"""Traducción del arranque. Solo se conservan las decisiones leídas en esta sesión."""
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body, formula, block, gate, option, proc, command, _table, g, need
from historia.gcl import edit_main, edit_procedure, PROG as G
from Narrativa_S22.darpa_stage_patch import hash24

P = {'var':'1100000a'}
TAG = 0x06180720
_datos = None

def objetivos(disc):
    if disc == 1:
        return {(n,TAG) for n in ('area01a','demo01a','demo02a','area02a')}
    return {('area01a', TAG)} if disc == 2 else set()

def uno(xs, nombre):
    valores = list(xs)
    need(len(valores)==1, f'Inicio, {nombre}: se encontró {len(valores)} veces')
    return valores[0]

def recorrer(x):
    if isinstance(x,dict):
        yield x
        for v in x.values():
            yield from recorrer(v)
    elif isinstance(x,list):
        for v in x:
            yield from recorrer(v)

def de(x,cmd):
    return [v for v in recorrer(x) if v.get('cmd')==cmd]

def test(rama):
    return p.decode_expr(rama['test']['hex'])

def fases(rama):
    return [p.decode_expr(x['args'][0]['hex']) for x in rama['commands']
            if x.get('cmd')=='eval' and x['args'][0].get('writes')==P['var']]

def llamada(rama):
    x=uno(de(rama,'radio'),'radio')
    return x['options']['c']

def destino(sc,actor):
    k=actor['options']['p'][0]['proc']
    cmds=sc[k]['commands']
    fin=cmds[-1]
    need(fin['cmd'] in ('restart','load'),'Terminación PSX desconocida')
    return fin['args'][0] if fin['cmd']=='load' else 'restart'

def leer(path):
    data=Path(path).read_bytes()
    sc={}
    for row in p.stage_index(data):
        if row[0] in ('s00a','d00a','s01a','d01a','s02a'):
            raw=uno((r for k,e,r in p.iter_stage(data,*row) if k=='ea54' and e==b'g'),row[0])
            sc[row[0]]=p.Reader(raw).script()
    r={}
    for nombre in ('d00a','d01a'):
        s=sc[nombre]
        selector=uno((x for x in s['main']['commands'] if x['cmd']=='if'
                      and de(x,'demo')),nombre)
        etapas=[]
        for rama in selector['branches']:
            a=uno([v for v in de(rama,'demo') if not v['options']['f'][0].endswith('e.dmo')]
                  +de(rama,'radio'),'acción DEMO o códec')
            etapas.append(dict(pc=rama['at'],cond=test(rama),escrituras=fases(rama),
                               a=a['options'].get('f',[None])[0] or llamada(rama),
                               fin=destino(s,a)))
        r[nombre]=etapas
    intro,asc=r['d00a']
    ini,codec,fin=r['d01a']
    need([v['fin'] for v in (intro,asc,ini,codec,fin)]==
         ['s00a','d01a','restart','restart','s01a'],'Continuaciones PSX del arranque')
    need(asc['escrituras'][-1][2]==ini['cond'][2] and
         [z['cond'][:2] for z in (intro,asc,ini,codec,fin)]==
         [['==',P]]*3+[['<=',P]]*2,'Cadena de cortes d00a/d01a')
    s=sc['s00a']['main']
    rampa=uno((v for v in recorrer(s) if 'test' in v and
               [x['cmd'] for x in v['commands']]==['eval','varsave','radio']),'códec del muelle')
    [guardar]=fases(rampa)
    need(test(rampa)==['<',P,guardar[2]],'Condición de entrada al muelle')
    r['muelle']=dict(pc=rampa['at'],cond=test(rampa),escritura=guardar,a=llamada(rampa))
    salida=uno((x for x in de(s,'trap') if any(y['args'][0].get('writes')==P['var'] and
                p.decode_expr(y['args'][0]['hex'])==['=',P,asc['cond'][2]] for y in de(x,'eval'))),'ascensor')
    r['ascensor']=salida['at']
    s=sc['s01a']
    helip=s['main']
    armas=uno((x['branches'] for x in helip['commands'] if x['cmd']=='if' and
               any(y.get('options',{}).get('c')==codec['a'][:2]+[4] for y in de(x,'radio'))),'aterrizaje')
    estados=[x for x in armas if x.get('test') and test(x)[0]=='&&' and
             test(x)[1][:2]==['<',P] and test(x)[2][:2]==['==',{'var':'11000076'}]]
    need([test(x)[2][2] for x in estados]==[0,1,2],'Secuencia del helipuerto')
    a,medio,b=estados
    despues=armas[armas.index(b)+1]
    need(test(a)[1]==test(medio)[1]==test(b)[1] and test(despues)[:2]==['<',P]
         and fases(b)==[['=',P,test(b)[1][2]]],'Cierre del aterrizaje')
    r['aterrizaje']=dict(pc=a['at'],cond=test(a)[1],siguiente=test(despues),
                          llamadas=[llamada(a),llamada(b)])
    # La misma pareja de contactos, el mismo trigger y la misma fase se repiten en el hangar.
    par=uno((v for v in recorrer(helip) if v.get('test') and
             [x['cmd'] for x in v['commands']]==['radio','radio'] and
             [x['options'].get('o',[0,0])[1] for x in v['commands']]==[14085,14096]),'doble aviso')
    ids=[x['options']['o'][1:] for x in par['commands']]
    hg=uno((x for x in sc['s02a']['main']['commands'] if x['cmd']=='if' and
            [a.get('options',{}).get('o',[0])[1:] for a in de(x,'radio')][:2]==ids),'pareja de avisos del hangar')
    need(test(hg['branches'][0])==test(par),'Divergencia de fases en el hangar')
    # Intervalos consecutivos de la conversación de 14152 para localizar los
    # hitos del tramo. No equivalen a sumar una constante a toda la partida.
    pasos=uno((x['branches'] for x in de(s,'if') if len(x['branches'])>=8 and
               all(y['options'].get('b',[None])[0]==14152 for y in de(x,'radio'))
               and len(de(x,'radio'))==8),'cambios de 14152')
    h1=test(pasos[0]); h2=test(pasos[1])[2]
    need(h1==test(par) and test(pasos[1])[1]==['<=',h1[2],P] and h2[:2]==['<',P],'Intervalos de 14152')
    r['par']=dict(pc=par['at'],cond=test(par),hangar=hg['at'],ids=ids)
    r['hitos']=[h1[2],h2[2]]
    r['conductos']={}
    for tr in de(helip,'trap'):
        for x in de(tr,'if'):
            ramas=x['branches']
            if not all([v['cmd'] for v in z['commands']]==['delay'] and
                       'p' in z['commands'][0]['options'] for z in ramas):continue
            ds=[destino(s,z['commands'][0]) for z in ramas]
            if ds[0] not in ('s02a','s02b'):continue
            r['conductos'][ds[0]]=dict(pc=x['at'],cond=test(ramas[0]),destinos=ds)
    need(sorted(x['destinos'] for x in r['conductos'].values())==
         [['s02a','s02c','s02e'],['s02b','s02d']],'Conductos PSX')
    return r

