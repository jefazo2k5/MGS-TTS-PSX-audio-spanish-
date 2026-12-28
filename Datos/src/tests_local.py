"""Offline smoke tests using disposable, synthetic data only."""
import unittest,tempfile,struct,math
from material import *
class Tests(unittest.TestCase):
 def test_marcas_vox(self):
  # El paquete con texto debe proceder del DVD. El resto son solo marcas.
  referencias=[]
  for k,fila in read('timing.json').items():
   if isinstance(fila[4],dict):
    referencias.append(int(k))
    continue
   datos=marcas_vox(b'',fila[4])
   n=struct.unpack_from('<I',datos)[0]
   self.assertEqual(n%20,0)
   self.assertTrue(n<=len(datos)<n+16 and not any(datos[n+4:]))
   for i in range(16,n+4,20):
    self.assertEqual(struct.unpack_from('<II',datos+bytes(4),i),(20,0))
  self.assertEqual(referencias,[0x3D1C])
  origen=bytes(range(24))
  esperado=origen[4:8]+struct.pack('<I',321)+origen[12:20]
  ficha=dict(offset_vox_pal=4,longitud=16,marcas=[[4,321]],sha256=ps.H(esperado))
  self.assertEqual(marcas_vox(origen,ficha),esperado)
  with self.assertRaises(ValueError):marcas_vox(origen[:-5],ficha)
  with self.assertRaises(ValueError):marcas_vox(bytes(24),ficha)
  with self.assertRaises(ValueError):marcas_vox(origen,dict(ficha,marcas=[[-1,321]]))
 def test_catalogue(self):
  self.assertEqual(len(wanted),404)
  self.assertEqual(len(ps.R['wav']),952)
  self.assertEqual({str(int(r['id_gc'],16)) for r in ps.M['runtime']},set(read('timing.json')))
  self.assertFalse(wanted.intersection({'3197','3258','0335','0344','5109','5391'}))
  self.assertTrue({'5121','5122','0354','0355','3261','5076','5079','5303','6011'}<=wanted)
  by={r['stream']:r for r in speech_rows()}
  self.assertEqual(sum(r.get('solo_pal',False) for r in by.values()),28)
  self.assertEqual(stream_hz['6010'],44100)
  self.assertEqual(by['5356']['sector_psx'],94814)
  self.assertEqual(by['5447']['sector_psx'],18617)
  self.assertEqual(by['5456']['sector_psx'],18771)
  self.assertEqual(by['5471']['adpcm_sha256'],by['5448']['adpcm_sha256'])
  self.assertEqual(by['5101']['sector_psx'],23630)
  self.assertEqual(len(by),len(speech_rows()))
  self.assertEqual(set(by),set(read('native.json')))
  self.assertEqual(by['0354']['sector_psx'],93824)
  self.assertEqual(by['0355']['adpcm_sha256'],by['0354']['adpcm_sha256'])
  self.assertEqual(by['5079']['sector_psx'],18487)
  self.assertEqual(stream_hz['6011'],44100)
  self.assertEqual(by['5336']['sector_psx'],70638)
  self.assertNotEqual(by['5336']['sector_psx'],by['5338']['sector_psx'])
  self.assertEqual(len(by['0360']['pieces']),2)
  self.assertEqual(len(by['5303']['montaje_ms']),4)
  with self.assertRaises(ValueError):fuente_stream(by['0360'],{},bytes(16),ps.Decoder())
  self.assertEqual(len(fundido(bytes(240),32000,5)),240)
  self.assertEqual(len(list(csv.DictReader((P.parent/'DEMOS/DVD1/plantilla.csv').read_text().splitlines()))),91)
 def test_stream(self):
  b=bytearray(14768)
  struct.pack_into('>IIIHH',b,0,25676,29346,32000,0,0)
  dsp.inspect_native(b)
  fs={'shared/audio/stream/'+s:bytes(b) for s in wanted}
  fs['shared/audio/stream/5122']=b'truncated'
  plan=plan_disc(1,fs,'keep')+plan_disc(2,fs,'replace')
  a=decisions(plan)
  self.assertEqual(a[1,'3240'],'KEEP_MOD')
  self.assertEqual(a[2,'3240'],'REPLACE')
  self.assertEqual(a[2,'5122'],'KEEP_INVALID')
  fs['shared/audio/stream/5371r']=b'corrupto'
  par=plan_disc(1,fs,'replace')+plan_disc(2,fs,'replace')
  prueba=decisions(par)
  self.assertEqual(prueba[1,'5371r'],'KEEP_INVALID')
  self.assertEqual(prueba[1,'5371l'],'KEEP_MOD')
  next(r for r in par if r['dvd']==1 and r['stream']=='5371l')['action']='REPLACE'
  with self.assertRaises(ValueError):decisions(par)
  with self.assertRaises(ValueError):decisions(plan[:-1])
  with self.assertRaises(ValueError):dsp.dsp_header(b,len(b))
  with self.assertRaises(ValueError):plan_disc(1,{},'keep')
 def test_batch(self):
  keys=[(44100,1,100),(44100,1,300)]
  out=silence_batch(keys)
  self.assertEqual(set(out),set(keys))
  for k,b in out.items():
   self.assertTrue(b.startswith(b'OggS'))
   self.assertEqual(len(ff(['-i','pipe:0','-f','s16le','pipe:1'],b))%2,0)
 def test_demos(self):
  with tempfile.TemporaryDirectory() as td:
   base=Path(td);d=base/'private';d.mkdir()
   demo_dir=base/'Juego/user/demo_audio/DVD1';demo_dir.mkdir(parents=True)
   info=dict(vox_collision_excluded=[],ambiguous_demo=[])
   ps.jwrite(demo_dir/'firmas.json',info)
   update(d,base)
   self.assertEqual(list((demo_dir/'WAV').iterdir()),[])
   ident=demo.CAT['rows'][0]['id']
   key='demo_'+ident
   raw=b''.join(struct.pack('<h',int(1500*math.sin(2*math.pi*i/50))) for i in range(22050))
   (d/(key+'.ogg')).write_bytes(ff(['-f','s16le','-ar','22050','-ac','1','-i','pipe:0','-c:a','libvorbis','-f','ogg','pipe:1'],raw))
   update(d,base)
   dst=demo_dir/'WAV'/(key+'.wav')
   with wave.open(str(dst)) as w:
    self.assertEqual(w.getparams()[:4],(2,2,32000,round(demo.CAT['rows'][0]['duration']*32000)))
    self.assertTrue(any(w.readframes(30000)));w.setpos(36000);self.assertFalse(any(w.readframes(300)))
   before=discs.digest(dst)
   (d/(key+'.wav')).write_bytes(ps.wav(raw,22050,1))
   with self.assertRaises(ValueError):update(d,base)
   self.assertEqual(before,discs.digest(dst))
   (d/(key+'.ogg')).unlink();update(d,base)
   (d/(key+'.wav')).unlink();update(d,base)
   self.assertFalse(dst.exists())
 def test_bad_image(self):
  with self.assertRaises(ValueError):demo.fst(bytes(4096))
 def test_adpcm(self):
  self.assertEqual(ps.Decoder().decode(bytes(16)),bytes(56))
  with self.assertRaises(ValueError):ps.Decoder().decode(b'abc')
if __name__=='__main__':unittest.main()
