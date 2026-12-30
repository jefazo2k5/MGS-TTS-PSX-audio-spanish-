"""Monta las voces de los dos CD en los dos DVD del usuario. Solo lee las imágenes."""
from __future__ import annotations
import csv, json, os, shutil, sys, tempfile, time, wave
from functools import lru_cache
from pathlib import Path
import numpy as np
import dialogos, demo, demo_dvd2, discs, mgs_datos as datos, mgs_pcm as pcm, mgs_uno as uno
from PSX import extractor as ps
from discs import check,digest
from auditoria_demo import publicar, validar_pcm
from informes_locales import guardar_registro

# El modelo y su caché no cambian. Las mezclas finales sí deben regenerarse.
MOTOR = dialogos.VERSION + '-Colas1'

def cd_es(imagen,cd):
    with ps.PSImage(discs.pista(imagen)) as iso:
        voz=iso.file('VOX.DAT')
        check(ps.H(voz)==ps.R['discs'][str(cd)]['sha256'],f'CD {cd} de PSX incorrecto. Revisa el orden y la edición española.')
        cine=iso.file('DEMO.DAT')
        check(ps.H(cine)==(datos.CD1 if cd==1 else datos.CD2),f'El archivo DEMO.DAT del CD {cd} no coincide con la edición española.')
    return cine,voz

from mascaras_locales import pistas

def cotejar(recetas,uno_activo):
    with (recetas/'inventario.json').open(encoding='utf8') as f:indice=json.load(f)
    for nombre,h in indice.items():
        path=recetas/nombre
        check(path.is_file() and digest(path)==h,'Receta incompleta o alterada. Extrae de nuevo el paquete. '+nombre)
    refs=demo.readj(recetas/'originales.json')
    check(len(refs)==179 and len({r['original']for r in refs.values()})==151,'Falta el índice de los dos DVD')
    for clave in refs:
        d,i=clave.split('_')
        check(f'Edicion/{d}/{i}/Receta.json' in indice and f'Edicion_1x/{d}/{i}/Receta_1x.json' in indice,
              'Falta una receta local en '+clave)
    for modelo in dialogos.MODELOS.values():
        nombre = 'Modelo/' + modelo['nombre']
        check(indice.get(nombre)==modelo['sha256'], 'Falta un modelo verificado de UVR.')
    return refs

def cache_previa(modo,huella):
    previo=os.getenv('RB_PREVIOUS')
    if not previo:return {}
    carpeta=Path(previo)
    archivo=carpeta/'DEMO_AUTOMATICAS.json'
    if not archivo.is_file():return {}
    try:
        datos=demo.readj(archivo)
        if (datos.get('modo'),datos.get('motor'),datos.get('inventario'))!=(modo,MOTOR,huella):return {}
        return {(s['dvd'],s['id']):s for s in datos['escenas'] if s.get('accion')=='automatica' and s.get('separacion')}
    except (ValueError,TypeError,KeyError,OSError):
        print('No se puede aprovechar la caché. Se calculará de nuevo.')
        return {}

def sesiones(recetas,refs):
    from collections import defaultdict
    fuentes=defaultdict(list)
    for k in refs:
        d,i=k.split('_')
        f=demo.readj(recetas/'Edicion'/d/i/'Receta.json')
        for b in f['bloques']:
            if b['accion']=='ES':fuentes[b['fuente']].append(b['receta']['psx_f'])
    return fuentes

