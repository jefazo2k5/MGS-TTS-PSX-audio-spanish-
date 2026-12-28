"""Traslada la distancia de visión de los tres estados de guardia de PSX a PAL."""
from pathlib import Path
from collections import Counter

from historia.gcl import Body, formula, g
from Narrativa_S22.darpa_stage_patch import hash24, need
from psx import gcx_psx as p
from reglas.reglas import _table


TAG = 0x06180720
# Áreas con patrullas homólogas. La traslación del origen no altera distancias.
SALAS = {
    'area01a': ('s00a', (1, 2)), 'area02a': ('s01a', (1,)),
    'area04a': ('s02a', (1,)), 'area06a': ('s04a', (1,)),
    'area07a': ('s02c', (1,)), 'area09a': ('s06a', (1,)),
    'area10a': ('s07a', (1,)), 'area21a': ('s13a', (2,)),
    'area23a': ('s15a', (1, 2)), 'area24a': ('s16c', (2,)),
}
NIVELES = {10: 0, 20: 0, 30: 1, 40: 2, 50: 3}
ORIGEN = ('11000412', '11000414', '11000416')
DESTINO = ('110000ac', '110000ae', '110000b0')
GUARDIAS = {hash24(n): '%06x' % n for n in (0x455f00, 0xab5915)}
_psx = None


def objetivos(disc):
    return {(name, TAG) for name, (_, dvds) in SALAS.items() if disc in dvds}


def _uno(xs, donde):
    filas = list(xs)
    need(len(filas) == 1, f'Sigilo, {donde}. Se encontraron {len(filas)} candidatos')
    return filas[0]


def _recorrer(v):
    if isinstance(v, dict):
        if 'cmd' in v:
            yield v
        v = list(v.values())
    if isinstance(v, list):
        for x in v:
            yield from _recorrer(x)


def _actores(v, actor):
    return (c for c in _recorrer(v) if c['cmd'] == 'chara' and c['args'][0] == actor)


def _escrituras(rama):
    for c in rama['commands']:
        if c['cmd'] == 'eval':
            for x in c['args']:
                if x.get('writes') in ORIGEN:
                    yield x


def _perfil(s, zona):
    # Comprueba el enlace director -> procedimientos -> patrulleros, no sólo
    # la presencia de variables locales con esos números en el main.
    directores = []
    for c in _actores(s, 0xc6d7):
        opts = c['options']
        if opts.get('l') != [{'var': k} for k in ORIGEN]:
            continue
        need(opts.get('n'), 'Director sin patrullas en ' + zona)
        for ref in opts['n']:
            pr = s[ref['proc']]
            need(any(a['options'].get('r') for a in _actores(pr, 0x6e9a)),
                 'Procedimiento sin ruta de patrulla en ' + zona)
        directores.append(c['at'])
    need(directores, 'Falta el director de guardias en ' + zona)
    selector = _uno((c for c in s['main']['commands'] if c['cmd'] == 'if'
                     and any(_escrituras(c['branches'][0]))), 'selector en ' + zona)
    ramas = selector['branches']
    pruebas = [p.decode_expr(r['test']['hex']) if 'test' in r else None for r in ramas]
    need(pruebas == [['==', {'var': '11800002'}, i] for i in range(3)] + [None],
         'Selector de dificultad PSX no reconocido en ' + zona)
    perfiles = {}
    for nivel in range(4):
        estado = {'11800002': nivel}
        rama = next(r for r, t in zip(ramas, pruebas) if t is None or p.calc(t, estado))
        valores = {}
        for x in _escrituras(rama):
            var = x['writes']
            arbol = p.decode_expr(x['hex'])
            need(var not in valores and arbol[:2] == ['=', {'var': var}],
                 'Asignación PSX ambigua en ' + zona)
            valor = p.calc(arbol[2], estado)
            need(type(valor) == int and 4000 <= valor <= 8000, 'Alcance PSX fuera de rango en ' + zona)
            valores[var] = valor
        need(len(valores) == 3, 'Falta un estado PSX en ' + zona)
        perfiles[nivel] = [valores[k] for k in ORIGEN]
    return dict(selector=selector['at'], directores=directores, vision=perfiles)


def _cd(path):
    data = Path(path).read_bytes()
    index = p.stage_index(data)
    result = {}
    for zona, _ in SALAS.values():
        row = _uno((r for r in index if r[0] == zona), zona)
        gcx = _uno((v for k, t, v in p.iter_stage(data, *row)
                    if (k, t) == ('ea54', b'g')), 'GCX de ' + zona)
        result[zona] = _perfil(p.Reader(gcx).script(), zona)
    return result


