"""Escenas de s10a y s15a. Empareja las ramas de PSX por sus nombres DMO."""
from pathlib import Path
from copy import deepcopy
from psx import gcx_psx as p
from historia.gcl import Body, formula, edit_main, edit_procedure, proc, option, block, g, command
from reglas.reglas import _table
from reglas.traducir import literal
from Narrativa_S22.darpa_stage_patch import need,hash24
from radio_pal import parsed_stage, number

P='1100000a'
G='118015de'
TAG=0x06180720
ZONAS={1:{'demo15a':'s10a','area15a':'s10a'},2:{'area15a':'s10a','demo23a':'s15a','demo23b':'s15a'}}
_fuente=None

def objetivos(disc):
    return {(n,TAG) for n in ZONAS.get(disc,{})}

def _uno(iterable,motivo):
    valores=list(iterable)
    need(len(valores)==1,'Torres, '+motivo+' ('+str(len(valores))+')')
    return valores[0]

def _cond(v):
    return p.decode_expr(v['test']['hex'])

def _escritura(seq):
    return _uno((p.decode_expr(x['hex'])[2] for c in seq if c['cmd']=='eval'
                 for x in c['args'] if x.get('writes')==P),'escritura de fase')

def _radio(c,s,rama):
    opts=c['options']
    f,v,m=opts['c']
    cb=opts['p'][0]['proc']
    need(any(x['cmd']=='restart' for x in s[cb]['commands']),'Falta retorno tras radio')
    return dict(pc=c['at'],test=_cond(rama),canal=f,voz_psx=hex(v),modo=m,retorno=cb)

def _fuente_psx(s,z):
    principal=s['main']['commands']
    selector=_uno((c['branches'] for c in principal if c['cmd']=='if'
                  and len(c['branches'])==(15 if z=='s10a' else 8)),'selector de '+z)
    escenas=[]
    avisos=[]
    for i,rama in enumerate(selector):
        cs=rama['commands']
        demos=[c for c in cs if c['cmd']=='demo']
        for c in cs:
            if c['cmd']=='proc':
                seq=s[c['proc']]['commands']
                demos.extend(x for x in seq if x['cmd']=='demo')
        eleccion=None
        for c in cs:
            if c['cmd']!='if': continue
            alternativas=[x for q in c['branches'] for x in q['commands'] if x['cmd']=='demo']
            if alternativas:
                need(len(alternativas)==2 and not demos and c['branches'][1]['arm']=='else',
                     'Selección de demo anidada desconocida')
                demos=alternativas
                eleccion=_cond(c['branches'][0])
        if demos:
            archivos=[c['options']['f'][0].lower() for c in demos]
            cb=_uno({c['options']['p'][0]['proc'] for c in demos},'continuación de escena')
            need(cb in s and all(f.startswith('s') and f.endswith('.dmo') for f in archivos),
                 'Escena PSX sin destino')
            escenas.append(dict(pc=rama['at'],rama=i,test=_cond(rama),dmo=archivos,eleccion=eleccion,
                                retorno=cb,sectores=[c['options']['s'][0] for c in demos]))
        if i and escenas and i==escenas[-1]['rama']+1:
            for c in cs:
                if c['cmd']=='radio':
                    escenas[-1]['radio']=dict(_radio(c,s,rama),escribe=_escritura(cs))
    if z=='s10a':
        for c in principal:
            if c['cmd']!='if': continue
            a=c['branches'][0]
            if len(a['commands'])!=1: continue
            q=a['commands'][0]
            espera=None
            if q['cmd']=='delay':
                ops=q['options']
                if not ops.get('e'): continue
                q=ops['e'][0]['commands'][0]
                espera=ops['t'][0]
            if q['cmd']!='radio': continue
            modo='b' if espera is None else 'c'
            if modo not in q['options']: continue
            freq,voz=q['options'][modo][:2]
            if freq not in (14180,14152,14085): continue
            avisos.append(dict(pc=a['at'],test=_cond(a),canal=freq,voz_psx=hex(voz),
                               espera=espera,modo=modo))
        need(len(avisos)==3 and len(escenas)==4,'Registro de s10a inesperado')
    else:
        # La emisión de Mei Ling parte del fin de la recompensa tras el jefe.
        # Seguir el delay, el actor de recompensa, su fin y el segundo delay.
        rama=selector[escenas[-1]['rama']+1]
        q=rama['commands'][0]['branches'][0]
        inicio=_uno((c['options']['p'][0]['proc'] for c in q['commands'] if c['cmd']=='delay'),'inicio de recompensa')
        fin=_uno((c['options']['e'][0]['proc'] for c in s[inicio]['commands']
                  if c['cmd']=='chara' and c['options'].get('e') and isinstance(c['options']['e'][0],dict)),
                 'fin de recompensa')
        delay=_uno((c['options'] for c in s[fin]['commands'] if c['cmd']=='delay'),'retardo de radio')
        enlace=delay['e'][0]['commands'][0]['proc']
        seq=s[enlace]['commands']
        actor=_uno((c for c in seq if c['cmd']=='radio'),'radio tras la recompensa')
        escenas[-1]['radio']=dict(_radio(actor,s,rama),escribe=_escritura(seq),
                                requisito_psx=_cond(q),demora_psx=delay['t'][0],origen=enlace)
        need(len(escenas)==4,'Secuencia de s15a inesperada')
    return dict(escenas=escenas,avisos=avisos)

