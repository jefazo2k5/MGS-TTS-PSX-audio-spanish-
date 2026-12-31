"""Private, local construction. Inputs are never opened for writing."""
import csv,json,mmap,os,struct,subprocess,tempfile,shutil,wave,sys
from pathlib import Path
import demo,discs,dsp,demo_dvd2,game_over
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
WORKERS=max(1,min(6,int(os.getenv('RB_AUDIO_WORKERS','3'))))

def banco_psx(im):
 # Un único lector para las rutas de STAGE del banco de voces y del guion.
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'conversion'))
 try:
  from cd_psx import _ubicar,REFERENCIAS
 finally:
  sys.path.pop(0)
 tam,h=REFERENCIAS[0]
 _,lba,n=_ubicar(im.files,tam)
 contenido=im.read(lba,n)
 check(ps.H(contenido)==h,'El banco STAGE de voces del CD1 no coincide con la edición española.')
 return contenido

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

def marcas_vox(gc,referencia):
 # Salvo el sector 003D1C, las entradas son solo tiempos e IDs de locutor.
 # Ese sector contiene texto en el propio paquete. Se toma del VOX del DVD
 # ya verificado y se aplican las tres marcas de la edición sincronizada.
 if isinstance(referencia,str):return bytes.fromhex(referencia)
 inicio=referencia['offset_vox_pal']
 n=referencia['longitud']
 check(0<=inicio<inicio+n<=len(gc),'Referencia de subtítulos fuera del VOX PAL')
 datos=bytearray(gc[inicio:inicio+n])
 for pos,tick in referencia['marcas']:
  check(0<=pos<=n-4,'Marca de subtítulo fuera de su paquete')
  struct.pack_into('<I',datos,pos,tick)
 check(ps.H(datos)==referencia['sha256'],'El paquete de subtítulos no coincide con la edición PAL')
 return bytes(datos)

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
  sub=marcas_vox(gc,sub)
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
    for t in languages:pkt+=H(t,16+len(sub),0,0)+sub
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
   if sid in perfiles_pal:
    # La referencia extraída en este grupo ya lleva voz castellana. Nunca
    # deducimos por el tamaño que el audio sea inglés.
    perfil=perfiles_pal[sid]
    if h==refs[sid]:
     if perfil['solo_pal']:
      action='KEEP_MOD'
      detail='Toma castellana conocida, se conserva'
     else:
      action='INSTALL'
      detail='Corrección de voz conocida del Ninja'
    elif mode=='replace' and len(b)==perfil['bytes_pal'] and struct.unpack_from('>I',b,8)[0]==perfil['hz']:
     action='REPLACE'
     detail='Perfil PAL solicitado, tamaño y formato válidos, idioma sin verificar'
    else:
     action='KEEP_MOD'
     detail='Otra versión de la voz, sin sustitución automática'
   else:
    action='INSTALL' if h==refs[sid] else ('KEEP_MOD' if mode=='keep' else 'REPLACE')
  except ValueError as exc:
   action='KEEP_INVALID';detail=str(exc)
  result.append(dict(dvd=dvd,stream=sid,action=action,sha256=h,reference=refs[sid],detail=detail))
 # Una pista estéreo se activa completa en el DVD o se conserva completa.
 por_id={r['stream']:r for r in result}
 for sid in estereo:
  par=[por_id[sid+lado] for lado in 'lr']
  if not all(r['action'] in INSTALL for r in par):
   for r in par:
    if r['action'] in INSTALL:
     r.update(action='KEEP_MOD',detail='Se conserva también el otro canal de '+sid)
 return result

def decisions(plan):
 index={(r['dvd'],r['stream']):r['action'] for r in plan}
 check(len(index)==len(plan)==2*len(wanted) and set(index)=={(i,s) for i in (1,2) for s in wanted},'Plan STREAM incompleto')
 check(set(index.values())<=INSTALL|{'KEEP_MOD','KEEP_INVALID'},'Accion STREAM incorrecta')
 for i in (1,2):
  for sid in estereo:
   check((index[i,sid+'l'] in INSTALL)==(index[i,sid+'r'] in INSTALL),'Canales separados '+sid)
 return index