def preparar(ps1, ps2):
    global _psx
    _psx = None
    a, b = _cd(ps1), _cd(ps2)
    need(a == b, 'Los alcances de los guardias difieren entre ambos CD')
    _psx = a
    return dict(vision_por_sala=a, niveles_pal_psx=NIVELES)


def _actores_pal(raw, bounds, name):
    clases = Counter()
    ajustados = 0
    normales = [bytes.fromhex(k) for k in DESTINO]
    for a, b in bounds.values():
        src = raw[a:b]
        if not any(k in src for k in GUARDIAS):
            continue
        body = Body(src)
        for pc in body.by:
            if body.ident(pc) != b'\xa7\x92\x65':
                continue
            args = body.kids[pc]
            tipo = body.bytes(args[0])
            if tipo not in GUARDIAS:
                continue
            opciones = [k for k in args if body.by[k][1] >> 4 == 5]
            i = _uno((k for k in opciones if src[body.by[k][2]] == ord('i')), 'visión de ' + name)
            campos = [body.bytes(h) for h in body.kids[i]]
            if campos != normales:
                # Refuerzo de la pasarela del almacén. Preservar el sumando
                # +1600 del primer estado y todos los argumentos de su actor.
                need(name == 'area23a' and tipo == hash24(0xab5915)
                     and campos == [bytes.fromhex('39110000ac014006a4a0')] + normales[1:],
                     'Perfil individual desconocido en ' + name)
                ajustados += 1
            clases[GUARDIAS[tipo]] += 1
    # Todas las lecturas pertenecen a los actores identificados y todas
    # las escrituras deben corresponder a los cinco niveles de main.
    n = sum(clases.values())
    need(n and ajustados == int(name == 'area23a') and
         all(raw.count(k) == n + len(NIVELES) for k in normales),
         'Uso adicional o incompleto de un radio de visión en ' + name)
    return dict(clases)


def _ramas(body):
    selector = _uno((q for q in body.kids[0] if body.ident(q) == g.IF_COMMAND and
                     body.bytes(body.kids[q][0]) == formula(['==', '11800018', 10]) and
                     body.bytes(body.kids[body.kids[q][1]][0])[1:5] == bytes.fromhex(DESTINO[0])),
                    'selector PAL de patrulla')
    hijos = body.kids[selector]
    need(body.bytes(hijos[-1]) == b'\0' and len(hijos) == len(NIVELES) + 2,
         'Número de ramas de dificultad PAL inesperado')
    ramas = [hijos[:2]]
    for q in hijos[2:-1]:
        need(body.by[q][1] >> 4 == 5 and body.src[body.by[q][2]] == ord('i')
             and len(body.kids[q]) == 2, 'Rama de dificultad PAL desconocida')
        ramas.append(body.kids[q])
    for nivel, (cond, bloque) in zip(NIVELES, ramas):
        need(body.bytes(cond) == formula(['==', '11800018', nivel])
             and body.by[bloque][1] >> 4 == 8 and len(body.kids[bloque]) >= 3,
             'Condición PAL alterada')
        for var, pc in zip(DESTINO, body.kids[bloque]):
            x = body.bytes(pc)
            valor = int.from_bytes(x[6:8], 'little', signed=True)
            need(4000 <= valor <= 12000 and x == formula(['=', var, valor]),
                 'Alcance PAL desconocido o fuera de rango')
            yield nivel, var, pc, valor


def aplicar(disc, name, tag, raw):
    if (name, tag) not in objetivos(disc):
        return raw, []
    need(_psx is not None, 'Primero hay que leer los dos guiones de PSX')
    ps = SALAS[name][0]
    _, bounds = _table(raw)
    clases = _actores_pal(raw, bounds, name)
    start, end = bounds['main']
    body = Body(raw[start:end])
    cambios = []
    nuevo = bytearray(raw)
    for nivel, var, pc, antes in _ramas(body):
        indice = DESTINO.index(var)
        ps_nivel = NIVELES[nivel]
        valor = _psx[ps]['vision'][ps_nivel][indice]
        if antes == valor:
            continue
        literal = start + pc + 6
        nuevo[literal:literal + 2] = valor.to_bytes(2, 'little')
        cambios.append(dict(offset=literal, dificultad_pal=nivel, dificultad_psx=ps_nivel,
                            estado=indice, antes=antes, despues=valor))
    for nivel, var, pc, valor in _ramas(Body(bytes(nuevo[start:end]))):
        need(valor == _psx[ps]['vision'][NIVELES[nivel]][DESTINO.index(var)],
             'No se pudo verificar el alcance de ' + name)
    return bytes(nuevo), [dict(tipo='vision_guardias', zona_psx=ps, actores=clases,
                              distancias=cambios)] if cambios else []