def _cd(path):
    data=Path(path).read_bytes()
    out={}
    for fila in p.stage_index(data):
        z=fila[0]
        if z not in ('s10a','s15a'): continue
        d=_uno((d for k,t,d in p.iter_stage(data,*fila) if k=='ea54' and t==b'g'),z)
        out[z]=_fuente_psx(p.Reader(d).script(),z)
    return out

def preparar(ps1,ps2):
    global _fuente
    _fuente=None
    a,b=_cd(ps1),_cd(ps2)
    for primero,segundo,z in ((a,b,'s10a'),(b,a,'s15a')):
        for x,y in zip(primero[z]['escenas'],segundo[z]['escenas']):
            need(min(x['sectores'])>0 and y['sectores']==[-1]*len(x['sectores']),
                 'Se requieren los dos STAGE.DIR de PSX ES en orden')
            y['sectores']=x['sectores']
    need(a==b,'Decisiones distintas en s10a/s15a entre los dos discos')
    _fuente=a
    return deepcopy(a)

def _llamada(b,u):
    original=b.bytes(u)
    k=original[1:4][::-1].hex()
    need(original==proc(k),'Llamada de torres no reconocida')
    return k

def _archivo(f):
    return (f[:3]+'_'+f[3:-4]).encode()+b'\0'

def _traducir(t,fases):
    if type(t)==int: return t
    if isinstance(t,dict):
        return {P:G,'11000060':'140405b6'}[t['var']]
    op,l,r=t
    a,b=_traducir(l,fases),_traducir(r,fases)
    if a==G: b=fases[b]
    if b==G: a=fases[a]
    if op=='<=' and b==G: return ['>=',b,a]
    return [op,a,b]

def _avisos(b,datos,edits,rows):
    for v in datos:
        # Buscar solo los registros directos de la radio de esta fase.
        esperado=165 if not v['espera'] else 164
        filtro=formula(['&&',['<=',162,G],['<',G,esperado]])
        pos=_uno((u for u in b.find(filtro) if literal(v['canal']) in b.bytes(b.by[u][4][-1])),
                 'aviso de '+str(v['canal']))
        padre=b.by[pos][4][-1]
        need(hash24(0x4acbcb) in b.bytes(padre),'Falta comando de radio')
        cond=_traducir(v['test'],{149:162,150:164,151:165})
        edits[pos]=formula(cond)
        fila=dict(v,tipo='registro_codec',predicado_gc=cond)
        if v['espera']:
            t=_uno((u for u in b.find(option('t',literal(2000))) if padre in b.by[u][4]),
                   'espera de aviso')
            fila['espera_gc']=2*v['espera']
            edits[t]=option('t',literal(fila['espera_gc']))
        rows.append(fila)

def _fases(b):
    # Solo se extraen las escrituras directas de la palabra de progreso.
    for u in b.by:
        tag,a,end=b.by[u][1:4]
        if tag>>4!=3 or b.src[a:a+4]!=bytes.fromhex(G) or b.src[end-2:end]!=b'\xb6\xa0':
            continue
        token,i,j=g.token(b.src,a+4,end)
        fase=number(b.src,(a+4,token,i,j,()))
        if fase is not None and b.bytes(u)==formula(['=',G,fase]):
            yield fase

