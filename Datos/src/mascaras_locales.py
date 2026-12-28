"""Verifica el modelo de UVR y localiza las tomas de los dos DVD PAL."""
import hashlib
import mmap
import os
import tempfile
import urllib.request
from contextlib import contextmanager
from http.client import HTTPException
from pathlib import Path

import demo
import demo_dvd2
from discs import check, digest
from uvr_mdx import MODELOS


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
    rutas = {}
    for datos in MODELOS.values():
        nombre, tam, esperado = datos['nombre'], datos['bytes'], datos['sha256']
        destino = rutas[nombre] = carpeta / nombre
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
        for intento in range(3):
            url = datos['url']
            try:
                with _atomico(destino) as tmp, urllib.request.urlopen(url, timeout=120) as f:
                    _copiar_modelo(f, tmp, tam, esperado)
                break
            except (OSError, ValueError, HTTPException) as error:
                causa = type(error).__name__
                if intento < 2:
                    import time
                    time.sleep(2**intento)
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
