"""Reconstrucción determinista de la mezcla a partir de las ventanas guardadas."""
import hashlib
import math
import struct
import wave
from pathlib import Path

import numpy as np

HZ=44100

def exigir(ok,msg):
    if not ok:raise ValueError(msg)

def superponer(x,y,pos,t,ventana,sol,fades):
    if sol not in fades:
        fades[sol]=(np.sin(np.linspace(0,np.pi/2,sol,dtype=np.float32))**2)[:,None]
    f=fades[sol]
    y[t:t+sol]*=1-f
    y[t:t+sol]+=x[pos:pos+sol]*f
    y[t+sol:t+ventana]=x[pos+sol:pos+ventana]

def repetir_onda(x,m,plan):
    """Reconstruye exactamente las ventanas elegidas, sin repetir la búsqueda."""
    if plan['tipo']=='copiar' and m==len(x):return x.copy()
    if plan['tipo']=='pausas':
        partes=[]
        a=b=0
        for fin,hasta,accion in plan['partes']:
            if not (a<fin<=len(x) and b<hasta<=m):raise ValueError('Partición de voz inválida')
            if accion['tipo']=='pausas':raise ValueError('Partición anidada no válida')
            partes.append(repetir_onda(x[a:fin],hasta-b,accion))
            a,b=fin,hasta
        if a!=len(x) or b!=m:raise ValueError('Partición incompleta')
        return np.concatenate(partes)
    if plan['tipo']!='wsola':raise ValueError('Método de audio desconocido')
    ancho=plan['ventana_f']
    pasos=plan['ventanas']
    if not (80<=ancho<=min(len(x),m,1764) and pasos and pasos[0]==[0,0]):
        raise ValueError('Ventana inicial inválida')
    y=np.empty((m,2),np.float32)
    y[:ancho]=x[:ancho]
    anterior=0
    fades={}
    for pos,t in pasos[1:]:
        sol=anterior+ancho-t
        if not (0<sol<ancho and t+ancho<=m and 0<=pos<=len(x)-ancho):
            raise ValueError('Ventana de solapamiento inválida')
        superponer(x,y,pos,t,ancho,sol,fades)
        anterior=t
    if anterior+ancho!=m or pasos[-1][0]+ancho!=len(x):raise ValueError('Falta el final de la toma')
    return y

