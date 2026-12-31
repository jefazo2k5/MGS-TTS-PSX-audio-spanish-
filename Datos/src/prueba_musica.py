"""Fixtures sintéticos sin audio de juego."""
import struct,tempfile,unittest
from pathlib import Path
import musica

def disco(path,dvd,mod=False):
    data=bytearray(0x5000)
    data[:8]=b'GGSPA4'+bytes((dvd,0))
    struct.pack_into('>I',data,28,0xc2339f3d)
    struct.pack_into('>II',data,0x424,0x500,0x500)
    nombres=['','shared','audio','stream']+[n+c for n in ('0001','0002','0003','0004','0201','0364','3000') for c in 'lr']
    pos=0x500+12*len(nombres)
    for i,n in enumerate(nombres):
        nombre=pos-(0x500+12*len(nombres))
        data[pos:pos+len(n)]=n.encode()
        pos+=len(n)+1
        if i<4:row=(0x1000000+nombre,max(i-1,0),len(nombres))
        else:
            off=0x1000+i*128
            row=(nombre,off,104)
            hz=22050 if mod and n=='0003r' else 32000
            struct.pack_into('>IIIHH',data,off,14,16,hz,0,0)
            if mod and n not in ('0002r','0004l','0004r'):data[off+99]=1
        struct.pack_into('>III',data,0x500+12*i,*row)
    path.write_bytes(data)

class Local(unittest.TestCase):
    def test_pares(self):
        with tempfile.TemporaryDirectory() as root:
            d=Path(root)
            a,b,c,e=[d/n for n in 'abce']
            for i,p in enumerate([a,b,c,e]):disco(p,i%2,i>=2)
            antes=[p.read_bytes() for p in (a,b,c,e)]
            with self.assertRaises(ValueError):musica.importar(d,[a,b],[c,c])
            self.assertFalse((d/'Juego').exists())
            lista=musica.importar(d,[a,b],[e,c])
            self.assertEqual([(x['dvd'],x['id']) for x in lista],[(2,'0001'),(1,'0001')])
            self.assertEqual(sorted(p.name for p in (d/'Juego').rglob('*') if p.is_file()),['0001l','0001l','0001r','0001r'])
            self.assertEqual(antes,[p.read_bytes() for p in (a,b,c,e)])
if __name__=='__main__':unittest.main()
