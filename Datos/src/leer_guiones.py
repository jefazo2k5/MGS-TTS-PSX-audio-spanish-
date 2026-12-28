"""Lectura local y en memoria de subtítulos de los cuatro discos PAL."""
from collections import defaultdict
import mmap
from pathlib import Path
import struct

import demo
from discs import check, pista
from PSX import extractor as ps


_GLIFOS = dict(zip((8, 15, 19, 23, 24, 29, 32, 65, 66, 74), 'áéíñóúü¿¡…'))
_GLIFOS_GC = {**_GLIFOS, 4: 'É', 0x68: 'Á', 0x73: 'Ú'}
_INICIO_GC = struct.pack('>III', 16, 16, 0)
_IDIOMAS = {0x50004: 'castellano', 0x10004: 'ingles'}
_FILA = struct.Struct('<4I')


def _normalizar(texto):
    """Mantiene la convención de espacios y escapado de las tablas de edición."""
    texto = ' '.join(texto.split())
    return "'" + texto if texto[:1] in ('=', '-', '+', '@') else texto


def _rotulos_psx(datos, vox):
    check(len(datos) >= 16, 'Cabecera de texto PSX truncada.')
    pos, fin = struct.unpack_from('<HI', datos, 10)
    check(16 <= pos <= fin <= len(datos), 'Punteros de texto PSX inválidos.')
    while pos < fin:
        check(pos + 16 <= fin, 'Entrada de texto PSX truncada.')
        paso, inicio, duracion, _ = _FILA.unpack_from(datos, pos)
        limite = pos + paso if paso else fin
        check(pos + 16 <= limite <= fin, 'Tamaño de subtítulo PSX inválido.')
        raw = datos[pos + 16:limite].split(b'\0', 1)[0]
        if vox:
            raw = raw.replace(b'\x80#\x80N', b' ')
        raw = raw.replace(b'\x80|', b' ')
        for codigo, letra in _GLIFOS.items():
            raw = raw.replace(bytes((31, codigo)), letra.encode('utf-8'))
        texto = _normalizar(raw.decode('utf-8'))
        if texto:
            yield inicio, inicio + duracion, texto
        pos = limite


def _datos_psx(datos, claves, vox):
    inicios = ps.ps_starts(datos)
    inicios.append(len(datos))
    for clave, ficha in claves:
        numero = int(clave.rsplit('_', 1)[1])
        pos = ficha['sector'] * 2048
        check(1 <= numero < len(inicios) and inicios[numero - 1] == pos,
              f'Índice del CD distinto del esperado en {clave}.')
        fin = inicios[numero]
        filas = []
        while pos + 4 <= fin and datos[pos] != 0xf0:
            longitud = int.from_bytes(datos[pos + 1:pos + 4], 'little')
            check(4 <= longitud <= fin - pos, f'Paquete PSX inválido en {clave}.')
            if datos[pos] == 3:
                paquete = datos[pos + 4:pos + longitud]
                for inicio, final, texto in _rotulos_psx(paquete, vox):
                    filas.append(dict(linea=str(len(filas) + 1),
                                      inicio_s=str(inicio / 25), fin_s=str(final / 25),
                                      texto=texto))
            pos += longitud
        check(pos < fin and datos[pos] == 0xf0, f'Pista PSX truncada en {clave}.')
        check(len(filas) == ficha['rotulos'], f'Número de rótulos incorrecto en {clave}.')
        yield clave, filas


def _texto_gc(raw):
    partes = []
    pos = 0
    while pos < len(raw):
        codigo = raw[pos]
        pos += 1
        if not codigo:
            break
        if codigo == 31 and pos < len(raw):
            glifo = raw[pos]
            pos += 1
            partes.append(_GLIFOS_GC.get(glifo, f'[1F {glifo:02X}]'))
        elif codigo == 128 and raw[pos:pos + 1] == b'|':
            pos += 1
            partes.append('\n')
        elif codigo in (10, 13):
            partes.append('\n')
        elif 32 <= codigo < 127:
            partes.append(chr(codigo))
        else:
            partes.append(f'[{codigo:02X}]')
    return ''.join(partes).strip()


