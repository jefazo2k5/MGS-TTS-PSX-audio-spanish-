"""Cálculo local, reanudable, de las máscaras de la guía de voz de MRX-2."""
from __future__ import annotations

import hashlib
import json
import math
import mmap
import os
import re
import struct
import tempfile
import urllib.request
import zlib
from contextlib import contextmanager
from http.client import HTTPException
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

import demo
import demo_dvd2
import discs
import mgs_datos as datos
from discs import check, digest
from mgs_datos import H, F, T, analisis, cantidad, ventanas
from PSX import extractor as ps

_SPLEETER = ('csukuangfj/sherpa-onnx-spleeter-2stems', '7001ba316a615cacddb3f9ef3ec416661a277e26')
_MRX = ('audiojs/mrx', 'dedc823a0bea2ed085d19e8b7f32589d35169ee8')
MODELOS = {
    'vocals.onnx': (*_SPLEETER, 39318336, 'bdc16ab6bf6117ddd4842c19e80e40e2be188fc555295064d424616b0224ac97'),
    'accompaniment.onnx': (*_SPLEETER, 39318343, '671ace17acd3720674a2bc14de32ac6292453dec20d9eb0ba4255d4ad8e3d8c0'),
    'mrx.int8.onnx': (*_MRX, 31287081, 'd876c92d224f5d8cd2207d528b23369da895a6de71fb24132416fcb16f9f8424'),
}
_INDICE = 'mascaras_cache.json'
_REFERENCIAS = 'mascaras_sha256.json'
_MGS1 = struct.Struct('<4sIB')


@contextmanager
def _atomico(destino):
    """No sustituir datos correctos por una descarga o escritura interrumpida."""
    with tempfile.NamedTemporaryFile(dir=destino.parent, delete=False, suffix='.tmp') as tmp:
        nombre = Path(tmp.name)
    try:
        yield nombre
        os.replace(nombre, destino)
    finally:
        nombre.unlink(missing_ok=True)


def _copiar_modelo(f, temporal, tam, esperado):
    h = hashlib.sha256()
    con = 0
    with temporal.open('wb') as out:
        while bloque := f.read(1024 * 1024):
            con += len(bloque)
            check(con <= tam, 'Tamaño de modelo incorrecto.')
            h.update(bloque)
            out.write(bloque)
    check(con == tam and h.hexdigest() == esperado, 'Modelo incompleto o huella incorrecta.')


def preparar_modelos(raiz, previo=None):
    """Descargar únicamente pesos fijados por SHA-256. No se envían datos de los discos."""
    carpeta = Path(raiz) / 'Modelo'
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = {nombre: carpeta / nombre for nombre in MODELOS}
    for nombre, destino in rutas.items():
        repo, revision, tam, esperado = MODELOS[nombre]
        if destino.is_file() and destino.stat().st_size == tam and digest(destino) == esperado:
            continue
        if previo:
            anterior = Path(previo) / 'Modelo' / nombre
            if anterior.is_file() and anterior.stat().st_size == tam:
                try:
                    with _atomico(destino) as tmp, anterior.open('rb') as f:
                        _copiar_modelo(f, tmp, tam, esperado)
                    continue
                except (OSError, ValueError):
                    pass
        print(f'Audio · Descargando {nombre} ({tam / 1048576:.1f} MiB)', flush=True)
        for ref in (revision, 'main'):
            url = f'https://huggingface.co/{repo}/resolve/{ref}/{nombre}'
            try:
                with _atomico(destino) as tmp, urllib.request.urlopen(url, timeout=120) as f:
                    _copiar_modelo(f, tmp, tam, esperado)
                break
            except (OSError, ValueError, HTTPException) as error:
                causa = type(error).__name__
        else:
            raise RuntimeError(f'No se pudo obtener y verificar {nombre} ({causa}). '
                               f'Comprueba la conexión y el espacio disponible. También puedes colocar '
                               f'el modelo indicado en MODELOS.md en {carpeta}.') from None
    return rutas


def pistas(path,dvd,esperadas):
    """Usa la posición de cada contenedor en su propio DVD, incluso para los 28 compartidos."""
    with path.open('rb') as fd,mmap.mmap(fd.fileno(),0,access=mmap.ACCESS_READ) as mm:
        inicio,largo=demo.fst(mm,dvd-1)['demo.dat']
        fin=inicio+largo
        cab=demo_dvd2.INICIO
        cortes=[a for a in range(inicio,fin-31,2048) if mm[a:a+12]==cab and mm[a+16:a+28]==cab]
        directorio={f'{(a-inicio)//2048:06X}':(a,b) for a,b in zip(cortes,cortes[1:]+[fin])}
        check(not esperadas.difference(directorio),f"DVD {dvd}. Faltan DEMO {sorted(esperadas.difference(directorio))}. Usa GGSPA4 PAL.")
        for identificador in sorted(esperadas):
            _,toma,motivo=demo_dvd2.contenido(mm,*directorio[identificador])
            check(toma and toma.eos and toma.hz==44100 and toma.canales==2,f'DVD {dvd} · {identificador}. Audio no compatible. {motivo}')
            yield identificador,toma


