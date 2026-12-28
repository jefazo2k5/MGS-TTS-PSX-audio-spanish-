"""Compila intervalos del guion español y enlaza las continuaciones de vídeo PAL."""
import re
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body,proc,formula,block,PROG,need,g
from historia import sustituir
from reglas.reglas import _table
from historia.origen import vars_of

# Correspondencia de salas, no de llamadas ni sectores.
SALAS={'demo06b':(1,'s04b'),'demo12b':(1,'s08b'),'demo26a':(2,'d18a')}
P='1100000a'
datos={}
enlaces=[]
def objetivos(disco):
    return {(name,0x06180720) for name,(n,_) in SALAS.items() if n==disco}

def psx(raw):
    s=p.Reader(raw).script()
    rows=[]
    for cmd in s['main']['commands']:
        for arm in cmd.get('branches',[]):
            if 'test' not in arm:continue
            t=p.decode_expr(arm['test']['hex'])
            if vars_of(t)!={P}:continue
            # Se conserva el orden de las ramas. Se resuelve un nivel de llamadas
            # de guion con sus escrituras previas y posteriores a la llamada.
            seq=[]
            for x in arm['commands']:
                if x['cmd']=='proc' and x['proc'] in s:seq+=s[x['proc']]['commands']
                else:seq.append(x)
            acts=[x for x in seq if x['cmd']=='demo' or (x['cmd']=='chara' and x['args'][:1]==[0x3453])]
            if len(acts)!=1:continue
            a=acts[0]
            vals=[v for v in range(400) if p.calc(t,{P:v})]
            if not vals or len(vals)>4:continue
            writes=[p.decode_expr(b['args'][0]['hex']) for b in seq[:seq.index(a)] if b['cmd']=='eval' and b.get('args') and isinstance(b['args'][0],dict) and b['args'][0].get('writes')==P]
            if not writes:continue
            cb=a['options']['p'][0]['proc']
            need(cb in s,'Fin de escena PSX ausente')
            v=a['cmd']=='chara'
            rows.append(dict(tipo='V' if v else 'D',test=t,desde=min(vals),hasta=max(vals),siguiente=writes[-1][2],pc=a['at'],retorno=cb,
                             nombre=('%04X'%a['args'][1]) if v else a['options'].get('f',[''])[0].split('.')[0]))
    return rows

def preparar(cd1,cd2):
    enlaces.clear()
    datos.clear()
    for n,path in enumerate((cd1,cd2),1):
        d=Path(path).read_bytes()
        for row in p.stage_index(d):
            for name,(disc,zone) in SALAS.items():
                if row[0]!=zone or n!=disc:continue
                [raw]=[raw for k,e,raw in p.iter_stage(d,*row) if k=='ea54' and e==b'g']
                datos[name]=psx(raw)
                need(any(x['tipo']=='V' for x in datos[name]),'Faltan ramas de vídeo PSX '+zone)
    need(set(datos)==set(SALAS),'Faltan guiones de cine')
    return datos

def pal(body,k):
    _,_,a,b,_=body.by[k]
    d=body.src[a:b]
    if d[:4]!=bytes.fromhex(PROG) or d[-2:]!=b'\xab\xa0':return
    n=d[4:-2]
    if len(n)==1 and n[0]>=192:return n[0]-193
    if n[:1] in (b'\x01',b'\x02'):return int.from_bytes(n[1:],'little',signed=n[0]==1)

def ramas(main):
    for u in main.by:
        if main.ident(u)!=g.IF_COMMAND:continue
        ks=main.kids[u]
        for pair in [ks[:2]]+[main.kids[x] for x in ks[2:] if main.by[x][1]>>4==5 and main.src[main.by[x][2]]==105]:
            if len(pair)!=2:continue
            k,b=pair
            phase=pal(main,k)
            if phase is None:continue
            m=re.fullmatch(rb'\x86\x74(...)\0\0',main.bytes(b),re.S)
            if m:yield dict(n=phase,u=k,b=b,proc=m[1][::-1].hex())

def actor(raw):
    body=Body(raw)
    for u in body.by:
        if body.ident(u)!=bytes.fromhex('a79265'):continue
        ks=body.kids[u]
        if body.bytes(ks[0])!=bytes.fromhex('06a16eed'):continue
        opts={chr(raw[body.by[k][2]]):raw[body.by[k][2]+1:body.by[k][3]] for k in ks if body.by[k][1]>>4==5}
        need(opts['f'][0]==10 and len(opts['f'])==5 and opts['p'][0]==8 and len(opts['p'])==4,'Reproductor PAL diferente')
        return dict(sector=int.from_bytes(opts['f'][1:],'little'),callback=int.from_bytes(opts['p'][1:],'little'))
def tras(cb,src):
    [k]=[k for k in src if k!='main' and proc(k)==src[cb][len(src[cb])-6:-1] and block(proc(k))==src[cb]]
    # El procedimiento de salto escribe la fase antes de recargar la sala.
    body=Body(src[k])
    [v]=[v for v in range(400) if body.find(formula(['=',PROG,v]))]
    return v
def adaptar(t,delta):
    if type(t)==int:return t+delta
    if isinstance(t,dict):
        need(t=={'var':P},'Estado PSX desconocido')
        return PROG
    need(t[0] in ('==','&&','<','<=','>=','>'),'Operación de fase no prevista')
    return [t[0],adaptar(t[1],delta),adaptar(t[2],delta)]
