"""Tramo entre la cueva y la segunda entrada a las torres.

El lector recorre las órdenes PSX y los bloques de espera y de sensor. El
enlazador usa predicados, nombres de escena, actores y retornos de ambos juegos.
Las voces y las rutinas que controlan actores se conservan en el DVD.
"""
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
from psx import gcx_psx as p
from historia.gcl import Body, formula, edit_main, edit_procedure, proc, option, block, g, command
from reglas.reglas import _table
from reglas.traducir import literal
from Narrativa_S22.darpa_stage_patch import need,hash24
from radio_pal import parsed_stage, number

P='1100000a'
G='118015de'
ITEM='1180012e'
TAG=0x06180720
# Hitos de historia, no direcciones del archivo. Algunos pasos intermedios
# tienen varios estados PAL. Los saltos de las demos se acotan localmente.
H={52:61,107:120,120:133,123:134,124:137,125:138,126:139,127:140,
   129:142,130:143,139:152,142:155,147:160,149:162,151:165,153:166,
   155:167,158:178,160:181,162:187,163:199,174:212,175:215,177:218,178:220,179:219,180:222,182:225,185:228,
   186:229,187:230,188:231,190:233,192:235,194:237,195:238,197:242,
   198:243,200:244,204:247}
V={P:G,'1180001e':ITEM,'14030001':'1405005d','14030016':'14070040',
   '140003e1':'14070987','140103e1':'1405099d','14000037':'14040041',
   '14010128':'140404bc','140003d6':'1404065a','11000218':'110005b8','1400021a':'1406001d',
   '12000066':'12000059','14020064':'1402008e','12000065':'19000060',
   '110003da':'110005ba','11000178':'1100005a'}
COMUN={'area13a','area20a'}
OBJ={1:COMUN|{'area12a','demo12a','demo13a','area14a','demo14a','demo15a','area15a','area16a','demo16b','demo16c','demo16d'},
     2:COMUN|{'area17a','area17b','area17c','area17d','area17e','area18a','area18b','area19a','demo17b','demo18a','demo19a','demo20a','demo20b'}}
ZONAS=('s03c','s07b','s08a','s09a','s10a','s11a','s11b','s11g','s11c','s11i','s11d','s11h','s11e','s12a','d11c')
_ps=None

def objetivos(disc):
    return {(n,TAG) for n in OBJ.get(disc,())}

def unico(seq,etiqueta):
    xs=list(seq)
    need(len(xs)==1,'Tramo intermedio, '+etiqueta+' ('+str(len(xs))+')')
    return xs[0]

def traducir(t,variables=None,fases=None,normalizar=True):
    if type(t)==int:return t
    if isinstance(t,dict):return (variables or V)[t['var']]
    op,l,r=t
    if op=='neg':return p.calc(t,{})
    a,b=(traducir(x,variables,fases,normalizar) for x in (l,r))
    if a==G:b=(fases or H)[b]
    if b==G:a=(fases or H)[a]
    if a==ITEM:b={17:18,21:20}[b]
    if normalizar and op=='<=' and b==G: return ['>=',G,a]
    return [op,a,b]

def _scan(s,z):
    out=[]
    def recorrer(v,k,tests=(),delay=None):
        if isinstance(v,list):
            for x in v: recorrer(x,k,tests,delay)
        if not isinstance(v,dict):return
        if 'test' in v:
            if 'unknown' in v['test']: return
            tests=tests+(p.decode_expr(v['test']['hex']),)
        cmd=v.get('cmd')
        opt=v.get('options',{})
        if cmd=='delay' and opt.get('t'):
            delay=opt['t'][0]
        if cmd in ('radio','demo','load') or (cmd=='eval' and v.get('args')):
            e=dict(zona=z,proc_psx=k,pc=v['at'],tipo=cmd,guardas=list(tests))
            if delay is not None:e['espera']=delay
            if cmd=='radio':
                tipo=next((x for x in ('b','c','o') if x in opt),None)
                if not tipo:return
                args=opt[tipo][1:] if tipo=='o' else opt[tipo]
                if len(args)<2 or not all(type(a)==int for a in args[:2]): return
                e.update(modo=tipo,canal=args[0],voz_psx=hex(args[1]))
                if tipo=='c':e['activacion']=args[2]
            elif cmd=='demo':
                e.update(nombre=opt.get('f',[''])[0].lower(),sector=opt.get('s',[None])[0])
            elif cmd=='eval':
                a=v['args'][0]
                if not isinstance(a,dict) or a.get('writes') not in (
                    P,'1180001c','1180001e','11800074','1404013e','1404015c','14070037','14000243'):return
                e.update(escribe=a['writes'],valor=p.decode_expr(a['hex'])[2])
            if opt.get('p') and isinstance(opt['p'][0],dict) and 'proc' in opt['p'][0]:
                e['retorno_psx']=opt['p'][0]['proc']
                need(e['retorno_psx'] in s,'Falta continuación PSX en '+z)
            out.append(e)
        if cmd=='proc':
            out.append(dict(zona=z,proc_psx=k,pc=v['at'],tipo='salto',salto=v['proc'],guardas=list(tests),espera=delay))
        for x in v.values():
            if isinstance(x,(dict,list)):recorrer(x,k,tests,delay)
    for k,v in s.items():
        if isinstance(v,dict) and 'commands' in v: recorrer(v['commands'],k)
    return out

