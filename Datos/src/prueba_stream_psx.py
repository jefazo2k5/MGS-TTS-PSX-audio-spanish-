"""Prueba la extracción de STREAM en memoria, sin discos ni diálogo del juego."""
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import stream_psx as sub
from material import speech_rows


class PruebaStream(unittest.TestCase):
    def test_inventario(self):
        filas={row['stream']:row for row in speech_rows()}
        self.assertEqual(len(set(sub.SECTORES.values())),len(sub.SECTORES))
        self.assertEqual(len(sub.SECTORES),213)
        self.assertEqual({filas[s]['cd_psx'] for s in sub.SECTORES},{1,2})
        for sid,sector in sub.SECTORES.items():
            row=filas[sid]
            self.assertLess(sector*2048,sub.LIMITE)
            self.assertIn('sector_psx',row)
            self.assertEqual(row['hz'],32000)
            self.assertEqual(len(row.get('montaje_ms',[])),len(sub.CORTES.get(sid,[])))

    def test_desde_cd(self):
        def paquete(tipo,cuerpo):
            return bytes([tipo])+(4+len(cuerpo)).to_bytes(3,'little')+cuerpo
        audio=bytes(18000)
        cabecera=struct.pack('>I',len(audio))+bytes([0,0,8,0,1,0,0,0])
        txt=b'Prueba de se\x1f\x17al.\x00'
        panel=bytes(10)+struct.pack('<HI',16,32+len(txt))+sub.FILA.pack(0,1,12,0)+txt
        cd=paquete(16,bytes(4))+paquete(2,cabecera)+paquete(1,audio)+paquete(3,panel)+paquete(240,b'')
        row=dict(stream='test',sector_psx=0,cd_psx=2,hz=32000,adpcm_sha256=sub.sha(audio))
        self.assertEqual(sub.extraer({2:cd},row),[(12,156,'Prueba de señal.')])
        row['adpcm_sha256']=''
        with self.assertRaises(ValueError):
            sub.extraer({2:cd},row)

    def test_cortes(self):
        row=next(r for r in speech_rows() if r['stream']=='5360l')
        marcas=[(i//40,(j+39)//40,'A') for i,j,d in row['montaje_ms']]
        salida=sub.montar(row,marcas,22050,500000)
        self.assertEqual([x for x,y,t in salida],[0,1014,1749,2640,4050,5001])
        corte=dict(stream='otro',tramo_pcm=[22050,66150])
        self.assertEqual(sub.montar(corte,[(0,10,'A'),(20,40,'B'),(50,90,'C')],22050,88200),
                         [(0,180,'B'),(300,600,'C')])

    def test_paquetes(self):
        cab=sub.H.pack
        pista=cab(16,16,0,0x70004)+cab(0x70004,32,0,0)+bytes(range(16))+cab(240,16,300,0)
        datos=bytearray(pista.ljust(2048,b'\0')+b'fuera')
        linea='¿Se leen bien los acentos y la letra eñe?'
        sub.insertar(datos,'5121',0,[(12,180,4,linea)])
        sub.insertar(datos,'5111',0,[(0,150,4,'A'),(152,270,5,linea)])
        self.assertEqual(sub.locutores(datos,0,'5111',2),[4,5])
        self.assertIn(pista[16:],datos)
        self.assertEqual(datos[2048:],b'fuera')
        previo=datos.copy()
        with self.assertRaises(ValueError):
            sub.insertar(datos,'5111',0,[(i,i+1,0,linea) for i in range(60)])
        self.assertEqual(datos,previo)

    def test_canales(self):
        with TemporaryDirectory() as d:
            raiz=Path(d)
            plan={}
            indices={}
            voz=struct.pack('>III',32000,0,32000)+bytes(100)
            for canal in ('5360l','5360r'):
                plan[1,canal]='INSTALL'
                indices[canal]=(1,32000,sub.sha(voz))
                f=raiz/sub.MODS/'Speech_PSX_ES/disc1/shared/audio/stream'/canal
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_bytes(voz)
            self.assertTrue(sub.disponible(raiz,'5360l',indices,plan,300))
            self.assertFalse(sub.disponible(raiz,'5360l',indices,plan,301))
            f.write_bytes(voz[:-1])
            self.assertFalse(sub.disponible(raiz,'5360l',indices,plan,300))


if __name__=='__main__':
    unittest.main()
