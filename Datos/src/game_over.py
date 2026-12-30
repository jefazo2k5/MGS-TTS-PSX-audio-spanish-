"""Game Over PAL. Cada evento conserva su número de STREAM y su reloj estéreo."""
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import math
import os
import struct
import subprocess
import sys
import tempfile

import dsp
from discs import check
from PSX import extractor as ps

HZ = 32000
MOD = 'GameOver_PSX_ES'
RUTA = 'shared/audio/stream/'
NUMEROS = tuple(f'{i:04d}' for i in [*range(201,219),364])
IDS = frozenset(i+c for i in NUMEROS for c in 'lr')
LIBRES = {i+c for i in ('0200',) for c in 'lr'}
PRED = (0,0,1920,0,3680,-1664,3136,-1760,3904,-1920,2048,0,3072,-1024,1024,0)


def cargar():
    filas = json.loads(Path(__file__).with_name('game_over.json').read_text('utf8'))
    check(tuple(r['stream'] for r in filas) == NUMEROS, 'Catálogo de Game Over incompleto')
    for r, a, b in zip(filas, [*range(1062,1074),*range(1084,1090),1082],
                       [*range(694,706),*range(720,726),718], strict=True):
        check((r['cd1'],r['cd2']) == (a,b) and r['muestras_gc'] > r['muestras'] > 0,
              'Correspondencia de Game Over inválida')
        check(set(r['huellas_gc']) == set('lr'), 'Falta un canal de Game Over')
    return filas


def extraer(r, ds, decoder=None):
    ref = []
    for cd in (1,2):
        a,h,_ = ps.ps_packets(ds[cd], r[f'sector_cd{cd}']*2048)
        check(ps.H(a) == r['adpcm_sha256'] and h[6] == 12 and h[8] == 2,
              f"Game Over {r['stream']} de PSX distinto en CD {cd}")
        ref.append((a,h))
    check(ref[0][0] == ref[1][0], 'Tomas distintas en los dos CD')
    if decoder is None:
        return
    pcm,hz,ch = decoder.pcm(*ref[0])
    check((hz,ch,len(pcm)) == (HZ,2,4*r['muestras']) and ps.H(pcm)==r['pcm_sha256'],
          'Decodificación estéreo incorrecta en '+r['stream'])
    return array('h',pcm)


def decidir(filas, archivos, dvd):
    """Un solo canal ausente o personalizado conserva la pareja entera del disco."""
    plan = []
    for r in filas:
        sid = r['stream']
        par = {c:archivos.get(RUTA+sid+c) for c in 'lr'}
        firmas = {c:ps.H(b) if b else None for c,b in par.items()}
        if not all(par.values()):
            accion = 'FALTA_CANAL'
        elif firmas != r['huellas_gc']:
            accion = 'CONSERVAR_OTRA_EDICION'
        else:
            for blob in par.values():
                dsp.inspect_native(blob)
                check(dsp.dsp_header(blob,len(blob)) == (r['muestras_gc'],HZ,0),
                      'Cabecera distinta en '+sid)
            accion = 'INSTALAR'
        plan.append(dict(dvd=dvd, stream=sid, accion=accion, originales=firmas,
                         cd1=r['cd1'], cd2=r['cd2'], muestras_gc=r['muestras_gc']))
    return plan


def preparar_onda(r, voz, archivos):
    """El barrido inicial se apaga antes del primer ataque musical de GC."""
    n = r['muestras_gc']
    pos = r['inicio_psx_f']
    ataque = r['ataque_psx_f']
    ultimo = r['ultimo_psx_f']
    check(sys.byteorder=='little' and voz.itemsize==2 and len(voz)==r['muestras']*2,
          'Se requiere PCM estéreo de 16 bits en Windows x64')
    check(0<=ataque<ultimo<len(voz)//2 and not any(voz[:2*ataque])
          and not any(voz[2*(ultimo+1):]) and pos>=0 and pos+ultimo+1<=n-640,
          'La toma perdería audio en '+r['stream'])
    fin = pos+ataque+2200
    inicio = fin-5500
    check(0 < inicio < fin <= 49600, 'Límite del efecto de entrada incompatible')
    env = [math.cos((i/(fin-inicio-1))*math.pi*.5)**2 for i in range(fin-inicio)]
    for lado,c in enumerate('lr'):
        blob = archivos[RUTA+r['stream']+c]
        fx = array('h',dsp.dsp_pcm16le(blob,n))
        y = array('h',[0])*n
        y[pos:pos+ultimo+1] = voz[lado:2*(ultimo+1):2]
        # Margen solo en el barrido. El PCM de PSX conserva su nivel.
        y[:inicio] = array('h',(round(v*0.84) for v in fx[:inicio]))
        for j,g in enumerate(env,inicio):
            v = y[j]+round(.84*g*fx[j])
            check(-32768<=v<=32767, 'Pico fuera de rango al unir el efecto de entrada')
            y[j] = v
        check(len(y)==n and not any(y[-640:]), 'Final de Game Over incorrecto')
        yield c,y.tobytes()