def _cd(path):
    data=Path(path).read_bytes()
    out={}
    for entrada in p.stage_index(data):
        z=entrada[0]
        if z not in ZONAS: continue
        d=unico((d for k,t,d in p.iter_stage(data,*entrada) if k=='ea54' and t==b'g'),z)
        out[z]=_scan(p.Reader(d).script(),z)
    need(set(out)==set(ZONAS),'Faltan zonas PSX en el STAGE.DIR')
    return out

def preparar(ps1,ps2):
    global _ps
    _ps=None
    a,b=_cd(ps1),_cd(ps2)
    for z in ZONAS:
        for x,y in zip(a[z],b[z]):
            if x['tipo']=='demo':
                activos={v['sector'] for v in (x,y) if type(v['sector'])==int and v['sector']>0}
                need(len(activos)==1,'Identificador de demo de PSX ausente o duplicado')
                x['sector']=y['sector']=activos.pop()
        need(a[z]==b[z],'Diferencias de guion entre CD en '+z)
    _ps=a
    return {z:dict(ordenes=len(v),demos=[x['sector'] for x in v if x['tipo']=='demo']) for z,v in a.items()}

def seleccionar(z,**atributos):
    return [r for r in _ps[z] if all(r.get(k)==v for k,v in atributos.items())]

def evento(z,**attr):
    return unico(seleccionar(z,**attr),z+' '+str(attr))

def llamada(b,u):
    original=b.bytes(u)
    k=original[1:4][::-1].hex()
    need(original==proc(k),'Llamada GC inesperada')
    return k

def fichero(n):
    return (n[:3]+'_'+n[3:-4]).encode()+b'\0'

V['1180002a']='218002d8e5c8'
CUERDA='21800368f1d5'
MODO=['&&',['!=','14040126',1],['==','198015e4',0]]

