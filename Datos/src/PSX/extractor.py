#!/usr/bin/env python3
"""Bring-your-own-disc build materializer. All image reads are read-only."""
import argparse, array, csv, ctypes, hashlib, json, mmap, os, re, shutil, struct, sys, zlib
from pathlib import Path
P=Path(__file__).resolve().parent
R=json.loads((P/'psx_recipe.json').read_text(encoding='utf-8-sig'))
M=json.loads((P/'manifest.json').read_text(encoding='utf-8-sig'))
SERIALS={'PAL':('SLES01734','SLES11734')}
GAMES={'PAL':b'GGSPA4'}
H=lambda x: hashlib.sha256(x).hexdigest()

def check(ok,msg):
 if not ok: raise ValueError(msg)

def emit(path,data):
 path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)

def jwrite(path,obj):
 emit(path,json.dumps(obj,indent=2,ensure_ascii=False).encode('utf-8'))

class PSImage:
 def __init__(self,path):
  self.path=Path(path);self.f=self.path.open('rb')
  try:self._abrir()
  except BaseException:
   self.f.close()
   raise
 def _abrir(self):
  self.length=self.path.stat().st_size
  self.stride=self.head=None
  for stride,head in [(2048,0),(2352,24),(2352,16)]:
   self.f.seek(16*stride+head);pvd=self.f.read(2048)
   if len(pvd)==2048 and pvd[:7]==b'\x01CD001\x01':self.stride,self.head=stride,head;break
  check(self.stride,'No se reconoce ISO9660 de PSX. Selecciona la pista BIN o ISO de datos y comprueba la referencia del CUE.')
  self.files={};self.seen=set();lba,size,_,_=self.record(pvd,156);self.walk(lba,size,'',0)
 def __enter__(self):return self
 def __exit__(self,*args):self.f.close()
 def read(self,lba,size):
  check(lba>=0 and 0<=size<=1024**3,'Tamaño/LBA PSX fuera de límites');n=(size+2047)//2048
  check((lba+n)*self.stride<=self.length,'PSX archivo fuera de imagen')
  self.f.seek(lba*self.stride)
  if self.stride==2048:return self.f.read(n*2048)[:size]
  out=bytearray()
  for i in range(0,n,512):
   count=min(512,n-i);raw=self.f.read(count*self.stride);check(len(raw)==count*self.stride,'Sector PSX truncado')
   for off in range(0,len(raw),self.stride):
    check(raw[off:off+12]==b'\x00'+b'\xff'*10+b'\x00','Cabecera sector PSX inválida')
    check(raw[off+15]==(2 if self.head==24 else 1),'Modo sector PSX inesperado')
    if self.head==24:check(not(raw[off+18]&0x20),'Sector Mode2 Form2 no válido para DAT ISO9660')
    out.extend(raw[off+self.head:off+self.head+2048])
  return bytes(out[:size])
 @staticmethod
 def record(b,p):
  n=b[p];check(n>=34 and p+n<=len(b),'Directorio PSX corrupto');lba,size=struct.unpack_from('<I',b,p+2)[0],struct.unpack_from('<I',b,p+10)[0];nn=b[p+32];check(33+nn<=n,'Nombre PSX truncado');name=b[p+33:p+33+nn];return lba,size,bool(b[p+25]&2),name
 def walk(self,lba,size,parent,depth):
  check(depth<=16 and size<=16*1024**2,'Directorio PSX fuera de límites')
  if lba in self.seen:return
  self.seen.add(lba);b=self.read(lba,size);p=0
  while p<len(b):
   n=b[p]
   if not n:p=(p//2048+1)*2048;continue
   off,length,isdir,name=self.record(b,p);p+=n
   if name in (b'\0',b'\1'):continue
   name=name.decode('ascii','replace').split(';')[0].upper();check('/' not in name and '\\' not in name and name not in ('.','..'),'Nombre inseguro')
   full=parent+name
   if isdir:self.walk(off,length,full+'/',depth+1)
   else:
    check(full not in self.files,'Archivo PSX duplicado');self.files[full]=(off,length)
 def find(self,name):
  matches=[(k,v) for k,v in self.files.items() if k.split('/')[-1]==name.upper()];check(len(matches)==1,f'No se localiza de manera única {name}');return matches[0]
 def file(self,name):
  _,(lba,n)=self.find(name);return self.read(lba,n)
 def serial(self):
  text=self.file('SYSTEM.CNF').decode('ascii','replace').upper();m=re.search(r'(?:SLES|SLUS)[_\-. ]*(\d{3})[.\-_ ]*(\d{2})',text);check(m,'No se identifica el ejecutable PSX en SYSTEM.CNF');return m.group(0)[:4]+m.group(1)+m.group(2)

def ps_starts(d):return [i for i in range(0,len(d)-8,2048) if d[i:i+4]==b'\x10\x08\x00\x00']

def ps_packets(d,start,end=None):
 check(0<=start<len(d) and start%2048==0 and d[start:start+4]==b'\x10\x08\x00\x00','Sector PSX inválido')
 p=start;end=len(d) if end is None else end;parts=[];head=None;rows=[];ended=False
 while p+4<=end:
  t=d[p];n=int.from_bytes(d[p+1:p+4],'little')
  if t==0xf0:ended=True;break
  if n<4 or p+n>end:break
  rows.append({'type':t,'offset':p,'bytes':n})
  if t==1:parts.append(d[p+4:p+n])
  if t==2:
   h=d[p+4:p+n];check(head is None or head==h,'Cabeceras PSX múltiples incompatibles');head=h
  p+=n
 check(ended,'Bloque PSX sin terminador F0');check(parts and head and len(head)>=12,'Sin audio PSX reconocido');a=b''.join(parts);check(len(a)==int.from_bytes(head[:4],'big'),'Longitud ADPCM no coincide con cabecera')
 return a,head,rows

class Decoder:
 def __init__(self,lib=None):
  self.lib=None
  p=Path(lib) if lib else P/'psdecode_x64.dll'
  if p.is_file():
   try:
    self.lib=ctypes.CDLL(str(p.resolve()));self.lib.decode.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_void_p];self.lib.decode.restype=ctypes.c_int
   except OSError:
    if lib:raise
  if not self.lib: print('Decodificador Python de respaldo (más lento).',flush=True)
 def decode(self,a):
  check(len(a)>0 and len(a)%16==0,'ADPCM no alineado')
  if self.lib:
   out=ctypes.create_string_buffer(len(a)//16*56);check(self.lib.decode(a,len(a),out)==0,'ADPCM inválido');return out.raw
  coef=((0,0),(60,0),(115,-52),(98,-55),(122,-60));x1=x2=0.0;out=array.array('h');append=out.append
  for p in range(0,len(a),16):
   f,s=a[p]>>4,a[p]&15;check(f<=4 and s<=12,'Cabecera SPU inválida');c,d=coef[f]
   for b in a[p+2:p+16]:
    for q in (b&15,b>>4):
     q=q-16 if q>=8 else q;x=((q*4096)>>s)+(x1*c+x2*d)/64.0;z=int(x+.5);append(max(-32768,min(32767,z)));x2=x1;x1=x
  if sys.byteorder!='little':out.byteswap()
  return out.tobytes()
 def pcm(self,a,h):
  rate={8:22050,12:32000,240:44100}.get(h[6]);channels=h[8];check(rate and channels in (1,2),'Formato PSX no contemplado')
  if channels==1:
   check(len(a)>=32,'ADPCM mono corto');return self.decode(a[:-16]),rate,1
  check(len(a)%8192==0,'Interleave estéreo distinto del validado');l=b''.join(a[p:p+4096] for p in range(0,len(a),8192));r=b''.join(a[p+4096:p+8192] for p in range(0,len(a),8192));x,y=self.decode(l),self.decode(r);check(len(x)==len(y),'Canales desiguales');z=bytearray(len(x)*2);z[0::4]=x[0::2];z[1::4]=x[1::2];z[2::4]=y[0::2];z[3::4]=y[1::2];return bytes(z),rate,2

def wav(pcm,rate,ch):return struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+len(pcm),b'WAVE',b'fmt ',16,1,ch,rate,rate*ch*2,ch*2,16,b'data',len(pcm))+pcm