def render(ficha,extra,toma,don,raiz,salida,modelo,registro):
    gc=datos.ogg(toma.ogg,toma.muestras)
    check(len(gc)==ficha['n'],f"Longitud de audio inesperada en {ficha['gc_key']}. FFmpeg devolvió {len(gc)} muestras de {ficha['n']}.")
    clave = ficha['gc_key']
    if dialogos.es_briefing(clave):
        fondo=np.zeros_like(gc)
        registro['base']='Briefing de voz aislada'
    else:
        bloques=[(round(b['inicio']*44100),round(b['fin']*44100)) for b in ficha['bloques']]
        registro['separacion_gc']={}
        fondo=modelo.procesar(clave,gc,bloques,True,registro['separacion_gc'])
        registro['base']=dialogos.MODELOS[dialogos.GC]['nombre']
    registro['fuentes']={b['fuente']:(dialogos.MODELOS[dialogos.PSX]['nombre']+' · Vocals' if datos.separar_fuente(b['fuente']) else 'VOX sin filtro') for b in ficha['bloques'] if b['accion']=='ES'}
    if extra:return uno.reconstruir(ficha,extra,gc,fondo,don,salida,registro=registro)
    return pcm.reconstruir(ficha,gc,fondo,don,salida,registro=registro)

def ndobladas(f,extra):
    if not extra:return f['sustituidas']
    return len({i for b in extra['bloques'] if b['estado']=='INSERTADA' for i in range(b['de'],b['a']+1)})

