"""Entrada de búsqueda para el aviso original del ascensor."""
from pathlib import Path

FIRMA=b'ASCENSOR_103430_01029C1C_4090_5279\n'
NOMBRE='ascensor_4090.wav'
ANTES=b'{0x004084u, 2u, 4006u, L"00245.wav"},'
DESPUES=b'{0x0040A8u, 1u, 12290u, L"00330.wav"},'
NUEVO=b'{0x004090u, 1u, 5279u, L"ascensor_4090.wav"},'

def insertar(b):
    if b.count(ANTES)!=1 or b.count(DESPUES)!=1 or b'0x004090u' in b:
        raise ValueError('Mezclador distinto para el aviso del ascensor')
    p=b.index(ANTES)+len(ANTES)
    if b[p:b.index(DESPUES)].strip() or b.index(DESPUES)<=p:
        raise ValueError('Orden del mezclador no compatible con el nuevo sector')
    return b[:p]+b'\n    '+NUEVO+b[p:]


def aplicar(b,src):
    marca=Path(src)/'source/ascensor.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de ascensor inválida')
    return insertar(b)