def reconstruct_psx(ds,out,decoder,previous=None):
 reused=0
 done=0;cache={};wanted={f'CD{e["cd"]}/{e["wav"]}':e['sha256'] for e in M['runtime']};check(len(wanted)==952 and set(wanted)==set(R['wav']),'Receta incompleta')
 for k,e in sorted(R['wav'].items()):
  if previous is not None:
   # Antes del cambio de nombre los ficheros ya comprobados están en WAV.
   # Una interrupción puede dejar la última escritura a medias.
   valid=None
   for candidate in (previous/'Juego/user/psx_audio'/k,previous/'WAV'/k):
    try:
     if candidate.is_file() and candidate.stat().st_size==e['bytes']+(len(e['header_hex'])+len(e['tail_hex']))//2:
      data=candidate.read_bytes()
      if H(data)==wanted[k]==e['sha256']:
       valid=data
       break
    except OSError:
     continue
   if valid is not None:
    emit(out/'WAV'/k,valid);done+=1;reused+=1;continue
  cd=int(k[2]);d=ds[cd];
  def get(off):
   ck=(cd,off)
   if ck not in cache:
    a,h,_=ps_packets(d,off);pcm,rate,ch=decoder.pcm(a,h);cache[ck]=(pcm,rate,ch)
    if len(cache)>8:cache.pop(next(iter(cache)))
   return cache[ck]
  if 'pieces' in e:
   buf=bytearray(e['bytes']);covered=bytearray(e['bytes'])
   for t in e['pieces']:
    raw,rate,ch=get(t['offset']);s,n,o=t['start'],t['length'],t['dest'];check(rate==22050 and ch==1 and s+n<=len(raw) and o+n<=len(buf),'Receta unión inválida');buf[o:o+n]=raw[s:s+n];covered[o:o+n]=b'\1'*n
   check(all(covered),'Receta unión incompleta');raw=bytes(buf)
  else:
   raw,rate,ch=get(e['offset']);check(ch==e['channels'],'Canal distinto de receta');raw=raw[e.get('slice_start',0):e.get('slice_end',len(raw))]
  check(len(raw)==e['bytes'] and H(raw)==e['pcm_sha256'],f'PCM distinto: {k}');b=bytes.fromhex(e['header_hex'])+raw+bytes.fromhex(e['tail_hex']);check(H(b)==e['sha256']==wanted[k],f'WAV SHA256 distinto: {k}');emit(out/'WAV'/k,b);done+=1
  if done%50==0 or done==952:print(f'WAV exactos desde PSX: {done}/952',flush=True)
 if previous is not None:print('WAV verificados y reutilizados:',reused,flush=True)
 return done


