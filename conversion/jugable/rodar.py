"""Revisión independiente del camino de agachado y voltereta del módulo PAL."""
from pathlib import Path
import struct,sys,re
from .vista import verificar


def comprobar(b,listado=None):
    verificar(b)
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
    # Actor del jugador, control y modelo se registran en las tres posiciones.
    for p,x in {0x3e3c8a:0x805b0b24,0x3e2976:0x805b0b20,0x3e2c7a:0x805577dc,
                0x3c751e:0x7f3cf688,0x3c7526:0x7f496128,0x3c7582:0x7f496128,
                0x3c79fa:0x7f3d02f4,0x3c7a02:0x7f3d02f4,0x3c75da:0x7f3d1004,
                0x3c7a22:0x7f3d1004}.items():assert links[p]==x
    assert b[0x48e128:].startswith(b'StandRun\0') and b[0x48e144:].startswith(b'rai_tumble_end\0')
    assert [a for a,t in links.items() if t==0x7f3d02f4]==[0x3c79fa,0x3c7a02]
    assert [a for a,t in links.items() if t==0x7f496144]==[0x3c8ba2,0x3c8ba6,0x3c8c1a,0x3c8c1e,0x3c8d22,0x3c8d26,0x3c8e1a,0x3c8e1e]
    for p,x in {0x3e3c7c:0x7c7e1b78,0x3e3c88:0x93c60000,0x3e2844:0x3bfd0040,0x3e29a0:0x93e50000,
                0x3e2b80:0x3bfc01d0,0x3e2c80:0x93e50000,0x3b97e0:0x93fe0a44,
                0x3c75ac:0x80030008,0x3c75b0:0x54000673,0x3c793c:0x807c0acc,0x3c7940:0x80030008,
                0x3c7944:0x54000673,0x3c79b8:0x3c8000cb,0x3c79bc:0x7f83e378,0x3c79c0:0x3884f155,
                0x3c79c8:0x2c030000,0x3c79cc:0x4082004c,0x3c7a28:0x38000001,
                0x3c7a2c:0x901c0a70}.items():assert w(p)==x
    # Entrada sin escrituras. Recorre los indicadores locales y devuelve el
    # miembro encontrado o cero. El llamante solo comprueba distinto de cero.
    assert struct.unpack_from('>13I',b,0x3bf000)==(
        0xa0c30134,0x38a30138,0x5484023e,0x48000018,0x80650000,0x5460023e,
        0x7c002040,0x4d820020,0x38a50004,0x34c6ffff,0x4080ffe8,0x38600000,0x4e800020)
    def dest(i):
        x=w(i)
        return i+((x&0x3fffffc)^0x2000000)-0x2000000 if x>>26==18 and x&3==1 else None
    entradas=[p for p in range(sec(1),sec(1)+w(w(16)+12),4) if dest(p)==0x3bf000]
    assert 0x3c79c4 in entradas and len(entradas)>=2
    assert all(dest(i)==0x3b96f8 for i in [0x3c75dc,0x3c7a04,0x3c7a24])
    assert 0x3c79cc+(w(0x3c79cc)&65532)==0x3c7a18
    presente=None
    if listado:
        presente=bool(re.search(r'(?<![a-f0-9])7f3c7000(?![a-f0-9])',Path(listado).read_text(errors='replace'),re.I))
    return dict(consulta='7F3C7000',retorno='7F3CF9C8',llamadas_bl=len(entradas),agacharse='7F3D1004',
                voltereta='7F3D02F4',presente_en_listado=presente)