def montar(paths,demos,local,recetas,modo=None):
    inicio=time.monotonic()
    modo=modo or ('1x' if os.environ.get('MGS_DEMO_1X')=='1' else 'ajuste')
    check(modo in ('ajuste','1x') and len(paths)==len(set(paths))==4,'Comprueba los cuatro discos y el modo de DEMO.')
    check(demos.resolve()==(local/'DEMOS').resolve(),'Carpeta de salida incorrecta')
    manifiesto=local/'DEMO_AUTOMATICAS.json'
    check(not manifiesto.exists(),'Esta instalación ya tiene un registro DEMO. Usa una carpeta nueva.')
    refs=cotejar(recetas,modo=='1x')
    meta=demo.readj(recetas/'psx.json')
    archivos={}
    for cd,path in enumerate(paths[:2],1):
        archivos['cd'+str(cd)],archivos['vox'+str(cd)]=cd_es(path,cd)
        print(f'DEMO y VOX comprobados en CD {cd}.',flush=True)
    indice=digest(recetas/'inventario.json')
    previa=cache_previa(modo,indice)
    modelo=dialogos.Separador(recetas)
    fragmentos=sesiones(recetas,refs)
    apoyos={}
    @lru_cache(maxsize=2)
    def don(k):
        x=datos.para_uvr(k,archivos,meta)
        if not datos.separar_fuente(k):return x
        check(fragmentos[k],'No hay cortes para '+k)
        print('  Procesando voz castellana',k,flush=True)
        apoyos[k]={}
        return modelo.procesar(k,x,fragmentos[k],False,apoyos[k])
    personales=demo_dvd2.archivar(demos)
    for d in (1,2):
        check(all(f'DVD{d}_{i}' in refs for i in personales[d]),f'Hay una DEMO personal desconocida en DVD{d}.')
    suma=sum(r['muestras']*4 for r in refs.values())
    check(shutil.disk_usage(local).free>suma+150*1024**2,'Falta espacio para el montaje. Reserva al menos 4 GB libres adicionales.')
    plan={'version':13,'motor':MOTOR,'inventario':indice,'modelo':dialogos.HUELLA,'modo':modo,'completo':False,'escenas':[]}
    publicar(manifiesto,plan)
    cache={}
    for dvd,iso in enumerate(paths[2:],1):
        disco=f'DVD{dvd}';directorio=demos/disco
        directorio.mkdir(parents=True,exist_ok=True)
        esp={x[5:]for x in refs if x.startswith(disco+'_')}
        check(len(esp)==(98 if dvd==1 else 81),'Índice de escenas inesperado')
        for ident,toma in pistas(iso,dvd,esp):
            k=disco+'_'+ident
            f=demo.readj(recetas/'Edicion'/disco/ident/'Receta.json')
            extra=demo.readj(recetas/'Edicion_1x'/disco/ident/'Receta_1x.json') if modo=='1x' else None
            ref=refs[k]
            check((f['id'],f['dvd'],f['n'],f['gc_key'],f['sha256_ogg_gc'])==(ident,dvd,ref['muestras'],ref['original'],ref['sha']),'Datos de otra escena '+k)
            digest_ogg=datos.sha(toma.ogg)
            frames=round(toma.muestras/44100*32000)
            nombre='demo_'+ident
            info=dict(id=ident,dvd=dvd,sha_ogg=digest_ogg,frames_32000=frames,n=toma.muestras,
                      lineas=f['lineas'],sustituidas=0,accion='nativa',archivo='',huella='',origen='DVD')
            if ident in personales[dvd]:
                p=personales[dvd][ident]
                info.update(accion='personal',archivo=p.relative_to(local).as_posix(),huella=digest(p),origen='Carpeta DEMOS')
            elif digest_ogg!=ref['sha'] or f['modo']=='original':
                # Se respeta cualquier mezcla inyectada. La versión personal se reproduce directamente.
                p=local/'Revision_DEMO'/'Originales'/disco/(nombre+'.ogg')
                ps.emit(p,toma.ogg)
                info.update(accion='inyectada' if digest_ogg!=ref['sha'] else 'nativa',archivo=p.relative_to(local).as_posix(),huella=digest_ogg)
            else:
                check(toma.muestras==ref['muestras'],'La duración de origen ha cambiado en '+k)
                esperada=(extra or f)['sha256_wav']
                destino=directorio/(nombre+'.wav')
                check(not destino.exists(),'Ya existe la mezcla '+k)
                origen='PSX'
                with tempfile.TemporaryDirectory(dir=directorio) as tmp:
                    temporal=Path(tmp)/destino.name
                    encontrado=cache.get((digest_ogg,esperada))
                    if encontrado:origen='Compartida'
                    elif (dvd,ident) in previa:
                        v=previa[dvd,ident]
                        path=Path(os.environ['RB_PREVIOUS'])/'DEMOS'/disco/(nombre+'.wav')
                        if path.is_file() and v.get('sha_ogg')==digest_ogg and v.get('huella')==digest(path):
                            encontrado=path,v['huella'],v['separacion']
                            origen='Reanudada'
                    reg={}
                    if encontrado:
                        path,huella,reg=encontrado
                        shutil.copyfile(path,temporal)
                    else:
                        print('Separando',k,'·',round(toma.muestras/44100,1),'s',flush=True)
                        huella=render(f,extra,toma,don,recetas,temporal,modelo,reg)
                        reg['apoyos']={n:apoyos[n] for n in reg['fuentes'] if n in apoyos}
                    validar_pcm(temporal,44100,f['n'])
                    check(digest(temporal)==huella,'Error al guardar la mezcla '+k)
                    os.replace(temporal,destino)
                info.update(accion='automatica',sustituidas=ndobladas(f,extra),archivo=destino.relative_to(local).as_posix(),
                            huella=huella,receta_base=esperada,origen=origen,separacion=reg)
                cache[(digest_ogg,esperada)]=(destino,huella,reg)
            plan['escenas'].append(info)
            publicar(manifiesto,plan)
            print(f"DEMO {len(plan['escenas']):3}/179  {disco}  {ident}  {info['accion']}  {info['sustituidas']}/{f['lineas']}  {info['origen']}",flush=True)
    don.cache_clear()
    archivos.clear()
    check(len(plan['escenas'])==179,'Inventario DEMO incompleto')
    guardar_registro(recetas,local,plan)
    plan['completo']=True
    publicar(manifiesto,plan)
    print(f"DEMO terminadas en {time.monotonic()-inicio:.1f} segundos. Se instalarán después de validar las firmas de cada DVD.",flush=True)
    return plan

if __name__=='__main__':
    check(len(sys.argv)==8,'Uso interno. Abre INSTALAR.cmd en el paquete.')
    args=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    montar(args[:4],*args[4:])
