"""Entrada de la cuarta pista de Miller en la oscuridad."""
from pathlib import Path
FIRMA=b'MILLER_099E3A_B561_90459_75626_13460\n'
NOMBRE='miller_b561.wav'
ANTES=b'{0x00B54Fu, 1u, 12710u, L"01022.wav"},'
DESPUES=b'{0x00B578u, 1u, 12116u, L"01023.wav"},'
NUEVO=b'{0x00B561u, 1u, 13460u, L"miller_b561.wav"},'

def insertar(b):
    if b.count(ANTES)!=1 or b.count(DESPUES)!=1 or b'0x00B561u' in b:
        raise ValueError('Mezclador distinto para la pista de Miller')
    p=b.index(ANTES)+len(ANTES)
    if b[p:b.index(DESPUES)].strip() or b.index(DESPUES)<=p:
        raise ValueError('Orden del mezclador no compatible con el nuevo sector')
    return b[:p]+b'\n    '+NUEVO+b[p:]

def aplicar(b,src):
    marca=Path(src)/'source/miller.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de Miller inválida')
    return insertar(b)
