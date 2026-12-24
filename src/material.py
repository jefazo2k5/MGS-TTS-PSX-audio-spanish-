"""Private, local construction. Inputs are never opened for writing."""
import csv,json,mmap,os,struct,subprocess,tempfile,shutil,wave,sys
from pathlib import Path
import demo,discs,dsp
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
WORKERS=max(1,min(6,int(os.getenv('RB_AUDIO_WORKERS','3'))))

def silence_batch(chunk):
 rate,ch,_=chunk[0]
 args=['-filter_threads','1','-f','lavfi','-i','anullsrc=r=%d:cl=%s'%(rate,'stereo' if ch==2 else 'mono')]
 with tempfile.TemporaryDirectory() as tmp:
  paths=[Path(tmp)/f'{i}.ogg' for i in range(len(chunk))]
  for (_,_,ms),path in zip(chunk,paths):
   args+=['-map','0:a','-t',str(ms/1000),'-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg',str(path)]
  ff(args)
  output={}
  for key,path in zip(chunk,paths):
   b=path.read_bytes()
   pos=b.rfind(b'OggS')
   check(pos>=0 and b[pos+5]&4 and abs(struct.unpack_from('<Q',b,pos+6)[0]-key[2]*rate/1000)<=1,'Duracion VOX incorrecta')
   output[key]=b
  return output

def silences(records):
 groups={}
 for x in ps.M['runtime']:
  rate,ch=records[str(int(x['id_gc'],16))][:2]
  groups.setdefault((rate,ch),set()).add(x['duration_ms'])
 chunks=[]
 for (rate,ch),ms in groups.items():
  keys=[(rate,ch,v) for v in sorted(ms,reverse=True)]
  chunks.extend(keys[i:i+12] for i in range(0,len(keys),12))
 out={}
 print('VOX:',len(chunks),'lotes, procesos simultaneos:',WORKERS,flush=True)
 with ThreadPoolExecutor(WORKERS) as pool:
  for i,result in enumerate(pool.map(silence_batch,chunks),1):
   out.update(result)
   if i%10==0:print('Lotes VOX',i,'/',len(chunks),flush=True)
 return out
from metadata import metadata
from PSX import extractor as ps
from Narrativa_S22 import darpa_stage_patch as stage
from discs import check
P=Path(__file__).resolve().parent
def read(n):return json.loads((P/n).read_text('utf8'))
def codec(gc,radio,ds):
 check(ps.H(gc)=='9758031ba4dae8faa068ff3b88bb22d0633fb315f1cfb63e3ebe9a43af19e781','CODEC PAL incorrecto')
 check(ps.H(radio)=='425c839096735f03ccd27076ce1f48fa50d08d5885c35dbdec6556aabd2de5bd','RADIO.DAT distinto')
 src=gc+radio+metadata([ds[1],ds[2]])
 result=bytearray()
 for offset,op in read('codec_delta.json'):
  if isinstance(op,int):result.extend(src[offset:offset+op])
  else:result.extend((src[offset+i]+delta)&255 for i,delta in enumerate(op))
 check(ps.H(result)==ps.M['codec_sha256'],'Error al aplicar cambios CODEC')
 return result

def crow(data,where):
 r=data[0x3a3af0:0x3a3af0+1959]
 where.write_text('#pragma once\n#include <array>\n#include <cstdint>\nnamespace gcstate22 {\ninline constexpr std::array<uint8_t,1959> crow_resource_bytes{\n'+','.join(map(str,r))+'};\n}\n',encoding='ascii')

def ff(args,raw=None):
 return subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror',*args],input=raw,stdout=subprocess.PIPE,check=True).stdout

