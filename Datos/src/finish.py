from material import *
from resultado import resumen
from motor_pal import comprobar as comprobar_motor
from port_s25 import VERSION, COMMIT
def comprobar_binario(exe):
 # El motor oficial también tiene cabecera PE. Verificar la marca de los hooks.
 import mmap
 with exe.open('rb') as f:
  check(f.read(2)==b'MZ','Ejecutable incorrecto')
  with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as image:
   check(image.find(b'MGS_GRAPHICS') >= 0 or image.find('MGS_GRAPHICS'.encode('utf-16le')) >= 0,
         'Falta el selector del renderizador en el ejecutable')
   check(image.find(b'MGS_GEOMETRY') >= 0 or image.find('MGS_GEOMETRY'.encode('utf-16le')) >= 0,
         'Falta el selector de geometría en el ejecutable')
   check(image.find(b'// MGS Luces 03.1 - secantes de profundidad, tres escalas') >= 0,
         'Falta el shader de iluminación de Luces 03.1')
   check(image.find(b'REBUILD_PAL_13 v1.2.0 VOX=%u DEMO=%u RADIO=%u')>=0,
         'El ejecutable carece de la integración castellana de Recomp 1.2.0')

def revisar_wolf(etapa,dvd):
 cambios=[(a['nombre'],r['tipo']) for a in etapa['escenarios'] for e in a['ediciones']
          for g in e['detalle'] if g['origen']=='wolf' for r in g['cambios']]
 esperados=[('area15a','retorno_cuevas'),('area15a','duelo_directo')] if dvd==1 else []
 check(cambios==esperados,f'Ajuste de Wolf ausente o aplicado fuera del DVD 1 en DVD {dvd}')

