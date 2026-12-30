"""Verifica la entrega de GitHub sin acceder a imágenes de disco ni a Internet."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile

BASE = Path(__file__).resolve().parent
NOMBRE = 'MGS_Rebuild_PAL_13_UVR2_Colas_GO'
INDICE = 'ARCHIVOS.json'
EXTENSIONES = {'.py', '.ps1', '.cmd', '.c', '.cpp', '.in', '.h', '.txt', '.md', '.json', '.gz', '.csv'}
TABLAS = {'Datos/DEMOS/DVD1/plantilla.csv', 'Datos/conversion/jugable/salas.csv', 'Datos/src/mapa_dvd2.csv'}


def exigir(ok, mensaje):
    if not ok:
        raise ValueError(mensaje)


def recorrer(raiz):
    for p in sorted(raiz.iterdir()):
        if raiz == BASE and p.name == '.git':
            continue
        exigir(not p.is_symlink() and p.resolve().is_relative_to(BASE), 'Enlace externo o simbólico. ' + p.name)
        if p.is_dir():
            yield from recorrer(p)
        elif p.parent.name == '__pycache__' and p.suffix == '.pyc':
            continue
        else:
            exigir(p.is_file(), 'Entrada no admitida. ' + p.name)
            yield p.relative_to(BASE).as_posix(), p


def validar():
    vistos = dict(recorrer(BASE))
    marcas = json.loads(vistos[INDICE].read_text('utf8'))
    permitidos = set(marcas) | {INDICE}
    cambios = set(vistos) ^ permitidos
    exigir(not cambios, 'Hay archivos ajenos o ausentes. Revisa ' + ', '.join(sorted(cambios)[:5]))
    for n, p in vistos.items():
        ext = p.suffix.lower()
        exigir(ext in EXTENSIONES or p.name in {'.gitignore', '.gitattributes'}, 'Tipo no publicable. ' + n)
        if ext == '.csv':
            exigir(n in TABLAS, 'Tabla no distribuible. ' + n)
        if ext == '.gz':
            exigir(n == 'Datos/src/labios_pal.json.gz' or n.startswith('Datos/Recetas/'), 'GZIP no admitido. ' + n)
        if n.startswith('Datos/Recetas/'):
            exigir(n.endswith(('.json.gz', '.json')), 'Recurso privado. ' + n)
        if n != INDICE:
            exigir(hashlib.sha256(p.read_bytes()).hexdigest() == marcas[n], 'Archivo alterado. ' + n)
        if ext == '.py':
            compile(p.read_bytes(), n, 'exec')
    subprocess.run([sys.executable, '-I', '-B', '-c',
                    'import sys; sys.path.insert(0,sys.argv[1]); '
                    'from prueba_montaje import probar_recetas; '
                    'from pathlib import Path; probar_recetas(Path(sys.argv[2]))',
                    str(BASE/'Datos/src'), str(BASE/'Datos/Recetas')], check=True)
    print(f'{len(vistos)} archivos comprobados. Lista de distribución cerrada.')
    return vistos, marcas


def empaquetar():
    archivos, marcas = validar()
    destino = BASE.parent/(NOMBRE + '.zip')
    marcas[INDICE] = hashlib.sha256(archivos[INDICE].read_bytes()).hexdigest()
    with zipfile.ZipFile(destino, 'x') as z:
        for nombre in sorted(archivos):
            p = archivos[nombre]
            datos = p.read_bytes()
            exigir(hashlib.sha256(datos).hexdigest() == marcas[nombre], 'Cambio al empaquetar. ' + nombre)
            entrada = zipfile.ZipInfo(NOMBRE + '/' + nombre, (2026, 12, 28, 0, 0, 0))
            entrada.create_system = 3
            entrada.external_attr = 0o100644 << 16
            z.writestr(entrada, datos, compress_type=zipfile.ZIP_STORED if p.suffix=='.gz' else zipfile.ZIP_DEFLATED,
                       compresslevel=None if p.suffix=='.gz' else 9)
    with zipfile.ZipFile(destino) as z:
        exigir(z.testzip() is None and len(z.namelist()) == len(archivos), 'El ZIP no ha superado la verificación.')
    print(destino.name, hashlib.sha256(destino.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='comprueba la distribución sin crear un ZIP')
    if parser.parse_args().check:
        validar()
    else:
        empaquetar()