def vox(gc):
 check(ps.H(gc)=='40ac9a7ff71416e04f8ee13a57be2f8a2f8e9e3565c60f89ce22cfab44c219d2','VOX PAL incorrecto')
 out=bytearray(gc)+bytearray(26624)
 ids=[i for i in range(0,len(gc),2048) if gc[i:i+4]==b'\0\0\0\x10']+[len(gc),len(out)]
 limits=dict(zip(ids,ids[1:]))
 records=read('timing.json')
 check(len(records)==987,'Número de entradas incorrecto')
 sounds=silences(records)
 H=struct.Struct('>4I').pack
 for num,x in enumerate(ps.M['runtime'],1):
  ident=int(x['id_gc'],16);start=ident*2048
  rate,ch,seq,end,sub,lip,lt,last=records[str(ident)]
  # Create fresh silent Vorbis locally. PCM is mixed by the AX callback.
  sound=sounds[rate,ch,x['duration_ms']]
  check(sound.startswith(b'OggS') and len(sound)<=sum(q for _,q in seq),'No cabe el silencio '+str(ident))
  languages=[65542,196614,131078,262150,327686,458758]
  pkt=bytearray(b''.join(H(16,16,0,t) for t in [7,1]+languages))
  pkt+=H(1,32,0,8)+struct.pack('>II',7,8192)+b'f'*8
  for j,(tick,cap) in enumerate(seq):
   body,sound=sound[:cap],sound[cap:]
   if body:pkt+=H(1,16+((len(body)+15)//16)*16,tick,len(body))+body+bytes(-len(body)%16)
   if j==0:
    for t in languages:pkt+=H(t,16+len(sub)//2,0,0)+bytes.fromhex(sub)
    pkt+=H(7,16+len(lip)//2,lt,0)+bytes.fromhex(lip)
   if not sound:break
  pkt+=H(1,16,end,0)+H(240,16,last,0)
  check(start in limits and start+len(pkt)<=limits[start] and not sound,'VOX fuera de límites '+str(ident))
  out[start:limits[start]]=pkt+bytes(limits[start]-start-len(pkt))
  if num%100==0:print('VOX',num,'/ 987',flush=True)
 return out

def speech_rows():
 rows=read('speech.json')
 for sid,sector,sha in [('5121',26570,'a459e29d1be8baffe16aac4522ce260f1fdc6dbb24521e81c1be5ac6c119b55f'),('5122',26618,'6d3e33aeb3464c5ddcec08d2a9c5b513003cc3725ac8678767d2c95184391dfb')]:
  rows.append(dict(stream=sid,sector_psx=sector,cd_psx=1,adpcm_sha256=sha,muestras_gc=round((6.82375 if sid=='5121' else 20.80653125)*32000),hz=32000))
 return rows

INSTALL={'INSTALL','REPLACE'}
def plan_disc(dvd,files,mode):
 refs=read('native.json')
 check(mode in ('keep','replace') and set(refs)==wanted,'Modo o inventario STREAM incorrecto')
 result=[]
 for sid in sorted(wanted):
  key='shared/audio/stream/'+sid
  check(key in files,f'Falta STREAM {sid} DVD {dvd}')
  b=files[key];h=ps.H(b)
  try:
   detail=dsp.inspect_native(b)
   action='INSTALL' if h==refs[sid] else ('KEEP_MOD' if mode=='keep' else 'REPLACE')
  except ValueError as exc:
   action='KEEP_INVALID';detail=str(exc)
  result.append(dict(dvd=dvd,stream=sid,action=action,sha256=h,reference=refs[sid],detail=detail))
 return result

def decisions(plan):
 index={(r['dvd'],r['stream']):r['action'] for r in plan}
 check(len(index)==len(plan)==412 and set(index)=={(i,s) for i in (1,2) for s in wanted},'Plan STREAM incompleto')
 check(set(index.values())<=INSTALL|{'KEEP_MOD','KEEP_INVALID'},'Accion STREAM incorrecta')
 return index

def speech(ds,bank,dec,encoder,user,files):
 rows=speech_rows()
 plan=[r for i,fs in enumerate(files,1) for r in plan_disc(i,fs,os.getenv('RB_STREAM_MODE','keep'))]
 actions=decisions(plan)
 ps.jwrite(user.parents[1]/'REVISION_STREAM.json',plan)
 report=[]
 def encode(row):
  with tempfile.TemporaryDirectory() as work:
   sid=row['stream'];path='shared/audio/stream/'+sid
   if not any(actions[i,sid] in INSTALL for i in (1,2)):
    return [sid,0,0,'']
   if 'sector_psx' in row:
    a,h,_=ps.ps_packets(ds[row['cd_psx']],2048*row['sector_psx'])
    check(ps.H(a)==row['adpcm_sha256'],'VOX distinto '+sid)
    raw,rate,ch=dec.pcm(a,h)
   else:
    off=int(row['wave_offset_stage_cd1'],16)
    a=bank[off:off+row['source_frames']//28*16]
    check(ps.H(a)==row['adpcm_sha256'],'Banco distinto '+sid)
    raw,rate,ch=dec.decode(a),row['source_rate'],1
   pcm=ff(['-filter_threads','1','-f','s16le','-ar',str(rate),'-ac',str(ch),'-i','pipe:0','-ar','32000','-ac','1','-f','s16le','pipe:1'],raw)
   check(len(pcm)>0 and any(pcm),'PCM vacío '+sid)
   pcm+=bytes(max(0,row['muestras_gc']*2-len(pcm)))
   (Path(work)/'in.raw').write_bytes(pcm)
   subprocess.run([str(encoder),'in.raw','out.raw'],cwd=work,check=True)
   body=(Path(work)/'out.raw').read_bytes()
   n=len(pcm)//2;k=dsp.nibs(n)
   hdr=bytearray(96)
   struct.pack_into('>IIIHHIII16h',hdr,0,n,k,32000,0,0,2,k-1,2,0,0,1920,0,3680,-1664,3136,-1760,3904,-1920,2048,0,3072,-1024,1024,0)
   hdr[63]=body[0]
   blob=bytes(hdr)+body
   check(dsp.dsp_header(blob,len(blob))==(n,32000,0),'DSP inválido '+sid)
   check(all(v>>4<8 and v&15<=12 for v in body[::8]),'Predictor inválido')
   count=0
   for dvd,fs in enumerate(files,1):
    if actions[dvd,sid] not in INSTALL:continue
    dst=user/'mods/Speech_PSX_ES'/('disc'+str(dvd))/path
    ps.emit(dst,blob);count+=1
   return [sid,count,n,ps.H(blob)]
 with ThreadPoolExecutor(WORKERS) as pool:
  for result in pool.map(encode,rows):
   report.append(result)
   if len(report)%40==0:print('STREAM',len(report),'/',len(rows),flush=True)
 return report

def custom(folder,target,info):
 durations={r['id']:round(r['duration']*32000) for r in demo.CAT['rows']}
 banned=set(info['vox_collision_excluded'])
 for group in info['ambiguous_demo']:banned.update(group)
 mapping={}
 for p in folder.rglob('*'):
  if not p.is_file() or p.suffix.lower() not in ('.ogg','.wav'):continue
  name=p.stem.upper().removeprefix('DEMO_')
  check(name in durations and name not in banned,'DEMO desconocida o ambigua '+p.name)
  check(name not in mapping,'DEMO duplicada '+name)
  mapping[name]=p
 rows=[]
 target.mkdir(parents=True,exist_ok=False)
 for name,p in sorted(mapping.items()):
  # Only accept local audio containers, never a playlist or network protocol.
  with p.open('rb') as f:header=f.read(4)
  check(header in (b'OggS',b'RIFF'),'Contenedor no admitido '+p.name)
  raw=ff(['-protocol_whitelist','file','-f','ogg' if header==b'OggS' else 'wav','-i',str(p),'-map','0:a:0','-ar','32000','-ac','2','-f','s16le','pipe:1'])
  n=durations[name];frames=len(raw)//4
  check(frames>0 and frames<=n+1,f'{name} dura {frames/32000:.3f}s. Máximo {n/32000:.3f}s. Ajusta tu mezcla o retírala.')
  raw=raw[:n*4].ljust(n*4,b'\0')
  ps.emit(target/f'demo_{name}.wav',ps.wav(raw,32000,2))
  rows.append([name,frames,n])
 return rows

def update(folder,dest):
 base=dest/'Juego/user/demo_audio/DVD1'
 info=json.loads((base/'firmas.json').read_text('utf8'))
 with tempfile.TemporaryDirectory(dir=base) as tmp:
  current=base/'WAV';new=Path(tmp)/'new';prev=Path(tmp)/'previous'
  rows=custom(folder,new,info)
  if current.exists():current.rename(prev)
  try:new.rename(current)
  except Exception:
   if prev.exists():prev.rename(current)
   raise
 ps.jwrite(dest/'DEMO_LOCAL.json',rows)
 print('DEMO personalizadas activas:',len(rows))

def prepare(paths,folder,dest,tools):
 check(len(set(paths))==4,'Elige cuatro discos distintos')
 for i,p in enumerate(paths[2:]):discs.gc(p,i)
 ds=discs.read_psx(paths[:2])
 with ps.PSImage(discs.pista(paths[0])) as im:
  bank=im.file('STAGE.DIR');radio=im.file('RADIO.DAT')
 user=dest/'Juego/user';shared=user/'mods/SpanishCodec_ES/shared'
 tables=[]
 for i,p in enumerate(paths[2:]):
  with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
   fs=demo.fst(mm,i)
   def get(k):
    off,n=fs[k];return mm[off:off+n]
   tables.append({k:get(k) for k in fs if k.startswith('shared/audio/stream/') and k.rsplit('/',1)[1] in wanted})
   if i==0:
    data=codec(get('shared/codec.dat'),radio,ds)
    ps.emit(shared/'codec.dat',data)
    crow(data,P/'source/cuervos_resource.generated.h')
    t0=perf_counter()
    ps.emit(shared/'vox.dat',vox(get('shared/vox.dat')))
    print('TIEMPO VOX %.2f s'%(perf_counter()-t0),flush=True)
  st,record=stage.patch_stage_blob(stage.input_stage(p,i+1,True),i+1)
  dst=user/f'mods/RebuildNarrativa/disc{i+1}/stage.dat'
  ps.emit(dst,st);del st
  check(discs.digest(dst)==record['stage_sha256_after'],'Verificación STAGE fallida')
  ps.jwrite(dest/f'STAGE_{i+1}.json',record)
 dec=ps.Decoder(tools/'psdecode_x64.dll')
 previous=os.getenv('RB_PREVIOUS')
 t0=perf_counter()
 check(ps.reconstruct_psx(ds,dest,dec,Path(previous) if previous else None)==952,'Faltan WAV')
 print('TIEMPO WAV %.2f s'%(perf_counter()-t0),flush=True)
 (dest/'WAV').rename(user/'psx_audio')
 t0=perf_counter()
 tracks=speech(ds,bank,dec,tools/'encoder.exe',user,tables)
 print('TIEMPO STREAM %.2f s'%(perf_counter()-t0),flush=True)
 check(len(tracks)==206,'Faltan STREAM')
 ps.jwrite(dest/'STREAM.json',tracks)
 sig,info=demo.make_signatures(paths[2],shared/'vox.dat')
 base=user/'demo_audio/DVD1'
 ps.emit(base/'signatures.bin',sig);ps.jwrite(base/'firmas.json',info)
 update(folder,dest)
 (user/'settings.ini').write_text('launcher=1\ncheck_updates=0\ndiscord_presence=0\nmods_off=\nlanguage=spanish\ndisc_path='+str(paths[2])+'\ndisc2_path='+str(paths[3])+'\n',encoding='utf8')
 for name in ['saves','textures']:(user/name).mkdir(exist_ok=True)
 print('Datos locales preparados. Pendiente compilación.',flush=True)

wanted={r['stream'] for r in read('speech.json')}|{'5121','5122'}
if __name__=='__main__':
 args=[Path(x).resolve() for x in sys.argv[2:]]
 if sys.argv[1]=='update':update(*args)
 elif sys.argv[1]=='build':prepare(args[:4],*args[4:])
 else:raise ValueError('Modo desconocido')
