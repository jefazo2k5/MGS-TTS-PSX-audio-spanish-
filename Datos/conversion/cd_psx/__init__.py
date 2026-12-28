"""Lectura local de los dos archivos de escenarios desde las pistas PSX españolas."""
from __future__ import annotations

from pathlib import Path
import hashlib
import importlib
import shutil
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[1]
RC3 = RAIZ.parent / 'src'
REFERENCIAS = (
    (69867520, '2f47ad0aaf12ef6bba457fb0ac60e95eaf3c095a19b47ddd3f34db2fbd202eb5'),
    (69861376, '66bbd49ee162d0b40bbc4f91bd05f80636c77be4b3c42d9df2ea9ea04af2e9a9'),
)


def _lector(src):
    """Usa los lectores de CUE y de sectores del mismo instalador RC3."""
    carpeta = Path(src).resolve(strict=True)
    sys.path.insert(0, str(carpeta))
    try:
        lector = importlib.import_module('discs')
        if (Path(lector.__file__).resolve() != carpeta / 'discs.py'
                or Path(lector.ps.__file__).resolve() != carpeta / 'PSX' / 'extractor.py'):
            raise ImportError('Hay otro lector de CD cargado. Usa el src de la misma instalación de RC3.')
        return lector
    finally:
        sys.path.pop(0)


def _ubicar(archivos, esperado):
    # PSImage separa los directorios, quita el sufijo ISO ;1 y convierte a mayúsculas.
    candidatas = []
    for ruta, (lba, tam) in archivos.items():
        partes = ruta.split('/')
        normal = partes[-1] in ('STAGE.DIR', 'STAGE.DAT')
        anidado = len(partes) >= 2 and partes[-2] in ('STAGE.DIR', 'STAGE') and partes[-1] == 'DAT'
        if normal or anidado:
            candidatas.append((ruta, lba, tam))
    if not candidatas:
        raise ValueError('No se encuentra STAGE.DIR ni STAGE.DAT en el sistema de archivos del CD.')
    aptas = [fila for fila in candidatas if fila[-1] == esperado]
    if not aptas:
        raise ValueError('Tamaño de STAGE distinto del esperado. Revisa el orden de los CD y la edición española.')
    if len(aptas) > 1:
        raise ValueError('El CD contiene varias entradas STAGE del mismo tamaño. No se puede elegir una con seguridad.')
    return aptas[0]


def _copiar(lector, pista, cd, destino):
    tam, huella = REFERENCIAS[cd - 1]
    with lector.ps.PSImage(lector.pista(Path(pista))) as imagen:
        # La edición se identifica por el contenido, como VOX.DAT en RC3.
        # El nombre del ejecutable por sí solo no acredita una versión del guion.
        _, (_, n) = imagen.find('SYSTEM.CNF')
        if not 0 < n <= 65536:
            raise ValueError('SYSTEM.CNF de tamaño inesperado.')
        serial = imagen.serial()
        nombre, lba, _ = _ubicar(imagen.files, tam)
        destino.parent.mkdir()
        h = hashlib.sha256()
        with destino.open('xb') as salida:
            for desplazamiento in range(0, tam, 1024 * 1024):
                bloque = min(tam - desplazamiento, 1024 * 1024)
                datos = imagen.read(lba + desplazamiento // 2048, bloque)
                if len(datos) != bloque:
                    raise ValueError('Pista truncada en STAGE.')
                h.update(datos)
                salida.write(datos)
        if h.hexdigest() != huella or destino.stat().st_size != tam:
            raise ValueError('El contenido de STAGE difiere de la edición española verificada.')
        print(f'CD {cd} de PSX ({serial}) · {nombre} verificado por SHA-256', flush=True)


def extraer(paths_cd1_cd2, directorio_temporal, src=RC3):
    """Devuelve (Path, Path) para get_profile o --psx en un directorio de trabajo del instalador."""
    paths = tuple(paths_cd1_cd2)
    if len(paths) != 2:
        raise ValueError('Selecciona el CD 1 y el CD 2 de PSX en orden.')
    lector = _lector(src)
    base = Path(directorio_temporal).resolve()
    base.mkdir(parents=True, exist_ok=True)
    trabajo = Path(tempfile.mkdtemp(prefix='stage-psx-', dir=base))
    salidas = tuple(trabajo / f'CD{cd}' / 'STAGE.DIR' for cd in (1, 2))
    try:
        for cd, (pista, destino) in enumerate(zip(paths, salidas), 1):
            try:
                _copiar(lector, pista, cd, destino)
            except (ValueError, OSError) as exc:
                raise ValueError(f'CD {cd} de PSX. {exc}') from exc
        return salidas
    except BaseException:
        shutil.rmtree(trabajo, ignore_errors=True)
        raise