def preparar(ps1,ps2):
    global _datos
    _datos=None
    a,b=leer(ps1),leer(ps2)
    need(a==b,'Decisiones de inicio distintas entre CD de PSX')
    _datos=a
    return a

def cuerpo(raw,k='main'):
    a,b=_table(raw)[1][k]
    return Body(raw[a:b])

def formula_gc(t):
    op,var,n=t
    need(var==P and type(n) is int,'Se esperaba una fase PSX')
    return [op,G,n]

def actor(raw,x):
    a=x['a'].split('.')[0]
    clave=(a[:3]+'_'+a[3:]).encode()+b'\0'
    return uno((k for k,(i,j) in _table(raw)[1].items() if clave in raw[i:j]),a)

def pos(b,part):
    return uno(b.find(part),part.hex()[:40])

def foto(origen,x,accion,**kw):
    return dict(tipo='inicio_'+accion,origen_psx=origen,pc=x['pc'],condicion_psx=p.fmt(x['cond']),**kw)

def primera(raw,r):
    intro,salida=r['d00a']
    pre=actor(raw,intro)
    b=cuerpo(raw)
    # La introducción PAL tiene prólogo propio y llega al muelle en G3.
    u=pos(b,block(proc(pre)))
    control=b.by[u][4][-1]
    primera_gc=['==',G,3]
    need(b.bytes(control)==command(g.IF_COMMAND,[formula(primera_gc),block(proc(pre))],
                                  [option('e',block())]),'Selector inicial GC distinto')
    nueva=formula_gc(salida['cond'])
    cargar=cuerpo(raw,'a7ed07')
    need(b'demo02a\0' in cargar.src and formula(['=',G,nueva[2]]) in cargar.src,
         'Sin salto al ascensor de demo02a')
    # d00a contiene dos escenas que PAL repartió entre demo01a y demo02a.
    # Se conserva la salida de galería y selección en sus modos originales.
    pred=['&&',nueva,['&&',['!=','14040126',1],['==','198015e4',0]]]
    extra=option('i',formula(pred),block(proc('a7ed07')))
    nuevo=command(g.IF_COMMAND,[formula(primera_gc),b.bytes(u)],[extra,option('e',block())])
    return edit_main(raw,b.change({control:nuevo})),[foto('d00a',salida,'ascensor',
             condicion_gc=pred,entrada='a7ed07',destino='demo02a',origen_trigger=r['ascensor'])]

