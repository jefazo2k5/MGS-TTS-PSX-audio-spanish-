"""Verificación transversal del selector de códec manual sin deducirlo de una lista de voces."""
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body,need,PROG,formula,g,sf
from reglas.reglas import _table
from radio_pal import number
from historia.origen import vars_of
from functools import lru_cache

# Identificadores de funciones, jamás offsets de las conversaciones.
P='1100000a'
PARES={'00f9':'0201e6','e42a':'35447c','5a77':'32c45d','db13':'011085'}
def extraer(ruta):
    data=Path(ruta).read_bytes()
    [r]=[x for x in p.stage_index(data) if x[0]=='s06a']
    [raw]=[raw for k,e,raw in p.iter_stage(data,*r) if k=='ea54' and e==b'g']
    s=p.Reader(raw).script()
    rows={}
    for proc,target in PARES.items():
        [cmd]=s[proc]['commands']
        sec=[]
        for arm in cmd['branches']:
            a=arm['commands']
            t=p.decode_expr(arm['test']['hex']) if 'test' in arm else None
            if t is not None:need(vars_of(t)=={P},'Selector depende de otro estado')
            if a:
                [x]=a
                need(x['cmd']=='radio','El registro de llamada incluye efectos no previstos')
                freq,voice=x['options']['b']
                sec.append((t,(freq,voice),bool(x['options'].get('p'))))
            else:sec.append((t,None,False))
        rows[target]=tuple(sec)
    return rows

def preparar(cd1,cd2):
    a=extraer(cd1)
    need(a==extraer(cd2),'Difieren los selectores de frecuencia de PSX')
    return a
def limites(t):
    if t is None or t=={'var':P}:return []
    if type(t)==int:return [t]
    return limites(t[1])+limites(t[2])
def traducir(t,tabla):
    if t=={'var':P}:return PROG
    if type(t)==int:return tabla[t]
    return [t[0],traducir(t[1],tabla),traducir(t[2],tabla)]
def leer_valor(expr):
    # La primera constante de un comparador simple y el extremo alto de su rango.
    d=expr
    vals=[]
    while d:
        if d.startswith(bytes.fromhex(PROG)):d=d[4:]
        elif d[0] in (0xab,0xad,0xae,0xb5,0xa0):d=d[1:]
        elif d[0]>=192:vals.append(d[0]-193);d=d[1:]
        elif d[0] in (1,2):
            end=4-d[0]
            vals.append(int.from_bytes(d[1:end],'little'));d=d[end:]
        else:raise ValueError('Selector con otro tipo de expresión')
    return vals
def comparar(programa,sec):
    b=Body(programa)
    u=b.kids[0][0]
    need(b.ident(u)==g.IF_COMMAND and b.kids[0][1:]==[len(programa)-1],'Procedimiento compuesto')
    kids=b.kids[u]
    ramas=[kids[:2]]+[b.kids[x] for x in kids[2:-1]]
    need(len(ramas)==len(sec),'Número de ramas distinto')
    tabla={};llamadas=[];calc=[]
    for (t,radio,ret),ks in zip(sec,ramas):
        if t is not None:
            pos,blk=ks
            _,_,a,z,_=b.by[pos]
            for x,y in zip(limites(t),leer_valor(programa[a:z]),strict=True):
                need(tabla.setdefault(x,y)==y,'El hito tiene dos traducciones')
            need(formula(traducir(t,tabla))==b.bytes(pos),'La condición PAL no coincide')
        else:[blk]=ks
        calc.append(t)
        if radio is None:
            need(len(b.kids[blk])==1,'El hueco PSX dispara otro registro PAL')
            continue
        [c]=b.kids[blk][:-1]
        args=b.kids[c]
        need(b.bytes(args[0])==bytes.fromhex('06cbcb4a'),'La rama no invoca la radio')
        op=args[1];keys=b.kids[op]
        need(b.src[b.by[op][2]]==ord('b') and len(keys)==2+int(ret),'Registro de códec incompatible')
        freq,packed=[number(b.src,b.by[k]) for k in keys[:2]]
        need(freq==radio[0] and packed is not None,'Frecuencia distinta')
        llamadas.append(dict(call=radio[1]&0xffffff,packed=packed,frecuencia=freq))
    order=sorted(tabla)
    need([tabla[k] for k in order]==sorted(set(tabla.values())),'Hitos de códec no monótonos')
    for valor in range(295):
        hits=[k for k,t in enumerate(calc) if t is not None and p.calc(t,{P:valor})]
        need(len(hits)==1 or (not hits and calc[-1] is None),'Intervalo PSX ambiguo')
    return tabla,llamadas,len(sec)
def verificar(datos,ps):
    vistos={};hitos={};resultado={'salas':{},'llamadas':[],'excepciones':[]}
    for r in sf.stage_index(datos):
        if not r['name'].startswith('area'):continue
        for grupo,blob in sf._groups(datos,r):
            for item in grupo['resources']:
                if item['tag']!=0x06180720:continue
                raw=blob[item['offset']:item['end']]
                try:_,bounds=_table(raw)
                except ValueError:continue
                for target,sec in ps.items():
                    if target not in bounds:continue
                    programa=raw[slice(*bounds[target])]
                    if programa not in vistos:
                        try:
                            tabla,calls,n=comparar(programa,sec)
                        except (ValueError,KeyError,IndexError) as error:
                            resultado['excepciones'].append([r['name'],target,str(error)])
                            continue
                        for h,v in tabla.items():need(hitos.setdefault(h,v)==v,'Cambio de hito entre salas')
                        vistos[programa]=n
                        for call in calls:
                            if call not in resultado['llamadas']:resultado['llamadas'].append(call)
                    resultado['salas'].setdefault(r['name'],{})[target]=vistos[programa]
    resultado['hitos']=hitos
    return resultado
