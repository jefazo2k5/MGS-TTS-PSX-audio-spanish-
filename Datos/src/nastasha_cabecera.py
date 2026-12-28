"""Añade dos relojes sin sustituir el audio ni los registros de PAL."""
from pathlib import Path
FIRMA=b'NASTASHA_129699_8F54_2066_1543C4_95B0_3064\n'
NOMBRE='nastasha_8f54.wav'
CAMBIOS=(
 (b'{0x008F50u, 1u, 3326u, L"00409.wav"},',b'{0x008F54u, 1u, 2066u, L"nastasha_8f54.wav"},',
  b'{0x008F5Cu, 1u, 34790u, L"00724.wav"},'),
 (b'{0x0095ACu, 2u, 2309u, L"00237.wav"},',b'{0x0095B0u, 2u, 3064u, L"00428.wav"},',
  b'{0x0095B7u, 2u, 7884u, L"00429.wav"},'))

def insertar(b):
    for ant,new,sig in CAMBIOS:
        if b.count(ant)!=1 or b.count(sig)!=1 or new[:10] in b:
            raise ValueError('Mezclador distinto para 141.52')
        p=b.index(ant)+len(ant)
        if b[p:b.index(sig)].strip() or b.index(sig)<=p:
            raise ValueError('Sector intermedio ocupado en 141.52')
        b=b[:p]+b'\n    '+new+b[p:]
    return b


def aplicar(b,src):
    marca=Path(src)/'source/nastasha.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de 141.52 inválida')
    return insertar(b)
