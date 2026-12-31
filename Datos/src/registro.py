"""Informe local opcional de una sesión. No altera el reloj ni las decisiones de los actores."""
from pathlib import Path
from datetime import datetime
import subprocess,os,json,re

radio=re.compile(r'\bRADIO_EVENT seq=(\d+) dvd=([12]) kind=([bco]) frequency=(\d+) packed=([0-9A-Fa-f]{8})\b')
voz=re.compile(r'\bPLAY id=([0-9A-Fa-f]{8}) CD([12]) duration_ms=(\d+) AX\b')
demo=re.compile(r'\bPLAY DVD([12]) id=([0-9A-Fa-f]{6}) PCM32K\b')
video=re.compile(r'\bCINE_PSX dvd=([12]) sector=([0-9a-fA-F]{8}) fin=([0-9a-fA-F]{8}) ms=\d+ origen=(PSX|GC)\b')
fallo=re.compile(r'\bERROR WAV id=([0-9A-Fa-f]{8}) CD([12])\b')
MODO={'b':'Se registró una opción de llamada manual','o':'Se ofreció un aviso','c':'Se solicitó una llamada entrante'}

inicio_vr=re.compile(r'\bVR id=0000055[Ff] original=00000558 duration_ms=(\d+)\b')
original=re.compile(r'\bORIGINAL id=([0-9A-Fa-f]{8})\b')
parada=re.compile(r'\bSTOP id=([0-9A-Fa-f]{8}) handle=[0-9A-Fa-f]{8} reason=(\w+) native=[0-9A-Fa-f]{8}\b(?: frames=(\d+) total=(\d+)\b)?')
razones={'eos':'el mezclador llegó al final','next_vox':'entró la pista siguiente',
         'native_cancel':'GameCube canceló la voz','native_release':'GameCube liberó la pista',
         'state_load':'se cargó un estado','native_stop_all':'GameCube detuvo todas las pistas',
         'disc_change':'se cambió de disco'}

seleccion=re.compile(r'\bGC_CODEC_SELECTED seq=(\d+) epoch=(\d+) dvd=([12]) actor=([A-Fa-f0-9]{8}) packed=([A-Fa-f0-9]{8})\b')
inicio=re.compile(r'\bGC_CODEC_MAIN seq=(\d+) epoch=(\d+) dvd=([12]) selection_seq=(\d+) actor=([A-Fa-f0-9]{8}) packed=([A-Fa-f0-9]{8}) block=([A-Fa-f0-9]{8})\b')
estado=re.compile(r'\bGC_STATE_VALUE seq=(\d+) epoch=(\d+) key=(118015DE|1406005D|1406008E) address=[A-Fa-f0-9]{8} value=(-?\d+)\b')
fin_estado=re.compile(r'\bGC_STATE_END seq=(\d+) epoch=(\d+)\b')
canal_psx=re.compile(r'\[\s*(?:\d+(?:\.\d+)?\s+)?psxes\s*\]')
cierre=re.compile(r'\bCLOSE DVD([12]) id=([A-Fa-f0-9]{6}) frames=(\d+)/(\d+) reason=([\w-]+)')
aviso_demo=re.compile(r'\b(NO NATIVE HANDLE|NO VALID WAV) ([A-Fa-f0-9]{6}); original')
cola=re.compile(r'\bQUEUE_FULL id=([0-9A-Fa-f]{8})\b')
cierres={'disc-change':'cambió el disco','init':'se reinició la escena','destroy':'terminó la escena',
         'native-handle-unavailable':'dejó de detectarse el canal de sonido','save-state-load':'se cargó un estado'}

