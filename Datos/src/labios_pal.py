"""Sincronización de los retratos del códec PAL durante la construcción.

Cada entrada contiene sector, SHA-256 del gesto base, SHA-256 del nuevo
gesto y la diferencia binaria. El ajuste se aplica al paquete 7 después
de montar los guiones, el audio de las dos ramas y la opción Discovery.
Después se ajustan los tiempos de las páginas del códec base. Los dos
cambios se validan y se publican juntos en el VOX de esta instalación.
"""
import subtitulos_pal
import gzip
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

DATOS = Path(__file__).with_suffix('.json.gz')
FIRMA = '0f4af258808007f8203a1fda07e8e4689be9f49af11e2d08e45cb582a9b52515'
VOX = Path('mods/SpanishCodec_ES/shared/vox.dat')
TAM = 97445888
H = struct.Struct('>4I')
VR = 0x55F
PAUSAS = {0x68E8, 0xA025, 0xB56F}
LARGAS = {0x0BFD, 0x12B3, 0x1438, 0x21DF, 0x2EC9, 0x3098, 0x3552, 0x38F5, 0xA3E5}


def exigir(valido, texto):
    if not valido:
        raise ValueError('Labios PAL · ' + texto)


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


def catalogo():
    blob = DATOS.read_bytes()
    exigir(sha(blob) == FIRMA, 'Faltan datos de sincronización. Extrae de nuevo el paquete completo.')
    lista = json.loads(gzip.decompress(blob))
    sectores = [x[0] for x in lista]
    exigir(len(sectores) == 1006 and sectores == sorted(set(sectores))
           and not PAUSAS.intersection(sectores) and LARGAS.union({VR}).issubset(sectores),
           'Tabla de gestos incompleta.')
    return lista


def pistas(info):
    """Conservar todas las referencias al mismo sector, incluso tras guardar JSON."""
    grupos = {}
    for cambio in [*info['radio_juego']['cambios'], info['ascensor']]:
        for p in cambio.get('pistas', ()):
            grupos.setdefault(p['sector_gc'], []).append(p)
    exigir(len(grupos) == 21 and PAUSAS.issubset(grupos), 'Faltan voces complementarias.')
    if info['discovery']['instalada']:
        p = info['discovery']
        exigir(p['sector_gc'] == VR and VR not in grupos, 'Sector VR no reconocido.')
        grupos[VR] = [p]
    for s, grupo in grupos.items():
        exigir(all(p == grupo[0] for p in grupo) and grupo[0]['inicio'] == s*2048,
               f'Referencias incompatibles en {s:06X}.')
    return grupos


def comprobar_tramos(datos, grupos):
    for s, grupo in grupos.items():
        p = grupo[0]
        inicio = s*2048
        final = inicio+p['longitud']
        exigir(inicio < final <= TAM and sha(datos[inicio:final]) == p['sha256_tramo'],
               f'El tramo {s:06X} difiere del que se preparó en el guion.')


def leer(datos, sector, limite):
    pos = sector*2048
    error = f'Paquete PAL incorrecto en el sector {sector:06X}.'
    exigir(pos+16 <= limite and H.unpack_from(datos, pos) == (16,16,0,7), error)
    boca = None
    while pos+16 <= limite:
        tipo, n, marca, aux = H.unpack_from(datos, pos)
        exigir(16 <= n <= limite-pos and n%16 == 0, error)
        if tipo == 7:
            exigir(boca is None and (marca,aux) == (1,0) and n <= 4112, error)
            boca = (pos, pos+n)
        pos += n
        if tipo == 240:
            exigir(boca is not None and n == 16, error)
            return (*boca, pos)
    raise ValueError(error + ' Falta el cierre de la pista.')


def paginas(p):
    n = struct.unpack_from('<I',p)[0]
    ini, fin, g, a, z = struct.unpack_from('>2I2HI',p,4)
    exigir(ini <= fin and n == z and 16 == g < a <= z <= len(p)-4 and (z-a)%20 == 0,
           'Estructura de gestos no reconocida.')
    return p[4+a:4+z]