def interludio(ps,pa,ramas_gc,src,disc,name):
    from epilogo import opciones,actores,referencia
    from Narrativa_S22.darpa_stage_patch import hash24
    x,z,y=[ps[j] for j in pa]
    need(x['siguiente']==z['desde'] and z['siguiente']==y['desde'] and x['retorno']==z['retorno'],'Fin del interludio PSX desconocido')
    internos=[]
    for r in ramas_gc:
        if not r['nombre']:continue
        body=Body(src[r['proc']])
        for a in actores(body,hash24(0x0ae380)):
            opts=opciones(body,a)
            for cb in opts['p']:
                k=referencia(cb)
                v=actor(src[k])
                if v:internos.append((r,k,v,opts))
    [(r,k,v,opts)]=internos
    [n]=opts['n']
    fin=Body(src[referencia(n)])
    need(fin.find(formula(['=',PROG,r['n']+1])),'No se reconoce la salida de la DEMO con vídeo')
    need(r['nombre']=='s0901c2' and r['n']==119 and src['%06x'%v['callback']].count(bytes.fromhex('062d55b2'))==1,
         'Otro tipo de vídeo dentro de DEMO')
    link=dict(dvd=disc,cd=disc,escena=name,id=z['nombre'],concurrente=True,**v)
    enlaces.append(link)
    return dict(tipo='video_en_demo',**link,demo=r['nombre'],marca=k,pc=z['pc'],psx=p.fmt(z['test']),siguiente_psx=z['siguiente'])

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    _,bounds=_table(raw)
    src={k:raw[slice(*r)] for k,r in bounds.items()}
    main=Body(src['main'])
    ramas_gc=list(ramas(main))
    for r in ramas_gc:
        d=src[r['proc']]
        m=re.search(rb'(s\d\d_\w+)\x00',d)
        r['nombre']=m[1].decode().replace('_','') if m else ''
        r['actor']=actor(d)
        r['tipo']='V' if r['actor'] else ('D' if m else '?')
    ps=datos[name]
    # Una secuencia válida debe tener DEMO a ambos lados, una vía de vuelta
    # y un salto a la siguiente fase que coincida en ambos motores.
    def grupos(rows):
        return [(i-1,i,i+1) for i in range(1,len(rows)-1) if ''.join(x['tipo'] for x in rows[i-1:i+2])=='DVD']
    pas=grupos(ps)
    gas=grupos(ramas_gc)
    if name=='demo12b':
        # El tercer STR se ejecuta dentro de una DEMO PAL y usa otro fin.
        need(len(pas)==3 and len(gas)==2,'Montaje de laboratorio desconocido')
        inter=interludio(ps,pas[-1],ramas_gc,src,disc,name)
        pas=pas[:-1]
    if name=='demo26a':
        gas=[x for x in gas if any(all(ps[i]['nombre']==ramas_gc[j]['nombre'] for i,j in zip(y[::2],x[::2])) for y in pas)]
    need(len(pas)==len(gas)>0,'Ramas sin pareja '+name+str((ps,ramas_gc)))
    changes={};report=[inter] if name=='demo12b' else [];asignados={}
    for pa,ga in zip(pas,gas):
        z=ps[pa[1]];r=ramas_gc[ga[1]]
        delta=r['n']-z['desde']
        for i,j in zip(pa,ga):
            x,y=ps[i],ramas_gc[j]
            need(x['desde']+delta==y['n'] and asignados.setdefault(i,j)==j,'Salto desalineado')
            if i!=pa[-1]:need(x['siguiente']==ps[i+1]['desde'],'Continuación PSX no lineal')
            if x['tipo']=='D' and x['nombre']:need(x['nombre']==y['nombre'],'Nombre de escena incompatible')
            # No invadir otro estado de GameCube (p.ej. paso a demo24c).
            upper=x['hasta']+delta
            if j+1<len(ramas_gc):need(upper<ramas_gc[j+1]['n'],'Intervalos solapados')
            if x['tipo']=='D' and upper-y['n']>1:continue
            changes[y['u']]=formula(adaptar(x['test'],delta))
        a=r['actor']
        after=tras('%06x'%a['callback'],src)
        need(after==ramas_gc[ga[-1]]['n']==z['siguiente']+delta,'Continuación de vídeo diferente')
        link=dict(dvd=disc,cd=disc,escena=name,id=z['nombre'],**a)
        enlaces.append(link)
        report.append(dict(tipo='video_psx',**link,psx=p.fmt(z['test']),gc=adaptar(z['test'],delta),despues_gc=after,pc=z['pc'],retorno_psx=z['retorno']))
    if name=='demo26a':
        extra=[r for r in ramas_gc if r['actor'] and r['n']<ramas_gc[gas[0][0]]['n']]
        [r]=extra
        cb='%06x'%r['actor']['callback']
        dest=tras(cb,src)
        need(dest==ramas_gc[gas[0][0]]['n'],'Destino del vídeo adicional ambiguo')
        # Hay que volver por el propio callback para recargar los recursos de b0.
        changes[r['b']]=block(proc(cb))
        report.append(dict(tipo='salto_pelicula_solo_gc',desde=r['n'],hasta=dest,retorno=cb))
    else:
        # El segundo filtro de precarga excluye exactamente las fases de vídeo.
        vs=[(ps[i[1]],ramas_gc[j[1]]['n']) for i,j in zip(pas,gas)]
        def excl(m):
            roots=[]
            for x,n in vs:
                for v in range(n,n+1+(x['hasta']-x['desde'] if m else 0)):roots.append(['!=',PROG,v])
            t=roots.pop(0)
            for a in roots:t=['&&',t,a]
            return formula(t)
        [pos]=main.find(excl(False))
        changes[pos]=excl(True)
    edits=[(k,main.bytes(k),v) for k,v in changes.items() if main.bytes(k)!=v]
    return sustituir(raw,'main',edits),report
