"""Emula sobre los bytes compilados la entrada y salida de cada sensor."""
import itertools
from . import puertas as p
from radio_pal import number
from reglas.reglas import _table
def check(ok):
    if not ok: raise AssertionError('Fallo de prueba de puertas')

def emular(z):
    # Evaluador independiente de los bytes de las expresiones emitidas.
    flag=z['flag']
    raw=p.block(p.formula(['=',flag,0]),p.trampa(z['zona'],z['actor'],flag))
    body=p.Body(raw)
    reg={flag:1}
    def ex(i):
        _,_,a,b,_=body.by[i]
        stk=[]
        while a<b:
            h,x,y=p.g.token(raw,a,b)
            if h==160: break
            if h in (171,172,181,182):
                right=stk.pop(); left=stk.pop()
                if h==182:reg[left]=right;stk.append(right)
                else:
                    l=reg.get(left,left)
                    val={171:l==right,172:l!=right,181:bool(l and right)}[h]
                    stk.append(int(val))
            elif h>>4==1:stk.append(raw[a:y].hex())
            elif h>>4==4:stk.append(reg[h&15])
            else:stk.append(number(raw,(a,h,x,y,())))
            a=y
        check(len(stk)==1)
        return stk[0]
    def ejecutar(i,events):
        for k in body.kids[i]:
            t=body.by[k][1]
            if t==0:break
            if t>>4==3:ex(k);continue
            kids=body.kids[k]
            if body.ident(k)==p.MSG:
                check(number(raw,body.by[kids[0]])==z['actor'])
                events.append((number(raw,body.by[kids[1]]),reg[2]))
            elif body.ident(k)==p.g.IF_COMMAND:
                if ex(kids[0]):ejecutar(kids[1],events)
                elif len(kids)>3:ejecutar(body.kids[kids[2]][0],events)
            else:raise AssertionError
    init,trap,_=body.kids[0]
    cb=body.kids[body.kids[trap][-2]][0]
    player=0xf6d542
    def step(entity,enter,card):
        reg[2]=entity;reg[3]=0x88dd18 if enter else 0x346d94;reg['1180012e']=card
        events=[]
        ejecutar(cb,events)
        return events
    for card,other in itertools.product((0,17,18,42),(0,17,18,42)):
        ex(init);check(reg[flag]==0)
        check(step(player,False,card)==[])
        check(step(player,True,card)==([(1,player)] if card==18 else []))
        check(step(123,True,other)==[(1,123)])
        check(step(player,True,card)==[])
        check(step(123,False,other)==[(2,123)])
        check(step(player,False,other)==([(2,player)] if card==18 else []))
        check(reg[flag]==0 and step(player,False,card)==[])
        check(step(player,True,18)==[(1,player)])
        ex(init)
        check(step(player,False,18)==[])


def verificar(disco,nombre,dst):
    lista=p.planes[disco].get(nombre,[])
    if not lista:return
    bb=_table(dst)[1]
    for z in lista:
        emular(z)
        check(dst[slice(*bb[z['proc']])].count(p.trampa(z['zona'],z['actor'],z['flag']))==1)
