"""python -B -m suministros.pruebas STAGE.DIR STAGEcd2.DIR stage1.dat stage2.dat [--compilado]

Sin la opción final se aplica este módulo a los STAGE recibidos y se reconstruyen
en memoria. Con --compilado se inspecciona el resultado final del instalador.
"""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
import suministros as m
from Narrativa_S22 import stage_full as sf
from historia.gcl import Body, formula, PROG, g
from reglas.reglas import _table
from tramo2.pruebas import ejecutar
from stage import rebuild, assets

def _procs(raw):
    return {k:raw[slice(*bounds)] for k,bounds in _table(raw)[1].items()}

def _dificultad(b,args):
    # La primera rama de dificultad cuelga de IF y las cuatro siguientes de -i.
    for u in args[0][4]:
        if b.by[u][1]>>4==5 and b.src[b.by[u][2]]==ord('i'):
            pred=b.bytes(b.kids[u][0])
            break
    else:
        sel=next(u for u in args[0][4] if b.ident(u)==g.IF_COMMAND)
        pred=b.bytes(b.kids[sel][0])
    return next(d for d in (10,20,30,40,50) if pred==formula(['==','11800018',d]))

def _verificar(n,r):
    ps=_procs(r)
    b=Body(ps[m.s.SUELO])
    calls=list(m.s.llamadas(b.src))
    grupos=Counter((_dificultad(b,args),k) for k,_,args,_ in calls)
    cont=0
    for a in m.RUTA[n][1]:
        nombre,k,old,mun,_=m.ARMAS[a]
        [(datos,u)]=m.s.plantilla(ps[k])
        assert datos==(2,old[1],{0:12,3:4,9:5,4:1}[a],old[3])
        assert all(grupos[d,k]==1 for d in (10,20,30,40,50))
        actor=Body(ps[k])
        inicio=actor.kids[0][0]
        pred,si,no,_=actor.kids[inicio]
        assert si in actor.by[u][4] and bytes.fromhex(mun)[::-1] in actor.bytes(no)
        for saldo in (-1,0,1,25):
            assert ejecutar(actor,pred,{'218002d8e5'+m.literal(old[1]).hex():saldo})==(saldo==-1)
            cont+=1
    if n=='area06a':
        controles=[]
        for k,pos,args,f in calls:
            if k not in ('5e6852','482894'):continue
            si=next(q for q in reversed(args[0][4]) if b.ident(q)==g.IF_COMMAND)
            controles.append(b.kids[si][0])
        assert len(controles)==15
        for u,fase,ver,superv,galeria,visor in product(controles,(0,159,160,161,162,163,165,233),(0,1),(0,1),(0,1),(0,1)):
            estado={PROG:fase,m.s.VER:ver,'140100c4':superv,'14040126':galeria,'198015e4':visor}
            assert bool(ejecutar(b,u,estado))==bool(ver and (superv or galeria or visor or fase>=162))
            cont+=1
    if n=='area17a':
        for d in (10,20,30,40,50):
            assert grupos[d,'058c9b']==9 and grupos[d,'9d94f0']==0
            assert grupos[d,'5fdda6']==1 and grupos[d,'8a425d']==7
            cont+=1
        [(ficha,_)]=m.s.plantilla(ps['058c9b'])
        assert ficha[:3]==(1,18,25)
        [(cuerda,_)]=m.s.plantilla(ps['5fdda6'])
        assert cuerda[:3]==(0,20,1)
    if n=='area17e':
        controles=b.find(formula(['<=',m.PSG,10]))
        assert len(controles)==10 and all(grupos[d,'019da3']==1 for d in (10,20,30,40,50))
        for u,balas in product(controles,range(-1,43)):
            assert ejecutar(b,u,{m.PSG:balas})==(balas<=10)
            cont+=1
    return cont

def _continuaciones(dvd,data,fuente,torres,compilado):
    # Confirmación cruzada de los procedimientos que quedan fuera de las
    # salas editadas. La entrega del arma y el acceso al siguiente combate
    # deben usar el mismo índice de inventario y los mismos hitos.
    from historia.gcl import proc
    from radio_pal import parsed_stage
    names={'demo15a'} if dvd==1 else {'area17c','area17d','area18a','area19a'}
    for r in sf.stage_index(data):
        n=r['name']
        if n not in names:continue
        [raw]=[raw for grp,blob in sf._groups(data,r) for tag,raw in assets(blob,grp) if tag==m.s.GCL]
        ps=_procs(raw)
        if n=='demo15a':
            info=fuente['area06a']
            [radio]=[e['radio'] for e in torres['s10a']['escenas']
                     if e.get('radio',{}).get('escribe')==info['fase_psx']]
            [pal]=[r for r in parsed_stage(raw,n)['references'] if r['procedure']=='512b59'
                   and r['kind']=='c' and r['frequency']==radio['canal']]
            assert proc(pal['procedure']) in ps['769175']
            assert formula(['=',PROG,info['fase_gc']]) in ps[pal['callback']]
        if n=='area17c':
            control=['==','1180012e',20]
            assert formula(['&&',control,['<',PROG,220]]) in ps['8f8802'] or (
                not compilado and formula(control) in ps['8f8802'])
        if n=='area17d':
            assert formula(['=','21800368f1d5',0]) in ps['1cfa9f']
        if n=='area18a':
            inv='218002d8e5c8'
            cam=['==','1402040c',1]
            fase=['<',PROG,225]
            actual=['&&',['&&',cam,['>=',inv,0]],fase]
            previo=['&&',['&&',cam,fase],['!=',inv,-1]]
            assert formula(actual) in ps['1cfa9f'] or (
                not compilado and formula(previo) in ps['1cfa9f'])
        if n=='area19a':
            # Reserva nativa del Hind. Conservar su lectura de saldo cero,
            # la entrega de diez misiles y el bucle de comprobación.
            reserva=ps['4d01fd']
            assert bytes.fromhex('218002d8e5c8c1ab') in reserva
            assert bytes.fromhex('0639053e5266c25269c8526ecb') in reserva
            assert proc('4d01fd') in reserva
        names.remove(n)
    assert not names

def comprobar_disco(disc,data,fuente,enlaces,compilado=True):
    objetivos=m.objetivos(disc)
    vistas=set()
    casos=0
    for r in sf.stage_index(data):
        n=r['name']
        if (n,m.s.GCL) not in objetivos:continue
        [raw]=[raw for grp,blob in sf._groups(data,r) for tag,raw in assets(blob,grp) if tag==m.s.GCL]
        assert m.aplicar(disc,n,0,raw)==(raw,[])
        casos+=_verificar(n,raw)
        vistas.add((n,m.s.GCL))
    assert vistas==objetivos
    _continuaciones(disc,data,fuente,enlaces,compilado)
    return casos

def probar(c1,c2,d1,d2,modo=None):
    assert modo in (None,'--compilado')
    import torres
    fuente=m.preparar(c1,c2)
    enlaces=torres.preparar(c1,c2)
    casos=0
    for disc,f in enumerate((d1,d2),1):
        data=Path(f).read_bytes()
        objetivos=m.objetivos(disc)
        if modo is None:
            data,rep=rebuild(data,disc,[m])
            assert rep['recursos_modificados']==len(objetivos)
            print('DVD',disc,'recursos releídos',rep['recursos_releidos'])
        casos+=comprobar_disco(disc,data,fuente,enlaces,modo is not None)
        del data
    print('Evaluaciones de recogida',casos)
if __name__=='__main__':probar(*sys.argv[1:])