def fuente_stream(row,ds,bank,dec):
 sid=row['stream']
 if 'sector_psx' in row:
  a,h,_=ps.ps_packets(ds[row['cd_psx']],2048*row['sector_psx'])
  check(ps.H(a)==row['adpcm_sha256'],'VOX distinto '+sid)
  raw,rate,ch=dec.pcm(a,h)
 else:
  # Cada muestra del banco empieza con su propio estado de predicción.
  piezas=row.get('pieces',[row])
  check(1<=len(piezas)<=4 and row['cd_psx']==1,'Secuencia STAGE no válida '+sid)
  rate,ch=piezas[0]['source_rate'],1
  trozos=[]
  for p in piezas:
   off=int(p['wave_offset_stage_cd1'],16)
   n=p['source_frames']
   check(off>=0 and n>0 and n%28==0 and rate==p['source_rate'],'Tramo STAGE incorrecto '+sid)
   a=bank[off:off+n//28*16]
   check(ps.H(a)==p['adpcm_sha256'],'Banco distinto '+sid)
   trozos.append(dec.decode(a))
  raw=b''.join(trozos)
 if 'tramo_pcm' in row:
  i,j=row['tramo_pcm']
  check(ch==1 and 0<=i<j<=len(raw)//2,'Corte fuera de la voz '+sid)
  raw=raw[2*i:2*j]
  raw=fundido(raw,rate,5)
 if 'montaje_ms' in row:
  check(ch==1 and 'tramo_pcm' not in row,'Montaje incompatible '+sid)
  salida=bytearray(2*(row['muestras_gc']*rate//row['hz']))
  previo=0
  for inicio,fin,destino in row['montaje_ms']:
   i,j,k=(round(ms*rate/1000) for ms in (inicio,fin,destino))
   check(0<=i<j<=len(raw)//2 and previo<=k and k+j-i<=len(salida)//2,'Montaje fuera de límites '+sid)
   previo=k+j-i
   salida[2*k:2*previo]=fundido(raw[2*i:2*j],rate,20 if sid.startswith('5360') else 10)
  raw=bytes(salida)
 return raw,rate,ch

def fundido(raw,hz,ms):
 out=bytearray(raw)
 n=min(len(out)//4,hz*ms//1000)
 for i in range(n):
  for pos in (2*i,len(out)-2*i-2):
   valor=struct.unpack_from('<h',out,pos)[0]
   struct.pack_into('<h',out,pos,round(valor*i/n))
 return bytes(out)

def pcm_stream(row,ds,bank,dec):
 raw,rate,ch=fuente_stream(row,ds,bank,dec)
 volume=row.get('gain_db',0)
 check(-6<=volume<=5,'Ganancia excesiva '+row['stream'])
 filtros=['-af',f'volume={volume}dB'] if volume else []
 pcm=ff(['-filter_threads','1','-f','s16le','-ar',str(rate),'-ac',str(ch),'-i','pipe:0',*filtros,'-ar',str(row['hz']),'-ac','1','-f','s16le','pipe:1'],raw)

 if 'ambiente' in row:
  from espacio_stream import pareja_voz
  return pareja_voz(pcm,row['stream'][-1],row['muestras_gc'],row['ambiente'])
 return pcm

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
   pcm=pcm_stream(row,ds,bank,dec)
   check(len(pcm)>0 and any(pcm),'PCM vacío '+sid)
   pcm+=bytes(max(0,row['muestras_gc']*2-len(pcm)))
   (Path(work)/'in.raw').write_bytes(pcm)
   subprocess.run([str(encoder),'in.raw','out.raw'],cwd=work,check=True)
   body=(Path(work)/'out.raw').read_bytes()
   n=len(pcm)//2;k=dsp.nibs(n)
   hdr=bytearray(96)
   struct.pack_into('>IIIHHIII16h',hdr,0,n,k,row['hz'],0,0,2,k-1,2,0,0,1920,0,3680,-1664,3136,-1760,3904,-1920,2048,0,3072,-1024,1024,0)
   hdr[63]=body[0]
   blob=bytes(hdr)+body
   check(dsp.dsp_header(blob,len(blob))==(n,row['hz'],0),'DSP inválido '+sid)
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

def custom(folder,target,info,mapping=None,durations=None):
 if durations is None:durations={r['id']:round(r['duration']*32000) for r in demo.CAT['rows']}
 banned=set(info['vox_collision_excluded'])
 for group in info['ambiguous_demo']:banned.update(group)
 if mapping is None:mapping=demo_dvd2.archivar(folder)[1]
 for name in mapping:check(name in durations and name not in banned,'DEMO desconocida o ambigua '+name)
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
 return demo_dvd2.actualizar(folder,dest,custom)

def prepare(paths,folder,dest,tools):
 check(len(set(paths))==4,'Elige cuatro discos distintos')
 for i,p in enumerate(paths[2:]):discs.gc(p,i)
 ds=discs.read_psx(paths[:2])
 with ps.PSImage(discs.pista(paths[0])) as im:
  bank=banco_psx(im);radio=im.file('RADIO.DAT')
 user=dest/'Juego/user';shared=user/'mods/SpanishCodec_ES/shared'
 tables=[]
 for i,p in enumerate(paths[2:]):
  with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
   fs=demo.fst(mm,i)
   def get(k):
    off,n=fs[k];return mm[off:off+n]
   tables.append({k:get(k) for k in fs if k.startswith('shared/audio/stream/') and k.rsplit('/',1)[1] in wanted | game_over.IDS})
   if i==0:
    data=codec(get('shared/codec.dat'),radio,ds)
    ps.emit(shared/'codec.dat',data)
    crow(data,P/'source/cuervos_resource.generated.h')
    t0=perf_counter()
    ps.emit(shared/'vox.dat',vox(get('shared/vox.dat')))
    print('TIEMPO VOX %.2f s'%(perf_counter()-t0),flush=True)
 dec=ps.Decoder(tools/'psdecode_x64.dll')
 previous=os.getenv('RB_PREVIOUS')
 t0=perf_counter()
 check(ps.reconstruct_psx(ds,dest,dec,Path(previous) if previous else None)==952,'Faltan WAV')
 print('TIEMPO WAV %.2f s'%(perf_counter()-t0),flush=True)
 (dest/'WAV').rename(user/'psx_audio')
 t0=perf_counter()
 tracks=speech(ds,bank,dec,tools/'encoder.exe',user,tables)
 print('TIEMPO STREAM %.2f s'%(perf_counter()-t0),flush=True)
 check(len(tracks)==len(wanted),'Faltan STREAM')
 ps.jwrite(dest/'STREAM.json',tracks)
 import stream_psx
 informe_stream=stream_psx.instalar(dest,ds,speech_rows())
 ps.jwrite(dest/'STREAM_PSX.json',informe_stream)
 game_over.instalar(ds,dec,tools/'encoder.exe',dest,tables)
 sig,info=demo.make_signatures(paths[2],shared/'vox.dat')
 base=user/'demo_audio/DVD1'
 ps.emit(base/'signatures.bin',sig);ps.jwrite(base/'firmas.json',info)
 demo_dvd2.preparar(paths[3],shared/"vox.dat",user/"demo_audio/DVD2")
 import auditoria_demo as cine
 cine.preparar_importacion(dest)
 update(folder,dest)
 cine.verificar_importacion(dest,registrar=True)
 (user/'settings.ini').write_text('launcher=1\ncheck_updates=0\ndiscord_presence=0\nmods_off=\nlanguage=spanish\ndisc_path='+str(paths[2])+'\ndisc2_path='+str(paths[3])+'\n',encoding='utf8')
 for name in ['saves','textures']:(user/name).mkdir(exist_ok=True)
 print('Datos locales preparados. Pendiente compilación.',flush=True)

stream_hz={r['stream']:r['hz'] for r in speech_rows()}
wanted=set(stream_hz)
check(not wanted.intersection(game_over.IDS | game_over.LIBRES),'Conflicto de STREAM con Game Over')
perfiles_pal={r['stream']:r for r in speech_rows() if 'solo_pal' in r}
check(len(perfiles_pal)==31 and {s for s,p in perfiles_pal.items() if not p['solo_pal']}=={'5447','5456','5471'},'Faltan perfiles PAL de voces')
estereo={s[:4] for s in wanted if len(s)==5}
def validar_pares():
 rows={r['stream']:r for r in speech_rows()}
 check(len(estereo)==15 and all(s[:4].isdigit() and (len(s)==4 or (len(s)==5 and s[-1] in 'lr')) for s in wanted),'Identificador STREAM incorrecto')
 for sid in estereo:
  check(all(sid+k in rows for k in 'lr'),'Falta un canal de '+sid)
  def comun(k):
   return {a:b for a,b in rows[sid+k].items() if a not in ('stream','gc_pcm_sha256')}
  check(comun('l')==comun('r') and (comun('l').get('ambiente') in ('eco','sala') or sid in {'5360','5372','5373','5374','5375','5376','5377'}),'Pistas estéreo incompatibles '+sid)
validar_pares()
check(len(wanted)==len(speech_rows())==404 and set(read('native.json'))==wanted,'Inventario de voces incompleto o repetido')
check(all(hz==(44100 if sid in ('6010','6011') else 32000) for sid,hz in stream_hz.items()),'Frecuencia STREAM incorrecta')
if __name__=='__main__':
 args=[Path(x).resolve() for x in sys.argv[2:]]
 if sys.argv[1]=='update':update(*args)
 elif sys.argv[1]=='build':prepare(args[:4],*args[4:])
 else:raise ValueError('Modo desconocido')
