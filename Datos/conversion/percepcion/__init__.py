"""Comprueba la percepción del actor 6e9a en ambos CD españoles."""
from pathlib import Path
from hashlib import sha256
import struct
from .parchear import parchear, verificar, REGLAS, PERFIL, _exigir

_perfiles = None
_FIRMA = '15eeab66c638d11eb96b1c3d848d95afc95a9973c9feae7fd97bbcb3739833db'


def _leer(overlay, sala):
    actores = [ctor - 0x800c4380 for tipo, ctor in
               struct.iter_unpack('<II', overlay[:0x300]) if tipo == 0x6e9a]
    _exigir(len(actores) == 1, 'No se localizó el guardia en ' + sala)
    # Posiciones con respecto al constructor de 6e9a, referidas al muelle.
    k = actores[0] - 0x1ea0
    _exigir(0 <= k+0x1e08 < k+0x6ffc <= len(overlay), 'Actor fuera de rango en ' + sala)
    def word(pc):
        return struct.unpack_from('<I', overlay, k + pc)[0]
    def dato(pc):
        return word(pc) & 0xffff
    # Verifica el mismo campo de alcance en inicialización y actualización.
    _exigir(word(0x1e08) == 0x3c07800e and word(0x6f48) == 0x3c02800e and
            word(0x1e0c) >> 16 == 0x94e7 and word(0x6f4c) >> 16 == 0x8c42 and
            dato(0x1e0c) == dato(0x6f4c) and word(0x1e10) >> 16 == 0x2406,
            'No coinciden los campos del alcance en ' + sala)
    # Excluir direcciones reubicadas. Incluye la resta vectorial, las
    # comparaciones, los dos filtros de obstáculos y el estado de salida.
    bloques = ((0x6e2c, 0x6ef0), (0x6f34, 0x6f48), (0x6f50, 0x6fe4),
               (0x6fe8, 0x6ff0), (0x6ff4, 0x6ffc))
    datos = b''.join(overlay[k+a:k+b] for a,b in bloques)
    _exigir(sha256(datos).hexdigest() == _FIRMA, 'Lógica de detección distinta en ' + sala)
    limites = dict(semicono=dato(0x1e10), cercania=dato(0x6f68),
                   altura=dato(0x6f44), margen=dato(0x6f54))
    _exigir(limites == REGLAS, 'Umbrales no compatibles en ' + sala)
    return dict(actor=actores[0], deteccion=k+0x6e2c, limites=limites)


def _cd(path):
    from psx import gcx_psx as p
    from alerta_psx import _SALAS
    from .oido import perfil
    data = Path(path).read_bytes()
    indice = p.stage_index(data)
    resultado = {}
    for sala in _SALAS.values():
        [fila] = [r for r in indice if r[0] == sala]
        recursos = [(k,t,v) for k,t,v in p.iter_stage(data,*fila) if t in (b'g', b'b')]
        [overlay] = [v for k,t,v in recursos if t == b'b']
        [gcx] = [v for k,t,v in recursos if (k,t)==('ea54',b'g')]
        ficha = _leer(overlay, sala)
        ficha['oido'] = perfil(overlay, p.Reader(gcx).script(), sala, ficha['actor'])
        resultado[sala] = ficha
    return resultado


def preparar(ps1, ps2):
    global _perfiles
    _perfiles = None
    from alerta_psx import CICLOS_H
    _exigir(PERFIL == CICLOS_H, 'Ha cambiado la marca de los directores adaptados')
    a, b = _cd(ps1), _cd(ps2)
    _exigir(a == b, 'Los sensores de ambos CD no coinciden')
    _perfiles = a
    return dict(salas=a, limites=REGLAS)


def objetivos(disc):
    import sigilo
    return sigilo.objetivos(disc)


def aplicar(disc, name, tag, raw):
    if (name,tag) not in objetivos(disc):
        return raw,[]
    from .oido import convertir
    _exigir(_perfiles is not None, 'Primero hay que verificar los dos CD de PSX')
    return convertir(name,raw,_perfiles)
