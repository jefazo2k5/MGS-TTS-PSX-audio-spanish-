"""Resuelve las referencias de las recetas usando exclusivamente los cuatro discos locales."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import os
import shutil
import sys

from discs import check, digest
from leer_guiones import extraer

# La huella comprueba los 349 conjuntos de rótulos, incluidos orden y tiempos.
HUELLA_GUIONES = 'f7715f07f7e03faa9299c9e02ddfde61f51f32988fcb8f609d344fa188d75534'
CAMPOS_GC = 'inicio_tick fin_tick inicio_aprox_s fin_aprox_s castellano ingles'.split()
CAMPOS_PS = 'linea inicio_s fin_s texto'.split()
CAMPOS_MARCA = 'linea palabra inicio_s fin_s confianza dtw_a dtw_b prob_token omitida'.split()
MOTIVOS = ('', 'Sin duración de atención', 'Duración o posición incompatible con la línea',
           'Sin actividad en la marca DTW')


def leer(p):
    with (gzip.open(p, 'rt', encoding='utf8') if p.suffix == '.gz' else p.open(encoding='utf8')) as fp:
        return json.load(fp)


def guardar(p, datos):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(json.dumps(datos, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode())


def tabla(p, campos, filas):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8-sig', newline='') as fp:
        w = csv.writer(fp, delimiter=';')
        w.writerow(campos)
        w.writerows(filas)


def cargar_par(base, clave):
    dvd, id_ = clave.split('_')
    return leer(base / 'Edicion' / dvd / (id_ + '.json.gz'))


def cargar_marcas(base, raiz, guiones):
    # Número de línea desde 1, intervalo semiabierto de caracteres desde 0.
    todas = leer(base / 'marcas.json.gz')
    check(len(todas) == 308 and sum(map(len, todas.values())) == 35862, 'Marcas incompletas.')
    palabras = {}
    for clave, filas in todas.items():
        guion = guiones[clave]
        campo = 'texto' if clave.startswith('CD') else 'ingles'
        marcas = []
        for n, pos, fin, t0, t1, confianza, a, b, prob, motivo in filas:
            rotulo = guion[n-1][campo]
            check(1 <= n <= len(guion) and 0 <= pos < fin <= len(rotulo), 'Posición inválida en ' + clave)
            marcas.append((n, rotulo[pos:fin], t0, t1, confianza, a, b, prob, MOTIVOS[motivo]))
        tabla(raiz / 'Marcas' / (clave + '.csv'), CAMPOS_MARCA, marcas)
        palabras[clave] = marcas
    return palabras


def fragmento(texto, edicion):
    """Etiqueta de un fragmento recortado a oído. Nunca modifica sus muestras."""
    if edicion is None:
        return texto
    if not edicion:
        return ''
    ini, fin, pregunta, coma, espacio, aspiracion, mayuscula = edicion
    texto = texto[ini:fin]
    if texto and mayuscula:
        texto = texto[0].upper() + texto[1:]
    if pregunta:
        texto = '¿' + texto
    if coma:
        texto = texto[:coma-1] + ',' + texto[coma-1:]
    if espacio:
        texto = texto[:espacio+2] + ' ' + texto[espacio+2:]
    if aspiracion:
        texto += 'h'
    return texto


def completar(f, g, guiones, marcas):
    gc = f['gc_key']
    check(len(f['bloques']) == len(g['bloques']), 'Falta una intervención a 1×.')
    for b, x in zip(f['bloques'], g['bloques']):
        fuente = b.get('fuente')
        b['texto'] = ' '.join(r['castellano'] for r in guiones[gc][b['de']-1:b['a']])
        es = ''
        if b.get('psx_de'):
            es = ' '.join(r['texto'] for r in guiones[fuente][b['psx_de']-1:b['psx_a']])
        b['es'] = fragmento(es, b.pop('_fragmento', None))
        x['texto'] = b['es'] or b['texto']
        detalle = b.get('receta', {}).get('detalle', {})
        voces = detalle.get('palabras_es', [])
        referencias = detalle.get('palabras_en', [])
        for origen, grupo in ((fuente, voces), (gc, referencias)):
            for p in grupo:
                _, p['texto'], t0, t1, *_ = marcas[origen][p.pop('_marca')]
                check(round(t0*44100) == p['marca_inicio_f'] and round(t1*44100) == p['marca_fin_f'],
                      'Desfase en la marca de palabra de ' + origen)
        for m in b.get('marcas', []):
            m['psx'] = voces[m.pop('_psx')]['texto']
            m['gc'] = referencias[m.pop('_gc')]['texto']
        if x.get('palabras'):
            for w, p in zip(x['palabras'], voces, strict=True):
                w['texto'] = p['texto']
                if w.pop('_en', 0):
                    w['en'] = referencias[p['pareja'] - 1]['texto']


def resolver(paths, base, raiz, refs, meta):
    guiones = extraer(paths, refs, meta)
    firma = hashlib.sha256(json.dumps(guiones, ensure_ascii=False, sort_keys=True,
                                       separators=(',', ':')).encode()).hexdigest()
    check(firma == HUELLA_GUIONES, 'Los textos o sus tiempos difieren de la edición PAL compatible. '
          'Comprueba los dos CD españoles y los dos DVD PAL originales.')
    print('Verificados 3.271 rótulos de PSX y 3.391 de GameCube.', flush=True)
    for k in meta:
        tabla(raiz / 'Guion_PSX' / (k + '.csv'), CAMPOS_PS, (r.values() for r in guiones[k]))
    marcas = cargar_marcas(base, raiz, guiones)

    def reconstruir():
        for k in sorted(refs):
            d, i = k.split('_')
            carpeta = raiz / 'Edicion' / d / i
            f, g = cargar_par(base, k)
            completar(f, g, guiones, marcas)
            tabla(carpeta / 'Guion_GC.csv', CAMPOS_GC, (r.values() for r in guiones[k]))
            guardar(carpeta / 'Receta.json', f)
            guardar(raiz / 'Edicion_1x' / d / i / 'Receta_1x.json', g)
            yield k, f, g
    from informes_locales import crear
    crear(raiz, reconstruir(), guiones)
    print('Resueltas las 35.862 marcas de palabra y ambas ediciones de las 179 escenas.', flush=True)
    return guiones


def preparar(paths, base, raiz, previo=None):
    from mascaras_locales import generar
    check(base.is_dir() and not raiz.is_relative_to(base), 'La carpeta privada debe estar fuera de las recetas públicas.')
    raiz.mkdir(parents=True, exist_ok=True)
    refs, meta = leer(base / 'originales.json'), leer(base / 'psx.json')
    for n in ('originales.json', 'psx.json', 'mascaras_sha256.json'):
        shutil.copyfile(base / n, raiz / n)
    guiones = resolver(paths, base, raiz, refs, meta)
    informe = generar(paths, raiz, refs, meta, guiones, previo)
    guardar(raiz / 'verificacion_separacion.json', informe)
    # La caché depende del contenido, no de la fecha o el número de ficheros reutilizados.
    entradas = sorted(p for p in raiz.rglob('*') if p.is_file() and p.suffix in ('.csv', '.json', '.msk', '.onnx')
                      and p.name not in ('inventario.json', 'verificacion_separacion.json', 'mascaras_cache.json'))
    guardar(raiz / 'inventario.json', {p.relative_to(raiz).as_posix(): digest(p) for p in entradas})


if __name__ == '__main__':
    anterior = os.getenv('RB_PREVIOUS')
    cache = Path(anterior).parent / 'Recetas' if anterior else None
    if len(sys.argv) == 3 and sys.argv[1] == '--modelos':
        from mascaras_locales import preparar_modelos
        preparar_modelos(Path(sys.argv[2]), cache)
    elif len(sys.argv) == 7:
        cd1, cd2, dvd1, dvd2, base, raiz = [Path(p).resolve() for p in sys.argv[1:]]
        preparar([cd1, cd2, dvd1, dvd2], base, raiz, cache)
    else:
        sys.exit('Uso interno · CD1 CD2 DVD1 DVD2 recetas_publicas carpeta_privada')
