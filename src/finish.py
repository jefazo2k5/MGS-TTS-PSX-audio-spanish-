from material import *
from recuperar_generador_s25 import HOOKS
def audit(dest,build):
 game=dest/'Juego';user=game/'user'
 for name in ['mgs_snakes.exe','SDL3.dll']:
  with (game/name).open('rb') as f:check(f.read(2)==b'MZ','Binario incorrecto '+name)
 for name in ['table.cpp','funcs.h','functions.txt']+[f'code_{i:03}.cpp' for i in range(96)]:
  check((build/'gen/GGSPA4'/name).stat().st_size>0,'Salida PAL incompleta '+name)
 text=(build/'gen/GGSPA4/functions.txt').read_text('utf8',errors='replace').upper()
 check(all(x in text for x in HOOKS),'Faltan enganches PAL')
 for row in ps.M['runtime']:
  path=user/'psx_audio'/('CD'+str(row['cd']))/row['wav']
  check(discs.digest(path)==row['sha256'],'WAV distinto '+row['wav'])
 for i in [1,2]:
  info=json.loads((dest/f'STAGE_{i}.json').read_text('utf8'))
  check(discs.digest(user/f'mods/RebuildNarrativa/disc{i}/stage.dat')==info['stage_sha256_after'],'STAGE incorrecto')
 shared=user/'mods/SpanishCodec_ES/shared'
 check(discs.digest(shared/'codec.dat')==ps.M['codec_sha256'],'CODEC distinto')
 check((shared/'vox.dat').stat().st_size==97445888,'VOX incompleto')
 rows=json.loads((dest/'STREAM.json').read_text('utf8'))
 plan=json.loads((dest/'REVISION_STREAM.json').read_text('utf8'))
 actions=decisions(plan)
 counts={a:list(actions.values()).count(a) for a in sorted(set(actions.values()))}
 check(len(rows)==206 and {x[0] for x in rows}==wanted,'Lista STREAM incompleta')
 for sid,count,n,h in rows:
  check(count==sum(actions[i,sid] in INSTALL for i in (1,2)),'Falta DVD en STREAM '+sid)
  for dvd in (1,2):
   path=user/f'mods/Speech_PSX_ES/disc{dvd}/shared/audio/stream'/sid
   if actions[dvd,sid] not in INSTALL:
    check(not path.exists(),'Hay un mod sobre una pista conservada '+sid)
    continue
   check(discs.digest(path)==h,'DSP distinto '+sid)
   check(dsp.dsp_header(path.read_bytes(),path.stat().st_size)==(n,32000,0),'DSP incompleto')
 check((user/'demo_audio/DVD1/signatures.bin').read_bytes()[:8]==b'MGSDEM01','Firmas DEMO ausentes')
 ps.jwrite(dest/'INSTALACION_OK.json',dict(estado='COMPILADO_SIN_PRUEBA_EN_PARTIDA',pal_hz=50,codec=987,wav=952,streams_revisados=len(plan),streams_instalados=sum(r[1] for r in rows),acciones=counts,exe=discs.digest(game/'mgs_snakes.exe')))
 (dest/'python.txt').write_text(sys.executable,encoding='utf8')
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))
