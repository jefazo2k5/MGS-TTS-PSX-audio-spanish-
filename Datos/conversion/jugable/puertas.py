"""Modo opcional de tarjeta manual para parejas de mensajes nativos comprobados."""
from pathlib import Path
import json,re
from functools import lru_cache
from Narrativa_S22.darpa_stage_patch import TRAP,hash24,need,command,block,option,sha
from Narrativa_S22 import gcl_principal as g
from reglas.reglas import _table
from historia.gcl import Body,formula,edit_procedure,edit_main
from radio_pal import number
GCL=0x06180720
HERE=Path(__file__).resolve().parent
CH=bytes.fromhex('a79265')
MSG=bytes.fromhex('c72238')
ENTRA=['==','43','0618dd88']
OTRO=['!=','42','0642d5f6']
TARJETA=['==','1180012e',18]
PROCS=('bca133','63186a','63186d')
def si(test,yes,no=b''):
    return command(g.IF_COMMAND,[formula(test),block(yes)],[option('e',block(no))] if no else [])
def trampa(zona,puerta,flag=None):
    def msg(n):
        return command(MSG,[hash24(puerta),hash24(n),b'\x42'])
    original=si(ENTRA,msg(1),msg(2))
    seq=original
    if flag:
        def fijar(b):return formula(['=',flag,b])
        entrada=si(['&&',TARJETA,['==',flag,0]],fijar(1)+msg(1))
        salida=si(['==',flag,1],fijar(0)+msg(2))
        seq=si(OTRO,original,si(ENTRA,entrada,salida))
    return command(TRAP,[hash24(zona),hash24(63)],[option('m',hash24(63)),option('e',block(seq))])

def identificar(raw):
    meta,bounds=_table(raw)
    lista=[]
    for k in PROCS:
        if k not in bounds:continue
        d=raw[slice(*bounds[k])]
        body=Body(d)
        for u in body.kids[0]:
            if body.ident(u)!=CH:continue
            kids=body.kids[u]
            if len(kids)<3 or body.bytes(kids[0])!=hash24(0x42d7c8) or body.by[kids[1]][1]!=6:continue
            ident=number(d,body.by[kids[1]])
            niveles=[]
            for opt in kids[2:]:
                _,t,x,y,_=body.by[opt]
                if t>>4==5 and d[x]==99 and len(body.kids[opt])==1:
                    niveles.append(number(d,body.by[body.kids[opt][0]]))
            if len(niveles)!=1 or niveles[0] not in range(1,8):continue
            # Solo el registro normal contiguo. No se toca el del destino de escenas.
            v=body.by[u][3]
            if v not in body.kids[0] or body.ident(v)!=TRAP: continue
            zona=number(d,body.by[body.kids[v][0]])
            if zona is None or body.bytes(v)!=trampa(zona,ident):continue
            idx=len(lista)
            need(idx<32,'Más banderas de puerta que bits reservados')
            lista.append(dict(proc=k,sha=sha(d),offset=v,actor=ident,zona=zona,nivel=niveles[0],
                              flag=f'14{idx%8:02x}{0x1bf8+idx//8:04x}'))
    return lista

planes={}
def aplicar(disc,name,tag,raw):
    spec=planes[disc].get(name)
    if tag!=GCL or not spec:return raw,[]
    need(identificar(raw)==spec,'Plantilla de puertas incompatible '+name)
    # Incluye también referencias literales en datos de argumentos no estructurados.
    need(not re.search(rb'[\x10-\x2f][\x00-\x0f]\x1b[\xf5-\xff]',raw),
         'Posible solapamiento de memoria local en '+name)
    meta,bounds=_table(raw)
    main=raw[slice(*bounds['main'])]
    new=edit_main(raw,main)
    rows=[]
    for k in PROCS:
        links=[z for z in spec if z['proc']==k]
        if not links:continue
        _,bb=_table(new)
        a,b=bb[k]
        d=new[a:b]
        body=Body(d)
        edits={}
        for z in links:
            flag=z['flag']
            pos=z['offset']
            need(body.bytes(pos)==trampa(z['zona'],z['actor']),'Ancla de puerta inesperada')
            edits[pos]=formula(['=',flag,0])+trampa(z['zona'],z['actor'],flag)
            rows.append(dict(tipo='tarjeta_manual',procedimiento=k,puerta=hex(z['actor']),
                             zona=hex(z['zona']),nivel=z['nivel'],flag_local=flag))
        updated=body.change(edits)
        new=edit_procedure(new,k,updated)
        view=Body(updated)
        for z in links:
            need(len(view.find(trampa(z['zona'],z['actor'],z['flag'])))==1,'Trampa no única')
    need((len(new)-len(raw))%32==0 and rows,'Emisión inválida de puertas')
    return new,rows