def comprobar_gestos(p, sector):
    """Reproducir la secuencia de órdenes por actor sin tocar el motor."""
    error = f'Secuencia de retratos incorrecta en {sector:06X}.'
    tabla = paginas(p)
    ini, fin, _, off = struct.unpack_from('>IIHH',p,4)
    exigir(ini == 0 and tabla, error)
    ultimo = max(t+d for _,t,d,_,_ in struct.iter_unpack('>5I',tabla))
    i = 20
    limite = 4+off
    actores = []
    while i+3 <= limite and 0x21 <= p[i] <= 0x26:
        exigir(p[i] == 0x21+len(actores), error)
        actores.append(int.from_bytes(p[i+1:i+3],'big'))
        i += 3
    exigir(actores and len(set(actores)) == len(actores), error)
    formas = [0]*len(actores)
    turno = None
    pulsos = cierre = 0
    hablan = set()
    while i < limite:
        q = p[i]
        i += 1
        if 65 <= q < 65+len(actores):
            turno = q-65
            continue
        exigir(turno is not None, error)
        if q == 0:
            formas[turno] = 0
            exigir(not any(formas) and not any(p[i:limite]) and hablan, error)
            exigir(fin == max(pulsos,ultimo-1), error)
            return cierre, len(hablan)
        if q == 16:
            exigir(i < limite, error)
            forma, dur = 0, p[i]
            i += 1
        elif 0x50 <= q <= 0x54:
            exigir(i+2 <= limite, error)
            forma, dur = q-0x50, int.from_bytes(p[i:i+2],'big')
            i += 2
        else:
            exigir(0x80 <= q < 0xD0, error)
            forma, dur = (q >> 4)-8, q & 15
        pulsos += dur
        if forma != 4:
            formas[turno] = forma
        if forma in (1,2,3) and dur:
            hablan.add(turno)
            cierre = pulsos+1
    raise ValueError(error + ' Falta el terminador.')


def ms_pal(pulso):
    """Primer fotograma a 60 Hz en que el lector PAL alcanza este pulso."""
    for t in range(0, 54001, 5):
        ms = round(t*1000/300)
        divisor = 13.5 if t <= 6096 else 13.75 if t <= 17600 else 13.85
        if int(t/divisor) >= pulso:
            return ms
    raise ValueError('Tiempo de códec fuera del rango previsto.')


