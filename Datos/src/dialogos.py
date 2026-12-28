import os,sys,time,math,hashlib
from pathlib import Path
import numpy as np
from scipy import fft
from scipy.ndimage import uniform_filter,uniform_filter1d
from functools import lru_cache

R=44100
H=256
NS=(1024,2048,8192)
@lru_cache(maxsize=8)
def win(n):
    return np.hanning(n+1)[:-1].astype('f')
def stft(x,n,h=H):
    y=np.pad(x,n//2,mode='reflect')
    frames=np.lib.stride_tricks.sliding_window_view(y,n)[::h]
    return fft.rfft(frames*win(n),axis=-1,norm='ortho',workers=1)
def inv(z,n,l,h=H):
    y=fft.irfft(z,axis=-1,norm='ortho',workers=1)*win(n)
    out=np.zeros(len(y)*h+n,dtype='f')
    norm=np.zeros_like(out)
    for k in range(n//h):
        o=slice(k*h,k*h+len(y)*h)
        out[o]+=y[:,k*h:k*h+h].reshape(-1)
        norm[o].reshape(-1,h)[:]+=win(n)[k*h:k*h+h]**2
    i=slice(n//2,n//2+l)
    return out[i]/np.maximum(norm[i],.001)

class MRX:
    def __init__(self,path,nt=1):
        import onnxruntime as rt
        opt=rt.SessionOptions()
        opt.inter_op_num_threads=1
        opt.intra_op_num_threads=nt
        opt.add_session_config_entry('session.intra_op.allow_spinning','0')
        self.sess=rt.InferenceSession(str(path),sess_options=opt,providers=['CPUExecutionProvider'])
    def pasar(self,x):
        specs=[stft(x,n)for n in NS]
        feed={f'mag_{n}':np.abs(z).T[None].copy()for n,z in zip(NS,specs)}
        masks=self.sess.run(None,feed)
        return sum(inv(z*m[0,1].T,n,len(x)) for z,m,n in zip(specs,masks,NS))

# El seguimiento del centro permite respetar reverberación, paneo y ambiente.
VERSION='MRX-2'
HUELLA='d876c92d224f5d8cd2207d528b23369da895a6de71fb24132416fcb16f9f8424'
def centro(x):
    return .5*(x[:,0]+x[:,1])

def rms(x):
    return float(np.sqrt(np.mean(x*x,dtype=np.float64))) if len(x) else 0.

def residuo(m,d,s):
    """Máscara suave sobre el residuo de diálogo. No se aplica al campo lateral."""
    n=2048;h=512
    z=stft(m,n,h);v=stft(d,n,h);b=stft(s,n,h)
    def score(y):
        u=abs(y)
        return u/(u+abs(z-y)+2.e-8)
    q=score(v);r=score(b)
    quitar=q**.75*r**.5
    # Respetar graves de impacto, aire y ambiente. En una banda con poca
    # evidencia de voz, conservar la mezcla que ya trae el DVD.
    freq=np.linspace(0,R/2,z.shape[1],dtype='f')
    suavizar=np.interp(freq,[0,45,95,6800,11000,15000,18000],[0.,.20,1.,1.,.55,.18,.04]).astype('f')
    return inv((v+(z-v)*quitar)*suavizar,n,len(m),h)

def panorama(v,lateral):
    # Solo descontar la parte del lateral que sigue de forma estable al diálogo.
    a=uniform_filter1d(v*lateral,13231,mode='nearest')
    b=uniform_filter1d(v*v,13231,mode='nearest')
    c=uniform_filter1d(lateral*lateral,13231,mode='nearest')
    conf=np.abs(a)/np.sqrt(np.maximum(b*c,1.e-13))
    ganancia=np.clip(a/(np.maximum(b,0)+1.e-7),-.9,.9)*np.clip((conf-.46)/.34,0.,1.)
    return uniform_filter1d(ganancia,3087,mode='nearest')*v

def intervalos(n,rangos):
    spans=[]
    for a,b in sorted(rangos):
        a,b=max(0,int(a)),min(n,int(b))
        if a>=b:continue
        if spans and a-spans[-1][1]<R*1.1:spans[-1][1]=max(spans[-1][1],b)
        else:spans.append([a,b])
    return spans

def actividad(n,fragmentos,margen):
    # Una sola envolvente continua por grupo de réplicas. Las islas cortas no abren y cierran la base.
    spans=intervalos(n,((a-int(margen*R),b+int((margen+.18)*R))for a,b in fragmentos))
    y=np.zeros(n,'f')
    for a,b in spans:
        y[a:b]=1
        f=min((b-a)//2,round(R*.10))
        if f:
            w=np.sin(np.linspace(0,np.pi/2,f,dtype='f'))**2
            if a:y[a:a+f]=w
            if b<n:y[b-f:b]=w[::-1]
    return y,spans

def aplicar(modelo,x,spans,guia=None):
    """Procesa con contexto a cada lado. Las ventanas se funden en el mismo reloj PCM."""
    from concurrent.futures import ThreadPoolExecutor
    n=len(x); y=np.zeros(n,'f')
    margen=round(.55*R); overlap=round(.25*R)
    trozos=[]
    for inicio,fin in spans:
        paso=8*R
        for a in range(inicio,fin,paso):
            b=min(a+paso,fin)
            trozos.append((a,min(b+overlap,fin),a>inicio,min(overlap,fin-b)))
    def separar(datos):
        a,b,izq,f=datos
        i=max(0,a-margen);j=min(n,b+margen)
        m=x[i:j]
        nivel=rms(m)
        if nivel<1e-8:return a,b,np.zeros(b-a,'f')
        g=min(64.,.041/nivel)
        v=modelo.pasar(np.ascontiguousarray(m*g,dtype='f'))/g
        if guia is not None:v=residuo(m,v,guia[i:j])
        if not np.isfinite(v).all() or v.shape!=m.shape:raise ValueError('Resultado de separación no válido.')
        v=v[a-i:b-i].copy()
        if izq:
            q=min(len(v),overlap)
            v[:q]*=np.sin(np.linspace(0,np.pi/2,q,dtype='f'))**2
        if f:v[-f:]*=np.cos(np.linspace(0,np.pi/2,f,dtype='f'))**2
        return a,b,v
    tareas=max(1,min(3,int(os.getenv('RB_AUDIO_WORKERS','2'))))
    with ThreadPoolExecutor(max_workers=tareas) as pool:
        for i,(a,b,v) in enumerate(pool.map(separar,trozos),1):
            y[a:b]+=v
            if len(trozos)>4 and i%4==0:print(f'  Separación de diálogo · {i}/{len(trozos)}',flush=True)
    return y

def fondo(modelo,x,guia,fragmentos):
    env,spans=actividad(len(x),fragmentos,.58)
    m=centro(x);s=(x[:,0]-x[:,1])*.5
    v=aplicar(modelo,m,spans,centro(guia))
    pan=panorama(v,s)
    ret=x.copy()
    ret[:,0]-=(v+pan)*env
    ret[:,1]-=(v-pan)*env
    return ret

def proteger(v,anterior):
    # Comparar potencia en banda vocal. Una consonante filtrada en exceso
    # puede recuperarse aun cuando el resto de la frase tenga un nivel normal.
    from scipy.signal import butter,sosfilt
    banda=butter(2,[280,4700],btype='bandpass',fs=R,output='sos').astype('f')
    def energia(x):
        y=sosfilt(banda,x)
        return np.maximum(0.,uniform_filter1d(y*y,11025,mode='nearest'))
    v0=energia(anterior); v1=energia(v)
    proporcion=np.sqrt(v1/(v0+1.e-10))
    apoyo=np.clip((.56-proporcion)/.44,0.,1.)*np.clip((v0-2.e-7)/3.e-6,0.,1.)
    return uniform_filter1d(apoyo,5291,mode='nearest')

def voz_es(modelo,x,fragmentos,guia,registro=None):
    env,spans=actividad(len(x),fragmentos,.28)
    v=aplicar(modelo,centro(x),spans)
    ref=centro(guia)
    w=proteger(v,ref)
    limpio=(1.-w)*v+w*ref
    original=centro(x)
    # Devolver el timbre directo cuando domina la voz. Al subir los efectos
    # en PSX, disminuye de forma continua la fracción de audio sin filtrar.
    directo=original-limpio
    pv=np.maximum(0.,uniform_filter1d(limpio*limpio,6175,mode='nearest'))
    pb=np.maximum(0.,uniform_filter1d(directo*directo,6175,mode='nearest'))
    fraccion=np.sqrt(pv/(pv+pb+1.e-9))
    natural=uniform_filter1d(.075*fraccion + .69*np.clip((fraccion-.66)/.34,0.,1.)**2,3087,mode='nearest')
    res=(limpio+natural*directo)*env
    if registro is not None:
        registro['directo_medio']=round(float(np.sum(natural*env)/max(1.,float(env.sum()))),5)
        registro['apoyo_medio']=round(float(np.sum(w*env)/max(1.,float(env.sum()))),5)
        registro['apoyo_fuerte_s']=round(np.count_nonzero((w>.5)&(env>.2))/R,3)
    return np.repeat(res[:,None],2,axis=1)

def proteger_picos(base,voz,registro):
    """Limitación estéreo sin retrasos ni normalización global por un único pico."""
    from scipy.ndimage import maximum_filter1d
    limite=.989
    pico=0.;mini=1.;total=0
    ancho=2205
    paso=5*R
    # El contexto de los extremos sale de la mezcla previa a aplicar la ganancia.
    siguiente=None
    for a in range(0,len(base),paso):
        b=min(len(base),a+paso)
        extremo=min(len(base),b+ancho*2)
        nivel=np.max(np.abs(base[a:extremo]+voz[a:extremo]),axis=1)
        pico=max(pico,float(nivel.max()))
        margen=0 if siguiente is None else len(siguiente)
        if margen:nivel=np.concatenate((siguiente,nivel))
        siguiente=nivel[max(0,margen+b-a-ancho*2):margen+b-a].copy()
        if nivel.max()<=limite:continue
        maximo=maximum_filter1d(nivel,ancho,mode='nearest')
        g=uniform_filter1d(limite/np.maximum(maximo,limite),ancho,mode='nearest')[margen:margen+b-a]
        mini=min(mini,float(g.min()))
        total+=int(np.count_nonzero(g<.99999))
        base[a:b]*=g[:,None]
        voz[a:b]*=g[:,None]
    registro.update(pico_previo=pico,proteccion=mini,limitador_muestras=total,limite=limite,ventana_limite_f=ancho,ganancia_total=1.)