class Sala:
    def __init__(self,n,raw):
        self.n=n
        self.raw=raw
        _,self.rangos=_table(raw)
        self.refs=parsed_stage(raw,n)['references']
        self.cuerpos={}
        self.edits=defaultdict(dict)
        self.rows=[]
        self.nuevos=defaultdict(list)
        self.b=self.cuerpo('main')

    def cuerpo(self,k):
        if k not in self.cuerpos:
            self.cuerpos[k]=Body(self.raw[slice(*self.rangos[k])])
        return self.cuerpos[k]

    def poner(self,k,u,valor):
        need(self.edits[k].setdefault(u,valor)==valor,'Ediciones incompatibles en '+self.n)
    def report(self,e,**info):
        self.rows.append({**e,**info})

    def encontrar(self,k,t,filtro=None):
        b=self.cuerpo(k)
        ps=b.find(formula(t))
        if filtro is not None:ps=[u for u in ps if filtro in b.bytes(b.by[u][4][-1])]
        return unico(ps,self.n+' '+k+' '+str(t))

    def guardia(self,e,anterior,nueva,k='main',filtro=None,**info):
        u=self.encontrar(k,anterior,filtro)
        self.poner(k,u,formula(nueva))
        self.report(e,proc_gc=k,predicado_gc=nueva,anterior=anterior,**info)

    def registro(self,e):
        t=e['guardas'][-1]
        anterior=traducir(t,normalizar=False)
        self.guardia(e,anterior,traducir(t),filtro=b'b'+literal(e['canal']))

    def registro_fase(self,z,f):
        e=unico((e for e in seleccionar(z,tipo='radio',modo='b',canal=f,proc_psx='main')
                  if e['guardas'] and P in str(e['guardas'][-1])),z+' canal '+str(f))
        self.registro(e)

    def selector(self,fase):
        b=self.b
        candidatos=[]
        for u in b.find(formula(['==',G,fase]))+b.find(formula(['&&',['<',G,fase+1],['>=',G,fase]])):
            padre=b.by[u][4][-1]
            if len(b.kids[padre])<2:continue
            si=b.kids[padre][1]
            if b.by[si][1]>>4!=8 or len(b.kids[si])!=2:continue
            paso=b.kids[si][0]
            if b.by[paso][1]>>4!=7:continue
            k=llamada(b,paso)
            if k not in self.rangos:continue
            sel=padre if b.ident(padre)==g.IF_COMMAND else b.by[padre][4][-1]
            if b.ident(sel)!=g.IF_COMMAND:continue
            candidatos.append((u,k,sel))
        return unico(candidatos,'punto de escena '+self.n+' '+str(fase))

    def escena(self,e,fase,cond,archivo=None):
        u,k,sel=self.selector(fase)
        actor=self.cuerpo(k)
        if archivo:
            need(archivo in actor.src,'No coincide la variante de escena '+self.n)
        need(hash24(0x971b47) in actor.src,'Actor DEMO no reconocido')
        self.poner('main',u,formula(cond))
        self.report(e,entrada_gc=k,fase_gc=fase,predicado_gc=cond,
                    archivo_gc=archivo[:-1].decode() if archivo else None)
        return k,sel

    def despues(self,k,fase):
        actor=self.cuerpo(k)
        return unico((i for i in self.rangos if i!='main' and (actor.find(proc(i)) or actor.find(option('n',b'\x08'+bytes.fromhex(i)[::-1]))) and
                      self.cuerpo(i).find(formula(['=',G,fase]))),'fin de escena '+k)

    def reentrada(self,sel,cond,destino):
        self.nuevos[sel].append(option('i',formula(['&&',cond,MODO]),block(destino)))

    def radio(self,e,desde,entrada,fin):
        _,k,selector=self.selector(desde)
        pre=self.despues(k,entrada if entrada==242 else 229)
        b=self.cuerpo(pre)
        r=unico((r for r in self.refs if r['kind']=='c' and r['frequency']==e['canal']
                 and r['procedure']!='main' and r['callback'] in self.rangos
                 and b.find(proc(r['procedure']))),'actor de radio tras demo')
        pc=unico(b.find(proc(r['procedure'])),'invocación de radio')
        seq=b.kids[b.by[pc][4][-1]]
        indice=seq.index(pc)
        need(indice>0 and b.find(formula(['=',G,entrada])) and
             self.cuerpo(r['callback']).find(formula(['=',G,fin])),'Continuación de radio inesperada')
        preparador=llamada(b,seq[indice-1])
        need(preparador in self.rangos and not self.b.find(formula(['==',G,entrada])),
             'La reentrada ya está ocupada')
        # La llamada de s12a sale de la escena y vuelve a area20a con la misma
        # fase. La recuperación sólo se instala en el selector de DEMO.
        cond=['==',G,entrada]
        self.reentrada(selector,cond,proc(preparador)+proc(r['procedure']))
        self.report(e,entrada_gc=pre,fase_gc=entrada,predicado_gc=cond,
                    radio_gc=r['procedure'],retorno_gc=r['callback'],fin_gc=fin)

    def salir(self):
        for sel,entradas in self.nuevos.items():
            fin=self.b.kids[sel][-2]
            need(self.b.bytes(fin)==option('e',block()),'Selector de demo cerrado')
            self.poner('main',fin,b''.join(entradas)+self.b.bytes(fin))
        cambios={k:self.cuerpo(k).change(v) for k,v in self.edits.items()}
        out=edit_main(self.raw,cambios.pop('main',self.b.src))
        for k,v in cambios.items():
            if v!=self.cuerpo(k).src:out=edit_procedure(out,k,v)
        def voces(refs):
            return [(r['procedure'],r['kind'],r['frequency'],r['packed'],r['callback']) for r in refs]
        need(voces(self.refs)==voces(parsed_stage(out,self.n)['references']),'Cambio de referencias de voz PAL')
        return out,self.rows

def cueva(a):
    e=evento('s08a',tipo='demo',proc_psx='main')
    t=e['guardas'][-1]
    need(t[0]=='&&' and t[1][1]=={'var':'1403013e'} and t[2][1]=={'var':'1404013e'},
         'Las marcas de la cueva han cambiado')
    need(evento('s08a',tipo='eval',escribe='1404013e')['valor']==1,'Escena sin cierre')
    if a.n=='area12a':
        a.registro_fase('s08a',14015)
        a.registro_fase('s08a',14112)
        # GC utiliza fase en lugar de las dos marcas, 83 dispara y 84 cierra.
        k=unico((k for k in a.rangos if k!='main' and
                 formula(['=',G,83]) in a.raw[slice(*a.rangos[k])] and formula(['<',G,83]) in a.raw[slice(*a.rangos[k])]),'entrada de la cueva')
        a.guardia(e,['<',G,83],['!',0,['>=',G,83]],k,filtro=formula(['=',G,83]))
    else:
        test=traducir(t,variables={'1403013e':['>=',G,83],'1404013e':['>=',G,84]})
        k,_=a.escena(e,83,test,b's08_01a0\0')
        a.despues(k,84)

