"""Contraste automático de llamadas al códec por frecuencia y señal reproducida.

Se comprueba el orden de las muestras y se conservan las condiciones de cada
rama, incluidas las opciones manuales. La coincidencia del audio por sí sola
no permite deducir que los dos motores activen la misma alternativa.
"""
from collections import defaultdict
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items
from historia.gcl import Body,sf,need,g
from radio_pal import number
from . import _mezclador,_voz,_wav,_sha

def psx(cd):
    data=Path(cd).read_bytes()
    referencias=[]
    for reg in p.stage_index(data):
        z=reg[0]
        if z[:1] not in ('s','d') or not z[1:2].isdigit():continue
        for k,e,b in p.iter_stage(data,*reg):
            if k!='ea54' or e!=b'g':continue
            for proc,tree in p.Reader(b).script().items():
                for x,guard in items(tree):
                    if x['cmd']!='radio':continue
                    for mode in ('c','o','b'):
                        args=x['options'].get(mode,[])
                        if not args:continue
                        if mode=='o':args=args[1:]
                        if len(args)<2 or not all(type(v)==int for v in args[:2]):continue
                        referencias.append(dict(z=z,proc=proc,pc=x['at'],modo=mode,frecuencia=args[0],call=args[1]&0xffffff))
    return referencias

def gc(datos):
    for z in sf.stage_index(datos):
        if not (z['name'].startswith('area') or z['name'].startswith('demo')):continue
        for grupo,blob in sf._groups(datos,z):
            for desc in grupo['resources']:
                if desc['tag']!=0x06180720:continue
                raw=blob[desc['offset']:desc['end']]
                q=sf.parse_gcx_payload(raw)
                pp=sorted((r['offset']+q['code_offset'],r['hash'][-6:]) for r in q['procedure_table'])
                ranges=[(a,b,k) for (a,k),b in zip(pp,[x[0] for x in pp[1:]]+[q['main_length_offset']])]
                for a,b,k in ranges+[(q['main_offset'],q['trailing_offset'],'main')]:
                    d=raw[a:b]
                    if b'\x06'+g.RADIO_HASH not in d:continue
                    t=Body(d)
                    for u in t.by:
                        if t.ident(u)!=g.EVAL_COMMAND or not t.kids[u] or t.bytes(t.kids[u][0])!=b'\x06'+g.RADIO_HASH:continue
                        for op in t.kids[u]:
                            _,typ,i,j,_=t.by[op]
                            if typ>>4!=5 or d[i] not in b'cob':continue
                            keys=t.kids[op]
                            for num,v in enumerate(keys):
                                if num and t.by[v][1]==10 and t.by[keys[num-1]][1]==1:
                                    yield dict(z=z['name'],proc=k,pc=u,modo=chr(d[i]),frecuencia=number(d,t.by[keys[num-1]]),packed=number(d,t.by[v]))

