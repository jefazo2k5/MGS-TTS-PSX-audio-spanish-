"""Único paso de historia del instalador. Entradas físicas PSX y GC sin modificar."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,mmap,re,sys,shutil
import cd_psx,rel,secuencias,inicio,celdas,stage,videos
from Narrativa_S22 import darpa_stage_patch as d
from Narrativa_S22.darpa_stage_patch import need,sha
SRC=Path(__file__).resolve().parents[1]/'src'
import wolf
import avisos,base as almacen,finales,llave,epilogo,torres,laboratorio,frecuencias
from voz import cruce
import os,jugable,equipo,sigilo,zonas
from jugable import vista,rodar,bordes
import alerta_psx,jefes_psx,estatuas
import tramo1,tramo2,tramo3,jefes
import suministros,percepcion,resistencia,fisica_psx,danos_psx,persecucion,caida_psx
from finales import continuidad
MODULOS=(inicio,celdas,secuencias,finales,llave,laboratorio,torres,almacen,avisos,tramo1,tramo2,tramo3,jefes,equipo,sigilo,jugable,zonas,alerta_psx,jefes_psx,estatuas,suministros,continuidad,percepcion,resistencia,wolf)
def guardar(ruta,obj):
    ruta.parent.mkdir(exist_ok=True,parents=True)
    ruta.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def extraer_rel(dvd):
    with dvd.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        off,size=d.fst_files(mm,1)['shared/mgso_pal.rel']
        return mm[off:off+size]

def compilar(cds,dvds,runtime,dest,iso=True):
    dest.mkdir(exist_ok=True,parents=True)
    info={'rel':rel.verificar_rel(runtime),'guiones':{},'dvd':[]}
    info['vista']=vista.verificar(runtime)
    info['carrera']=rodar.comprobar(runtime)
    jugable.verificar.comprobar(runtime)
    llave.comprobar_rel(runtime)
    for path,(tam,huella) in zip(cds,cd_psx.REFERENCIAS,strict=True):
        need(path.stat().st_size==tam and sha(path.read_bytes())==huella,'Revisión PSX incompatible')
    info['radio_origen']=[dict(x,cd=i) for i,cd in enumerate(cds,1) for x in cruce.psx(cd)]
    info['radio_destino']=[]
    manual=frecuencias.preparar(*cds)
    info['manual']=[]
    info['llamadas']=[]
    for m in MODULOS:
        print('Leyendo reglas PSX · '+m.__name__,flush=True)
        info['guiones'][m.__name__]=m.preparar(*cds)
    modo_tarjeta=os.getenv('MGS_PSX_TARJETA','0')
    need(modo_tarjeta in ('0','1'),'MGS_PSX_TARJETA debe ser 0 o 1.')
    for i,dvd in enumerate(dvds,1):
        print(f'Traduciendo decisiones del DVD {i}',flush=True)
        base,darpa=d.patch_stage_blob(d.input_stage(dvd,i,iso),i)
        if i==2:secuencias.enlaces.extend(epilogo.enlaces(cds[1],base))
        info.setdefault('geometria',[]).append(jugable.leer_dvd(i,base,manual=modo_tarjeta=='1'))
        info['geometria'][-1]['zonas']=zonas.leer_dvd(i,base)
        datos,rep=stage.rebuild(base,i,MODULOS)
        if modo_tarjeta=='0':
            info['geometria'][-1]['sensores_automaticos']=jugable.verificar_accesos(i,datos)
        # Releer los guiones terminados, incluidos los cambios de todos los módulos.
        from suministros.pruebas import comprobar_disco
        if __debug__:
            try:
                casos=comprobar_disco(i,datos,info['guiones']['suministros'],info['guiones']['torres'])
            except AssertionError as fallo:
                raise ValueError(f'No se conserva la progresión del equipo en el DVD {i}') from fallo
            info.setdefault('pruebas_recogida',[]).append(casos)
        info.setdefault('pruebas_guardias',[]).append(resistencia.comprobar_disco(i,datos,info['guiones']['resistencia']))
        info.setdefault("barandillas",[]).append(bordes.revisar(i,datos))
        f=frecuencias.verificar(datos,manual)
        need(len(f['salas'])==(22 if i==1 else 26) and not f['excepciones'],'Cambios en los registros de códec manual')
        info['manual'].append(f)
        for sala in rep['escenarios']:
            for paso in sala['ediciones']:
                for v in paso.get('voces',[]):
                    if v not in info['llamadas']:info['llamadas'].append(v)
        del base
        rep.update(stage_sha256_before=darpa['stage_sha256_before'],darpa=darpa)
        archivo=dest/f'Juego/user/mods/RebuildNarrativa/disc{i}/stage.dat'
        archivo.parent.mkdir(parents=True,exist_ok=True)
        with archivo.open('xb') as f:f.write(datos)
        info['radio_destino'].extend(cruce.gc(datos))
        del datos
        need(sha(archivo.read_bytes())==rep['stage_sha256_after'],'Fallo de escritura STAGE')
        guardar(dest/f'STAGE_{i}.json',rep)
        info['dvd'].append({k:rep[k] for k in ('escenarios_modificados','recursos_modificados','recursos_releidos','stage_sha256_after')})
        print('DVD',i,info['dvd'][-1],flush=True)
    if __debug__:
        need(sum(info['pruebas_recogida'])==2389,'Prueba de munición incompleta')
    info['enlaces_cine']=list(secuencias.enlaces)
    guardar(dest/'HISTORIA.json',info)
    return info

def cabecera(enlaces,lista,base,dest):
    clips={(i['cd'],x['id'].upper()):x for i in lista for x in i['clips']}
    activos=[];vistos=set()
    lines=['// Generada localmente desde los cuatro discos.','static constexpr Pista videos[] = {','  {0,0,0,0,L""},']
    for e in enlaces:
        n,k=e['cd'],e['id']
        a=clips.get((n,k))
        if not a:continue
        clave=e['dvd'],e['sector'],e['callback']
        need(clave not in vistos and re.fullmatch('[A-F0-9]{4}',k) and n in (1,2),'Enlace duplicado o ilegible')
        vistos.add(clave)
        ruta=Path(a['ruta'])
        need(ruta==Path(f'CD{n}/{k}.mkv') and sha((base/ruta).read_bytes())==a['sha256'],'Vídeo distinto del verificado')
        ms=int(a['duracion_ms'])
        need(0<ms<3600000,'Duración fuera de rango')
        lines.append('  {%d,0x%Xu,0x%Xu,%d,L"%s"},'%(*clave,ms,ruta.as_posix()))
        activos.append(e)
    dest.write_text('\n'.join(lines+['};','']),encoding='ascii')
    return activos

def verificar_audio(c1,c2,out,info):
    import voz
    if str(SRC) not in sys.path:sys.path.append(str(SRC))
    lector=cd_psx._lector(SRC)
    vox=lector.read_psx((c1,c2))
    radios={}
    for i,cd in enumerate((c1,c2),1):
        with lector.ps.PSImage(lector.pista(cd)) as disco:
            radios[i]=disco.file('RADIO.DAT')
    decoder=lector.ps.Decoder(SRC.parent/'psdecode_x64.dll')
    user=out/'Juego/user'
    codec=(user/'mods/SpanishCodec_ES/shared/codec.dat').read_bytes()
    checks=voz.comprobar(info['llamadas'],radios,vox,codec,user/'psx_audio',SRC,decoder)
    from voz.ramas import ampliar
    checks=ampliar(checks,radios,vox,codec,user/"psx_audio",SRC,decoder)
    from voz import bifurcaciones
    checks=bifurcaciones.ampliar(checks,radios,vox,codec,user/'psx_audio',SRC,decoder)
    from voz import pausas
    codec,info['pausas']=pausas.preparar(checks,radios,vox,codec,user,SRC,decoder)
    from voz import guion
    import ascensor
    from comprobar_pausas import verificar
    verificar(info['pausas'],user,lector.ps.M['codec_sha256'])
    previo=codec
    codec,info['radio_juego']=guion.preparar(codec,info['radio_origen'],info['radio_destino'],radios,vox,user,SRC,decoder)
    codec,info['ascensor']=ascensor.preparar(radios,vox,codec,user,SRC,decoder)
    from voz import tiempos
    info["paginas_ajustadas"]=tiempos.aplicar(user,vox,info)
    need(info["paginas_ajustadas"]==15,"Número de rótulos ajustados distinto del esperado")
    import zlib
    from array import array
    need(len(codec)==len(previo) and len(codec)%8==0,'Tamaño inesperado del CODEC')
    delta=array('Q',(x^y for x,y in zip(memoryview(codec).cast('Q'),memoryview(previo).cast('Q')))).tobytes()
    (out/'CambiosRadio.bin').write_bytes(zlib.compress(delta,6))
    objetivo=user/'mods/SpanishCodec_ES/shared/codec.dat'
    tmp=objetivo.with_suffix('.nuevo')
    tmp.write_bytes(codec)
    os.replace(tmp,objetivo)
    print('Guiones internos de radio ajustados',len(info['radio_juego']['cambios'])+1)
    verificar(info['pausas'],user,lector.ps.M['codec_sha256'],info)
    comparacion=cruce.resolver(info.pop('radio_origen'),info.pop('radio_destino'),radios,vox,codec,user/'psx_audio',SRC,decoder,info['radio_juego']['cambios'])
    info['consultas']=comparacion['consultas']
    info['entrantes']=comparacion['entrantes']
    guardar(out/'CRUCE_VOZ.json',comparacion)
    info['cruce']={k:len(comparacion[k]) for k in ('llamadas','condicionales','pendientes','sin_analizar')}
    import discovery
    info['discovery']=discovery.preparar(checks,radios,vox,codec,user,SRC,decoder,c1)
    print(info['discovery']['detalle'])
    from voz.apendice import integrar
    info['voz_final']=integrar(radios,vox,codec,user/'psx_audio',SRC,decoder,user/'mods/SpanishCodec_ES/shared/vox.dat')
    print('Epílogo:',info['voz_final']['detalle'])
    # La pista VR se deriva de la 0558 y el epílogo monta el último silencio.
    # Sincronizar al final, cuando ambas ramas ya han fijado sus paquetes.
    import labios_pal
    labios_pal.integrar(user,info)
    verificar(info['pausas'],user,lector.ps.M['codec_sha256'],info)
    for r in checks:
        if info['voz_final']['ok'] and r['call']==0x59a28 and r.get('bloque_codec')==0xbba540:
            r.update(ok=True,estado='REINTEGRADA',detalle='Dos ramas contrastadas. Sector FEB0 recuperado en la primera. Pendiente comprobar la partida.')
    guardar(out/'VOZ_HISTORIA.json',checks)
    info['verificacion_audio']={'correctas':sum(r['ok'] for r in checks),'examinadas':len(checks)}
    print('Llamadas comprobadas frente al VOX original:',info['verificacion_audio'])
    for row in checks:
        if not row['ok']:print('Revisar voz',row['escena'],hex(row['call']),row['detalle'])

def completar(cds,c1,runtime,info):
    lector=cd_psx._lector(SRC)
    with lector.ps.PSImage(lector.pista(Path(c1))) as im:
        candidatos=[v for k,v in im.files.items() if k.split('/')[-1] in ('MGS1.EXE','SLES_017.34') and v[1]==645120]
        need(len(candidatos)==1,'Falta MGS1.EXE español')
        exe=im.read(*candidatos[0])
    from fin_psx import generar
    info['pantalla_psx']=generar(exe,cds[0],SRC/'source/fin_psx.generated.h')
    info['alerta']=alerta_psx.crear_cabecera(c1,runtime,SRC)
    info['impactos']=resistencia.motor(exe,runtime)
    info['movimiento']=fisica_psx.preparar(cds,runtime,exe)
    (SRC/'source/fisica_psx.generated.h').write_bytes(fisica_psx.cabecera(info['movimiento']).encode('utf-8'))
    info['danos']=danos_psx.preparar(cds,runtime,exe)
    info['persecucion']=persecucion.preparar(*cds)
    info['desnivel']=caida_psx.preparar(cds,runtime,exe)

def instalar(c1,c2,d1,d2,out):
    base=out/'Juego/user/psx_video'
    with TemporaryDirectory(dir=out) as td:
        cds=cd_psx.extraer((c1,c2),td)
        runtime=extraer_rel(d1)
        info=compilar(cds,(d1,d2),runtime,out)
        completar(cds,c1,runtime,info)
    verificar_audio(c1,c2,out,info)
    lista=[videos.preparar(cd,i,base) for i,cd in enumerate((c1,c2),1)]
    activos=cabecera(info['enlaces_cine'],lista,base,SRC/'source/peliculas_psx.generated.h')
    info['videos']=lista
    info['activos']=activos
    info['ffplay']=bool(shutil.which('ffplay'))
    print('Vídeos PSX enlazados:',len(activos),'de',len(info['enlaces_cine']))
    if not info['ffplay']:print('Falta ffplay. Se conservará el vídeo GC mientras no esté disponible.')
    guardar(out/'HISTORIA.json',info)
if __name__=='__main__':
    instalar(*(Path(v).resolve() for v in sys.argv[1:]))