def mantis(a):
    for e in seleccionar('s07b',tipo='radio',modo='c',proc_psx='main',canal=14085):
        if e.get('espera'):
            if a.n!='area13a':continue
            # Solo el contador de reintentos de PSX. Los otros dos motivos
            # del remake para reproducir este aviso conservan su espera.
            cond=traducir(e['guardas'][-1])
            k=unico({r['procedure'] for r in a.refs if r['kind']=='c' and
                     r['procedure']!='main' and r['frequency']==14085 and
                     a.cuerpo(r['procedure']).find(formula(cond))},'reintentos de Mantis')
            b=a.cuerpo(k)
            u=a.encontrar(k,cond)
            padre=b.by[u][4][-1]
            grupo=b.kids[padre][1]
            delay=unico((t for t in b.find(option('t',literal(700))) if grupo in b.by[t][4]),'espera de Mantis')
            need(formula(traducir(e['guardas'][0])) in b.src,'Fase de Mantis diferente')
            a.poner(k,delay,option('t',literal(2*e['espera'])))
            a.report(e,proc_gc=k,espera_previa_gc=700,espera_gc=2*e['espera'],predicado_gc=cond)
        elif len(e['guardas'])==2:
            t=unico((t for t in e['guardas'] if P in str(t)),'fase de Mantis')
            a.guardia(e,traducir(t,normalizar=False),traducir(t),filtro=literal(14085))
    if a.n=='demo13a':
        ds=seleccionar('s07b',tipo='demo',proc_psx='main')
        need(len(ds)==5,'Inesperado montaje de Mantis')
        # Los tres primeros disparos son las dos entradas de la sala y la
        # intervención de Meryl. El montaje final del remake se conserva.
        for e in ds[:3]:
            t=e['guardas'][-1]
            lo,hi=t[2][2],t[1][2]
            fase=H[lo]
            a.escena(e,fase,traducir(t,fases={lo:fase,hi:fase+1}))

def paso(a):
    if a.n=='area14a':
        a.registro_fase('s09a',14112)
        a.registro_fase('s09a',14180)
    else:
        e=evento('s09a',tipo='demo',proc_psx='main')
        post=evento('s09a',tipo='eval',escribe=P,proc_psx=e['retorno_psx'])
        need(post['valor']==e['guardas'][0][2],'No se cierra la escena del pasillo')
        cond=['&&',traducir(e['guardas'][0]),['>=',G,H[post['valor']]-1]]
        k,_=a.escena(e,151,cond,b's12_01a0\0')
        a.despues(k,152)

def prision(a):
    if a.n=='area15a':
        # Avisos de avance durante la huida. El mismo contador GC da servicio
        # a las dos llamadas, con el umbral exacto que escribe PSX.
        for e in seleccionar('s10a',tipo='radio',modo='c',canal=14085):
            if e['proc_psx']=='main' or not e['guardas']: continue
            t=e['guardas'][-1]
            if t[1] not in ({'var':'110003da'},{'var':'11000178'}):continue
            prueba=traducir(t)
            k=unico({r['procedure'] for r in a.refs if r['kind']=='c' and
                     r['procedure']!='main' and a.cuerpo(r['procedure']).find(formula(prueba))},
                     'contador del aviso de prisión')
            a.guardia(e,prueba,['==',prueba[2],prueba[1]],k)
        return
    escenas=seleccionar('s10a',tipo='demo',proc_psx='main')
    e=unico((v for v in escenas if v['nombre']=='s1207a0.dmo'),'escena de prisión')
    i=escenas.index(e)
    # S12_06A0 es el único actor entre las mismas dos escenas vecinas.
    # No se sustituye el vídeo. Se verifica el salto al sector siguiente.
    for j,fase in ((i-1,159),(i+1,202)):
        _,key,_=a.selector(fase)
        need(fichero(escenas[j]['nombre']) in a.cuerpo(key).src,'Montaje de prisión inesperado')
    guard=traducir(e['guardas'][0])
    post=evento('s10a',tipo='eval',proc_psx=e['retorno_psx'],escribe='1404015c')
    need(post['valor']==1,'El retorno no completa la escena')
    k,sel=a.escena(e,166,['&&',guard,['>=',G,166]],b's12_06a0\0')
    pre=a.despues(k,167)
    c=a.cuerpo(pre)
    need(all(c.find(formula(['=',G,x])) for x in range(167,172)),'Continuación de prisión alterada')
    # PSX limpia el objeto equipado antes del interrogatorio. El objeto
    # sigue en el inventario. No intervenir en el selector de películas.
    quitar=unico((x for x in seleccionar('s10a',proc_psx='main',tipo='eval',escribe='1180001e')
                  if x['guardas']==e['guardas']),'desequipar objeto')
    need(p.calc(quitar['valor'],{})==-1,'Estado de objeto desconocido')
    pc=unico(a.b.find(proc(k)),'activación de interrogatorio')
    a.poner('main',pc,command(g.IF_COMMAND,[formula(MODO),block(formula(['=',ITEM,0]))])+proc(k))
    a.report(quitar,proc_gc=k,escribe_gc=ITEM,valor_gc=0)
    cond=['&&',['>=',G,167],['<',G,171]]
    a.reentrada(sel,cond,proc(pre))
    a.report(post,proc_gc=pre,predicado_gc=cond,fin_gc=171)