def recorrer(datos, tabla, vr):
    siguientes = [fila[0] for fila in tabla[1:]] + [TAM//2048]
    for (s, antes, despues, mascara), sig in zip(tabla,siguientes,strict=True):
        if s == VR and not vr:
            exigir(not any(datos[s*2048:sig*2048]), 'La reserva de Discovery está ocupada.')
            continue
        a,b,fin = leer(datos,s,sig*2048)
        yield s,antes,despues,mascara,a,b,fin,sig*2048


def validar(datos, tabla, vr):
    """Verificar cada sector releyendo el VOX que se va a entregar."""
    exigir(len(datos) == TAM, 'Tamaño de VOX incorrecto.')
    cantidad = varios = 0
    muestras = {}
    for s,_,despues,_,a,b,_,_ in recorrer(datos,tabla,vr):
        p = datos[a+16:b]
        exigir(sha(p) == despues, f'El gesto de {s:06X} no corresponde a la edición 9.')
        cierre, actores = comprobar_gestos(p,s)
        if s in (0x4D6,0x6E0,0x3552,VR):
            muestras[f'{s:06X}'] = ms_pal(cierre)
        cantidad += 1
        varios += int(actores >= 2)
    exigir(cantidad == 1005+int(vr) and varios == 275+int(vr) and muestras['0004D6'] == 41483,
           'Número de voces, cambios de interlocutor o cierre del muelle incorrectos.')
    return dict(edicion=9, pal_hz=60, pistas=cantidad, con_varios_interlocutores=varios,
                continuaciones=len(LARGAS), discovery=vr, cierres_simulados_ms=muestras,
                sha256_tabla=FIRMA, sha256_vox=sha(datos))


def integrar(user, info):
    """Última etapa de VOX. Solo se ejecuta en el directorio nuevo del instalador."""
    ruta = user/VOX
    exigir('labios' not in info and not ruta.is_symlink() and ruta.stat().st_size == TAM,
           'Se esperaba un VOX recién construido.')
    tabla = catalogo()
    original = ruta.read_bytes()
    grupos = pistas(info)
    comprobar_tramos(original, grupos)
    final = info['voz_final']
    if final['ok']:
        exigir(final['sha256_vox'] == sha(original), 'El epílogo ha cambiado.')
    datos = bytearray(original)
    vr = VR in grupos
    cambios = {}
    for s,antes,despues,mascara,a,b,fin,limite in recorrer(original,tabla,vr):
        p = original[a+16:b]
        exigir(sha(p) == antes, f'Gesto de partida distinto en {s:06X}.')
        dif = bytes.fromhex(mascara)
        extra = len(dif)-len(p)
        exigir(0 <= extra and len(dif) <= 4096 and len(dif)%16 == 0
               and (extra > 0) == (s in LARGAS or s == VR)
               and fin+extra <= limite and not any(original[fin:fin+extra]),
               f'No se puede ampliar el bloque de {s:06X}.')
        nuevo = bytes(x^y for x,y in zip(p + bytes(extra),dif,strict=True))
        exigir(sha(nuevo) == despues and paginas(nuevo) == paginas(p),
               f'Fallo de conversión en {s:06X}.')
        # Mantener el sector y copiar íntegra la cola hasta F0 sobre el relleno.
        datos[a+4:a+8] = struct.pack('>I',16+len(nuevo))
        datos[a+16:fin+extra] = nuevo + original[b:fin]
        u,v,c = leer(datos,s,limite)
        exigir((u,v,c) == (a,b+extra,fin+extra) and datos[v:c] == original[b:fin]
               and datos[s*2048:a+4] == original[s*2048:a+4] and datos[a+8:a+16] == original[a+8:a+16],
               f'Cambio fuera de los gestos en {s:06X}.')
        if s in grupos:
            exigir(fin-s*2048 == grupos[s][0]['longitud'], f'Longitud de radio distinta en {s:06X}.')
            cambios[s] = (c-s*2048,sha(datos[s*2048:c]))
    exigir(set(cambios) == set(grupos)-PAUSAS, 'No se ajustaron todas las voces de radio.')
    del original
    # El sector VR ya ha recibido su copia independiente. Conservarla intacta.
    rotulos = subtitulos_pal.procesar(datos,tabla,aplicar=True)
    with tempfile.TemporaryDirectory(dir=ruta.parent) as temp:
        tmp = Path(temp)/'vox.dat'
        tmp.write_bytes(datos)
        publicado = tmp.read_bytes()
        exigir(publicado == datos, 'Escritura incompleta del VOX sincronizado.')
        informe = validar(publicado,tabla,vr)
        exigir(subtitulos_pal.procesar(publicado,tabla) == rotulos, 'Falló la relectura de los subtítulos.')
        for s,(n,firma) in cambios.items():
            for p in grupos[s]:
                p.update(longitud=n,sha256_tramo=firma)
        comprobar_tramos(publicado, grupos)
        os.replace(tmp,ruta)
    if final['ok']:
        final['sha256_vox'] = informe['sha256_vox']
    info['labios'] = informe
    info['subtitulos_codec'] = rotulos
    print('Subtítulos PAL ·',rotulos['paginas'],'páginas verificadas en',rotulos['pistas'],'pistas.',flush=True)
    print('Códec PAL ·',informe['pistas'],'pistas sincronizadas y verificadas.',flush=True)


def verificar(user, info):
    datos = (user/VOX).read_bytes()
    grupos = pistas(info)
    comprobar_tramos(datos, grupos)
    tabla = catalogo()
    calculado = validar(datos,tabla,VR in grupos)
    exigir(subtitulos_pal.procesar(datos,tabla) == info.get('subtitulos_codec'),
           'No coincide el informe de los subtítulos del códec.')
    exigir(info.get('labios') == calculado, 'El VOX terminado no coincide con la sincronización.')
    return calculado
