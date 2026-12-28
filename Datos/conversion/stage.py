"""Compila recursos por DVD, reconstruye las tablas PAL y contrasta cada recurso tras la escritura."""
import struct,zlib,hashlib,collections
from Narrativa_S22 import darpa_stage_patch as d,stage_full as sf
from Narrativa_S22.darpa_stage_patch import sha,need
from radio_pal import parsed_stage
def assets(blob,group):
    for item in group['resources']:
        yield item['tag'],blob[item['offset']:item['end']]
def convert(n,name,tag,raw,modulos):
    report=[]
    for m in modulos:
        if (name,tag) in m.objetivos(n):
            raw,rows=m.aplicar(n,name,tag,raw)
            report.append(dict(origen=m.__name__,cambios=rows))
    return raw,report
def esqueleto(g):
    return [(e['tag'],e['table_index']) for e in g['resources']]
def signature(x):
    return [(r['kind'],r['frequency'],r['packed'],r['activation'],r['callback']) for r in x['references']]
def new_stage(data,row,n,modulos,wanted):
    start=row['start'];name=row['name']
    table=bytearray(data[start:start+d.aligned(4+8*d.u32(data,start))])
    pos=0;edits=[];chunks=[];seen=set();verify=[];counts=collections.Counter(cambiados=0)
    for group,raw in sf._groups(data,row):
        i=group['index']
        p=group['compressed_offset'];orig_size=group['compressed_bytes']
        change=False;offset=0;parts=[];post=[]
        for desc,(tag,old) in zip(group['resources'],assets(raw,group)):
            new=old
            if (name,tag) in wanted:
                need((name,tag) not in seen,'Recurso duplicado en '+name)
                seen.add((name,tag))
                new,detail=convert(n,name,tag,old,modulos)
                if old!=new:
                    change=True
                    rec=dict(tag=f'{tag:08x}',antes=sha(old),despues=sha(new),bytes_antes=len(old),bytes_despues=len(new),detalle=detail)
                    edits.append(rec)
                    if tag>>24==6:
                        prev=parsed_stage(old,name);after=parsed_stage(new,name)
                        esperado=signature(prev)
                        if (n,name)==(2,'area24a') and any(m.__name__=='avisos' for m in modulos):
                            for ajuste in [('c',14180,0x050b80c3,3,'d9945d'),('c',14085,0x0a0b8921,3,'ed15ba')]:
                                need(esperado.count(ajuste)==1,'Aviso de montacargas no único')
                                esperado.remove(ajuste)
                            rec['avisos_retirados']=2
                        need(esperado==signature(after),'Se ha desviado un destino de radio en '+name)
                        need(len(prev['opaque'])==len(after['opaque']),'Nueva instrucción opaca en '+name)
                        rec['voces']=[]
                        for parte in detail:
                            for evt in parte['cambios']:
                                if 'voz_psx' in evt and 'radio_gc' in evt:
                                    [r]=[x for x in after['references'] if x['kind']=='c' and x['frequency']==evt['canal'] and x['procedure']==evt['radio_gc'] and x['callback']==evt['retorno_gc']]
                                    voz,packed,canal=evt['voz_psx'],r['packed'],r['frequency']
                                elif all(k in evt for k in ('llamada','packed','frecuencia')):
                                    voz,packed,canal=evt['llamada'],int(evt['packed'],0),evt['frecuencia']
                                    need(any(r['packed']==packed and r['frequency']==canal for r in after['references']),'Falta comando en salida de radio')
                                else:continue
                                rec['voces'].append(dict(call=int(voz,0)&0xffffff,packed=packed,frecuencia=canal,escena=name))
                        rec['referencias_radio']=len(after['references'])
                        rec['posiciones_radio']=[(a['command'],b['command']) for a,b in zip([r for r in prev['references'] if signature(dict(references=[r]))[0] in esperado],after['references']) if a['command']!=b['command']]
                    counts['cambiados']+=1
            need((offset-desc['offset'])%32==0,'Alineación PAL incorrecta')
            d.put32(table,8+8*desc['table_index'],offset)
            parts.append(new);post.append((tag,offset,len(new),sha(new)));offset+=len(new)
            counts['recursos']+=1
        verify.append((esqueleto(group),post))
        if change:
            counts['grupos_recomprimidos']+=1
            d.put32(table,8+8*i,offset)
            k=i+2+len(parts);need(d.u32(table,4+8*k)==0x7f000000,'Terminador de grupo incorrecto')
            d.put32(table,8+8*k,offset)
            compressed=zlib.compress(b''.join(parts),6);size=len(compressed)
            need(0<size<1<<24,'Longitud de grupo no representable')
            d.put32(table,4+8*(i+1),0x7e000000|size)
            chunk=compressed+bytes(-size%2048)
        else:
            chunk=data[p:p+d.aligned(orig_size)]
        d.put32(table,8+8*(i+1),pos)
        chunks.append(chunk);pos+=len(chunk)
    chunk=bytes(table)+b''.join(chunks)
    need(len(chunk)%2048==0,'Error de sectores')
    return chunk,seen,verify,dict(nombre=name,bytes_antes=row['end']-start,bytes_despues=len(chunk),ediciones=edits,**counts)
def rebuild(data,disc,modulos):
    before=sha(data)
    wanted=set().union(*(m.objetivos(disc) for m in modulos))
    names={a for a,_ in wanted};seen=set();verify={};edits=[]
    rows=sf.stage_index(data);need(rows[0]['start']==2048,'Directorio STAGE irregular')
    head=bytearray(data[:2048]);blobs=[];cursor=2048
    for row in rows:
        name=row['name'];d.put32(head,24+row['index']*12,cursor//2048)
        if name in names:
            blob,subset,v,report=new_stage(data,row,disc,modulos,wanted)
            seen.update(subset);verify[name]=v;edits.append(report)
        else:blob=memoryview(data)[row['start']:row['end']]
        blobs.append(blob);cursor+=len(blob)
    need(seen==wanted,'Faltan objetivos '+str(wanted-seen))
    result=b''.join([head]+blobs);del blobs
    out=sf.stage_index(result)
    need([r['name'] for r in out]==[r['name'] for r in rows],'Cambios en el directorio')
    verified=0
    for a,b in zip(rows,out):
        name=b['name']
        if name not in verify:
            need(data[a['start']:a['end']]==result[b['start']:b['end']],'Escenario ajeno alterado '+name)
            continue
        i=0
        for g,raw in sf._groups(result,b):
            original,post=verify[name][i];i+=1
            need(original==esqueleto(g),'Grupo o etiqueta alterados en '+name)
            actual=[(tag,x['offset'],len(resource),sha(resource)) for x,(tag,resource) in zip(g['resources'],assets(raw,g))]
            need(post==actual,'Recurso distinto tras la lectura en '+name)
            verified+=len(post)
        need(i==len(verify[name]),'Grupos perdidos')
    modified=sum(bool(a['ediciones']) for a in edits)
    return result,dict(dvd=disc,base="DARPA",stage_sha256_darpa=before,stage_sha256_after=sha(result),total_bytes=len(result),diferencia_bytes=len(result)-len(data),
        entradas=len(rows),escenarios_modificados=modified,escenarios_intactos=len(rows)-modified,recursos_releidos=verified,
        recursos_modificados=sum(t['cambiados'] for t in edits),escenarios=edits,validacion='ARCHIVOS_SIN_PARTIDA')