def _rotulos_gc(buf, pos, longitud):
    check(longitud >= 20, 'Cabecera de texto del DVD truncada.')
    p = pos + 20
    fin = p + struct.unpack_from('<I', buf, pos + 16)[0]
    check(fin <= pos + longitud, 'Longitud de texto del DVD inválida.')
    while p + 16 <= fin:
        inicio, final, _, paso = _FILA.unpack_from(buf, p)
        if not paso and not any(buf[p:fin]):
            return
        check(paso >= 16 and paso % 4 == 0 and p + paso <= fin and final >= inicio,
              'Entrada de texto del DVD inválida.')
        texto = _texto_gc(buf[p + 16:p + paso])
        if texto:
            yield inicio, final, texto
        p += paso
    check(not any(buf[p:fin]), 'Cola de texto del DVD incompleta.')


def _escena_gc(buf, pos, fin, clave):
    # Los dos idiomas se emparejan por marcas de tiempo, nunca por posición.
    grupos = defaultdict(lambda: {idioma: [] for idioma in _IDIOMAS.values()})
    while pos + 16 <= fin:
        tipo, longitud, _, _ = demo.H.unpack_from(buf, pos)
        if tipo == 0xf0 or not (tipo or longitud):
            break
        check(longitud >= 16 and longitud % 16 == 0 and pos + longitud <= fin,
              f'Paquete del DVD inválido en {clave}.')
        if tipo in _IDIOMAS:
            for inicio, final, texto in _rotulos_gc(buf, pos, longitud):
                grupo = grupos[inicio, final][_IDIOMAS[tipo]]
                if texto not in grupo:
                    grupo.append(texto)
        pos += longitud
    return [dict(inicio_tick=str(inicio), fin_tick=str(final),
                 inicio_aprox_s=str(inicio / 300), fin_aprox_s=str(final / 300),
                 castellano=_normalizar(' '.join(grupo['castellano'])),
                 ingles=_normalizar(' '.join(grupo['ingles'])))
            for (inicio, final), grupo in sorted(grupos.items())]


def _dvd(buf, dvd, refs):
    archivos = demo.fst(buf, dvd - 1)
    check('demo.dat' in archivos, f'Falta DEMO.DAT en el DVD {dvd}.')
    base, longitud = archivos['demo.dat']
    fin = base + longitud
    inicios = [p for p in range(base, fin - 31, 2048)
               if buf[p:p + 12] == _INICIO_GC and buf[p + 16:p + 28] == _INICIO_GC]
    inicios.append(fin)
    for pos, limite in zip(inicios, inicios[1:]):
        clave = f'DVD{dvd}_{(pos - base) // 2048:06X}'
        if clave in refs:
            yield clave, _escena_gc(buf, pos, limite, clave)


def extraer(paths, refs, meta):
    """Devuelve las tablas de las recetas solicitadas. Orden CD1, CD2, DVD1, DVD2."""
    check(len(paths) == 4, 'Se necesitan dos CD y dos DVD.')
    tablas = {}
    for cd, ruta in enumerate(paths[:2], 1):
        with ps.PSImage(pista(Path(ruta))) as disco:
            check(disco.serial() == ps.SERIALS['PAL'][cd - 1],
                  f'CD {cd} de PSX incorrecto. Revisa el orden y la edición española.')
            for tipo in ('DEMO', 'VOX'):
                claves = [(k, v) for k, v in meta.items() if k.startswith(f'CD{cd}_{tipo}_')]
                if claves:
                    tablas.update(_datos_psx(disco.file(tipo + '.DAT'), claves, tipo == 'VOX'))
    for dvd, ruta in enumerate(paths[2:], 1):
        with Path(ruta).open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as buf:
            tablas.update(_dvd(buf, dvd, refs))
    faltan = (set(meta) | set(refs)) - tablas.keys()
    check(not faltan, 'Faltan pistas o escenas en los discos. ' + ', '.join(sorted(faltan)))
    return tablas
