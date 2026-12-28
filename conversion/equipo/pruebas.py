"""Interpreta las escrituras emitidas y coteja el resto de GCX byte a byte."""

from pathlib import Path
from functools import lru_cache
import operator,itertools,json,sys
from Narrativa_S22 import stage_full as sf
from historia.gcl import Body,g,formula,block,need,PROG
from reglas.reglas import _table
from radio_pal import number,parsed_stage
from . import (preparar,objetivos,aplicar,TAG,JEFES,ARMAS,OBJETOS,
               RACION,DIF_GC,MAX_GC,indices,_curar)
from rel import verificar_rel

# Lee el flujo real del disco PAL, incluidas rutas de llamadas. El comando de
# recuperación se modela con el límite que el REL comprueba al actualizar.
OPS={0xab:operator.eq,0xac:operator.ne,0xad:operator.lt,0xae:operator.le,
     0xaf:operator.gt,0xb0:operator.ge,0xb5:lambda a,b:bool(a and b)}

def verificar_motor(path):
    d=Path(path).read_bytes()
    verificar_rel(d)
    fijos={0x468910:0x0086e21f,0x3b6574:0x38600076,0x3b6590:0xa8040782,
           0x3b6594:0x7c001a14,0x3b6598:0xb0040782,0x3e07c0:0xa81e0782,
           0x3e07c4:0xa8630124,0x3e07c8:0x7c001800,0x3e07d0:0xb07e0782,
           0x3e07ec:0xa81e0782,0x3e07f8:0xb0030122,0x6c8c0:0xa9230124,0x3a70f8:0xb37f001a}
    for off,w in fijos.items():
        need(d[off:off+4]==w.to_bytes(4,'big'),'Acceso a la vida de PAL no reconocido')
    return len(fijos)

def scripts(file):
    d=Path(file).read_bytes()
    for reg in sf.stage_index(d):
        if reg['name'] not in {*JEFES,'area16a'}:continue
        for group,b in sf._groups(d,reg):
            for r in group['resources']:
                if r['tag']==TAG:yield reg['name'],b[r['offset']:r['end']]
def partes(d):
    return {k:d[a:b] for k,(a,b) in _table(d)[1].items()}

@lru_cache(maxsize=256)
def leer(d):
    t,i,end=g.token(d,0,len(d))
    need(t>>4==3 and d[end-1]==0xa0 and end==len(d),'Expresión incompleta')
    inst=[]
    while i<end-1:
        tag,a,z=g.token(d,i,end-1)
        if tag==0x21:
            z=i+6
            need(0xc1<=d[i+5]<=0xff,'Índice no literal')
            inst.append(d[i:z].hex())
        elif tag in (0x11,0x14,0x19):inst.append(d[i:z].hex())
        elif tag==0xb6:inst.append('=')
        elif tag in OPS:inst.append(OPS[tag])
        else:
            x=number(d,(i,tag,a,z,()))
            need(type(x)==int,'Literal desconocido')
            inst.append(x)
        i=z
    return tuple(inst)

def ejecutar(b,pos,mem):
    def evalua(d):
        stack=[]
        def valor(v):return mem[v] if type(v)==str else v
        for tok in leer(d):
            if callable(tok):
                der=valor(stack.pop())
                stack.append(tok(valor(stack.pop()),der))
            elif tok=='=':
                der=valor(stack.pop())
                mem[stack.pop()]=der
                stack.append(der)
            else:stack.append(tok)
        [r]=stack
        return valor(r)
    for k in b.kids[pos]:
        if b.by[k][1]==0:break
        if b.by[k][1]>>4==3:
            evalua(b.bytes(k))
        elif b.ident(k)==g.IF_COMMAND:
            test,then,*alts=b.kids[k]
            if evalua(b.bytes(test)):ejecutar(b,then,mem)
            else:
                for opt in alts[:-1]:
                    ks=b.kids[opt]
                    if len(ks)==1 or evalua(b.bytes(ks[0])):
                        ejecutar(b,ks[-1],mem)
                        break
        elif b.bytes(k)==_curar():
            mem['vida']=min(mem[MAX_GC],mem['vida']+mem[MAX_GC])
        else:raise ValueError('Acción inesperada en el bloque de equipo')

