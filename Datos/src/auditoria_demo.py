"""Comprobaciones independientes del motor y registro de lo que se activa en el juego."""
from pathlib import Path
import os,json,wave,csv,shutil
import demo,discs
from discs import check,digest

def publicar(path,plan):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    os.replace(tmp,path)

def validar_pcm(path,hz,n):
    with wave.open(str(path),'rb') as f:
        check(f.getparams()[:4]==(2,2,hz,n) and f.getcomptype()=='NONE','Formato o duración incorrecta en '+path.name)
        f.setpos(n-1)
        check(len(f.readframes(1))==4,'WAV truncado '+path.name)

def crear_visor(recetas,local,plan):
    from visor_local import crear
    crear(recetas,local,plan)

ACTIVAS={'automatica','personal'}

def leer_plan(dest):
    plan=demo.readj(dest/'DEMO_AUTOMATICAS.json')
    check(plan['version']==13 and plan['completo'] is True and plan['modo'] in ('ajuste','1x'),'Montaje DEMO incompleto')
    lista=plan['escenas']
    ids={n:{s['id'] for s in lista if s['dvd']==n} for n in (1,2)}
    check(len(lista)==179 and ids[1]=={x['id'] for x in demo.CAT['rows']} and len(ids[2])==81,'Faltan escenas de DVD1 o DVD2')
    for s in lista:
        check(s['accion'] in ACTIVAS|{'nativa','inyectada','excluida'} and 0<=s['sustituidas']<=s['lineas'],'Registro DEMO incorrecto')
        f=(dest/s['archivo']).resolve(strict=True)
        check(f.is_relative_to(dest.resolve()) and f.is_file(),'La mezcla debe estar en la instalación')
    return plan

def preparar_importacion(dest):
    import demo_dvd2
    plan=leer_plan(dest)
    base=dest/'Juego/user/demo_audio'
    f1=demo.readj(base/'DVD1/firmas.json')
    f2=demo_dvd2.verificar(base)
    vetadas=set(f1['vox_collision_excluded'])
    for grupo in f1['ambiguous_demo']:vetadas.update(grupo)
    dur={r['id']:round(r['duration']*32000) for r in demo.CAT['rows']}
    dur.update({k:v['frames'] for k,v in f1.get('modified_demo',{}).items()})
    visor=dest/'Escuchar.html'
    check(visor.is_file(),'Falta el visor de las mezclas')
    cambios=[]
    for s in plan['escenas']:
        k,d=s['id'],s['dvd']
        if s['accion'] not in ACTIVAS:continue
        if (d==1 and k in vetadas) or (d==2 and k not in f2):
            check(s['accion']!='personal',f'DVD{d} · {k}. La firma es ambigua y no permite activar tu mezcla personal.')
            cambios.append(s)
            continue
        n=dur[k] if d==1 else f2[k]['frames']
        check(s['frames_32000']==n,f'DVD{d} · {k}. La duración del catálogo difiere del audio.')
        if d==2:check(f2[k]['sha256']==s['sha_ogg'],'Cambió la pista de DVD2 '+k)
        if s['accion']=='automatica':
            validar_pcm(dest/s['archivo'],44100,s['n'])
        check(digest(dest/s['archivo'])==s['huella'],'Mezcla modificada durante la instalación '+k)
    if cambios:
        html=visor.read_text('utf8')
        for s in cambios:
            original=s['archivo']
            archivo=dest/'Revision_DEMO/Excluidas'/f"DVD{s['dvd']}"/Path(original).name
            archivo.parent.mkdir(parents=True,exist_ok=True)
            (dest/original).rename(archivo)
            s.update(accion='excluida',sustituidas=0,archivo=archivo.relative_to(dest).as_posix(),origen='Firma ambigua. El juego conserva el DVD.')
            html=html.replace(original,s['archivo'])
            print('Solo para escucha. Firma no exclusiva',original)
        visor.write_text(html,encoding='utf8')
    plan['firmas']={f'DVD{d}':digest(base/f'DVD{d}/signatures.bin') for d in (1,2)}
    publicar(dest/'DEMO_AUTOMATICAS.json',plan)

def verificar_importacion(dest,registrar=False):
    plan=leer_plan(dest)
    base=dest/'Juego/user/demo_audio'
    resultado={'modo':plan['modo']}
    for d in (1,2):
        dvd=f'DVD{d}'
        check(digest(base/dvd/'signatures.bin')==plan['firmas'][dvd],'Firmas alteradas en '+dvd)
        escena=[s for s in plan['escenas'] if s['dvd']==d]
        mezclas=[s for s in escena if s['accion'] in ACTIVAS]
        auto=[s for s in mezclas if s['accion']=='automatica']
        wavs=base/dvd/'WAV'
        check({p.name for p in wavs.glob('*.wav')}=={'demo_'+s['id']+'.wav' for s in mezclas},'Inventario de WAV activados incorrecto en '+dvd)
        for s in mezclas:
            wav=wavs/('demo_'+s['id']+'.wav')
            validar_pcm(wav,32000,s['frames_32000'])
            huella=digest(wav)
            if registrar:s['sha256_juego']=huella
            check(s.get('sha256_juego')==huella,'Cambió el WAV del juego '+wav.name)
        resultado[dvd]=dict(total=len(escena),activas=len(mezclas),automaticas=len(auto),
            revisar_nivel=sum(len(s.get('separacion',{}).get('revisar_bajo',[])) for s in auto),personales=len(mezclas)-len(auto),
            inyectadas=sum(s['accion']=='inyectada' for s in escena),nativas=sum(s['accion']=='nativa' for s in escena),
            excluidas=sum(s['accion']=='excluida' for s in escena),lineas=sum(s['lineas'] for s in escena),
            parciales=sum(s['sustituidas']<s['lineas'] for s in auto),sustituidas=sum(s['sustituidas'] for s in auto))
    if registrar:
        plan['resumen']=resultado
        historial=dest/'Revision_DEMO/Resumen.csv'
        with historial.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames='dvd id accion origen lineas sustituidas archivo n frames_32000 sha_ogg huella receta_base sha256_juego'.split(),delimiter=';',extrasaction='ignore')
            w.writeheader();w.writerows(plan['escenas'])
        with (historial.parent/'Separacion.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f,delimiter=';')
            w.writerow(['dvd','id','motor','fuente','proceso','directo_medio','apoyo_medio','apoyo_fuerte_s','ganancia_minima','muestras_limitadas','bloques_bajo_55dBFS'])
            for s in plan['escenas']:
                r=s.get('separacion')
                if not r:continue
                for fuente,metodo in r['fuentes'].items():
                    inf=r['apoyos'].get(fuente,{})
                    w.writerow([s['dvd'],s['id'],plan['motor'],fuente,metodo,inf.get('directo_medio',''),inf.get('apoyo_medio',''),inf.get('apoyo_fuerte_s',''),r['proteccion'],r.get('limitador_muestras',''),len(r['revisar_bajo'])])
        publicar(dest/'DEMO_AUTOMATICAS.json',plan)
    check(resultado==plan['resumen'],'Cambió el inventario de las DEMO')
    return resultado