def antes_de_radio(raw,k,x,etapa,refs):
    b=cuerpo(raw,k)
    reg=uno((v for v in refs if v['procedure']==k and v['kind']=='c' and
             v['frequency']==x['a'][0] and v['callback']),'arranque del códec')
    u=pos(b,bytes.fromhex(reg['command_hex']))
    guarda=formula(formula_gc(etapa))
    if k=='8f8802':
        need(len(b.find(guarda))>=1 and formula(formula_gc(x['cond'])) in
             b.bytes(b.by[u][4][-2]),'Fases de s00a y area01a incompatibles')
    else:
        need(guarda in cuerpo(raw,reg['callback']).src,'Fase de retorno de radio incompatible')
    nuevo=b.change({u:guarda+b.bytes(u)})
    return edit_procedure(raw,k,nuevo), foto('s00a' if k=='8f8802' else 'd01a',x,
            'fase_antes_radio',escritura_gc=formula_gc(etapa),entrada=k,
            llamada=hex(x['a'][1]),packed=hex(reg['packed']),retorno=reg['callback'],frecuencia=reg['frequency'])

def hitos(raw,r,refs):
    # Correspondencias obtenidas del propio directorio PAL. No se asume una
    # escala fija en el resto del juego, ni se consultan catálogos externos.
    canal=[x for x in refs if x['kind']=='b' and x['frequency']==14152]
    need(len(canal)==8 and len({x['procedure'] for x in canal})==1,'Secuencia PAL de 14152')
    b=cuerpo(raw,canal[0]['procedure'])
    hs=[]
    for q in canal[:2]:
        u=pos(b,bytes.fromhex(q['command_hex']))
        parent=b.by[u][4][-2]
        hs.append(b.bytes(b.kids[parent][0]))
    i=uno((x for x in range(63) if hs[0]==formula(['<',G,x])),'primer hito de radio')
    j=uno((x for x in range(i+1,256) if hs[1]==formula(['&&',['<=',i,G],['<',G,x]])),'segundo hito de radio')
    h1,h2=r['hitos']
    need(i-h1==j-h2,'Hitos de radio no concordantes')
    return i-h1

def avisos(b,r,delta,refs):
    x=r['par']
    entradas=[]
    for frec,_ in x['ids']:
        ref=uno((v for v in refs if v['procedure']=='main' and v['kind']=='o' and
                 v['frequency']==frec and v['packed'] in (0x300b813,0x1404eb28)),'aviso de hangar')
        entradas.append(pos(b,bytes.fromhex(ref['command_hex'])))
    u=b.by[entradas[0]][4][-1]
    need(sorted(entradas)==b.kids[u][:-1] and len(b.by[u][4])==3 and
         hash24(0xc39de4) in b.bytes(b.by[u][4][1]),'Volumen de acceso al hangar')
    cond=formula_gc(x['cond'])
    cond[2]+=delta
    # Al entrar en el volumen se comprueba la fase, como en s01a. Mantener el
    # orden nativo de ambos comandos conserva los índices de recursos PAL.
    evento=block(gate(cond,b''.join(b.bytes(k) for k in sorted(entradas))))
    return {u:evento},foto('s01a',x,'aviso_hangar',condicion_gc=cond,
                          cotejo_s02a=x['hangar'],frecuencias=[i[0] for i in x['ids']])

def segunda(raw,r,refs):
    s=r['d01a']
    k=uno((v['procedure'] for v in refs if v['kind']=='c' and v['frequency']==s[1]['a'][0]
           and v['callback'] and v['activation']==4),'códec entre DEMO')
    raw,reg=antes_de_radio(raw,k,s[1],s[1]['escrituras'][0],refs)
    b=cuerpo(raw)
    mods,fila=avisos(b,r,hitos(raw,r,refs),refs)
    filas=[reg,fila]
    prev=None
    for etapa,dest in zip([r['d00a'][1]]+s,[actor(raw,r['d00a'][1]),actor(raw,s[0]),k,actor(raw,s[2])]):
        u=pos(b,block(proc(dest)))
        rama=b.by[u][4][-1]
        t=b.kids[rama][0]
        cond=formula_gc(etapa['cond'])
        need(b.bytes(t)==formula(['==',G,cond[2]]),'Entrada PAL ajena al selector d01a')
        if cond[0]=='<=':
            need(prev is not None and prev['escrituras'][-1][2]==prev['cond'][2]+1,
                 'Falta la fase intermedia de DEMO')
            # No reinterpretar fases anteriores de d00a ni estados de la galería.
            pred=['&&',['<',prev['cond'][2],G],cond]
            seguro=['||',['==',G,cond[2]],['&&',pred,
                    ['&&',['!=','14040126',1],['==','198015e4',0]]]]
            mods[t]=formula(seguro)
            filas.append(foto('d01a',etapa,'selector_demo',entrada=dest,condicion_gc=seguro,
                              evento=etapa['a'],continuacion=etapa['fin']))
        prev=etapa
    return edit_main(raw,b.change(mods)),filas