def audit(dest,build):
 game=dest/'Juego';user=game/'user'
 comprobar_binario(game/'mgs_snakes.exe')
 with (game/'SDL3.dll').open('rb') as f:check(f.read(2)==b'MZ','Binario incorrecto SDL3.dll')
 from jugabilidad import verificar
 motor=comprobar_motor(build/'gen/GGSPA4')
 motor['adaptaciones']=verificar(build/'gen/GGSPA4')
 ps.jwrite(dest/'MOTOR_PAL.json',motor)
 info=json.loads((dest/'HISTORIA.json').read_text('utf8'))
 pantalla=info['pantalla_psx']
 check(pantalla['segmentos']==120 and pantalla['opciones']==2 and
       pantalla['sha256']==discs.digest(dest/'herramientas/source/fin_psx.generated.h')==
       '5d2bc83403bb671a28976486caf56a844a354b2399d1630aa2e085ebd3dc5209',
       'Pantalla de fin de partida incompleta')
 check(len(info['dvd'])==2 and all(r['recursos_modificados'] for r in info['dvd']),'Historia no generada')
 check(info['movimiento']['entrada'] in motor['entradas'] and info['movimiento']['regreso'] in motor['retornos'],
       'Falta el ajuste de movimiento en el motor')
 check(info['danos']['cuerpo_a_cuerpo']['origen']['area23a']=='s15c' and
       set(info['danos']['cuerpo_a_cuerpo']['zonas'])==set(info['persecucion']['salas']) and
       info['impactos']['psg1']==256 and len(info['guiones']['resistencia'])==10 and
       len(info['pruebas_guardias'])==2 and [len(d) for d in info['pruebas_guardias']]==[8,4] and
       all(x['casos']==40 for d in info['pruebas_guardias'] for x in d.values()),'Faltan pruebas de combate')
 check(len(info['persecucion']['salas'])==10 and
       info['persecucion']['salas']['area01a']['ciclos_guardia']==154 and
       info['alerta']['ciclos_totales_libres']==720 and
       info['desnivel']['pasos']==[-9, -15, -21, -26, -32, -37, -43, -48] and
       len(info['movimiento']['acciones'])==19 and len(info['movimiento']['equipo'])==10 and
       [sum(x['ubicaciones'] for x in d.values()) for d in info['pruebas_guardias']]==[183,84] and
       [(x['dvd'],x['peticiones']) for x in info['barandillas']]==[(1,108),(2,114)],
       'Faltan comprobaciones de alerta, desniveles o barandillas')
 vr=info.get('discovery',{})
 if vr.get('subtitulo_vr'):
  check('7F0FB8E0' in motor['entradas'],'Falta la ejecución del guion de voz de Discovery')
 if vr.get('instalada'):
  check(vr['ok'] and vr['wav']=='CD1/00023_vr.wav' and vr['inicio']==0x55F*2048,'Informe VR incorrecto')
  check(discs.digest(user/'psx_audio'/vr['wav'])==vr['sha256_wav'],'WAV de Discovery distinto')
  with (user/'mods/SpanishCodec_ES/shared/vox.dat').open('rb') as f:
   f.seek(vr['inicio'])
   check(ps.H(f.read(vr['longitud']))==vr['sha256_tramo'],'Temporizador VR incorrecto')
 fin=info['voz_final']
 if fin['ok']:
  check(discs.digest(user/'psx_audio'/fin['wav'])==fin['sha256_wav'],'WAV del final incorrecto')
  check(discs.digest(user/'mods/SpanishCodec_ES/shared/vox.dat')==fin['sha256_vox'],'Duración final incorrecta')
 for video in info['videos']:
  for clip in video['clips']:
   check(discs.digest(user/'psx_video'/clip['ruta'])==clip['sha256'],'Pista de vídeo incorrecta')
 for row in ps.M['runtime']:
  path=user/'psx_audio'/('CD'+str(row['cd']))/row['wav']
  check(discs.digest(path)==row['sha256'],'WAV distinto '+row['wav'])
 for i in [1,2]:
  etapa=json.loads((dest/f'STAGE_{i}.json').read_text('utf8'))
  revisar_wolf(etapa,i)
  check(discs.digest(user/f'mods/RebuildNarrativa/disc{i}/stage.dat')==etapa['stage_sha256_after']==info['dvd'][i-1]['stage_sha256_after'],'STAGE incorrecto')
 shared=user/'mods/SpanishCodec_ES/shared'
 import labios_pal,subtitulos_pal
 labios=labios_pal.verificar(user,info)
 check(discs.digest(dest/'herramientas'/labios_pal.DATOS.name)==labios['sha256_tabla'],
       'La tabla de sincronización no llegó a la carpeta de herramientas')
 rotulos=info['subtitulos_codec']
 check(discs.digest(dest/'herramientas'/subtitulos_pal.DATOS.name)==rotulos['sha256_tabla'],
       'La tabla de subtítulos no llegó a la carpeta de herramientas')
 from comprobar_pausas import verificar
 verificar(info['pausas'],user,ps.M['codec_sha256'],info)
 check(len(info['entrantes'])==74,'Comprobación de llamadas entrantes incompleta')
 r=info['consultas']
 programas={(x['frecuencia'],x['call']):x for x in r['referencias']}
 check(len(programas)==len(r['referencias'])==len({x['packed'] for x in programas.values()})==200 and not r['pendientes'] and not r['variantes_sin_destino'],
       'Faltan referencias de los CD o el tipo de uso no corresponde al guion de GameCube')
 check(all(x['modos'] and set(x['modos'])<=set(x['modos_pal']) and x['origen'] and x['destino']
           for x in programas.values()),'Destino incompleto en el registro de radio')
 check(sum(len(x['modos']) for x in programas.values())==214 and
       sum(x['sensor'] is not None for x in programas.values())==16,
       'No coinciden todas las modalidades de radio o los sensores de cámara')
 check(all(programas[x['frecuencia'],x['call']]['packed']==x['packed'] and
           'c' in programas[x['frecuencia'],x['call']]['modos'] for x in info['entrantes']),
       'El registro de radio y el análisis de llamadas entrantes no coinciden')
 pendientes_rama=sum(len(x['ramas_psx_pendientes']) for x in programas.values())
 torres=[x['torre'] for x in info['radio_juego']['cambios'] if 'torre' in x]
 check(len(torres)==1 and torres[0]['voces_pal']==[0x9fec,0xa010] and
       torres[0]['repeticion_psx']=='140101fe' and torres[0]['repeticion_pal']=='1406008e' and
       torres[0]['acceso_secundario']=='14020203' and torres[0]['bytes_por_bloque']==391 and
       [par[1] for par in torres[0]['pares_psx']]==programas[14112,0x6b76e]['ramas_psx_pendientes'],
       'La prueba de repetición de Otacon no corresponde al aviso de la torre')
 check((shared/'vox.dat').stat().st_size==97445888,'VOX incompleto')
 import stream_psx
 informe_stream=stream_psx.leer(dest/'STREAM_PSX.json')
 stream_psx.verificar(dest,informe_stream)
 finales=game_over.verificar(dest)
 rows=json.loads((dest/'STREAM.json').read_text('utf8'))
 plan=json.loads((dest/'REVISION_STREAM.json').read_text('utf8'))
 actions=decisions(plan)
 counts={a:list(actions.values()).count(a) for a in sorted(set(actions.values()))}
 check(len(rows)==len(wanted) and {x[0] for x in rows}==wanted,'Lista STREAM incompleta')
 for sid,count,n,h in rows:
  check(count==sum(actions[i,sid] in INSTALL for i in (1,2)),'Falta DVD en STREAM '+sid)
  for dvd in (1,2):
   path=user/f'mods/Speech_PSX_ES/disc{dvd}/shared/audio/stream'/sid
   if actions[dvd,sid] not in INSTALL:
    check(not path.exists(),'Hay un mod sobre una pista conservada '+sid)
    continue
   check(discs.digest(path)==h,'DSP distinto '+sid)
   check(dsp.dsp_header(path.read_bytes(),path.stat().st_size)==(n,stream_hz[sid],0),'DSP incompleto')
 check((user/'demo_audio/DVD1/signatures.bin').read_bytes()[:8]==b'MGSDEM01','Firmas DEMO ausentes')
 demo_dvd2.verificar(user/'demo_audio')
 import auditoria_demo as cine
 verificacion_demo=cine.verificar_importacion(dest)
 check([p.name for p in dest.iterdir() if p.suffix.lower() in ('.cmd','.bat')]==['JUGAR.cmd'],
       'La carpeta de juego debe tener un único lanzador JUGAR.cmd')
 for item in ('Mando12/integrado.txt','Juego/MGS_Graficos.ini','Juego/MGS_Materiales.ini',
              'herramientas/OPCIONES_MANDO.cmd','herramientas/COMPROBAR_CAMARA.cmd','herramientas/ACTUALIZAR_DEMOS.cmd'):
  check((dest/item).is_file() and (dest/item).stat().st_size>0,'Falta un componente de RC5 '+item)
 check(discs.digest(dest/'JUGAR.cmd')=='d15dbf1e5a0233a714cba7902057a832aeaa2b34ea936bb345682cf61835b313','Lanzador de RC5 incorrecto')
 agacharse='7F3C7000' in motor['entradas']
 evasion='7F21600C' in motor['entradas']
 pendientes=resumen(dest,agacharse,evasion)
 ps.jwrite(dest/'INSTALACION_OK.json',dict(estado='COMPILADO_SIN_PRUEBA_EN_PARTIDA',edicion=13,build=10,graficos='luces-03.1',subtitulos_stream=informe_stream,reloj_demo_hz=300,pantalla_psx=pantalla,subtitulos_codec=rotulos,wolf_dvd1=True,recomp=VERSION,commit=COMMIT,game_over_por_dvd=finales,demo_automatica=verificacion_demo,pal_hz=60,labios=labios,entradas_comprobadas=len(motor['entradas']),retornos_comprobados=len(motor['retornos']),consulta_agacharse=agacharse,ajuste_evasion=evasion,llamadas_pendientes=pendientes,referencias_radio=len(programas),intervenciones_con_acceso_secundario=pendientes_rama,acceso_secundario_torre_confirmado=torres[0]["activacion_confirmada"],videos_psx=len(info['activos']),codec_base=987,wav_base=952,pausas_psx=2,discovery=bool(vr.get("instalada")),streams_revisados=len(plan),streams_instalados=sum(r[1] for r in rows),acciones=counts,exe=discs.digest(game/'mgs_snakes.exe')))
 (dest/'python.txt').write_text(sys.executable,encoding='utf8')
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))
