from material import *
def verificar_stream(paths):
 from labios_pal import catalogo
 catalogo()
 check(len(paths)==4 and len(set(paths))==4,'Elige cuatro discos distintos')
 ds=discs.read_psx(paths[:2])
 finales=game_over.cargar()
 for r in finales:game_over.extraer(r,ds)
 with ps.PSImage(discs.pista(paths[0])) as im:
  check(ps.H(im.file('RADIO.DAT'))=='425c839096735f03ccd27076ce1f48fa50d08d5885c35dbdec6556aabd2de5bd','RADIO.DAT CD1 no coincide')
  bank=banco_psx(im)
  for row in speech_rows():
   sid=row['stream']
   if 'sector_psx' in row:
    a,_,_=ps.ps_packets(ds[row['cd_psx']],2048*row['sector_psx'])
    check(ps.H(a)==row['adpcm_sha256'],'Voz de PSX distinta '+sid)
   else:
    for pieza in row.get('pieces',[row]):
     p=int(pieza['wave_offset_stage_cd1'],16)
     check(ps.H(bank[p:p+pieza['source_frames']//28*16])==pieza['adpcm_sha256'],'Muestra de STAGE distinta '+sid)
 plan=[]
 for i,path in enumerate(paths[2:]):
  discs.gc(path,i)
  with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
   fs=demo.fst(mm,i)
   check(all('shared/audio/stream/'+sid in fs for sid in wanted),'Faltan STREAM en DVD '+str(i+1))
   streams={}
   for sid in wanted:
    key='shared/audio/stream/'+sid
    off,n=fs[key];streams[key]=mm[off:off+n]
   for sid in game_over.IDS:
    key=game_over.RUTA+sid
    if key in fs:
     off,n=fs[key];streams[key]=mm[off:off+n]
   detalle=game_over.decidir(finales,streams,i+1)
   mantener=[r['stream'] for r in detalle if r['accion']!='INSTALAR']
   print('Game Over DVD',i+1,19-len(mantener),'de 19 parejas compatibles')
   if mantener:print('Pistas de Game Over conservadas',', '.join(mantener))
   part=plan_disc(i+1,streams,os.getenv('RB_STREAM_MODE','keep'))
   plan.extend(part)
   print('DVD',i+1,{a:sum(r['action']==a for r in part) for a in sorted(set(r['action'] for r in part))})
   for r in part:
    if r['action']!='INSTALL':print('STREAM',r['stream'],r['action'],r['detail'])
   off,n=fs['shared/vox.dat']
   check(ps.H(mm[off:off+n])=='40ac9a7ff71416e04f8ee13a57be2f8a2f8e9e3565c60f89ce22cfab44c219d2','VOX GC distinto')
 decisions(plan)
 ps.jwrite(P.parent/'REVISION_STREAM.json',plan)
def verify(paths):
 verificar_stream(paths)
 demo.make_signatures(paths[2])
 print('Discos verificados')
if __name__=='__main__':verify([Path(p).resolve(strict=True) for p in sys.argv[1:]])