def codificar(raw, encoder):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'in.raw').write_bytes(raw)
        subprocess.run([str(Path(encoder).resolve()),'in.raw','out.raw'],cwd=d,check=True)
        body=(d/'out.raw').read_bytes()
    n=len(raw)//2
    k=dsp.nibs(n)
    hdr=bytearray(96)
    struct.pack_into('>IIIHHIII16h',hdr,0,n,k,HZ,0,0,2,k-1,2,*PRED)
    hdr[63]=body[0]
    b=bytes(hdr)+body
    dsp.inspect_native(b)
    check(dsp.dsp_header(b,len(b))==(n,HZ,0),'Error de tamaño en Game Over')
    return b


def destino(dest,dvd):
    return dest/'Juego'/'user'/'mods'/MOD/f'disc{dvd}'/RUTA


def instalar(ds, decoder, encoder, dest, tablas):
    filas=cargar()
    check(len(tablas)==2 and not (dest/'GAME_OVER.json').exists(), 'Destino de Game Over ocupado')
    check(not (dest/'Juego'/'user'/'mods'/MOD).exists(), 'Ya existe el mod de Game Over')
    plan=[x for dvd,t in enumerate(tablas,1) for x in decidir(filas,t,dvd)]
    def montar(r):
        sid=r['stream']
        pendientes=[x for x in plan if x['stream']==sid and x['accion']=='INSTALAR']
        if not pendientes:
            return
        t=tablas[pendientes[0]['dvd']-1]
        voz=extraer(r,ds,decoder)
        pareja={c:codificar(pcm,encoder) for c,pcm in preparar_onda(r,voz,t)}
        check(set(pareja)==set('lr') and all(len(pareja[c])==len(t[RUTA+sid+c]) for c in 'lr'),
              'La pareja no mantiene el tamaño original '+sid)
        for x in pendientes:
            base=destino(dest,x['dvd'])
            for c,b in pareja.items():
                ps.emit(base/(sid+c),b)
            x.update(instalados={c:ps.H(b) for c,b in pareja.items()},
                     inicio_psx_f=r['inicio_psx_f'], fin_efecto_f=r['inicio_psx_f']+r['ataque_psx_f']+2200,
                     ultimo_audio_psx_f=r['inicio_psx_f']+r['ultimo_psx_f'])
    with ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 1)) as workers:
        list(workers.map(montar,filas))
    ps.jwrite(dest/'GAME_OVER.json',dict(hz=HZ,mod=MOD,conservada='0200',ganancia_fx=0.84,pares=plan))
    cuenta=verificar(dest)
    print(f"Game Over · DVD 1 {cuenta[0]}/19 · DVD 2 {cuenta[1]}/19. Detalle en GAME_OVER.json",flush=True)
    return cuenta


def verificar(dest):
    plan=json.loads((dest/'GAME_OVER.json').read_text('utf8'))['pares']
    catalogo={r['stream']:r for r in cargar()}
    check(len(plan)==38 and {(r['dvd'],r['stream']) for r in plan}==
          {(d,s) for d in (1,2) for s in NUMEROS},'Plan de Game Over incompleto')
    cuenta=[0,0]
    for x in plan:
        sid=x['stream']
        r=catalogo[sid]
        activo=x['accion']=='INSTALAR'
        check(activo==(x['originales']==r['huellas_gc']) and x['accion'] in
              ('INSTALAR','CONSERVAR_OTRA_EDICION','FALTA_CANAL'),'Selección Game Over incorrecta')
        for c in 'lr':
            f=destino(dest,x['dvd'])/(sid+c)
            check(f.exists()==activo,'Falta un canal o se ha sustituido una variante ajena')
            if activo:
                b=f.read_bytes()
                check(ps.H(b)==x['instalados'][c] and dsp.dsp_header(b,len(b))==(r['muestras_gc'],HZ,0),
                      'Game Over alterado '+sid+c)
                dsp.inspect_native(b)
        cuenta[x['dvd']-1]+=int(activo)
    for dvd in (1,2):
        check(all(not (destino(dest,dvd)/n).exists() for n in LIBRES),'Game Over instrumental alterado')
    return cuenta