def torres(a):
    if a.n in ('area17a','area17c'):
        z='s11a' if a.n=='area17a' else 's11g'
        e=evento(z,tipo='radio',modo='c',proc_psx='main',canal=14085)
        t,marca=map(traducir,e['guardas'])
        a.guardia(e,t,['&&',t[2],t[1]],filtro=formula(marca))
    if a.n=='area17a':
        e=evento('s11a',tipo='radio',modo='c',proc_psx='main',canal=14112)
        pred=traducir(e['guardas'][-1])
        need(pred[1][2]==['==',ITEM,18],'La tarjeta no aparece en la guarda')
        a.guardia(e,['&&',pred[1][1],pred[2]],pred,filtro=literal(14112))
    elif a.n=='area17b':
        e=evento('s11b',tipo='eval',proc_psx='main',escribe=P,valor=174)
        test=traducir(e['guardas'][0])
        a.guardia(e,test,['>',test[2],G],filtro=formula(['=',G,H[e['valor']]]))
    elif a.n=='area17c':
        e=evento('s11g',tipo='eval',proc_psx='main',escribe=P,valor=178)
        test=traducir(e['guardas'][-1])
        k=unico((k for k in a.rangos if k!='main' and formula(test[1]) in a.raw[slice(*a.rangos[k])]),
                'activación del descenso')
        need(a.cuerpo(k).find(formula(test[2])),'Falta límite del descenso')
        # Volver a consultar la fase cuando el jugador pulsa en la cornisa,
        # no solo cuando se registró el sensor al cargar la sala.
        a.guardia(e,test[1],test,k)
    elif a.n=='area17d':
        e=evento('s11d',tipo='radio',modo='c',proc_psx='main',canal=14085)
        test=traducir(e['guardas'][0])
        pc=a.encontrar('main',test)
        espera=unico((v for v in a.b.by[pc][4] if a.b.ident(v)==bytes.fromhex('a79265')
                     and option('t',literal(800)) in a.b.bytes(v)),'retardo de la cornisa')
        t=unico((v for v in a.b.kids[espera] if a.b.bytes(v)==option('t',literal(800))),'espera')
        a.poner('main',t,option('t',literal(e['espera']*2)))
        a.guardia(e,test,['==',test[2],0],espera_gc=e['espera']*2)
    elif a.n=='demo17b':
        e=evento('s11b',tipo='demo',nombre='s1600a0.dmo')
        flag=evento('s11b',tipo='eval',proc_psx=e['retorno_psx'],escribe='14000243')
        need(flag['valor']==0,'Falta cierre de la entrada')
        t=traducir(e['guardas'][0],variables={'14000243':['==',G,213]})
        k,_=a.escena(e,213,t,fichero(e['nombre']))
        a.despues(k,214)
        e=evento('s11b',tipo='demo',nombre='s1601a0.dmo')
        k,_=a.escena(e,215,traducir(e['guardas'][0]),fichero(e['nombre']))
        a.despues(k,216)
        e,f=seleccionar('s11g',tipo='demo',proc_psx='main')
        test=traducir(e['guardas'][0])
        k,_=a.escena(e,217,['&&',test,['>=',G,217]],fichero(e['nombre']))
        b=a.cuerpo(k)
        actual=['<=',CUERDA,0]
        u=a.encontrar(k,actual)
        padre=b.by[u][4][-1]
        si,no=b.kids[padre][1:3]
        need(fichero(e['nombre']) in b.bytes(si) and fichero(f['nombre']) in b.bytes(no)
             and e['retorno_psx']==f['retorno_psx'],'No coinciden las dos versiones de la cuerda')
        # En s11d al consumir la cuerda PSX escribe -1. En PAL el actor
        # de recogida de area17a y el de consumo de area17d usan cero.
        ausente=unico({p.calc(v['valor'],{}) for v in seleccionar('s11d',tipo='eval',escribe='11800074')
                       if v['proc_psx']!='main'},'valor de objeto ausente')
        op,var,valor=e['guardas'][1]
        need(var=={'var':'11800074'} and p.calc(valor,{})==ausente and op=='!=',
             'Estado PSX de la cuerda inesperado')
        a.guardia(e,actual,[op,CUERDA,0],k,alternativa=f['nombre'])
        a.despues(k,218)

