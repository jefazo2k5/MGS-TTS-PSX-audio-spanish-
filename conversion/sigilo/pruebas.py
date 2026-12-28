"""Verificación aislada sobre los dos CD y ambos stage.dat ya convertidos."""
from collections import Counter
import json
from pathlib import Path
import sys

from historia.gcl import Body, formula, sf
from Narrativa_S22.darpa_stage_patch import need
from psx import gcx_psx as p
from radio_pal import parsed_stage
from reglas.reglas import _table
import sigilo as mod
from stage import assets, signature


def rechazar(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Se aceptó una entrada incompatible')


def guion_modificado(cd):
    data = Path(cd).read_bytes()
    r = next(r for r in p.stage_index(data) if r[0] == 's00a')
    gcx = next(x for k, t, x in p.iter_stage(data, *r) if (k, t) == ('ea54', b'g'))
    s = p.Reader(gcx).script()
    pred = next(c for c in s['main']['commands']
                if c['cmd'] == 'if' and any(mod._escrituras(c['branches'][0])))
    x = next(mod._escrituras(pred['branches'][1]))
    dato = bytes.fromhex(x['hex'])
    need(dato[6:9] == b'\x01\x0f\xa0', 'Falta el radio original')
    def cambiar(valor):
        x['hex'] = (dato[:7] + valor.to_bytes(2, 'big') + dato[9:]).hex()
    cambiar(0)
    rechazar(mod._perfil, s, 's00a')
    cambiar(4001)
    need(mod._perfil(s, 's00a')['vision'][1] == [4001, 4000, 4000],
         'No se ha leído el valor real del guion modificado')
    pred['branches'][1]['test'] = pred['branches'][0]['test']
    rechazar(mod._perfil, s, 's00a')


def comprobar(disc, name, tag, raw, perfiles):
    out, detalle = mod.aplicar(disc, name, tag, raw)
    need(len(detalle) == 1 and len(raw) == len(out), 'Cantidad de cambios inválida')
    fila = detalle[0]
    origen = perfiles[fila['zona_psx']]['vision']
    main = Body(out[slice(*_table(out)[1]['main'])])
    for nivel, var, pc, valor in mod._ramas(main):
        esperado = origen[mod.NIVELES[nivel]][mod.DESTINO.index(var)]
        need(main.bytes(pc) == formula(['=', var, esperado]) and valor == esperado, 'Perfil incorrecto')
    recuperar = bytearray(out)
    for x in fila['distancias']:
        k = x['offset']
        need(recuperar[k:k+2] == x['despues'].to_bytes(2, 'little') and x['antes'] != x['despues'],
             'Literal nuevo inconsistente')
        recuperar[k:k+2] = x['antes'].to_bytes(2, 'little')
    need(recuperar == raw, 'Se han tocado bytes ajenos a los literales')
    a, b = [parsed_stage(v, name) for v in (raw, out)]
    need(signature(a) == signature(b) and a['opaque'] == b['opaque'], 'Cambios de radio o instrucciones')
    need(mod.aplicar(disc, name, tag, out) == (out, []), 'Segunda aplicación inestable')
    need(mod.aplicar(disc, name, tag+1, raw) == (raw, []), 'Modificación fuera del GCX')
    pos = fila['distancias'][0]['offset']
    rechazar(mod.aplicar, disc, name, tag, raw[:pos]+b'\x00\x00'+raw[pos+2:])
    # Simula una lectura distinta en el primer guardia.
    seq = bytes.fromhex('69110000ac110000ae110000b0')
    need(seq in raw, 'Falta el parámetro -i')
    rechazar(mod.aplicar, disc, name, tag, raw.replace(seq, b'j'+seq[1:], 1))
    return fila


def probar(ps1, ps2, gc1, gc2):
    guion_modificado(ps1)
    perfiles = mod.preparar(ps1, ps2)['vision_por_sala']
    need(perfiles['s00a']['vision'][1] == [4000, 4000, 4000]
         and perfiles['s02a']['vision'][1] == [5000, 7000, 6000]
         and perfiles['s16c']['vision'][3] == [8000, 8000, 8000],
         'Perfiles de referencia incorrectos')
    resumen = []
    for disc, archivo in enumerate((gc1, gc2), 1):
        vistos = set()
        data = Path(archivo).read_bytes()
        n, actores = 0, Counter()
        targets = mod.objetivos(disc)
        for row in sf.stage_index(data):
            name = row['name']
            if (name, mod.TAG) not in targets:
                continue
            for group, blob in sf._groups(data, row):
                for tag, raw in assets(blob, group):
                    if (name, tag) not in targets:
                        continue
                    need((name, tag) not in vistos, 'GCX duplicado')
                    vistos.add((name, tag))
                    fila = comprobar(disc, name, tag, raw, perfiles)
                    n += len(fila['distancias'])
                    actores.update(fila['actores'])
        del data
        need(vistos == targets, 'Faltan salas')
        resumen.append(dict(dvd=disc, salas=len(vistos), actores=dict(actores), constantes=n))
    return resumen


if __name__ == '__main__':
    if len(sys.argv) != 5:
        raise SystemExit('Uso: python -B -m sigilo.pruebas CD1/STAGE.DIR CD2/STAGE.DIR DVD1/stage.dat DVD2/stage.dat')
    print(json.dumps(probar(*sys.argv[1:]), ensure_ascii=False, indent=2))