def diferencia(antes,despues,n):
    _,_,k=JEFES[n]
    a,b=partes(antes),partes(despues)
    need(set(a)==set(b) and [key for key in a if a[key]!=b[key]]==[k],
         'Se ha tocado otro procedimiento')
    for r in (antes,despues):sf.parse_gcx_payload(r)
    def voces(raw):return [(x['procedure'],x['command_hex']) for x in parsed_stage(raw,n)['references']]
    need(voces(antes)==voces(despues),'Cambio de códec')
    src=Body(b[k])
    [u]=[j for j in src.by if src.ident(j)==g.IF_COMMAND and
         formula(['==','140100c4',0])[1:-1] in src.bytes(src.kids[j][0]) and
         bytes.fromhex('21800320e5') in src.bytes(j) and
         bytes.fromhex('198015e4') in src.bytes(src.kids[j][0])]
    parent=src.by[u][4][-1]
    _,_,lo,hi,_=src.by[parent]
    rev=block(src.src[lo:u],src.src[u+len(src.bytes(u)):hi-1])
    need((rev if parent==0 else src.change({parent:rev}))==a[k],
         'No se conserva íntegro el código del motor')
    nivel=JEFES[n][1]
    if nivel not in ('init','s10a'):
        need(src.src[u+len(src.bytes(u)):].startswith(_curar()),'Se perdió la cura de victoria')
    return Body(block(src.bytes(u)))

def estado(dif):
    mem={MAX_GC:100,DIF_GC:dif,'140100c4':0,'14040126':0,'198015e4':0,PROG:5,'vida':15}
    for v in {*ARMAS,*OBJETOS}:
        _,actual,cap=indices(v)
        mem[actual]=-1 if v in ARMAS else 0
        mem[cap]=72
    return mem

def casos(b,x):
    n=0
    for dif,ps in ((10,0),(20,0),(30,1),(40,2),(50,3)):
        for vida,stock in itertools.product((100,125,150,175,200,225,250,275,300),(-1,0,1,2,3,7,30,101,452)):
            mem=estado(dif)
            mem[MAX_GC]=vida
            for v in {*ARMAS,*OBJETOS}:
                _,actual,cap=indices(v)
                mem[actual]=max(stock,0) if v in OBJETOS else stock
                mem[cap]=max(72,stock)
            esperado=dict(mem)
            nuevo=x['vida_gc']
            if vida<nuevo or (vida==100 and nuevo==100):
                esperado[MAX_GC]=nuevo
                for v,m in {**x['topes_psx'],RACION:x['raciones'][ps]}.items():
                    _,actual,cap=indices(v)
                    if mem[actual]<=m:esperado[cap]=m
                if x['nivel']==6:esperado['vida']=nuevo
            ejecutar(b,0,mem)
            need(mem==esperado,'Inventario, dificultad o vida incorrectos '+x['origen_psx'])
            n+=1
    for key,v in [('140100c4',1),('14040126',1),('198015e4',1),(DIF_GC,60),(DIF_GC,0)]:
        mem=estado(30)
        mem[key]=v
        antes=dict(mem)
        ejecutar(b,0,mem)
        need(mem==antes,'Cambio de equipo fuera de partida')
        n+=1
    if x['nivel']==1:
        mem=estado(30)
        mem[PROG]=6
        antes=dict(mem)
        ejecutar(b,0,mem)
        need(mem==antes,'Reinicio de inventario después del inicio')
        n+=1
    return n

def probar(a,b,d1,d2,rel=None):
    info=preparar(a,b)
    out={}
    if rel:out['instrucciones_rel']=verificar_motor(rel)
    tot=0
    idx={}
    bloques={}
    for disc,file in enumerate((d1,d2),1):
        wanted=objetivos(disc)
        for nombre,d in scripts(file):
            if nombre=='area16a':
                # Las doce relaciones entre inventario y máximo se cotejan
                # en el procedimiento original de restitución de equipo.
                body=Body(partes(d)['eb495f'])
                for v in {*ARMAS,*OBJETOS}:
                    alias,actual,cap=indices(v)
                    need(len(body.find(formula(['=',actual,cap])))==1,'Índice no confirmado '+alias)
                    idx[alias]=(actual,cap)
            nuevo,rows=aplicar(disc,nombre,TAG,d)
            if (nombre,TAG) not in wanted:
                need(nuevo==d and not rows,'Cambio en un DVD o zona sin campaña')
                continue
            wanted.remove((nombre,TAG))
            bloque=diferencia(d,nuevo,nombre)
            x=info[JEFES[nombre][1]]
            tot+=casos(bloque,x)
            bloques[x['nivel']]=bloque
        need(not wanted,'No se probaron todos los guiones')
    need(len(idx)==12 and len(bloques)==9,'Prueba sin equipo o victorias')
    # Recorrer los nueve hitos conservando la misma memoria entre ambos discos.
    for dif in (10,20,30,40,50):
        mem=estado(dif)
        for nivel in range(1,10):
            ejecutar(bloques[nivel],0,mem)
            need(mem[MAX_GC]==75+25*nivel,'Escalón de vida incorrecto')
            tot+=1
    out.update(pruebas=tot,indices=len(idx),niveles=len(bloques),dvd=[len(objetivos(i)) for i in (1,2)])
    return out
if __name__=='__main__':print(json.dumps(probar(*sys.argv[1:]),indent=2))
