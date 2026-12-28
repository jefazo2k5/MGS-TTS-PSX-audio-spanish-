"""Entradas adicionales que se materializan desde los sectores de los dos CD."""
from pathlib import Path
PISTAS={
 0x6c0:(1,38889,104244,4728),0x6d0:(1,38919,1009316,45774),
 0x6e0:(1,39635,1210412,54894),0x6f0:(1,38550,224952,10202),
 0x700:(1,40099,165704,7515),0x710:(1,47116,106400,4825),
 0x720:(2,39667,63756,2891),0x730:(2,40950,133588,6058)}
FIRMA=b'CAMPBELL_5_PAL_ES\n'
def nombre(n):return f'campbell_{n:04x}.wav'
def insertar(b):
    a=b'{0x000692u, 1u, 85887u, L"00030.wav"},'
    z=b'{0x00077Du, 1u, 58560u, L"00031.wav"},'
    if b.count(a)!=1 or b.count(z)!=1 or b.index(a)>b.index(z) or b[b.index(a)+len(a):b.index(z)].strip():
        raise ValueError('Tabla de entradas de voz distinta')
    texto=''.join('\n    {0x%06Xu, %du, %du, L"%s"},'%(k,cd,ms,nombre(k)) for k,(cd,_,_,ms) in PISTAS.items())
    return b.replace(a,a+texto.encode('ascii'))
def aplicar(b,src):
    m=Path(src)/'source/campbell.generated'
    if not m.exists():return b
    if m.read_bytes()!=FIRMA:raise ValueError('Marca de Campbell incorrecta')
    return insertar(b)
