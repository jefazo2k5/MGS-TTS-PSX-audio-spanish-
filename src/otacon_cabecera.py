"""Entrada de la indicación geográfica de Otacon en la torre."""
from pathlib import Path
FIRMA=b'OTACON_06AAAF_06B76E_A155_85722_3208_A025_A02B\n'
NOMBRE='otacon_a155.wav'
ANTES=b'{0x00A14Fu, 2u, 4179u, L"00460.wav"},'
DESPUES=b'{0x00A15Eu, 2u, 1704u, L"00461.wav"},'
NUEVO=b'{0x00A155u, 1u, 3208u, L"otacon_a155.wav"},'

def insertar(b):
    if b.count(ANTES)!=1 or b.count(DESPUES)!=1 or b'0x00A155u' in b:
        raise ValueError('Mezclador distinto para la voz de Otacon')
    p=b.index(ANTES)+len(ANTES)
    if b[p:b.index(DESPUES)].strip() or b.index(DESPUES)<=p:
        raise ValueError('Orden del mezclador no compatible con el nuevo sector')
    b=b[:p]+b'\n    '+NUEVO+b[p:]

    antes=b'{0x00A01Cu, 1u, 17510u, L"00925.wav"},'
    despues=b'{0x00A046u, 1u, 5865u, L"00926.wav"},'
    if b.count(antes)!=1 or b.count(despues)!=1 or b'0x00A025u' in b or b'0x00A02Bu' in b:
        raise ValueError('Mezclador distinto para las pistas de Otacon')
    p=b.index(antes)+len(antes)
    if b[p:b.index(despues)].strip() or b.index(despues)<=p:
        raise ValueError('Secuencia de voces de Otacon incorrecta')
    return (b[:p]+b'\n    {0x00A025u, 1u, 3290u, L"otacon_a025.wav"},'
            +b'\n    {0x00A02Bu, 1u, 4936u, L"otacon_a02b.wav"},'+b[p:])

def aplicar(b,src):
    marca=Path(src)/'source/otacon.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de Otacon inválida')
    return insertar(b)