def tiempo(n,ls,gc):
    y=np.zeros(n,'f')
    for a,b,*_ in ls:
        a=max(0,math.floor((a-(.28 if gc else .38))*44100/H))
        b=min(n,math.ceil((b+(.44 if gc else .50))*44100/H)+2)
        y[a:b]=1
    return uniform_filter1d(y,7,mode='nearest')


def guardar_mask(p,q,n,tipo):
    with _atomico(p) as tmp, tmp.open('wb') as out:
        out.write(_MGS1.pack(b'MGS1',n,tipo))
        if q is not None:
            out.write(zlib.compress(memoryview(q),2))


class Motor:
    def __init__(self, rutas):
        import onnxruntime as ort
        opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
        opt.add_session_config_entry('session.intra_op.allow_spinning','0')
        self.models=[ort.InferenceSession(str(rutas[name+'.onnx']),sess_options=opt,providers=['CPUExecutionProvider']) for name in ['vocals','accompaniment']]
    def decidir(self,x,ls,gc,brief,p):
        n=len(x);ng=cantidad(n);q=np.zeros((ng,F),'u1')
        if not ls:
            guardar_mask(p,None,n,0)
            return 0
        if brief:
            guardar_mask(p,None,n,1)
            return 0
        v=ventanas(x)
        gate=tiempo(ng,ls,gc); margen=16
        sol=T-2*margen
        pasadas=0
        for a in range(0,ng,sol):
            b=min(ng,a+sol)
            if not np.any(gate[a:b]):continue
            u=max(0,a-margen);r=min(ng,a+sol+margen)
            mag=np.zeros((2,1,T,F),'f'); offset=u-a+margen
            mag[:,0,offset:offset+r-u]=np.abs(analisis(v[:,u:r])[:,:,:F])
            voz,base=[m.run(None,{'x':mag})[0][:,0,margen:margen+b-a] for m in self.models]
            pv=voz[0]**2+voz[1]**2
            pb=base[0]**2+base[1]**2
            f=pv/(pv+pb+1.e-10)
            # Mismo filtro para ambos canales, atendiendo a fase y balance.
            if gc:f=1.-(1.-f)**2.4
            else:f=f**1.18
            f*=gate[a:b,None]
            q[a:b]=np.rint(np.clip(f,0.,1.)*63).astype('u1')
            pasadas+=1
        guardar_mask(p,q,n,2)
        return pasadas


