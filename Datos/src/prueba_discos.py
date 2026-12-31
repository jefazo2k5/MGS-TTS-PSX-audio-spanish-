"""Verifica el selector con nombres y referencias de pista simulados."""
import tempfile,unittest,subprocess,sys
from pathlib import Path
from preflight import verificar_rutas
import discs

class Pruebas(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.base=Path(tmp.name).resolve()
  self.bin=self.base/'Disco español.bin'
  self.bin.touch()
  self.cue=self.base/'cd.cue'
  self.otros=[self.base/n for n in ('2.bin','1.iso','2.iso')]
  for p in self.otros:p.touch()
 def escribir(self,nombre,encoding='utf8',antes='',despues=''):
  self.cue.write_text(antes+f'FILE "{nombre}" BINARY\n TRACK 01 MODE2/2352\n'+despues,encoding)
 def test_acentos(self):
  for enc in ['utf-8-sig','cp1252','utf-16']:
   self.escribir(self.bin.name,enc)
   self.assertEqual(verificar_rutas([self.cue]+self.otros)[0],self.bin)
 def test_asociacion(self):
  self.escribir(self.bin.name,antes='FILE "otro.bin" BINARY\n',despues='FILE "extra.bin" BINARY\n TRACK 02 AUDIO\n')
  self.assertEqual(discs.pista(self.cue),self.bin)
 def test_doble(self):
  self.escribir(self.bin.name,despues='TRACK 1 MODE1/2352\n')
  with self.assertRaises(ValueError):discs.pista(self.cue)
 def test_alias(self):
  self.escribir(self.bin.name)
  with self.assertRaisesRegex(ValueError,'repetidas'):verificar_rutas([self.cue,self.bin]+self.otros[1:])
 def test_sin_bin(self):
  self.escribir('mycd.bin')
  p=subprocess.run([sys.executable,'-X','utf8','-B',Path(__file__).with_name('preflight.py'),self.cue,*self.otros],capture_output=True,encoding='utf8')
  self.assertNotEqual(p.returncode,0)
  for t in ['CD 1','mycd.bin','cd.cue','FILE']:self.assertIn(t,p.stderr)
  self.assertNotIn('Traceback',p.stderr)
 def test_rutas(self):
  for n in ['../dato.bin',r'C:\datos.bin',r'\datos.bin','C:datos.bin',r'..\datos.bin']:
   self.escribir(n)
   with self.assertRaises(ValueError):discs.pista(self.cue)
 def test_serie(self):
  for i,s in enumerate(('SLES01734','SLES11734'),1):
   discs.comprobar_edicion(s,i)
   with self.assertRaisesRegex(ValueError,'intercambiados'):discs.comprobar_edicion(s,3-i)
   with self.assertRaisesRegex(ValueError,'English'):discs.comprobar_edicion('SLUS00594',i)
 def test_imagen_invalida(self):
  with self.assertRaisesRegex(ValueError,'ISO9660'):discs.ps.PSImage(self.bin)
  self.bin.unlink()

if __name__=='__main__':unittest.main()