def traducir(lineas,historia):
    peliculas={(p['dvd'],p['sector'],p['callback']):str(p['id']) for p in historia['enlaces_cine']}
    psx={}
    for e in historia.get('consultas',{}).get('referencias',historia.get('entrantes',[])):
        for tipo in e.get('modos',['c']):
            psx.setdefault((tipo,e['frecuencia'],e['packed']),set()).add(e['call'])
    nombres={14085:'Campbell',14015:'Meryl',14096:'Mei Ling',14112:'Otacon',14152:'Nastasha',14180:'Miller'}
    pistas={p['sector_gc']:p['ms'] for x in historia.get('radio_juego',{}).get('cambios',[]) for p in x.get('pistas',[])}
    for grupo in ('ascensor','pausas'):
        for p in historia.get(grupo,{}).get('pistas',[]):pistas[p['sector_gc']]=p['ms']
    temas={0x046ddd:'llegada al helipuerto',0x059a28:'epílogo',
           0x02c212:'guardado',0x0a6ee1:'consejo contra Mantis',
           0x103430:'ascensor',0x103d38:'escalera',0x1036f3:'sensores desactivados',
           0x103de0:'barreras láser',0x104428:'duelo con Ocelot',
           0x106080:'consulta desde la celda',0x6b76e:'aviso de la torre',
           0x99e3a:'visión nocturna',0xbf85c:'ayuda en el muelle',
           0x85eb0:'consulta de Miller sobre la misión y la llave',0x9aae0:'consulta de Miller sobre la celda',
           0xa9381:'búsqueda de la llave',0x299:'suelo electrificado'}
    por_bloque={}
    for e in historia.get('consultas',{}).get('referencias',[]):
        por_bloque.setdefault(e['packed'],set()).add((e['frecuencia'],e['call']))
    seleccionados={}
    torres={}
    ultima_fase=None
    for raw in lineas:
        if m:=re.search(r'REBUILD_PAL_13 v1\.2\.0 VOX=(\d+) DEMO=(\d+) RADIO=(\d+)',raw):
            yield f'Rebuild PAL 13 con Recomp 1.2.0 · VOX {m[1]}, DEMO {m[2]}, máscara de radio {m[3]}.'
        if 'ES-S21-PSX-AX mode=ORIGINAL' in raw:
            yield 'Sin mezcla PSX. Comprueba SpanishCodec_ES y reinicia el juego.'
        if 'ES-S21-PSX-AX mode=AX' in raw:
            yield 'Mezclador de voces PSX activo.'
        if 'Rebuild PAL: missing, empty or conflicting files in' in raw:
            yield 'Falta un archivo de códec o de historia, está vacío o lo sustituye otro mod.'
        if 'GC_PENDING_INVALIDATE' in raw or 'GC_STATE_INVALIDATE' in raw:
            seleccionados.clear()
            torres.clear()
            ultima_fase=None
        if 'key=118015DE' in raw and (dato:=estado.search(raw)):
            fase=int(dato[4])
            if fase!=ultima_fase and 159<=fase<=167:
                yield f'Primer duelo de Wolf · Fase PAL {fase} observada en el registro.'
            ultima_fase=fase
        if m:=seleccion.search(raw):
            seq,ep,dvd,actor,pk=m.groups()
            if len(seleccionados)>=32 and actor not in seleccionados:seleccionados.clear()
            seleccionados[actor]=(seq,ep,dvd,pk)
            continue
        if m:=inicio.search(raw):
            seq,ep,dvd,prev,actor,pk,offset=m.groups()
            ref=seleccionados.pop(actor,None)
            if ref!=(prev,ep,dvd,pk) or int(seq)<=int(prev) or (int(pk,16)&0xffffff)*16!=int(offset,16):
                yield f'DVD {dvd} · Inicio de códec sin selección confirmada en el registro.'
                continue
            destinos=por_bloque.get(int(pk,16),set())
            if len(destinos)!=1:
                yield f'DVD {dvd} · Se inició el guion PAL {pk}.'
                continue
            f,c=next(iter(destinos))
            tema=' ('+temas[c]+')' if c in temas else ''
            yield f'DVD {dvd} · El motor inició el guion de códec en {f//100}.{f%100:02d}{tema}. Referencia PSX {c:06X}.'
            if (f,c)==(14112,0x6b76e):
                torres.clear()
                torres[seq,ep]={}
            continue
        if torres and (m:=estado.search(raw)):
            seq,ep,key,v=m.groups()
            if (seq,ep) in torres:torres[seq,ep][key]=int(v)
            continue
        if torres and (m:=fin_estado.search(raw)):
            t=torres.pop(m.groups(),None)
            if t and t.get('1406008E') in (0,1) and t.get('1406005D') in (0,1):
                repetida='ya se dio la primera respuesta' if t['1406008E'] else 'primera respuesta pendiente'
                zona='activa' if t['1406005D'] else 'inactiva'
                fase=f"Fase PAL {t['118015DE']}. " if '118015DE' in t else ''
                yield f'Torre de Otacon · {fase}Marca del aviso {zona}, {repetida}.'
            continue
        if m:=radio.search(raw):
            _,dvd,tipo,frecuencia,codigo=m.groups()
            f=int(frecuencia)
            nota=' de '+nombres[f] if f in nombres else ''
            evento=f'DVD {dvd} · {MODO[tipo]} en la frecuencia{nota} {f//100}.{f%100:02d}.'
            candidatos=psx.get((tipo,f,int(codigo,16)),set())
            if len(candidatos)==1:
                c=next(iter(candidatos))
                tema=' ('+temas[c]+')' if c in temas else ''
                evento+=f' Guion de PSX{tema}, referencia {c:06X}.'
                if c==0x6b76e:
                    evento+=' El segundo acceso al diálogo de la torre sigue sin confirmarse.'
            elif 'consultas' in historia:
                evento+=f' Se conserva la referencia PAL {codigo}.'
            yield evento
        elif m:=inicio_vr.search(raw):
            yield f'CD 1 · Comenzó la variante de Discovery con entrenamiento VR. Duración prevista de {int(m[1])/1000:.2f} s.'
        elif (m:=original.search(raw)) and canal_psx.search(raw):
            yield f'Se conservó el audio de GameCube para la petición {m[1]}.'
        elif m:=voz.search(raw):
            identificador,cd,ms=m.groups()
            linea=f'CD {cd} · Comenzó la pista de voz {identificador} de PSX. Duración prevista de {int(ms)/1000:.2f} s.'
            objetivo=pistas.get(int(identificador,16))
            if objetivo is not None and abs(objetivo-int(ms))>1:
                linea+=f' Revisar duración. La instalación esperaba {objetivo} ms.'
            yield linea
        elif m:=parada.search(raw):
            ident,fin,hecho,total=m.groups()
            linea=f'Voz {ident}. {razones.get(fin,fin).capitalize()}.'
            if hecho is not None:
                hecho,total=int(hecho),int(total)
                if 0<=hecho<=total and total>0 and (fin!='eos' or hecho==total):
                    if hecho<total:
                        linea+=f' Quedaron {(total-hecho)/32:.1f} ms sin mezclar de un total de {total/32:.1f} ms.'
                else:linea+=' Contadores de audio incoherentes.'
            yield linea
        elif m:=demo.search(raw):
            yield f'DVD {m[1]} · Comenzó la mezcla externa de la DEMO {m[2]}.'
        elif m:=cierre.search(raw):
            dvd,codigo,hecho,total,fin=m.groups()
            hecho,total=int(hecho),int(total)
            detalle=cierres.get(fin,fin)
            if not (0<=hecho<=total and total>0):
                detalle+=' con contadores de audio incoherentes'
            elif hecho==total:detalle+=' tras mezclar la pista completa'
            else:detalle+=f'. Quedaron {(total-hecho)/32000:.3f} segundos sin mezclar'
            yield f'DVD {dvd} · Terminó la mezcla de la DEMO {codigo} porque {detalle}.'
        elif m:=aviso_demo.search(raw):
            causa='sin un WAV externo válido' if m[1]=='NO VALID WAV' else 'sin un canal de audio identificado'
            yield f'DEMO {m[2]} {causa}. Se conserva el audio del DVD.'
        elif m:=cola.search(raw):
            yield f'El mezclador no pudo preparar la voz {m[1]} porque había demasiadas solicitudes simultáneas.'
        elif m:=video.search(raw):
            dvd,s,cb,fuente=m.groups()
            k=peliculas.get((int(dvd),int(s,16),int(cb,16)),s)
            accion='El reproductor de PSX terminó sin error' if fuente=='PSX' else 'Falló la reproducción de PSX y se cedió el control a GameCube'
            yield f'DVD {dvd} · Vídeo {k}. {accion}.'
        elif m:=fallo.search(raw):
            yield f'CD {m[2]} · El motor no pudo cargar la voz {m[1]}.'
        elif 'GC_STATE_INVALIDATE' in raw and 'reason=load_state' in raw:
            yield 'Se cargó un estado de partida. La secuencia de eventos puede repetirse.'