def _secuencias(raw,n,datos,bounds,b,edits,rows):
    def cuerpo(k):
        return Body(raw[slice(*bounds[k])])
    refs=parsed_stage(raw,n)['references']
    inicio=155 if n=='demo15a' else 257
    pos=_uno(b.find(formula(['==',G,inicio])),'selector principal')
    sel=b.by[pos][4][-1]
    nodos=b.kids[sel]
    cierre=nodos[-2]
    need(b.ident(sel)==g.IF_COMMAND and b.bytes(cierre)==option('e',block()),'Selector de torres desconocido')
    parejas=[nodos[:2]]+[b.kids[v] for v in nodos[2:-2]]
    need(len(parejas)==len(datos),'Número de ramas distinto')
    entradas=[]
    prots={}
    for v,(pos,bloque) in zip(datos,parejas):
        fase=_uno((i for i in range(inicio,inicio+64) if b.bytes(pos)==formula(['==',G,i])),'fase de demo')
        k=_llamada(b,b.kids[bloque][0])
        actor=cuerpo(k)
        if v['dmo']==['s1207a0.dmo']:
            # El remake agrupa esta secuencia de otra forma. Sin equivalencia
            # de nombre se mantienen el disparador y la continuación de GC.
            need(b's12_06a0\0' in actor.src,'La escena no emparejada ha cambiado')
            continue
        need(all(_archivo(f) in actor.src for f in v['dmo']),'Nombres de demo distintos')
        op,var,valor=v['test']
        need(op in ('<','==') and var=={'var':P},'Límite PSX de escena desconocido')
        # La rama PSX < N incluye estados ya atendidos por las anteriores.
        # El actor PAL recibe solo el estado de entrada de la escena.
        pred=_traducir(v['test'],{valor:fase+(op=='<')})
        if op=='<': pred=['&&',pred,['>=',G,fase]]
        edits[pos]=formula(pred)
        evento=dict(v,tipo='demo',fase_gc=fase,predicado_gc=pred,entrada_gc=k)
        if v['eleccion']:
            test=_traducir(v['eleccion'],{})
            choice=_uno(actor.find(formula(['==','140405b6',1])),'variante de demo')
            padre=actor.by[choice][4][-1]
            afirmativa,negativa=actor.kids[padre][1:3]
            need(_archivo(v['dmo'][0]) in actor.bytes(afirmativa) and
                 _archivo(v['dmo'][1]) in actor.bytes(negativa),'Orden de variantes diferente')
            prots[k]=actor.change({choice:formula(test)})
            evento['eleccion_gc']=test
        rows.append(evento)
        if 'radio' not in v: continue
        r=v['radio']
        # La opción -n del actor y el salto de omisión se reúnen aquí.
        pre=_uno((key for key in bounds if key!='main' and actor.find(proc(key))
                  and formula(['=',G,fase+1]) in raw[slice(*bounds[key])]),'continuación de la demo')
        antes=cuerpo(pre)
        ref=_uno((x for x in refs if x['kind']=='c' and x['frequency']==r['canal']
                  and x['procedure']!='main' and x['callback'] in bounds and antes.find(proc(x['procedure']))),
                 'radio asociada a la demo')
        loc=_uno(antes.find(proc(ref['procedure'])),'invocación de radio')
        sec=antes.kids[antes.by[loc][4][-1]]
        indice=sec.index(loc)
        need(indice>0,'Falta preparación')
        preparar_radio=_llamada(antes,sec[indice-1])
        pasos=list(_fases(antes))
        need(pasos and pasos==list(range(fase+1,max(pasos)+1)),'Fases intermedias no lineales')
        fin=_uno(_fases(cuerpo(ref['callback'])),'salida de radio')
        need(fin>max(pasos) and preparar_radio in bounds,'Sin continuación de radio')
        op,var,valor=r['test']
        need(var=={'var':P} and op in ('<','=='),'Guarda de radio desconocida')
        if op=='==':
            need(len(pasos)==1 and r['escribe']==valor+1,'Salto de radio inesperado')
            cond=_traducir(r['test'],{valor:pasos[0]})
        else:
            need(r['escribe']==valor and fin==max(pasos)+1,'Límite de radio inesperado')
            cond=['&&',_traducir(r['test'],{valor:fin}),['>=',G,pasos[0]]]
        prots[pre]=antes.change({loc:command(g.IF_COMMAND,[formula(cond),block(proc(ref['procedure']))])})
        guard=['&&',cond,['&&',['!=','14040126',1],['==','198015e4',0]]]
        llamar=proc(preparar_radio)+proc(ref['procedure'])
        if len(pasos)>1:
            llamar=command(g.IF_COMMAND,[formula(['<',G,max(pasos)]),block(proc(pre))],
                           [option('e',block(llamar))])
        need(all(formula(['==',G,i]) not in b.bytes(sel) for i in pasos),'Reentrada ya ocupada')
        entradas.append(option('i',formula(guard),block(llamar)))
        rows.append(dict(r,tipo='llamada',predicado_gc=cond,fases_gc=pasos,fin_gc=fin,
                         entrada_gc=pre,radio_gc=ref['procedure'],retorno_gc=ref['callback'],
                         recompensa_nativa='requisito_psx' in r))
    edits[cierre]=b''.join(entradas)+b.bytes(cierre)
    return prots

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc): return raw,[]
    need(_fuente is not None,'Falta preparar torres con los dos CD de PSX')
    datos=_fuente[ZONAS[disc][name]]
    _,bounds=_table(raw)
    main=Body(raw[slice(*bounds['main'])])
    cambios,filas={},[]
    _avisos(main,datos['avisos'],cambios,filas)
    proc_edits={}
    if name.startswith('demo'):
        proc_edits=_secuencias(raw,name,datos['escenas'],bounds,main,cambios,filas)
    out=edit_main(raw,main.change(cambios))
    for k,data in proc_edits.items():
        out=edit_procedure(out,k,data)
    def voces(blob):
        return [(r['procedure'],r['kind'],r['frequency'],r['packed'],r['callback'])
                for r in parsed_stage(blob,name)['references']]
    need(voces(raw)==voces(out),'Cambio de referencias de voz PAL')
    return out,filas