def conducto(raw,r,delta,origen,k,antes,despues):
    x=r['conductos'][origen]
    pred=formula_gc(x['cond'])
    need(pred[0]=='<' and pred[2]==r['hitos'][1]+1,'Conducto sin referencia de fase')
    pred[2]+=delta
    b=cuerpo(raw,k)
    u=pos(b,formula(['>',G,47]))
    c=b.by[u][4][-1]
    _,si,op,_=b.kids[c]
    [no]=b.kids[op]
    for v,z,n in ((no,antes,'area04a'),(si,despues,'area07a')):
        need(hash24(int(z,16)) in b.bytes(v) and (n.encode()+b'\0') in cuerpo(raw,z).src,
             'Destino del conducto GC incompatible')
    need(b.bytes(c)==command(g.IF_COMMAND,[b.bytes(u),b.bytes(si)],[option('e',b.bytes(no))]),
         'Bifurcación PAL desconocida')
    # La condición PSX decide el acceso inicial. GC compara a la inversa.
    nuevo=command(g.IF_COMMAND,[formula(pred),b.bytes(no)],[option('e',b.bytes(si))])
    return edit_procedure(raw,k,b.change({c:nuevo})),foto('s01a',x,'conducto',
          entrada=k,condicion_gc=pred,destinos_psx=x['destinos'],destinos_gc=['area04a','area07a'])

def helipuerto(raw,r,refs):
    d=hitos(raw,r,refs)
    filas=[]
    for args in (('s02a','12e03d','509b16','5c9b16'),('s02b','a3443d','114912','914913')):
        raw,fila=conducto(raw,r,d,*args)
        filas.append(fila)
    x=r['aterrizaje']
    b=cuerpo(raw,'8f8802')
    cond=formula_gc(x['cond'])
    antes=r['d01a'][-1]['escrituras'][-1][2]
    u=pos(b,formula(['==',G,cond[2]-1]))
    rama=b.bytes(b.by[u][4][-1])
    need(formula(['=',G,cond[2]]) in rama and
         formula(['==',G,x['siguiente'][2]-1]) in b.src,'Fases de aterrizaje PAL')
    a=uno((v for v in refs if v['procedure']=='8f8802' and v['callback']=='7f3050' and
           v['frequency']==x['llamadas'][0][0]),'llegada al helipuerto')
    need(bytes.fromhex(a['command_hex']) in rama and
         any(v['procedure']=='8947a3' and v['callback']=='6dd52a' and
             v['frequency']==x['llamadas'][1][0] for v in refs),'Retornos de radio de aterrizaje')
    pred=['&&',['<=',antes,G],cond]
    raw=edit_procedure(raw,'8f8802',b.change({u:formula(pred)}))
    filas.append(foto('s01a',x,'aterrizaje',condicion_gc=pred,entrada='8f8802',retorno=a['callback']))
    b=cuerpo(raw)
    mods,fila=avisos(b,r,d,refs)
    return edit_main(raw,b.change(mods)),filas+[fila]

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_datos is not None,'Falta leer ambos guiones de PSX')
    from radio_pal import parsed_stage
    refs=parsed_stage(raw,name)['references']
    if name=='demo01a':
        salida,filas=primera(raw,_datos)
    elif name=='area01a':
        x=_datos['muelle']
        salida,fila=antes_de_radio(raw,'8f8802',x,x['escritura'],refs)
        filas=[fila]
    elif name=='demo02a':
        salida,filas=segunda(raw,_datos,refs)
    elif name=='area02a':
        salida,filas=helipuerto(raw,_datos,refs)
    need([(a['procedure'],a['command_hex']) for a in refs]==
         [(a['procedure'],a['command_hex']) for a in parsed_stage(salida,name)['references']],
         'Cambios de llamada o continuación de radio')
    return salida,filas