def jefe(a):
    if a.n=='demo18a':
        e=evento('d11c',tipo='demo',nombre='s1701a0.dmo')
        k,_=a.escena(e,225,traducir(e['guardas'][0]),fichero(e['nombre']))
        pre=a.despues(k,226)
        b=a.cuerpo(pre)
        salida=unico((u for u in b.by if b.by[u][1]>>4==7 and len(b.bytes(u))==5 and
                       b'area18a\0' in a.cuerpo(llamada(b,u)).src),'retorno a la azotea')
        # Equivalencia de manos vacías, sin modificar ni retirar inventario.
        desactivar=[]
        for clave,pal in [('1180001e',ITEM),('1180001c','1180012c')]:
            v=evento('d11c',tipo='eval',escribe=clave,proc_psx=e['retorno_psx'])
            need(p.calc(v['valor'],{})==-1,'Equipo PSX no vacío')
            desactivar.append(formula(['=',pal,0]))
            a.report(v,proc_gc=pre,escribe_gc=pal,valor_gc=0)
        a.poner(pre,salida,b''.join(desactivar)+b.bytes(salida))
    elif a.n=='demo19a':
        e=evento('s11h',tipo='demo',nombre='s1702a0.dmo',proc_psx='main')
        a.escena(e,228,['&&',traducir(e['guardas'][0]),['>=',G,228]],fichero(e['nombre']))
        f=evento('s11h',tipo='demo',nombre='s1704a0.dmo',proc_psx='main')
        t=f['guardas'][0]
        # El otro camino PSX llama a la misma película directamente desde
        # el procedimiento de victoria. La unión no requiere la marca extra.
        alterna=unico((v for v in seleccionar('s11h',tipo='demo',nombre=f['nombre'])
                       if v['proc_psx']!='main'),'salida alternativa del jefe')
        need(alterna['sector']==f['sector'] and t[0]=='&&','Montaje de victoria diferente')
        a.escena(f,230,traducir(t[1]),fichero(f['nombre']))
        e=evento('s11h',tipo='radio',modo='c',canal=14112)
        a.radio(e,230,232,233)
    else:
        e=evento('s11e',tipo='radio',modo='c',proc_psx='main',canal=14112)
        fin=evento('s11e',tipo='eval',proc_psx='main',escribe=P,valor=194)
        cond=traducir(e['guardas'][0])
        need(fin['guardas']==e['guardas'],'Falta avance de ascensor')
        a.guardia(e,cond,['>',cond[2],G],filtro=formula(['=',G,H[fin['valor']]]),fin_gc=H[fin['valor']])

def nieve(a):
    if a.n=='area20a':
        for freq in (14180,14152):
            a.registro_fase('s12a',freq)
        # PSX separa el fin de cámara (45) y la voz (60). En PAL ambos
        # coinciden en 90. Conservar la cámara y desplazar solo la llamada.
        voces=[v for v in seleccionar('s12a',tipo='radio',modo='c',canal=14085) if v['proc_psx']!='cce3']
        v=voces[0]
        need(len(voces)==2 and len({(e['voz_psx'],e['espera']) for e in voces})==1,'Dos avisos distintos')
        camara=unico({e.get('espera') for e in seleccionar('s12a',tipo='salto',proc_psx=v['proc_psx'])
                      if e.get('espera')},'fin de cámara')
        r=unico((x for x in a.refs if x['kind']=='c' and x['frequency']==v['canal'] and
                 x['callback'] in a.rangos),'radio tras cámara')
        k=r['procedure']
        b=a.cuerpo(k)
        pc=unico(b.find(bytes.fromhex(r['command_hex'])),'llamada en la nieve')
        padre=unico((u for u in b.by[pc][4] if b.ident(u)==bytes.fromhex('a79265')),'actor de espera')
        need(option('t',literal(2*camara)) in b.bytes(padre) and v['espera']>camara,
             'Duración de cámara incompatible')
        demora=2*(v['espera']-camara)
        nuevo=command(b.ident(padre),[hash24(0xbd685b),hash24(0xa900aa)],
                      [option('t',literal(demora)),option('e',block(b.bytes(pc)))])
        a.poner(k,pc,nuevo)
        a.report(v,proc_gc=k,fin_camara_gc=2*camara,espera_gc=2*v['espera'],demora_gc=demora)
    else:
        e=evento('s12a',tipo='radio',modo='c',canal=14112)
        estado=evento('s12a',tipo='eval',proc_psx=e['proc_psx'],escribe=P)
        need(e['retorno_psx'] and estado['valor']==197,'Falta retorno de radio')
        a.radio(e,241,H[estado['valor']],H[estado['valor']])

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_ps is not None,'Falta leer el tramo intermedio de ambos CD')
    a=Sala(name,raw)
    if name in ('area17e','area18a','area19a'):
        azotea(a)
        return a.salir()
    {'12':cueva,'13':mantis,'14':paso,'15':prision,'16':celda,'17':torres,'18':jefe,'19':jefe,'20':nieve}[name[4:6]](a)
    return a.salir()