def _leer(ruta):
    """El índice de trabajo se puede reconstruir después de un fallo."""
    try:
        d = json.loads(ruta.read_text(encoding='utf-8-sig'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _tiempos(filas, gc):
    if gc:
        return [(int(r['inicio_tick']) / 300., int(r['fin_tick']) / 300.) for r in filas]
    # Los tiempos de edición PSX se guardaron en el reloj de origen.
    return [(float(r['inicio_s']) * 64 / 63, float(r['fin_s']) * 64 / 63) for r in filas]


def _recuperar(origen, destino, huellas, n, tipo, gc):
    if not huellas or not origen.is_file():
        return None
    try:
        with origen.open('rb') as f:
            firma, largo, clase = _MGS1.unpack(f.read(_MGS1.size))
        if firma != b'MGS1' or abs(largo - n) > (0 if gc else 1) or clase != tipo:
            return None
        if origen.stat().st_size > _MGS1.size + cantidad(largo) * F * 2:
            return None
        contenido = origen.read_bytes()
        h = datos.sha(contenido)
        if h not in huellas:
            return None
        if origen != destino:
            with _atomico(destino) as tmp:
                tmp.write_bytes(contenido)
        return h
    except (OSError, struct.error):
        return None


def generar(paths, raiz, referencia, meta, guiones, previo=None):
    """Genera solo las guías utilizadas por las recetas. Las tomas VOX son voz directa."""
    raiz = Path(raiz)
    carpeta = raiz / 'Mascaras'
    carpeta.mkdir(parents=True, exist_ok=True)
    modelos = preparar_modelos(raiz, previo)
    originales = _leer(raiz / _REFERENCIAS)
    indice = _leer(raiz / _INDICE)
    caches = [(raiz, indice)]
    if previo and Path(previo) != raiz:
        caches.append((Path(previo), _leer(Path(previo) / _INDICE)))
    resumen = dict(generadas=0, reutilizadas=0, modificadas=0, coincidentes=0, diferentes=0)
    motor = None
    hechas = set()

    def procesar(k, filas, gc, sha, n, decodificar):
        nonlocal motor
        if k in hechas:
            return
        archivo = carpeta / (k + '.msk')
        ls = _tiempos(filas, gc)
        check(ls, f'Faltan tiempos de voz para {k}.')
        brief = k.startswith('DVD1_') and k[5:] <= '007413'
        firma = ['MGS1-v1', k, sha, n, ls, brief, [m[-1] for m in MODELOS.values()]]
        entrada = datos.sha(json.dumps(firma, separators=(',', ':')).encode('ascii'))
        for base, registros in caches:
            reg = registros.get(k)
            huellas = {originales[k]} if isinstance(originales.get(k), str) else set()
            if isinstance(reg, dict) and reg.get('entrada') == entrada and isinstance(reg.get('sha256'), str):
                huellas.add(reg['sha256'])
            h = _recuperar(base / 'Mascaras' / archivo.name, archivo, huellas, n,
                           1 if brief else 2, gc)
            if h:
                resumen['reutilizadas'] += 1
                break
        else:
            print(f'Audio · Calculando máscara {len(hechas)+1} · {k}', flush=True)
            if brief:
                guardar_mask(archivo, None, n, 1)
            else:
                if motor is None:
                    motor = Motor(modelos)
                x = decodificar()
                check(abs(len(x) - n) <= (0 if gc else 1), f'Longitud de audio inesperada en {k}.')
                motor.decidir(x, ls, gc, False, archivo)
            resumen['generadas'] += 1
            h = digest(archivo)
        if k in originales:
            # La FFT, ONNX Runtime y zlib pueden diferir ligeramente entre plataformas.
            resumen['coincidentes' if h == originales[k] else 'diferentes'] += 1
        indice[k] = {'entrada': entrada, 'sha256': h}
        with _atomico(raiz / _INDICE) as tmp:
            tmp.write_text(json.dumps(indice, sort_keys=True), encoding='utf8')
        hechas.add(k)

    for cd in (1, 2):
        claves = sorted(k for k in meta if datos.validar_key(k)[:2] == (cd, 'DEMO'))
        if not claves:
            continue
        print(f'Audio · Verificando las tomas de PSX del CD {cd}', flush=True)
        with ps.PSImage(discs.pista(Path(paths[cd-1]))) as iso:
            cine = iso.file('DEMO.DAT')
        check(ps.H(cine) == (datos.CD1 if cd == 1 else datos.CD2),
              f'El archivo DEMO.DAT del CD {cd} no coincide con la edición española.')
        for k in claves:
            procesar(k, guiones[k], False, meta[k]['sha'], round(meta[k]['dur'] * 44100),
                     lambda: datos.fuente(k, {f'cd{cd}': cine}, meta))
        del cine

    for dvd in (1, 2):
        disco = f'DVD{dvd}'
        esperadas = set()
        for k in referencia:
            check(re.fullmatch(r'DVD[12]_[A-F0-9]{6}', k), 'Identificador de DVD incorrecto.')
            if k.startswith(disco + '_'):
                ficha = raiz / 'Edicion' / disco / k[5:] / 'Receta.json'
                if demo.readj(ficha)['modo'] != 'original':
                    esperadas.add(k[5:])
        if not esperadas:
            continue
        print(f'Audio · Comprobando las pistas originales del DVD {dvd}', flush=True)
        for ident, toma in pistas(Path(paths[dvd+1]), dvd, esperadas):
            k = f'{disco}_{ident}'
            ref = referencia[k]
            if datos.sha(toma.ogg) != ref['sha']:
                resumen['modificadas'] += 1
                continue
            original = ref['original']
            check(re.fullmatch(r'DVD[12]_[A-F0-9]{6}', original), 'Nombre de máscara incorrecto.')
            procesar(original, guiones[k], True, ref['sha'], ref['muestras'],
                     lambda: datos.ogg(toma.ogg, toma.muestras))
    print(f"Audio · {resumen['generadas']} máscaras nuevas, {resumen['reutilizadas']} reutilizadas "
          f"y {resumen['modificadas']} pistas modificadas sin filtrar.", flush=True)
    return resumen