def resolver(orig,dest,radios,vox,codec,wav,src,decoder,ediciones):
    tabla=_mezclador(src)
    gc_id={};psx_id={}
    def pcm_gc(ident):
        if ident not in gc_id:
            need(ident in tabla,f'Identificador {ident:06X} fuera del mezclador WAV')
            cd,ms,f=tabla[ident]
            data,hz,ch=_wav(Path(wav)/f'CD{cd}'/f,ms)
            gc_id[ident]=(hz,ch,_sha(data))
        return gc_id[ident]
    def pcm_psx(sectores):
        cd,s=next(iter(sectores.items()))
        if (cd,s) not in psx_id:
            data,hz,ch=_voz(vox[cd],s,decoder)
            psx_id[cd,s]=(hz,ch,_sha(data))
        return psx_id[cd,s]
    gc_sonido=defaultdict(set)
    ids_gc=defaultdict(set)
    ids_psx=defaultdict(set)
    for r in dest:ids_gc[r['frecuencia'],r['packed']].add((r['z'],r['proc'],r['modo']))
    for r in orig:ids_psx[r['frecuencia'],r['call']].add((r['z'],r['proc'],r['modo']))
    from .bifurcaciones import ramas_gc,ramas_psx
    pendientes=[]
    estructuras={}
    sin_analizar=[]
    for f,packed in ids_gc:
        try:
            dests=ramas_gc(codec,packed,f)
            seq=tuple(pcm_gc(ident) for ident,proc,guard in dests)
            if seq:
                gc_sonido[f,seq].add(packed)
                estructuras[f,packed]=dests
        except (ValueError,KeyError,IndexError) as e:
            sin_analizar.append(dict(frecuencia=f,packed=packed,causa=str(e)))
    llamadas=[];condicionales=[]
    for (f,c),usos in sorted(ids_psx.items()):
        r=dict(call=c,frecuencia=f,origen=sorted(usos))
        try:
            psx=ramas_psx(radios,c,f)
            ps=tuple(pcm_psx(s) for _,s,_ in psx)
            need(bool(ps),'Sin voz')
            candidatos=sorted(gc_sonido.get((f,ps),set()))
            need(len(candidatos)==1,'Sin correspondencia de audio única')
            [packed]=candidatos
            dests=estructuras[f,packed]
            pares=[dict(pc=pc,id_gc=ident,proc_gc=proc,psx=a,gc=b) for (pc,_,a),(ident,proc,b) in zip(psx,dests,strict=True)]
            result=dict(r,packed=packed,destino=sorted(ids_gc[f,packed]),fragmentos=len(ps),ramas=pares)
            if any(k['psx'] or k['gc'] for k in pares):condicionales.append(result)
            else:llamadas.append(result)
        except (ValueError,KeyError,IndexError) as e:
            pendientes.append(dict(r,causa=str(e)))
    # Para una entrante exigimos una referencia c real a ambos lados. Solo
    # plegamos grabaciones idénticas en alternativas estrictamente opuestas.
    def reducir(seq,ramas):
        pares=[]
        for pcm,(_,_,guard) in zip(seq,ramas,strict=True):
            while (pares and guard and pares[-1][0]==pcm and guard[-1][1] is False and
                   pares[-1][1]==guard[:-1]+[(guard[-1][0],True)]):
                pares.pop();guard=guard[:-1]
            pares.append((pcm,guard))
        return tuple(v for v,r in pares)
    candidatas=defaultdict(list)
    for (f,seq),packs in gc_sonido.items():
        for packed in packs:
            if any(u[2]=='c' for u in ids_gc[f,packed]):
                breve=reducir(seq,estructuras[f,packed])
                candidatas[f,breve].append((packed,len(seq)-len(breve)))
    entrantes=[]
    omitidas=[]
    for (f,c),usos in sorted(ids_psx.items()):
        directas=[u for u in usos if u[2]=='c']
        if not directas: continue
        p=ramas_psx(radios,c,f)
        secuencia=tuple(pcm_psx(s) for _,s,_ in p)
        clase='secuencia'
        if c==0x046ddd and f==14085:
            clase='helicoptero_vr'
            secuencia=secuencia[:2]+secuencia[3:]
        if c==0x59a28 and f==14085:
            clase='pausa_final'
            secuencia=secuencia[:1]+secuencia[2:]
        if c==0x2c212 and f==14096:
            # Cuatro diagnósticos del hardware de memoria PSX no aplican a PC.
            need(len(secuencia)==8 and all('1180000a' in str(v[2]) for v in p[4:]),'Ramas de guardado de Mei Ling')
            clase='guardado_gc'
            secuencia=secuencia[:4]
        if c==0xa6ee1 and f==14085:
            # Las dos porciones se han verificado como un único PCM en guion.preparar.
            need(len(secuencia)==8,'Ayuda de Mantis distinta')
            clase='consejo_partido'
            secuencia=secuencia[:5]+(pcm_gc(0x4c8d),pcm_gc(0x4c9a))+secuencia[6:]
        opciones=candidatas.get((f,secuencia),[])
        if len(opciones)!=1:
            omitidas.append(dict(frecuencia=f,call=c,opciones=opciones))
            continue
        packed,plegadas=opciones[0]
        dests=estructuras[f,packed]
        entrantes.append(dict(frecuencia=f,call=c,packed=packed,origen=sorted(directas),
                      destino=sorted(u for u in ids_gc[f,packed] if u[2]=='c'),tipo=clase,
                      alternativas_con_misma_voz=plegadas,ids_voz=sorted(set(x[0] for x in dests))))
    need(not omitidas and len(entrantes)==74,'No se han podido seguir las referencias entrantes '+str(omitidas))
    from .consultas import analizar
    revisado=analizar(ids_psx,ids_gc,estructuras,pcm_gc,pcm_psx,reducir,entrantes,radios,ediciones)
    return dict(entrantes=entrantes,consultas=revisado,criterio='Frecuencia y secuencia de muestras únicas. Las condiciones adjuntas no se dan por equivalentes.',
                llamadas=llamadas,condicionales=condicionales,pendientes=pendientes,sin_analizar=sin_analizar,
                referencias_psx=len(orig),referencias_gc=len(dest))
