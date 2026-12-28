"""Verifica los selectores y las llamadas de la salida PAL con las dos fuentes PSX."""
from pathlib import Path
import operator,itertools,sys
from functools import lru_cache
from radio_pal import number
from Narrativa_S22 import stage_full as sf
from . import preparar, objetivos, aplicar, cuerpo, pos, formula, hash24, G, p, need, g, proc
OPS={0xab:operator.eq,0xac:operator.ne,0xad:operator.lt,0xae:operator.le,0xaf:operator.gt,0xb0:operator.ge,
     0xb4:lambda x,y:bool(x or y),0xb5:lambda x,y:bool(x and y)}

@lru_cache(maxsize=256)
def leer(d):
    t,pc,end=g.token(d,0,len(d))
    need(t>>4==3 and end==len(d) and d[-1]==0xa0,'Expresión truncada')
    inst=[]
    while pc<end-1:
        tag,a,b=g.token(d,pc,end-1)
        if tag in (0x11,0x14,0x16,0x19):inst.append(d[pc:b].hex())
        elif tag in OPS:inst.append(OPS[tag])
        else:
            v=number(d,(pc,tag,a,b,()))
            need(v is not None,'Literal de prueba desconocido')
            inst.append(v)
        pc=b
    return tuple(inst)

def probar(d,fase,galeria=0,modo=0,otra=0):
    mem={G:fase,'14040126':galeria,'198015e4':modo,'140706c3':otra}
    stk=[]
    for op in leer(d):
        if callable(op):
            der=stk.pop();izq=stk.pop()
            stk.append(op(izq,der))
        else:stk.append(mem[op] if isinstance(op,str) else op)
    [q]=stk
    return bool(q)

def prueba(dvd,name,tag,raw,r):
    gc,filas=aplicar(dvd,name,tag,raw)
    b=cuerpo(gc)
    total=0
    for v in filas:
        tipo=v['tipo'].split('inicio_')[-1]
        if tipo=='fase_antes_radio':
            actor=cuerpo(gc,v['entrada'])
            z=pos(actor,formula(v['escritura_gc'])) if name!='area01a' else actor.find(formula(v['escritura_gc']))[0]
            nxt=actor.by[z][3]
            need(actor.ident(nxt)==bytes.fromhex('c92b08') and
                 int(v['packed'],16).to_bytes(4,'little') in actor.bytes(nxt),'Fase escrita tras radio')
            total+=1
        if tipo=='conducto':
            x=cuerpo(gc,v['entrada'])
            u=pos(x,formula(v['condicion_gc']))
            k=x.by[u][-1][-1]
            for f in range(18,70):
                inicial=p.calc(r['conductos'][v['destinos_psx'][0]]['cond'],{'1100000a':f})
                esperado=([0x509b16,0x5c9b16] if v['destinos_psx'][0]=='s02a' else [0x114912,0x914913])[int(not inicial)]
                rama=x.kids[k][1 if probar(x.bytes(u),f+9) else 2]
                need(hash24(esperado) in x.bytes(rama),'Destino de ventilación')
                total+=1
        if tipo in ('aterrizaje','aviso_hangar','ascensor'):
            x=cuerpo(gc,'8f8802') if tipo=='aterrizaje' else b
            u=pos(x,formula(v['condicion_gc']))
            for f in range(360):
                pred={'aterrizaje':14<=f<16,'aviso_hangar':f<33,'ascensor':f==7}[tipo]
                need(probar(x.bytes(u),f)==pred,'Desfase '+tipo)
                total+=1
    if name=='demo02a':
        call=pos(b,proc('282b77'))
        control=b.by[call][-1][-3]
        need(b.ident(control)==g.IF_COMMAND,'Selector de DEMO ausente')
        a=b.kids[control]
        lista=[a[:2]]+[b.kids[z] for z in a[2:-1]]
        for f,gal,modo,otra in itertools.product(range(360),range(2),range(2),range(2)):
            res=next(b.bytes(arm[-1]) for arm in lista if len(arm)==1 or probar(b.bytes(arm[0]),f,gal,modo,otra))
            esperado={7:'686ff3',9:'6873f3',11:'282b77',13:'687433',17:'687473'}.get(f)
            if not (gal or modo) and 9<=f<=13:
                indice=next(i for i,v in enumerate(r['d01a']) if p.calc(v['cond'],{'1100000a':f}))
                esperado=['6873f3','282b77','687433'][indice]
            if otra:esperado='6877f3'
            need((proc(esperado) in res) if esperado else res==b'\x81\0','Desvío en selector de DEMO')
            total+=1
    return total

def run(ps1,ps2,dvd1,dvd2):
    r=preparar(ps1,ps2)
    total=0
    for dvd,archivo in enumerate((dvd1,dvd2),1):
        vistos=set()
        for m,raw in sf.iter_gcx(Path(archivo).read_bytes()):
            n,t=m['name'],int(m['resource_tag'],16)
            if (n,t) not in objetivos(dvd):continue
            total+=prueba(dvd,n,t,raw,r)
            vistos.add((n,t))
        need(vistos==objetivos(dvd),'Faltan guiones PAL')
    return total

if __name__=='__main__':print(run(*sys.argv[1:]))