def celda(a):
    contactos=[e for e in seleccionar('s03c',tipo='radio',modo='c',canal=14085)
               if 'retorno_psx' in e and e['activacion']==5]
    need(len(contactos)==2,'Llamadas posteriores al interrogatorio distintas')
    contactos.sort(key=lambda e:e['guardas'][0][2])
    inicio,repeticion=contactos
    for v in contactos:
        avance=evento('s03c',tipo='eval',escribe=P,proc_psx=v['proc_psx'])
        need(avance['guardas']==v['guardas'] and avance['valor']==v['guardas'][0][2],
             'La radio PSX no cierra el paso')
    if a.n=='area16a':
        demo=evento('s03c',tipo='demo',nombre='s1405b0.dmo')
        pred=traducir(demo['guardas'][0])
        k=unico((k for k in a.rangos if k!='main' and formula(pred) in a.raw[slice(*a.rangos[k])]),
                'visita a la celda')
        a.guardia(demo,pred,['&&',pred[2],pred[1]],k)
        salto=evento('s03c',tipo='salto',proc_psx='main',salto=repeticion['proc_psx'])
        exterior,recibida=map(traducir,salto['guardas'])
        need(a.cuerpo(k).find(formula(exterior)),'Fase de cautiverio diferente')
        real=unico((r for r in a.refs if r['kind']=='c' and r['frequency']==repeticion['canal']
                    and r['callback'] in a.rangos),'segunda llamada en la celda')
        actor=real['procedure']
        # La primera voz en GC sale del reproductor de la demo. Se mantiene la
        # exclusión hasta su retorno para que no se pisen ambas llamadas.
        previa=traducir(inicio['guardas'][0])
        anterior=['&&',['>=',G,previa[2]],recibida[2]]
        nueva=['&&',['!',0,previa],recibida]
        a.guardia(salto,anterior,nueva,k,filtro=proc(actor))
        fin=traducir(repeticion['guardas'][0])
        b=a.cuerpo(actor)
        need(fin==recibida[1] and b.find(formula(['=',G,fin[2]])),'Retorno inesperado de radio')
        espera=unico(b.find(option('t',literal(600))),'espera de la segunda llamada')
        a.poner(actor,espera,option('t',literal(repeticion['espera']*2)))
        a.guardia(repeticion,['<=',G,185],fin,actor,
                  filtro=literal(repeticion['canal']),espera_gc=2*repeticion['espera'],
                  radio_gc=actor,retorno_gc=real['callback'])
        return
    escena=evento('s03c',tipo='demo',nombre='s1400a0.dmo')
    _,k,selector=a.selector(178)
    need(fichero(escena['nombre']) in a.cuerpo(k).src,'Escena previa a la radio no identificada')
    pre=a.despues(k,179)
    b=a.cuerpo(pre)
    real=unico((r for r in a.refs if r['kind']=='c' and r['frequency']==inicio['canal']
                and r['callback'] in a.rangos and a.cuerpo(r['callback']).find(formula(['=',G,181]))),
               'retorno de la primera llamada')
    actor=real['procedure']
    llamada_gc=unico(b.find(proc(actor)),'llamada del modo historia')
    pasos=b.kids[b.by[llamada_gc][4][-1]]
    i=pasos.index(llamada_gc)
    need(i>=2 and b.bytes(pasos[i-2])==formula(['=',G,180]),'Galería y campaña se confundirían')
    preparar_radio=llamada(b,pasos[i-1])
    need(preparar_radio in a.rangos and not a.b.find(formula(['==',G,180])),
         'Fase de reentrada ya ocupada')
    salto=evento('s03c',tipo='salto',proc_psx='main',salto=inicio['proc_psx'])
    fase,test=map(traducir,salto['guardas'])
    need(test==traducir(inicio['guardas'][0]) and test[2]==181,'Salto al aviso PSX distinto')
    cond=['&&',['&&',fase,test],['>=',G,179]]
    a.poner(pre,llamada_gc,command(g.IF_COMMAND,[formula(cond),block(proc(actor))]))
    dest=command(g.IF_COMMAND,[formula(['==',G,179]),block(proc(pre))],
                 [option('e',block(proc(preparar_radio),proc(actor)))])
    a.reentrada(selector,cond,dest)
    # Si el jugador cedió en la tortura, GC usa un segundo selector dentro
    # de la primera rama. Los tres pasos de su montaje siguen teniendo
    # prioridad y la misma reentrada se ofrece al terminar esos pasos.
    sub=unico((u for u in a.b.by if a.b.ident(u)==g.IF_COMMAND and selector in a.b.by[u][4]
              and formula(['==',G,188]) in a.b.bytes(u) and formula(['==',G,197]) in a.b.bytes(u)),
              'rama alternativa de la tortura')
    a.reentrada(sub,cond,dest)
    a.report(inicio,entrada_gc=pre,predicado_gc=cond,radio_gc=actor,retorno_gc=real['callback'],
             fin_gc=test[2],tiempo_nativo=True)

