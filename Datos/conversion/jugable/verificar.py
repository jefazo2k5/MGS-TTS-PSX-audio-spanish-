"""Verifica en lectura las tablas de inventario y los enlaces del actor de puerta del REL PAL."""
import argparse,struct,hashlib
from pathlib import Path
FIRMA='1fef55de3a3a522b258055a54a20abca4dd214f4a46bb57fe30d3c813ccc9b1f'
def comprobar(raw):
    def ok(test):
        if not test:raise ValueError('El REL no coincide con la versión PAL estudiada.')
    ok(hashlib.sha256(raw).hexdigest()==FIRMA)
    u=lambda i:struct.unpack_from('>I',raw,i)[0]
    secs=[a&~1 for a,_ in struct.iter_unpack('>II',raw[u(16):u(16)+u(12)*8])]
    destinos={}
    for lib,base in struct.iter_unpack('>II',raw[u(40):u(40)+u(44)]):
        if lib!=1:continue
        while True:
            delta,t,sec,x=struct.unpack_from('>HBBI',raw,base);base+=8
            if t==203:break
            if t==202:at=secs[sec];continue
            at+=delta;destinos[at&~3]=x+secs[sec]
    def tabla(base,indices):
        for i,k in indices.items():
            pos=destinos[base+4*i]
            ok(raw[pos:pos+len(k)+1]==k.encode('ascii')+b'\0')
    tabla(0x469a94,{1:'M9',3:'SOCOM',4:'PSG1',6:'NIKITA',7:'STINGER',9:'C4',10:'CHAFF.G',
                    11:'STUN.G',17:'GRENADE',18:'FAMAS'})
    tabla(0x469c40,{1:'RATION',5:'PENTAZEM',17:'CIGS',18:'CARD',25:'AP SENSR',42:'PAL KEY'})
    ok(destinos[0x2734d8]==0x47de08 and u(0x47de08+4*25)==18)
    ok(destinos[0x2734fc]==0x253614 and destinos[0x24d5e4]==0x47c7fc)
    ok(raw[0x47c7fc:0x47c801]==b'Lv.%d')
    ok(u(0x4685f0)==0x42d7c8 and destinos[0x4685f4]==0x1480ac)
    ok(u(0x1474f0)==0x38600063 and u(0x147528)==0x907f00b0)
    ok(u(0x146bdc)==0x2c030012 and u(0x146be4)==0x38600012)
    ok(u(0x3c69f0)==0xa803012e and u(0x3c69f4)==0x901a09c8)
    ok(u(0x3e4398)==0x806309c8)
    ok(destinos[0xf292c]==0x4757a0 and u(0xf293c)==0x38a01c00)
    for i,func in ((0x146bd8,0x3e437c),(0x146be8,0xf508),(0x146430,0xf508)):
        q=u(i)
        ok(q>>26==18 and i+((q&0x3fffffc)^0x2000000)-0x2000000==func)
    return True
