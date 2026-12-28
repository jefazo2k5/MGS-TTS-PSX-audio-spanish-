"""Prueba in situ del compilador, sin emular física, entrada ni render.

python -m tramo1.pruebas STAGE.DIR STAGEcd2.DIR disc1/stage.dat disc2/stage.dat
"""
from pathlib import Path
import itertools,operator,json,sys
from functools import lru_cache
from Narrativa_S22 import stage_full as sf
from historia.gcl import Body,proc,formula,block,g,need
from reglas.reglas import _table
from radio_pal import number
from . import preparar,objetivos,aplicar,TAG,ref,cuerpo,unico,p,P,G,option,literal,parsed_stage

def binarios(file):
    data=Path(file).read_bytes()
    for reg in sf.stage_index(data):
        if reg['name'][4:6] not in ('02','20','04','05','06','07','08','09','10','11'):continue
        for group,b in sf._groups(data,reg):
            for r in group['resources']:
                if r['tag']==TAG:yield reg['name'],b[r['offset']:r['end']]
OPS={0xa2:lambda a,b:not b,0xab:operator.eq,0xac:operator.ne,0xad:operator.lt,
     0xae:operator.le,0xaf:operator.gt,0xb0:operator.ge,
     0xb4:lambda a,b:bool(a or b),0xb5:lambda a,b:bool(a and b)}
@lru_cache(maxsize=128)
def compilar(d):
    tag,i,end=g.token(d,0,len(d))
    need(tag>>4==3 and d[end-1]==0xa0 and end==len(d),'Expresión GCX inválida')
    ins=[]
    while i<end-1:
        tag,a,z=g.token(d,i,end-1)
        if tag==0x21:
            z=i+6
            need(d[i:z].hex()=='218002d8e5c4','Arma diferente')
            ins.append('SOCOM')
        elif tag in (0x11,0x14,0x19):ins.append(d[i:z].hex())
        elif tag in OPS:ins.append(OPS[tag])
        else:
            val=number(d,(i,tag,a,z,()))
            need(val!=None,'Memoria desconocida '+d.hex())
            ins.append(val)
        i=z
    return tuple(ins)
def valor(d,estado):
    stack=[]
    for op in compilar(d):
        if callable(op):
            b=stack.pop()
            stack.append(op(stack.pop(),b))
        elif isinstance(op,str):stack.append(estado[op])
        else:stack.append(op)
    [result]=stack
    return result
def condiciones(b,u):
    lista=[]
    for j in b.by[u][4]:
        if b.ident(j)!=g.IF_COMMAND:continue
        opciones=b.kids[j]
        if opciones[1] in b.by[u][4]:lista.append(b.bytes(opciones[0]))
        for opt in opciones[2:-1]:
            if opt in b.by[u][4] and len(b.kids[opt])==2:
                lista.append(b.bytes(b.kids[opt][0]))
    return lista
def asigna(b,k):
    return condiciones(b,unico(b,proc(k)))
def modo(fase,galeria=0,especial=0,survival=0):
    return {G:fase,'14040126':galeria,'198015e4':especial,'140100c4':survival}
def par(d,k,primera,segunda):
    b=cuerpo(d,k)
    [j]=b.find(bytes.fromhex(primera))
    [u]=[j for j in b.by[j][4] if b.ident(j)==g.IF_COMMAND]
    cond,then,other,_=b.kids[u]
    need(bytes.fromhex(primera) in b.bytes(then) and bytes.fromhex(segunda) in b.bytes(other),
         'Destinos de armería invertidos')
    return b.bytes(cond)
