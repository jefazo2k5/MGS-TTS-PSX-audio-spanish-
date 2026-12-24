"""Offline smoke tests using disposable, synthetic data only."""
import unittest,tempfile,struct,math
from material import *
class Tests(unittest.TestCase):
 def test_catalogue(self):
  self.assertEqual(len(wanted),206)
  self.assertEqual(len(ps.R['wav']),952)
  self.assertEqual({str(int(r['id_gc'],16)) for r in ps.M['runtime']},set(read('timing.json')))
  self.assertFalse(wanted.intersection({'3197','3258','3261'}))
  self.assertTrue({'5121','5122'}<=wanted)
  self.assertEqual(len(list(csv.DictReader((P.parent/'DEMOS/plantilla.csv').read_text().splitlines()))),91)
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
