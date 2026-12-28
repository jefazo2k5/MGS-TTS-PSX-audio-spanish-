"""Separa el original estéreo a 44,1 kHz sin alterar el reloj de las recetas."""
from pathlib import Path
import hashlib
import json
import os
import tempfile

import numpy as np
from scipy.ndimage import uniform_filter1d
from uvr_mdx import MODELOS, Modelo

R = 44100
GC = PSX = 'inst'
VERSION = 'UVR-13.3-HQ5'
HUELLA = hashlib.sha256(json.dumps(
    [VERSION, MODELOS], sort_keys=True).encode()).hexdigest()


def es_briefing(clave):
    return clave.startswith('DVD1_') and clave[5:] <= '007413'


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


def _huella(x):
    return hashlib.sha256(memoryview(np.ascontiguousarray(x)).cast('B')).digest()


def _leer(ruta, llave, n):
    # La cabecera fija evita deserializar objetos o reservar memoria según
    # dimensiones tomadas de una caché anterior.
    try:
        if ruta.stat().st_size != n*8 + 64:
            return
        with ruta.open('rb') as f:
            if f.read(32) != llave:
                return
            firma = f.read(32)
            x = np.fromfile(f, dtype='<f4', count=2*n)
        if x.size == 2*n and _huella(x) == firma and np.isfinite(x).all():
            return x.reshape(n, 2)
    except OSError:
        return


def _guardar(ruta, llave, y):
    y = np.ascontiguousarray(y, dtype='<f4')
    with tempfile.NamedTemporaryFile(dir=ruta.parent, suffix='.part', delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open('wb') as f:
            f.write(llave + _huella(y))
            y.tofile(f)
        os.replace(tmp, ruta)
    finally:
        tmp.unlink(missing_ok=True)


class Separador:
    def __init__(self, recetas):
        self.modelos = Path(recetas)/'Modelo'
        self.cache = Path(recetas)/'UVR_cache'
        self.cache.mkdir(exist_ok=True)
        anterior = os.getenv('RB_PREVIOUS')
        self.anterior = Path(anterior).parent/'Recetas'/'UVR_cache' if anterior else None
        self.modelo = None

    def _inferir(self, clave, tipo, x, zonas, es_gc):
        config = json.dumps([HUELLA, clave, tipo, zonas, es_gc], separators=(',', ':')).encode()
        llave = hashlib.sha256(config + _huella(x)).digest()
        ruta = self.cache/(llave.hex()+'.pcm')
        for carpeta in (self.cache, self.anterior):
            if carpeta is None:
                continue
            pista = _leer(carpeta/ruta.name, llave, len(x))
            if pista is not None:
                if carpeta != self.cache:
                    _guardar(ruta, llave, pista)
                return pista, 'caché verificada'
        if self.modelo is None or self.modelo.clave != tipo:
            self.modelo = None
            self.modelo = Modelo(self.modelos, tipo, hilos=min(6, os.cpu_count() or 2))
        m = self.modelo
        print(f"  {clave} · {m.dispositivo} · {MODELOS[tipo]['nombre']} · {len(x)/R:.1f} s", flush=True)
        y = m.primaria(x, denoise=False, overlap=None, zonas=zonas, pcm16=es_gc)
        if y.shape != x.shape or not np.isfinite(y).all():
            raise ValueError(f'Salida de UVR no válida en {clave}.')
        _guardar(ruta, llave, y)
        return y, m.dispositivo

    def procesar(self, clave, x, fragmentos, es_gc, registro=None):
        x = np.asarray(x, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
            raise ValueError(f'Pista de origen no válida en {clave}.')
        tipo = GC if es_gc else PSX
        n = len(x)
        fragmentos = list(fragmentos)
        env, activas = actividad(n, fragmentos, .58 if es_gc else .28)
        # Calcular las ventanas a partir del origen de la pista. Los recortes
        # de la receta se aplican después de la separación en ambos discos.
        pista, dispositivo = self._inferir(clave, tipo, x, activas, es_gc)
        y = x.copy() if es_gc else np.zeros_like(x)
        for i,j in activas:
            if es_gc:
                y[i:j] -= (x[i:j]-pista[i:j]) * env[i:j,None]
            else:
                y[i:j] = (x[i:j]-pista[i:j]) * env[i:j,None]
        if registro is not None:
            registro.update(modelo=MODELOS[tipo]['nombre'], sha256=MODELOS[tipo]['sha256'],
                            dispositivo=dispositivo, tramos_f=activas, solapamiento='Default',
                            doble_polaridad=False, salto_f=256000, canales=2, hz=R,
                            origen_f=0, pista='Instrumental' if es_gc else 'Vocals',
                            compensacion=MODELOS[tipo]['compensacion'],
                            hz_origen=44100 if es_gc else (22050 if '_VOX_' in clave else 33075),
                            conversion='PCM16' if es_gc else 'ADPCM PSX y sinc Kaiser')
        return y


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
