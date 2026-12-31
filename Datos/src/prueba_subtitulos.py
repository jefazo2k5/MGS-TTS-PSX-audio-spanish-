"""Comprueba las marcas del códec con paquetes de prueba sin voces ni discos."""
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import labios_pal as pal
import subtitulos_pal as sub


class PruebaTexto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tabla = pal.catalogo()
        cls.paquetes, cls.informe = sub.catalogo()
        base = json.loads(sub.DATOS.with_name('timing.json').read_bytes())
        cls.vox = bytearray(sub.TAM)
        cls.marcas = {}
        cls.gestos = {}
        for s, antes, despues, mascara in cls.tabla:
            if s not in cls.paquetes:
                continue
            original, esperado, gesto, cantidad = cls.paquetes[s]
            boca = bytes.fromhex(base[str(s)][5])
            dif = bytes.fromhex(mascara)
            ajustada = bytes(x^y for x,y in zip(boca.ljust(len(dif),b'\0'),dif,strict=True))
            if pal.sha(boca)!=antes or pal.sha(ajustada)!=despues or despues!=gesto:
                raise ValueError('No coincide el retrato de prueba')
            bloque = bytearray(sub.CAB.pack(16,16,0,7))
            for idioma in (1,3,2,4,5,7):
                cls.marcas[s,idioma] = s*2048+len(bloque)+16
                bloque += sub.CAB.pack((idioma<<16)|6,16+len(original),0,0)+original
            cls.gestos[s] = s*2048+len(bloque)+16
            bloque += sub.CAB.pack(7,16+len(ajustada),1,0)+ajustada
            bloque += sub.CAB.pack(240,16,0,0)
            cls.vox[s*2048:s*2048+len(bloque)] = bloque

    def test_solo_tiempos(self):
        datos = self.vox.copy()
        self.assertEqual(sub.procesar(datos,self.tabla,aplicar=True),self.informe)
        self.assertEqual(sub.procesar(datos,self.tabla),self.informe)
        self.assertTrue(pal.LARGAS.issubset(self.paquetes))
        self.assertTrue((pal.PAUSAS|{pal.VR}).isdisjoint(self.paquetes))
        self.assertEqual(len(self.marcas),535*6)
        self.assertEqual(struct.unpack_from('<I',datos,self.marcas[0x4d6,5]+4+15*20)[0],11784)
        plan = json.loads(sub.DATOS.read_bytes())
        cuentas = 0
        for (s,idioma),inicio in self.marcas.items():
            for j,par in enumerate(plan[str(s)]['paginas']):
                i = inicio+4+j*20
                self.assertEqual(struct.unpack_from('<II',datos,i),tuple(par))
                cuentas += datos[i:i+8]!=self.vox[i:i+8]
                datos[i:i+8] = self.vox[i:i+8]
        self.assertEqual(cuentas,3428*6)
        self.assertEqual(datos,self.vox)

    def test_rechazar_antes_de_escribir(self):
        datos = self.vox.copy()
        for pos in (max(self.gestos.values()),max(self.marcas.values())+12,
                    max(self.marcas.values())-15,0x4d6*2048+4):
            datos[pos]^=1
            with self.assertRaises(ValueError):
                sub.procesar(datos,self.tabla,aplicar=True)
            datos[pos]^=1
            self.assertEqual(datos,self.vox)

    def test_relectura(self):
        datos = self.vox.copy()
        sub.procesar(datos,self.tabla,aplicar=True)
        with self.assertRaises(ValueError):
            sub.procesar(datos,self.tabla,aplicar=True)
        datos[self.marcas[0x4d6,5]+4]^=1
        with self.assertRaises(ValueError):
            sub.procesar(datos,self.tabla)

    def test_tabla_alterada(self):
        with patch.object(Path,'read_bytes',return_value=b'{}'):
            with self.assertRaisesRegex(ValueError,'Tabla de tiempos alterada'):
                sub.catalogo()


if __name__=='__main__':
    unittest.main()