def pruebas(z,d,n):
    total=0
    def igual(a,b):
        nonlocal total
        need(a==b,'Decisión incorrecta en '+n+' '+repr((a,b)))
        total+=1
    if n=='area04a':
        b=cuerpo(d,'1cfa9f')
        for s,cb in (('s02a','df69ac'),('s02b','bca487')):
            [pred]=asigna(b,cb)
            for fase,socom,ya in itertools.product(range(0,100),(-1,0,1,7),(0,1)):
                v={P:fase-5,'11800022':socom,'1403005d':ya,'1407005d':ya}
                esperado=all(p.calc(t,v) for t in z[s]['tests'])
                igual(valor(pred,{G:fase,'SOCOM':socom,'19000258':ya,'1900025c':ya}),esperado)
    if n.endswith('04a'):
        b=cuerpo(d,'main')
        refs=parsed_stage(d,n)['references']
        u=unico(b,ref(refs,z['conducto'],0x40a07c2,'main'))
        pred=condiciones(b,u)[-2]
        for x,y in itertools.product((0,1),repeat=2):
            igual(valor(pred,{'14050854':x,'14050096':y}),p.calc(z['conducto']['tests'][-1],{'14010081':x,'14050081':y}))
    if n=='area06a':
        for k,primera,segunda,t in [('af523f','06710efe','06720ebe',z['s04a']['test']),
                                   ('1cfa9f','06720e80','06720e82',z['s04a']['44bd']['test'])]:
            pred=par(d,k,primera,segunda)
            for fase in range(10,400):igual(valor(pred,{G:fase}),p.calc(t,{P:fase-9}))
    if n=='area06b':
        b=cuerpo(d,'8f8802')
        for x,cb in zip(z['s04b'],('f22d5b','504949')):
            # El primer cargador se usa también en la entrada a la trampa.
            [u]=[u for u in b.find(proc(cb)) if len(b.by[u][4])==4]
            [pred]=condiciones(b,u)
            for fase,a,c,r in itertools.product(range(10,400),(0,1),(0,1),(0,1)):
                igual(valor(pred,modo(fase,a,c,r)),p.calc(x['test'],{P:fase-9}) and not (a or c or r))
        b=cuerpo(d,'9adf15')
        u=unico(b,formula(['=',G,48]))
        igual(len(b.by[u][4]),3)
        igual(len(b.find(option('t',literal(2*z['s04b'][1]['t'])))),2)
    if n.endswith('07a'):
        b=cuerpo(d,'6b1aa6')
        [pred]=condiciones(b,unico(b,formula(['=',G,67])))
        br=cuerpo(d,'9f6ea6')
        cmd=ref(parsed_stage(d,n)['references'],z['s02c'],0x30b288a,'9f6ea6')
        replay=condiciones(br,unico(br,cmd))[0]
        for fase in range(10,400):
            igual(valor(pred,{G:fase}),p.calc(z['s02d_base']['test'],{P:fase-9}))
            igual(valor(replay,{G:fase}),p.calc(z['s02c']['tests'][0],{P:fase-9}))
    if n=='area08a':
        b=cuerpo(d,'8f8802')
        for x,cb in zip(z['s05a'],('14957c','bdf444')):
            pred=asigna(b,cb)
            for fase,a,c in itertools.product(range(10,400),(0,1),(0,1)):
                igual(all(valor(t,modo(fase,a,c)) for t in pred),p.calc(x['test'],{P:fase-9}) and not(a or c))
        b=cuerpo(d,'f3d259')
        u=unico(b,formula(['=',G,74]))
        igual(len(b.by[u][4]),4)
        igual(b.kids[b.by[u][4][-1]][0],u)
    if n=='demo08a':
        [pred]=asigna(cuerpo(d,'main'),'686bff')
        for fase,a,c in itertools.product(range(10,400),(0,1),(0,1)):
            igual(valor(pred,modo(fase,a,c)),fase==76 or (fase==77 and not(a or c)))
    if n=='area09a':
        b=cuerpo(d,'main')
        cmd=ref(parsed_stage(d,n)['references'],z['s06a'],0x3033ef2,'main')
        u=unico(b,cmd)
        pred=condiciones(b,u)[-1]
        for dentro,visto,carga,cortada in itertools.product((0,1),repeat=4):
            gc={'1400001c':visto,'14070019':dentro,'140706c3':carga,'14050019':cortada}
            psx={'140700f8':visto,'1405006e':carga,'14050037':cortada}
            igual(valor(pred,gc),bool(dentro and p.calc(z['s06a']['tests'][0],psx)))
        igual(any(b.by[j][4][-1] in b.by[u][4] for j in b.find(option('t',literal(z['s06a']['t']*2)))),True)
    if n.endswith('10a'):
        if n=='area10a':
            reloj=formula(['=','19000330','198015d4'])
            b=cuerpo(d,'77b059')
            igual(b.kids[0][:2],[unico(b,formula(['=',G,125])),unico(b,reloj)])
            igual(cuerpo(d,'71cbbe').find(reloj),[])
            [pred]=asigna(cuerpo(d,'8f8802'),'71cbbe')
        else:[pred]=asigna(cuerpo(d,'main'),'20b0d7')
        for fase,a,c in itertools.product(range(10,400),(0,1),(0,1)):
            igual(valor(pred,modo(fase,a,c)),fase==(125 if n=='area10a' else 126) and not(a or c))
    if n.endswith('11a'):
        if n=='area11a':
            a=cuerpo(d,'267488')
            pred=asigna(a,'0633c5')[-1]
            b=cuerpo(d,'0633c5')
            igual(len(b.find(option('t',literal(z['s08a']['t']*2)))),1)
        else:[pred]=asigna(cuerpo(d,'main'),'6fd84b')
        for fase in range(400):
            flags={'1404013e':int(fase>=80),'1406013e':int(fase>=82)}
            igual(valor(pred,modo(fase)),p.calc(z['s08a']['tests'][0],flags))
    if n in ('area02a','area09a','area20a','demo02a','demo09a','demo20b'):
        camion(z,d,n,igual)
    need(total>0,'Recurso sin prueba '+n)
    return total