def informe(base,carpeta,rc):
    historia=json.loads((base/'HISTORIA.json').read_bytes())
    def entradas():
        for path in sorted(carpeta.glob('mgs_snakes_*.log')):
            with path.open('r',encoding='utf8',errors='replace') as f:yield from f
    salida=carpeta/'PARTIDA.txt'
    with salida.open('x',encoding='utf-8-sig') as file:
        print('MGS · Registro local de la partida',file=file)
        print('Una opción manual o un aviso puede quedar sin contestar. Las voces se anotan al iniciarse.',file=file)
        print('Se muestran los eventos reconocidos en orden. Una pista iniciada no confirma que se oyera entera.',file=file)
        print('Un corte puede deberse a que hayas pasado un diálogo. Los tiempos se miden en el mezclador de sonido.',file=file)
        print('Se distinguen los avisos, la ejecución del guion, las voces y los cierres de las mezclas de DEMO.',file=file)
        if rc:print('El juego salió con código',rc,file=file)
        n=0
        for n,event in enumerate(traducir(entradas(),historia),1):print(f'{n:04d}  {event}',file=file)
        if not n:print('No se encontraron eventos reconocibles en el registro de esta sesión.',file=file)
    return salida

def localizar_cmd(env):
    # La copia de os.environ en Windows usa claves en mayúsculas y
    # pierde la búsqueda sin distinción de mayúsculas del entorno original.
    claves={k.upper():v for k,v in env.items()}
    for nombre in ('SYSTEMROOT','WINDIR','COMSPEC'):
        valor=claves.get(nombre,'').strip().strip('"')
        if not valor:continue
        ruta=Path(valor)
        if nombre!='COMSPEC':ruta=ruta/'System32'/'cmd.exe'
        if ruta.is_absolute() and ruta.name.lower()=='cmd.exe' and ruta.is_file():
            return ruta
    return None

def main(mixto=False):
    base=Path(__file__).resolve().parents[1]
    env=os.environ.copy()
    cmd=localizar_cmd(env)
    if cmd is None:
        print('No se encontró cmd.exe. Comprueba las variables SystemRoot, WINDIR y ComSpec de Windows.')
        return 1
    carpeta=base/'Registro'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    carpeta.mkdir(parents=True,exist_ok=False)
    env.pop('R2_LOG_STDERR',None)
    env['R2_LOG_DIR']=os.path.relpath(carpeta,base/'Juego')
    lanzador='JUGAR_MIXTO.cmd' if mixto else 'JUGAR.cmd'
    rc=subprocess.call([str(cmd),'/d','/c',lanzador,'registro'],cwd=base,env=env)
    print('Informe local guardado en',informe(base,carpeta,rc))
    return rc

if __name__=='__main__':
    import sys
    raise SystemExit(main(sys.argv[1:]==['--mixto']))
