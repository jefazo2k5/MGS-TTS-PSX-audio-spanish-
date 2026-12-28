"""Ajusta los rótulos y gestos de las pistas añadidas sin alargar los WAV."""
import os,struct,tempfile
from pathlib import Path
from . import _sha,need
from .apendice import TIPO
from .dialogo import boca,paquete

# Sector de destino, locutor del CD, retrato usado por el programa PAL,
# páginas y sectores libres comprobados al materializar cada pista.
RUTAS={
    0x4090:(0x6588,0x35d30d,1,3),
    0x68d0:(0xd78a,0x2b343f,1,8),0x68d8:(0xd78a,0x2b343f,1,8),
    0x68e0:(0xd78a,0x2b343f,1,8),0x68e8:(0xd78a,0x2b343f,1,8),
    0x8f54:(0x33af,0x35d30d,1,8),0x95b0:(0x33af,0x35d30d,1,7),
    0xa025:(0x3d2c,0x721b33,1,6),0xa02b:(0x3d2c,0x75e28e,1,6),
    0xa155:(0x3d2c,0x721b33,1,6),
    0xb561:(0x6c22,0xb7680d,3,9),0xb56a:(0x6c22,0xb7680d,1,5),
    0xb56f:(0xd78a,0xb7680d,1,5),
}
def paquetes(buf):
    i=0
    while i<len(buf):
        t,n,ti,l=TIPO.unpack_from(buf,i)
        need(n>=16 and not n%16 and i+n<=len(buf),'VOX sin límite de paquete')
        yield t,ti,l,buf[i:i+n]
        i+=n
    need(i==len(buf) and t==240,'Falta fin del VOX')

def cambiar(datos,p,vox):
    k=p['sector_gc']
    loc,actor,count,hueco=RUTAS[k]
    cd=int(p['wav'][2])
    inicio=p['inicio'];antes=datos[inicio:inicio+p['longitud']]
    need(inicio==2048*k and _sha(antes)==p['sha256_tramo'],'El VOX de partida ha cambiado')
    # La pausa de Mei Ling también da voz a unos puntos suspensivos de Miller.
    # El actor de destino se toma de cada bloque PAL y se comprueba por separado.
    lab,subs,marcas=boca(vox[cd],p['sector_psx'],[(actor,None)]*count,p['muestras'],{loc:actor})
    if k==0x68e8:
        # El programa de guardado espera un rótulo sin actor en esta pausa.
        subs=subs[:12]+bytes(4)+subs[16:]
    if k==0xb561:
        need((lab,subs,marcas)==boca(vox[2],75626,[(actor,None)]*count,p['muestras'],{loc:actor}),
             'Los tiempos de Miller de ambos CD no coinciden')
    partes=[];clases=[];bocas=0
    for t,ti,l,raw in paquetes(antes):
        if t&65535==6:
            need(raw[16:20]==subs[:4] and raw[28:32]==subs[12:16] and ti==(13 if k==0x68e8 else 0) and l==0,
                 f'Páginas o locutor diferentes en {k:04X}')
            raw=paquete(t,ti,l,subs)
            clases.append(t>>16)
        elif t==7:
            need(raw[36:39]==lab[20:23] and l==0,'Locutor del gesto ajeno al retrato')
            raw=paquete(t,ti,l,lab)
            bocas+=1
        partes.append(raw)
    despues=b''.join(partes)
    need(bocas==1 and clases==[1,3,2,4,5,7] and len(despues)<=hueco*2048,
         f'Espacio o idiomas inesperados al sincronizar {k:04X}')
    n=max(len(antes),len(despues))
    need(not any(datos[inicio+len(antes):inicio+n]),'Se ocuparía otra pista de VOX')
    # No modificar la paginación OGG, el reloj del canal de audio ni la orden de fin.
    fijos=lambda b:[raw for t,_,_,raw in paquetes(b) if t!=7 and t&65535!=6]
    need(fijos(antes)==fijos(despues),'El audio de la escena cambió')
    for t,ti,l,raw in paquetes(despues):
        if t&65535==6:
            need(raw[16:16+len(subs)]==subs,'Tiempo de lectura diferente')
        if t==7:need(raw[16:16+len(lab)]==lab,'Gestos de locutor diferentes')
    datos[inicio:inicio+n]=despues.ljust(n,b'\0')
    nuevo=dict(p)
    nuevo.pop('marcas_300hz',None)
    nuevo.update(paginas=count,tiempos_psx=marcas,sha256_tramo=_sha(despues),longitud=len(despues))
    return nuevo

def aplicar(user,vox,info):
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    need(ruta.is_file() and not ruta.is_symlink(),'VOX fuera de la carpeta de instalación')
    pistas={}
    for x in [*info['radio_juego']['cambios'],info['ascensor']]:
        for p in x.get('pistas',[]):
            k=p['sector_gc']
            if k in RUTAS:pistas.setdefault(k,[]).append(p)
    need(set(pistas)==set(RUTAS),'Faltan pistas de sincronía de radio')
    datos=bytearray(ruta.read_bytes())
    original=len(datos)
    for k,grupo in pistas.items():
        need(all(p==grupo[0] for p in grupo),'Dos temporizaciones distintas para la misma voz')
        v=cambiar(datos,grupo[0],vox)
        for p in grupo:p.clear();p.update(v)
    need(len(datos)==original==97445888,'Cambió el tamaño de VOX')
    with tempfile.TemporaryDirectory(dir=ruta.parent) as temp:
        tmp=Path(temp)/'vox.dat'
        tmp.write_bytes(datos)
        need(_sha(tmp.read_bytes())==_sha(datos),'Escritura de tiempos incompleta')
        os.replace(tmp,ruta)
    return sum(grupo[0]['paginas'] for grupo in pistas.values())
