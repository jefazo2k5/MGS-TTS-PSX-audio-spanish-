"""Añade un motor alternativo a una instalación PAL sin tocar su ejecución normal."""
import json, os, re, shutil, sys, tempfile
from pathlib import Path
import discs, port_s25
from discs import check
from motor_pal import comprobar
from jugabilidad import verificar

NOMBRES=('Mando12','JUGAR_MIXTO.cmd','OPCIONES_MANDO.cmd')
MARCAS=['ascensor','campbell','mei','miller','miller_extra','nastasha','otacon','pausas']
CABECERAS=('alerta_psx','fisica_psx','cuervos_resource','final_voz','peliculas_psx')
def leer(p):
 return json.loads(p.read_text(encoding='utf-8-sig'))

def validar(base):
 meta=leer(base/'INSTALACION_OK.json')
 check(meta.get('edicion') in (9,10,11) and meta.get('pal_hz')==50,
       'Selecciona JUGAR.cmd de la versión PAL 9, 10 u 11. La 12 ya incorpora el mando mixto.')
 check((base/'JUGAR.cmd').is_file() and (base/'Juego/user/settings.ini').is_file(),'Falta el lanzador o el archivo de preferencias.')
 check(all(not os.path.lexists(base/p) for p in NOMBRES),'Ya hay un mando mixto. Usa JUGAR_MIXTO.cmd o revisa los tres archivos de la actualización.')
 check(discs.digest(base/'Juego/mgs_snakes.exe')==meta['exe'],'El ejecutable de esta instalación es distinto del registrado.')
 return meta

def preparar(base,work,dvd):
 meta=validar(base)
 discs.gc(dvd,0)
 destino=work/'src/source'
 original=base/'herramientas/source'
 check(destino.is_dir() and original.is_dir(),'Faltan las cabeceras de la instalación anterior.')
 nombres=[n+'.generated' for n in MARCAS]+[n+'.generated.h' for n in CABECERAS]
 if meta.get('discovery'):nombres.append('discovery.generated')
 for nombre in nombres:
  p=original/nombre
  check(p.is_file() and 0<p.stat().st_size<4*1024*1024,'Falta la fuente generada de tu instalación. '+nombre)
  check(not (destino/nombre).exists(),'No se reutiliza una carpeta de compilación anterior.')
 for nombre in nombres:shutil.copyfile(original/nombre,destino/nombre)
 check(all((destino/n).is_file() for n in port_s25.HEADERS),'Faltan cabeceras de la recompilación.')
 check((destino/'discovery.generated').exists()==bool(meta.get('discovery')),'La opción VR no coincide.')
 print('Fuentes de la edición',meta['edicion'],'preparadas. Se conserva la configuración original de campaña y VR.')

def revisar_motor(work):
 build=work/'build'
 for n in ('mgs_snakes.exe','SDL3.dll'):
  with (build/n).open('rb') as f:check(f.read(2)==b'MZ','Binario no válido. '+n)
 carpeta=build/'gen/GGSPA4'
 motor=comprobar(carpeta)
 motor['adaptaciones']=verificar(carpeta)
 check({'7F3C7000','7F3CAED8','7F3C4634'}<=set(motor['entradas']),'Faltan las funciones PAL de Snake.')
 return motor

def publicar(base,work,kit):
 meta=validar(base)
 motor=revisar_motor(work)
 build=work/'build'
 with tempfile.TemporaryDirectory(dir=base,prefix='mando-preparacion-') as tmp:
  tmp=Path(tmp);salida=tmp/'Mando12';app=salida/'motor'
  app.mkdir(parents=True)
  for p in [build/'mgs_snakes.exe',*build.glob('*.dll')]:
   shutil.copyfile(p,app/p.name)
   check(discs.digest(app/p.name)==discs.digest(p),'Error al copiar '+p.name)
  for nombre in NOMBRES[1:]:shutil.copyfile(kit/nombre,tmp/nombre)
  shutil.copyfile(kit/'MANDO_MIXTO.md',salida/'MANDO_MIXTO.md')
  resumen=dict(base=meta['edicion'],exe=discs.digest(app/'mgs_snakes.exe'),motor=motor)
  (salida/'COMPROBACION.json').write_text(json.dumps(resumen,ensure_ascii=False,indent=2),encoding='utf8')
  validar(base)
  hechos=[]
  try:
   for n in NOMBRES:
    check(not os.path.lexists(base/n),'Ya existe '+n)
    (tmp/n).rename(base/n)
    hechos.append(n)
  except BaseException:
   for n in reversed(hechos):
    (base/n).rename(tmp/n)
   raise

if __name__=='__main__':
 try:
  _,modo,base,work,ruta=sys.argv
  check(modo in ('preparar','publicar'),'Operación desconocida')
  (preparar if modo=='preparar' else publicar)(Path(base).resolve(),Path(work).resolve(),Path(ruta).resolve())
 except Exception as e:
  print('ERROR ·',e,file=sys.stderr);sys.exit(1)