def rampa(n,ms):
    z=min(round(ms*.001*HZ),n//2)
    env=np.ones((n,1),np.float32)
    if z>1:
        v=np.sin(np.linspace(0,np.pi/2,z,dtype=np.float32))**2
        env[:z,0]=v;env[-z:,0]=v[::-1]
    return env

def repetir_bloque(r,don,base,voz,original,fondo,conservar_fondo=False,cola=None):
    p,q=r['psx_f']
    a,b=r['salida_f']
    iz,dr=r['zona_f']
    exigir(0<=p<q<=len(don) and 0<=iz<=a<b<=dr<=min(len(voz),len(fondo)),
           'Corte fuera de la pista')
    exigir(not np.any(voz[iz:dr]),'Dos voces se solapan')
    exigir(r['mapa_f'][0]==[0,0] and r['mapa_f'][-1]==[q-p,b-a],'Límites de mapa distintos al corte')
    y=repetir_onda(don[p:q],b-a,r['algoritmo'])
    for k in ('ganancia','reduccion','ajuste_pico'):
        exigir(0<r[k]<=32 and math.isfinite(r[k]),'Ganancia inválida')
    exigir(r['fundido_ms']==7. and r['fundido_base_ms']==14.,'Fundido incompatible')
    y*=r['ganancia']
    fundido=rampa(len(y),r['fundido_ms'])
    if cola is not None:
        z=min(round(r['fundido_ms']*.001*HZ),len(y)//2)
        if z:fundido[-z:]=1.
        cola*=r['ganancia']
    y*=fundido
    env=rampa(dr-iz,r['fundido_base_ms'])
    bg=fondo[iz:dr].copy() if original is fondo else original[iz:dr]*(1-env)+fondo[iz:dr]*env
    zona=slice(a-iz,b-iz)
    if r['reduccion']<1:
        escala=1-(1-r['reduccion'])*env
        if not conservar_fondo:bg*=escala
        y*=escala[zona]
        if cola is not None:cola*=escala[zona][-1]
        if r['ajuste_pico']!=1.:
            if not conservar_fondo:bg[zona]*=r['ajuste_pico']
            y*=r['ajuste_pico']
            if cola is not None:cola*=r['ajuste_pico']
    base[iz:dr]=bg
    voz[a:b]=y


def huella_archivo(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as src:
        for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def pista(path,x):
    """WAV de trabajo estéreo en coma flotante para no recortar picos."""
    exigir(len(x)>0 and x.shape==(len(x),2),'Dimensiones de audio incorrectas')
    with path.open('xb') as f:
        f.write(struct.pack('<4sI4s4sIHHIIHHH4sII4sI',b'RIFF',50+len(x)*8,b'WAVE',b'fmt ',18,
                          3,2,HZ,HZ*8,8,32,0,b'fact',4,len(x),b'data',len(x)*8))
        for i in range(0,len(x),HZ*5):
            z=np.ascontiguousarray(x[i:i+HZ*5],dtype='<f4')
            exigir(np.isfinite(z).all(),'Muestra no finita')
            z.tofile(f)


def reconstruir(ficha,gc,fondo,don,destino,separar=False,registro=None):
    """Devuelve el SHA-256 del WAV estéreo PCM16. Nunca reemplaza una salida.

    gc y fondo son matrices de la escena (frames, 2) a 44.100 Hz. La función
    don(clave) devuelve la voz separada de PSX. En modo original se ignora
    don. separar admite True o la carpeta concreta para las pistas de trabajo.
    """
    destino=Path(destino)
    destino.parent.mkdir(parents=True,exist_ok=True)
    exigir(not destino.exists(),'Ya existe el WAV de salida')
    n=ficha['n']
    modo=ficha['modo']
    exigir(modo in ('solo_es','original'),'Modo de receta no compatible')
    gc=np.asarray(gc,dtype=np.float32)
    exigir(0<n<530000000 and gc.shape==(len(gc),2) and abs(len(gc)-n)<HZ*.1,
           'Duración de la escena incompatible')
    if fondo is not None:
        fondo=np.asarray(fondo,dtype=np.float32)
        exigir(gc.shape==fondo.shape,'El fondo no corresponde a esta escena')
    if modo=='solo_es':exigir(fondo is not None,'Falta fondo de GameCube')
    referencia=fondo if modo=='solo_es' else gc
    base=np.zeros((n,2),np.float32)
    base[:min(n,len(referencia))]=referencia[:n]
    es=np.zeros_like(base)
    if modo=='solo_es':
        from colas_voz import espacios, decidir
        # En 1× la cola se lee antes de que se recorte el donante.
        directo=registro is not None and not ficha.get('_previstas_1x')
        libres=espacios(ficha) if directo else {}
        pendientes=[]
        for i,b in enumerate(ficha['bloques']):
            if b['accion']!='ES':continue
            x=don(b['fuente'])
            cola=None
            if registro is not None:
                cola,datos=decidir(x,b,libres[i],i+1) if directo else b['_cola']
                registro.setdefault('colas',[]).append(datos)
            repetir_bloque(b['receta'],x,base,es,fondo,fondo,
                           conservar_fondo=registro is not None,cola=cola)
            if cola is not None:
                pendientes.append((b['receta']['salida_f'][1],cola))
        for t,cola in pendientes:
            fin=t+len(cola)
            exigir(fin<=n and not np.any(es[t:fin]),'Una cola invadiría otra voz')
            es[t:fin]=cola
    ganancia=ficha.get('ganancia_global',1.) if registro is None else 1.
    exigir(0<ganancia<=1.,'Protección de picos incorrecta')
    if ganancia!=1.:
        base*=ganancia
        es*=ganancia
    if registro is not None:
        # Los cortes y los movimientos de las ventanas no cambian.
        from dialogos import proteger_picos
        proteger_picos(base,es,registro)
        niveles=[]
        for bloque in ficha['bloques']:
            if bloque.get('accion')!='ES':continue
            a,b=bloque['receta']['salida_f']
            rms=float(np.sqrt(np.mean(es[a:b]**2,dtype=np.float64)))
            niveles.append([a,b,round(20.*math.log10(max(1.e-9,rms)),2)])
        registro['rms_voz_dbfs']=niveles
        registro['revisar_bajo']=[i for i,(_,_,v) in enumerate(niveles,1) if v< -55.]
        if niveles and all(v<=-150 for _,_,v in niveles):raise ValueError('Toda la voz española quedó muda. Se ha detenido la instalación.')
    if separar:
        carpeta=destino.parent/(destino.stem+'_pistas') if separar is True else Path(separar)
        carpeta.mkdir(exist_ok=False,parents=True)
        if fondo is not None:
            pista(carpeta/'Voz_GC.wav',gc-fondo)
            pista(carpeta/'Fondo_GC.wav',fondo)
        pista(carpeta/'Base_GC.wav',base)
        pista(carpeta/'Voz_ES.wav',es)
    with destino.open('xb') as salida,wave.open(salida,'wb') as f:
        f.setparams((2,2,HZ,0,'NONE',''))
        for ini in range(0,n,HZ*5):
            mix=base[ini:ini+HZ*5]+es[ini:ini+HZ*5]
            exigir(np.isfinite(mix).all(),'Muestras de mezcla no válidas')
            f.writeframesraw(np.rint(np.clip(mix,-1,1)*32767).astype('<i2').tobytes())
    return huella_archivo(destino)
