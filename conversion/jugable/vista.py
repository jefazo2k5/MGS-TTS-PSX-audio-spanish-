"""Verificación local de las posiciones y de los índices leídos por control_psx.h."""
from hashlib import sha256
from pathlib import Path
import struct

HUELLA='1fef55de3a3a522b258055a54a20abca4dd214f4a46bb57fe30d3c813ccc9b1f'


def verificar(b):
    def ok(t):
        if not t:raise ValueError('El REL PAL no coincide con la vista ni el inventario verificados')
    ok(sha256(b).hexdigest()==HUELLA)
    def w(p):return struct.unpack_from('>I',b,p)[0]
    def sec(i):return w(w(16)+8*i)&~1
    pos=w(w(40)+4)
    links={}
    while pos+8<=len(b):
        paso,tipo,suma,add=struct.unpack_from('>HBBI',b,pos)
        pos+=8
        if tipo==203:break
        if tipo==202:p=sec(suma)
        else:
            p+=paso
            links[p]=(0x7f008000+sec(suma) if sec(suma) else 0x8054a180)+add
    # El registro y el índice de arma se usan como índice de propiedades
    # en 03BC60. La pantalla en 24DAD0 lee nombres y propiedades con r25.
    for p,x in {
        0x475798:0x80566590,0x47579c:0x805680f8,
        0x03bc56:0x7f47d798,0x03bc5e:0x7f47d798,0x03bc66:0x7f471aec,
        0x24dace:0x7f471a94,0x24daee:0x7f471aec,
        0x03c136:0x805576fc,0x3ba1c2:0x805576fc,0x09721a:0x805576fc,
    }.items():ok(links[p]==x)
    for p,x in {
        0x03bc60:0x80840000,0x03bc68:0xa804012c,0x03bc6c:0x5400103a,0x03bc70:0x7c03002e,
        0x24dad0:0x7c84c82e,0x24daf0:0x7c03c82e,
        0x03c130:0x38000000,0x3ba1bc:0x38000001,0x097214:0x38000002,
    }.items():ok(w(p)==x)
    nombres={1:'M9',3:'SOCOM',4:'PSG1',6:'NIKITA',7:'STINGER',8:'CLAYMORE',9:'C4',
             10:'CHAFF.G',11:'STUN.G',17:'GRENADE',18:'FAMAS',19:'PSG1-T'}
    for i,k in nombres.items():
        p=links[0x469a94+4*i]-0x7f008000
        ok(b[p:p+len(k)+1]==k.encode('ascii')+bytes(1))
    return dict(tabla='7F47D798',arma='012C',armas_limitadas=[nombres[i] for i in (1,3,10,11,17,18)],
                sin_cambios=[k for i,k in nombres.items() if i not in (1,3,10,11,17,18)])


if __name__=='__main__':print(verificar(Path('x/DVD1/files/shared/mgso_pal.rel').read_bytes()))
