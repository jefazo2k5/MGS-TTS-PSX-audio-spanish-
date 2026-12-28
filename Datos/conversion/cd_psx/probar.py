"""Prueba las lecturas ISO y BIN mediante contenedores temporales montados con STAGE locales."""
from pathlib import Path
import argparse
import hashlib
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cd_psx as cd

SRC = cd.RC3
STAGES = None
def entrada(nombre, sector, tam, directorio=False):
    nombre = nombre.encode('ascii')
    reg = bytearray((34 + len(nombre)) & ~1)
    reg[0] = len(reg)
    struct.pack_into('<I', reg, 2, sector)
    struct.pack_into('>I', reg, 6, sector)
    struct.pack_into('<I', reg, 10, tam)
    struct.pack_into('>I', reg, 14, tam)
    reg[25] = 2 if directorio else 0
    reg[28:32] = b'\x01\0\0\x01'
    reg[32] = len(nombre)
    reg[33:33+len(nombre)] = nombre
    return reg


def imagen(path, origen, numero, modo=0, carpeta='MGS', nombre='STAGE.DIR;1'):
    def sectores():
        yield from [bytes(2048)] * 16
        pvd = bytearray(2048)
        pvd[:7] = b'\x01CD001\x01'
        root = entrada('\0', 18, 2048, True)
        pvd[156:156+len(root)] = root
        yield pvd
        yield b'\xffCD001\x01'
        config = f'BOOT = cdrom:\\SLES_{numero-1}17.34;1\r\n'.encode('ascii')
        yield root + entrada('SYSTEM.CNF;1', 19, len(config)) + entrada(carpeta, 20, 2048, True)
        yield config
        yield entrada(nombre, 21, origen.stat().st_size)
        with origen.open('rb') as f:
            while bloque := f.read(2048):
                yield bloque
    with path.open('xb') as f:
        for datos in sectores():
            datos = datos.ljust(2048,b'\0')
            if modo:
                cab = b'\0'+b'\xff'*10 + bytes(4) + bytes([modo])
                cab += bytes(8 if modo == 2 else 0)
                datos = (cab + datos).ljust(2352,b'\0')
            f.write(datos)


class Pruebas(unittest.TestCase):
    def setUp(self):
        entorno = tempfile.TemporaryDirectory()
        self.addCleanup(entorno.cleanup)
        self.temp = Path(entorno.name)
        self.salidas = self.temp/'destino'
        self.origen = [self.temp/'uno', self.temp/'dos']
        muestras = (b'cd1'*1700, b'cd2'*2300)
        for f, m in zip(self.origen, muestras):
            f.write_bytes(m)
        self.referencia = tuple((len(m), hashlib.sha256(m).hexdigest()) for m in muestras)

    def leer(self, par):
        with patch.object(cd, 'REFERENCIAS', self.referencia):
            return cd.extraer(par, self.salidas, src=SRC)

    def test_iso_y_cue(self):
        uno, dos = self.temp/'cd1.iso', self.temp/'Disco español.bin'
        cue = self.temp/'cd2.cue'
        imagen(uno, self.origen[0], 1)
        imagen(dos, self.origen[1], 2, 2, carpeta='STAGE.DIR', nombre='STAGE.DAT;1')
        cue.write_text('FILE "Disco español.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n', encoding='cp1252')
        result = self.leer((uno, cue))
        self.assertEqual([x.read_bytes() for x in result], [x.read_bytes() for x in self.origen])
        self.assertNotEqual(result, self.leer((uno, dos)))

    def test_dos_bin(self):
        uno, dos = self.temp/'cd1.bin', self.temp/'cd2.bin'
        imagen(uno, self.origen[0], 1, 1, carpeta='STAGE.DIR', nombre='DAT;1')
        imagen(dos, self.origen[1], 2, 2)
        result = self.leer((uno, dos))
        self.assertEqual([x.read_bytes() for x in result], [x.read_bytes() for x in self.origen])

    def test_orden_y_fallo_segundo(self):
        uno, dos = self.temp/'cd1.iso', self.temp/'cd2.iso'
        imagen(uno, self.origen[0], 1)
        imagen(dos, self.origen[1], 2)
        with self.assertRaisesRegex(ValueError,'CD 1 de PSX'):
            self.leer((dos, uno))
        self.assertEqual(list(self.salidas.iterdir()), [])
        with dos.open('r+b') as f:
            f.seek(21*2048+180)
            f.write(b'X')
        with self.assertRaisesRegex(ValueError, 'CD 2 de PSX'):
            self.leer((uno, dos))
        self.assertEqual(list(self.salidas.iterdir()), [])

    def test_truncada(self):
        uno, dos = self.temp/'cd1.iso', self.temp/'cd2.bin'
        imagen(uno, self.origen[0], 1)
        imagen(dos, self.origen[1], 2, 2)
        with dos.open('r+b') as f:
            f.truncate(dos.stat().st_size - 2352)
        with self.assertRaisesRegex(ValueError, 'CD 2 de PSX'):
            self.leer((uno, dos))

    def test_nombre_ambiguo(self):
        with self.assertRaisesRegex(ValueError,'varias entradas'):
            cd._ubicar({'MGS/STAGE.DIR':(40,8192),'STAGE.DAT':(44,8192)},8192)

    def test_dos_archivos_locales(self):
        if not STAGES:
            self.skipTest('Se requieren los dos STAGE.DIR reales con --psx.')
        uno, dos = self.temp/'cd1.iso', self.temp/'cd2.bin'
        imagen(uno, STAGES[0], 1)
        imagen(dos, STAGES[1], 2, 2)
        cue = self.temp/'cd2.cue'
        cue.write_text('FILE "cd2.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n',encoding='utf-8')
        result = cd.extraer((uno,cue), self.salidas, src=SRC)
        for x,y in zip(result, STAGES):
            self.assertEqual(x.read_bytes(),y.read_bytes())
        import frecuencias
        self.assertTrue(frecuencias.preparar(*result))


if __name__ == '__main__':
    a = argparse.ArgumentParser(add_help=False)
    a.add_argument('--src', type=Path, default=SRC)
    a.add_argument('--psx', type=Path, nargs=2)
    a.add_argument('--kit', type=Path)
    opt, rest = a.parse_known_args()
    SRC, STAGES = opt.src, opt.psx
    if opt.kit:
        sys.path.insert(0, str(opt.kit.resolve()))
    unittest.main(argv=[sys.argv[0], *rest])
