"""Prueba autocontenida del catálogo DVD2 con paquetes de silencio y una ISO mínima simulada."""
import csv,sys,struct,hashlib,subprocess,tempfile,wave,json,shutil
from pathlib import Path
from unittest.mock import patch
from material import update,ff,ps
import demo_dvd2 as dd
import demo

def require(c):
 if not c:raise AssertionError
def packet(t,data):
 size=16+(len(data)+15)//16*16
 return struct.pack('>4I',t,size,0,len(data))+data.ljust(size-16,b'\0')
def demo_data(stream):
 body=packet(16,b'')*2+packet(1,struct.pack('>II',7,8192))
 body+=b''.join(packet(1,stream[i:i+8192]) for i in range(0,len(stream),8192))
 body+=packet(240,b'')
 return body+bytes(-len(body)%2048)
def img(a):
 # GC PAL DVD 2. El primer bloque de audio comienza en el sector 3.
 b=bytearray(0x800);b[:8]=b'GGSPA4\1\0'
 struct.pack_into('>I',b,28,0xc2339f3d)
 struct.pack_into('>2I',b,0x424,0x480,100)
 z=bytes(2048*3)+demo_data(a)
 names=b'demo.dat\0shared\0vox.dat\0'
 for j,t in enumerate([(0x1000000,0,4),(0,len(b),len(z)),(0x1000009,0,4),(16,len(b)+len(z),1024)]):
  struct.pack_into('>III',b,0x480+12*j,*t)
 b[0x4b0:0x4b0+len(names)]=names
 return b+z+bytes(1024)
def comprobar(root):
 wav=ff(['-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t','1','-c:a','libvorbis','-f','ogg','pipe:1'])
 intro=demo_data(wav)
 rows=list(csv.DictReader(dd.RUTA.open(encoding='utf-8-sig'),delimiter=';'))
 require(len(rows)==53 and len({r['DEMO_GC_DVD2'] for r in rows})==53)
 iso=root/'disco.iso';iso.write_bytes(img(wav))
 vox=root/'vox.dat';vox.write_bytes(bytes(1024))
 folder=root/'DEMOS';d2=folder/'DVD2';d2.mkdir(parents=True)
 game=root/'Juego';base=game/'user/demo_audio';v1=base/'DVD1';v2=base/'DVD2'
 v1.mkdir(parents=True);ps.jwrite(v1/'firmas.json',dict(vox_collision_excluded=[],ambiguous_demo=[]))
 # Simular firma común DVD1/DVD2. Reutilización solo por SHA-256 completo.
 key='000003';song='demo_'+key+'.wav'
 with patch.dict(demo.CAT,rows=[dict(id=key,duration=1,sha256=demo.sha(wav))]):
  dd.preparar(iso,vox,v2)
  require(dd.verificar(base)[key]['frames']==32000)
  (folder/song).write_bytes(ps.wav(struct.pack('<h',1234)*2000,32000,2))
  update(folder,root)
  a=v1/'WAV'/song;b=v2/'WAV'/song
  require(a.read_bytes()==b.read_bytes())
  (d2/song).write_bytes(ps.wav(struct.pack('<h',1456)*2000,32000,2))
  update(folder,root)
  require(a.read_bytes()!=b.read_bytes())
  before=a.read_bytes(),b.read_bytes()
  (d2/song).write_bytes(ps.wav(bytes(32002*4),32000,2))
  try:update(folder,root)
  except ValueError:pass
  else:raise AssertionError
  require(before==(a.read_bytes(),b.read_bytes()))
  (d2/song).unlink();(folder/song).unlink()
  update(folder,root)
  require(not a.exists() and not b.exists())
  (d2/song).write_bytes(ps.wav(struct.pack('<h',1456)*2000,32000,2))
  update(folder,root)
  with wave.open(str(b)) as vf:
   require(vf.getparams()[:4]==(2,2,32000,32000))
   vf.setpos(16000);require(not any(vf.readframes(16000)))
  c=bytes(6144)+intro*2
  _,info=dd.catalogo(c,0,len(c),[])
  require(len(info['ambiguous_demo'])==1 and info['signatures']==0)
  c=bytes(6144)+intro
  with patch.dict(demo.CAT,vox_entries=[(0,len(intro))]):
   _,info=dd.catalogo(c,0,len(c),[(intro,0,len(intro))])
   require(info['vox_collision_excluded']==[key] and info['signatures']==0)
  d=bytearray(c);d[d.index(b'OggS')+27]^=1
  _,info=dd.catalogo(d,0,len(d),[])
  require(info['signatures']==0)
  print('Mapa de 53 sectores, importación, reutilización, separación de DVD, duración, silencio, colisiones y CRC correctos')
if __name__=='__main__':
 if len(sys.argv)>1:
  root=Path(sys.argv[1]);root.mkdir()
  comprobar(root)
 else:
  with tempfile.TemporaryDirectory() as temp:comprobar(Path(temp))
