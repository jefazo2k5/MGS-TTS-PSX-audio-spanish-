"""python -B -m finales.pruebas_continuidad CD1.DIR CD2.DIR DVD1.dat DVD2.dat

Se ejecuta sobre los cuatro STAGE de entrada. Evalúa el bytecode de las
decisiones de campaña y comprueba la conservación del visor y la galería.
"""
import sys
from pathlib import Path
from itertools import product
from historia.gcl import Body, formula, proc, g
from Narrativa_S22 import stage_full as sf
from epilogo import uno, actores, opciones, referencia
from reglas.reglas import _table
from finales import P,F,G,R,p,TAG
from finales.selectores import pred
from finales import continuidad as c
import finales, secuencias, tramo2, jefes
from stage import convert


def salas(dvd,d):
    data = Path(dvd).read_bytes()
    nombres = {n for n,t in c.objetivos(d)}
    for fila in sf.stage_index(data):
        z = fila['name']
        if z not in nombres: continue
        for grupo,raw in sf._groups(data,fila):
            for r in grupo['resources']:
                if r['tag']==TAG: yield z,raw[r['offset']:r['end']]


def cuerpos(raw):
    return {k:Body(raw[slice(*r)]) for k,r in _table(raw)[1].items()}


def selector(b):
    pos = uno((u for u in b.by if b.ident(u)==g.IF_COMMAND and len(b.kids[u])>5
               and b.bytes(u).count(bytes.fromhex(G))>=4),'selector de prueba')
    ks = b.kids[pos]
    return [ks[:2]]+[b.kids[u] for u in ks[2:-2]]


def activar(b,ramas,estado):
    actos = [b.bytes(grupo) for u,grupo in ramas if pred(b.src,u,estado)]
    assert len(actos)<=1, (estado,'Dos ramas activas')
    return actos[0] if actos else None


def ejecutar(b,u,estado):
    """Toma las opciones if, elseif y else del temporizador o del actor."""
    if b.ident(u)==g.IF_COMMAND:
        kids = b.kids[u]
        if pred(b.src,kids[0],estado):
            yield from ejecutar(b,kids[1],estado)
            return
        for v in kids[2:-1]:
            if b.src[b.by[v][2]]==ord('i') and not pred(b.src,b.kids[v][0],estado): continue
            yield from ejecutar(b,b.kids[v][-1],estado)
            return
    elif b.by[u][1]>>4==8:
        for v in b.kids[u]: yield from ejecutar(b,v,estado)
    else:
        yield u


def verificar(z,antes,despues,fuente):
    original,salida = cuerpos(antes),cuerpos(despues)
    a,b = original['main'],salida['main']
    previo,nuevo = selector(a),selector(b)
    assert len(nuevo)==len(previo)+2
    # Fase, decisión y continuación PAL que corresponde al reproducir en campaña.
    esperadas = {'demo26a':{338:(1,['795729','be1682']),342:(0,['be1682'])},
                 'demo51a':{348:(None,['991407']),354:(None,['c8be47'])},
                 'demo51b':{356:(None,['e8ce86']),358:(None,['a6e88d'])}}
    esperadas['demo51c'] = esperadas['demo51a']
    contados = recuperadas = 0
    for fase,valor,galeria,visor in product(range(362),range(2),range(2),range(2)):
        estado = {G:fase,R:valor,'14040126':galeria,'198015e4':visor}
        pre = activar(a,previo,estado)
        post = activar(b,nuevo,estado)
        permitido,llamadas = esperadas[z].get(fase,(None,[]))
        if llamadas and permitido in (None,valor) and not (galeria or visor):
            assert not pre and post
            cuerpo = Body(post)
            timer = uno(actores(cuerpo,c.hash24(0xbd685b)),'espera de prueba')
            retorno = Body(uno(opciones(cuerpo,timer)['e'],'continuación'))
            salto = list(ejecutar(retorno,0,estado))
            resultado = [retorno.bytes(u) for u in salto if retorno.by[u][1]>>4==7]
            assert resultado==list(map(proc,llamadas)),(fase,valor,resultado)
            recuperadas += 1
        else:
            assert pre==post,(z,fase,valor,galeria,visor)
        contados += 1
    if z=='demo51b':
        for fila in fuente['ending']:
            estado = {G:{292:355,293:357}[fila['fase']],R:fila['valor'],
                      '14040126':0,'198015e4':0}
            paso = Body(activar(b,nuevo,estado))
            k = c._llamada(paso,paso.kids[0][0])
            escena = salida[k]
            pares = []
            for por_nombre in (0,1):
                estado['14060126'] = por_nombre
                actor = uno((u for u in ejecutar(escena,0,estado)
                             if escena.ident(u)==bytes.fromhex('a79265')),'actor del cierre')
                opciones_gc = opciones(escena,actor)
                if por_nombre:
                    assert opciones_gc['d'][0][2:]==c._archivo(fila)
                pares.append((opciones_gc['i'],referencia(opciones_gc['n'][0])))
            assert pares[0]==pares[1] and pares[0][1] in salida
    return contados,recuperadas


def probar(c1,c2,r1,r2):
    mods = (secuencias,finales,tramo2,jefes)
    for m in mods: m.preparar(Path(c1),Path(c2))
    fuente = c.preparar(c1,c2)
    casos = recuperadas = celda = fallos = 0
    for d,ruta in enumerate((r1,r2),1):
        vistos = set()
        for z,raw in salas(ruta,d):
            vistos.add((z,TAG))
            antes,_ = convert(d,z,TAG,raw,mods)
            despues,rep = c.aplicar(d,z,TAG,antes)
            assert c.aplicar(d,z,TAG,antes)==(despues,rep)
            assert c.aplicar(3-d,z,TAG,antes)==(antes,[])
            if z in c.PASOS:
                total,a = verificar(z,antes,despues,fuente)
                casos += total
                recuperadas += a
            else:
                assert antes==despues
            if z=='area16a':
                b = cuerpos(despues)['8f8802']
                u = uno(b.find(formula(rep[0]['visita'])),'condición PAL')
                for valor,n,v in product(range(2),range(6),range(6)):
                    psx = p.calc(fuente['s03c'],{F:valor,c.RONDA:n,c.VISITA:v})
                    pal = pred(b.src,u,{R:valor,c.N:n,c.V:v})
                    assert bool(psx)==bool(pal)
                    celda += 1
            cambios = {'area16a':(formula(['=',R,1]),formula(['=',R,0])),
                       'demo51b':(b's28_01f0\0',b's28_01e0\0'),
                       'ending':(bytes.fromhex('08d09ec8'),bytes.fromhex('08d19ec8')),
                       'area27a':(bytes.fromhex('08605f3b'),bytes.fromhex('08615f3b'))}
            if z in cambios:
                viejo,nuevo = cambios[z]
                assert viejo in antes
                try: c.aplicar(d,z,TAG,antes.replace(viejo,nuevo))
                except ValueError: fallos += 1
                else: raise AssertionError('No detectó una ruta dañada en '+z)
        assert vistos==c.objetivos(d)
    assert (casos,recuperadas,celda,fallos)==(11584,14,72,4)
    print(casos,'selecciones,',recuperadas,'reentradas,',celda,'estados de celda,',
          fallos,'alteraciones detectadas')


if __name__=='__main__': probar(*sys.argv[1:])