def azotea(a):
    if a.n=='area17e':
        registros=seleccionar('s11i',tipo='radio',modo='b',proc_psx='main')
        for r in registros:
            if not r['guardas']: continue
            t=traducir(r['guardas'][0])
            need(t[0]=='<' and t[1]==G,'Registro posterior a la cornisa no reconocido')
            a.guardia(r,t,['>',t[2],t[1]],filtro=b'b'+literal(r['canal']))
        canales=seleccionar('s11i',tipo='radio',modo='o',proc_psx='main')
        need(len(canales)==3 and len({str(x['guardas']) for x in canales})==1,
             'Grupo de contactos de la cornisa desconocido')
        t=traducir(canales[0]['guardas'][0])
        u=a.encontrar('main',t)
        ramas=a.b.bytes(a.b.by[u][4][-1])
        need(all(literal(v['canal']) in ramas for v in canales),'Falta un contacto en la cornisa')
        a.guardia(canales[0],t,['&&',t[2],t[1]],canales=[v['canal'] for v in canales])
        return
    if a.n=='area18a':
        e=evento('s11c',tipo='eval',proc_psx='main',escribe=P,valor=182)
        salto=unico((v for v in seleccionar('s11c',tipo='salto',proc_psx='main')
                     if v['guardas']==e['guardas'] and v.get('espera')),'entrada a la torre')
        op,pre,final=e['guardas'][0]
        # El actor de cámara que en PSX escribe 181 deja en GC un bit de
        # finalización. No inferir el progreso solo de la sala cargada.
        marca=evento('s11c',tipo='eval',escribe=P,valor=181)
        need(op=='&&' and pre[0]=='&&' and pre[1]==['<=',marca['valor'],{'var':P}]
             and any(formula(['=','1402040c',1]) in a.raw[slice(*r)] for r in a.rangos.values()),
             'No se pudo identificar la marca de cámara')
        flag=['==','1402040c',1]
        anterior=['&&',['&&',flag,traducir(final)],['!=',V['1180002a'],-1]]
        actual=['&&',['&&',flag,traducir(pre[2])],traducir(final)]
        espera=salto['espera']
    else:
        e=evento('s11h',tipo='eval',proc_psx='main',escribe=P,valor=185)
        anterior=traducir(e['guardas'][0])
        actual=['>',anterior[2],G]
        espera=e['espera']
    fase=H[e['valor']]
    k=unico((k for k,r in a.rangos.items() if formula(anterior) in a.raw[slice(*r)]
             and formula(['=',G,fase]) in a.raw[slice(*r)]),'escena de azotea')
    b=a.cuerpo(k)
    pc=a.encontrar(k,anterior,filtro=formula(['=',G,fase]))
    grupo=b.kids[b.by[pc][4][-1]][1]
    tiempos=[u for u in b.find(option('t',literal(70))) if grupo in b.by[u][4]]
    # Mantener sincronizados fundido y salto de escena. No tocar el contador
    # de la IA del Hind ni las rutinas posteriores a la victoria.
    ids=[hash24(0x25d14b),hash24(0xbd685b)]
    need(len(tiempos)==2 and all(h in b.bytes(b.by[u][4][-1]) for u,h in zip(tiempos,ids))
         and formula(['=',G,fase]) in b.bytes(b.by[tiempos[1]][4][-1]),
         'El fundido y el cambio de escena no corresponden')
    for u in tiempos:
        a.poner(k,u,option('t',literal(espera*2)))
    a.guardia(e,anterior,actual,k,filtro=formula(['=',G,fase]),espera_psx=espera,
              espera_previa_gc=70,espera_gc=espera*2,fin_gc=fase)
