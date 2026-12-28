import struct
from Narrativa_S22.darpa_stage_patch import need
def literal(value):
    need(-32768<=value<32768,'Valor fuera de rango')
    if -1<=value<=62:return bytes([value+193])
    if 63<=value<=255:return bytes([2,value])
    return b'\x01'+struct.pack('<h',value)

