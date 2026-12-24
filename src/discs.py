"""Selector PAL privado, con validación antes de la compilación."""
import argparse,csv,hashlib,json,mmap,os,re,shutil,struct,subprocess,sys,tempfile,wave
from pathlib import Path
from PSX import extractor as ps
import demo
P=Path(__file__).resolve().parent
def check(ok,msg):
 if not ok:raise ValueError(msg)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pista(p):
 if p.suffix.lower()!='.cue':return p
 text=p.read_bytes()
 try:s=text.decode('utf-8-sig')
 except UnicodeDecodeError:s=text.decode('cp1252')
 tracks=re.findall(r'(?im)^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+BINARY',s)
 check(tracks and re.search(r'(?im)^\s*TRACK\s+0*1\s+MODE[12]/',s),'CUE sin pista 1 de datos')
 name=next(filter(bool,tracks[0]))
 check(not Path(name).is_absolute() and '..' not in Path(name).parts,'Elige directamente el BIN de datos')
 return (p.parent/name).resolve(strict=True)
def read_psx(paths):
 ds={}
 for cd,p in enumerate(paths,1):
  with ps.PSImage(pista(p)) as im:
   serial=im.serial();v=im.file('VOX.DAT');want=ps.R['discs'][str(cd)]
   check(len(v)==want['size'] and ps.H(v)==want['sha256'],f'CD {cd} de PS1 incorrecto ({serial}). Comprueba orden y edición española.')
   ds[cd]=v
   print(f'CD {cd} de PS1 verificado por contenido ({serial})',flush=True)
 return ds
def gc(p,idx):
 check(p.suffix.lower() in ('.iso','.gcm'),'Selecciona una ISO o GCM sin comprimir')
 with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
  check(mm[:8]==b'GGSPA4'+bytes([idx,0]) and mm[28:32]==bytes.fromhex('c2339f3d'),f'DVD {idx+1} incorrecto. Se requiere GGSPA4 PAL rev. 0.')
  files=demo.fst(mm,idx)
  check('demo.dat' in files and 'shared/vox.dat' in files,'Faltan archivos en DVD '+str(idx+1))
  for name,expected in {'shared/mgso_pal.rel':'1fef55de3a3a522b258055a54a20abca4dd214f4a46bb57fe30d3c813ccc9b1f','shared/codec.dat':'9758031ba4dae8faa068ff3b88bb22d0633fb315f1cfb63e3ebe9a43af19e781','stage.dat':{0:'918700e2f0b4a2bdbea4443ba65873c2592ec6b2f2ffe54208c7d8ae83ca654f',1:'17d30c8e266dbf63b3988e5eeef455238772ec9219d39b10a6cd71b4d3798441'}[idx]}.items():
   check(name in files,'Falta '+name)
   off,n=files[name];check(ps.H(mm[off:off+n])==expected,'Recurso PAL no coincide: '+name)
  if idx==0:
   p0=struct.unpack_from('>I',mm,0x420)[0]
   size=max([256]+[a+b for a,b in zip(struct.unpack_from('>18I',mm,p0),struct.unpack_from('>18I',mm,p0+144)) if b])
   check(size<=64*1024**2 and ps.H(mm[p0:p0+size])=='41dc43d78ff045ddc9f1f9c22394ff8ebb9bfc403c7b7a5c47251ef0fe72d0db','DOL del DVD 1 distinto del PAL de referencia')
 print('DVD',idx+1,'PAL identificado',flush=True)