def decidir(b,j,estado):
    ks=b.kids[j]
    if valor(b.bytes(ks[0]),estado):return ks[1]
    for opt in ks[2:-1]:
        ramas=b.kids[opt]
        if len(ramas)==1 or valor(b.bytes(ramas[0]),estado):return ramas[-1]

def camion(scripts,d,n,igual):
    puntos=['02','09','20']
    ids=['s01a','s06a','s12c']
    cajas=[16,22,23]
    origen=puntos.index(n[4:6])
    sc=scripts['camion'][ids[origen]]
    if n.startswith('area'):
        b=cuerpo(d,'2ee609')
        cb=unico(b,proc('b78c9f'))
        anc=[k for k in b.by[cb][4] if b.ident(k)==g.IF_COMMAND]
        es_caja=[k for k in anc if bytes.fromhex('1180012e') in b.bytes(b.kids[k][0]) and
                 '110006ce' not in b.bytes(b.kids[k][0]).hex()]
        [es_caja]=es_caja
        cond=b.bytes(b.kids[es_caja][0])
        tiempo=b.bytes(b.kids[anc[-1]][0])
        for fase,equipo in itertools.product((0,75,78,79,240,241,242,243,244,245,280,399),range(45)):
            permitido=(equipo in cajas and equipo!=cajas[origen] and
                       not(origen==1 and equipo==23 and fase<243))
            ok=valor(cond,{'1180012e':equipo,G:fase})
            igual(ok,permitido)
            if not ok:
                rama=decidir(b,es_caja,{'1180012e':equipo,G:fase})
                igual(b.bytes(rama),block(formula(['=','190006e0',0])))
        for cuenta in range(500):
            igual(valor(tiempo,{'190006e0':cuenta}),cuenta>2*sc['t'])
        if origen==2:
            [prev]=[j for j in anc if bytes.fromhex(G) in b.bytes(b.kids[j][0])]
            igual(valor(b.bytes(b.kids[prev][0]),{G:244}),False)
            igual(valor(b.bytes(b.kids[prev][0]),{G:245}),True)
        actor=cuerpo(d,'9ffde0')
        clip=b'demo'+(puntos[origen]+'ab'[origen==2]).encode()+b'\0'
        igual(actor.src.count(clip),2)
        igual(cuerpo(d,'f6cd01').src.count(clip),2)
    else:
        b=cuerpo(d,'6ba1cd')
        estado={'140406c3':int(origen==0),'140506c3':int(origen==1),'140606c3':int(origen==2)}
        root=unico(b,formula(['==','140406c3',1]))
        rama=decidir(b,b.by[root][4][-1],estado)
        [j]=[k for k in b.kids[rama] if b.ident(k)==g.IF_COMMAND]
        for etapa in sc['rutas']:
            dest=ids.index(etapa['destino'])
            obj=cajas[dest]
            puerta=decidir(b,j,dict(estado,**{'1180012e':obj}))
            [llamada]=[u for u in b.kids[puerta] if b.by[u][1]>>4==7]
            destino=b.bytes(llamada)[1:4][::-1].hex()
            loader=cuerpo(d,destino)
            igual(loader.bytes(loader.kids[0][1]),formula(['=','1180012e',obj]))
            igual(loader.src.count(('area'+puntos[dest]+'a').encode()+b'\0'),2)
            igual(len(loader.find(option('d',literal(2 if dest==2 else 1)))),2)

def prueba(a,b,gc1,gc2):
    scripts=preparar(a,b)
    informe={}
    for disc,file in enumerate((gc1,gc2),1):
        faltan=set(objetivos(disc))
        for n,d in binarios(file):
            new,rows=aplicar(disc,n,TAG,d)
            if (n,TAG) not in faltan:
                need(new==d and not rows,'Guion ajeno modificado')
                continue
            need(d!=new and rows and set(_table(d)[1])==set(_table(new)[1]),'Recurso inválido')
            informe[str(disc)+'/'+n]=dict(decisiones=pruebas(scripts,new,n),filas=len(rows),delta=len(new)-len(d))
            faltan.remove((n,TAG))
        need(not faltan,'Recursos ausentes '+repr(faltan))
    return dict(resultados=informe,decisiones=sum(x['decisiones'] for x in informe.values()),
                filas=sum(x['filas'] for x in informe.values()))
if __name__=='__main__':print(json.dumps(prueba(*sys.argv[1:]),indent=2))
