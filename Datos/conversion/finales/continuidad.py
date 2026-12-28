"""Conserva la decisión de la celda hasta el último par de escenas y los créditos.

Se ejecuta después de finales, tramo2 y jefes. Lee ambas copias PSX, contrasta
las salidas de la tortura y compila el selector de demo51b. Si se vuelve a
abrir el guion durante la espera de un fotograma, reanuda el retorno que dejó
esa fase. No activa de nuevo la película, ni altera las búsquedas del visor.
"""
from pathlib import Path
from copy import deepcopy
from historia.origen import items, tests
from historia.gcl import Body, formula, proc, option, block, g, edit_main, edit_procedure, need
from Narrativa_S22.darpa_stage_patch import hash24
from reglas.traducir import literal
from reglas.reglas import _table
from finales import P, F, G, R, TAG, p, _archivo, _actor, _llamada
from epilogo import uno, actores, opciones, referencia, cuerpos, escritura, condicion

RONDA, VISITA = '12000065', '12000066'
N, V = '19000060', '12000059'
MODO = ['&&', ['!=','14040126',1], ['==','198015e4',0]]
# Fases transitorias escritas por los retornos de las DEMO de PAL.
# Se identifica cada retorno desde el selector y la opción -n del actor.
PASOS = {'demo26a': ((337,338,1),(341,342,0)),
         'demo51a': ((347,348,None),(353,354,None)),
         'demo51c': ((347,348,None),(353,354,None)),
         'demo51b': ((355,356,None),(357,358,None))}
_fuente = None


def objetivos(disc):
    rutas = {1:{'area16a'}, 2:{'area27a','ending',*PASOS}}
    return {(n,TAG) for n in rutas.get(disc,())}


def _interrogatorio(s):
    actor = uno((c for c,_ in items(s['7197']) if c['cmd']=='chara'
                 and c['args']==[58888,8650]),'actor PSX de interrogatorio')
    opts = actor['options']
    need(opts['c']==[{'var':RONDA}],'Cambió el contador de la celda')
    salidas = []
    for opcion in ('e','s'):
        k = uno(opts[opcion],'salida de interrogatorio')['proc']
        cs = s[k]['commands']
        if opcion=='s':
            need(escritura(cs[0])==['=',{'var':F},1],'Ceder no activa la decisión de PSX')
            cs = cs[1:]
        rama = uno(cs[0]['branches'],'primera ronda')
        need(cs[0]['cmd']=='if' and condicion(rama)==['==',{'var':RONDA},0] and not rama['commands'],
             'Condición inesperada antes del contador')
        cs = cs[1:]
        need([x['cmd'] for x in cs]==['eval','sound','proc','delay']
             and escritura(cs[0])==['=',{'var':RONDA},['+',{'var':RONDA},1]],
             'Ronda PSX sin avance')
        espera = cs[-1]['options']
        fin = uno(espera['p'],'retorno de celda')['proc']
        carga = s[fin]['commands'][-1]
        need(carga['cmd']=='load' and carga['args']==['s03c'],'Salida PSX fuera de la celda')
        salidas.append(dict(proc_psx=k, retorno=fin, espera=uno(espera['t'],'espera PSX')))
    need(salidas[0]['espera']==salidas[1]['espera']==35 and
         salidas[0]['retorno']==salidas[1]['retorno'],'Retornos PSX de tortura distintos')
    return salidas


def _visita(s):
    v = uno((p.decode_expr(t) for x,ruta in items(s['main'])
             if escritura(x)==['=',{'var':VISITA},1]
             for t,si in ruta if si and F in t),'primera visita en la celda')
    need(v==['&&',['||',['==',{'var':RONDA},2],{'var':F}],['==',{'var':VISITA},0]],
         'Visita de PSX con condición desconocida')
    return v


def _huida(s):
    filas = [(c,guardas) for c,guardas in items(s['main'])
             if c['cmd']=='chara' and c['args']==[46202,25534]]
    out = []
    for valor in (0,1):
        actor = uno((x for x,c in filas if tests(c,283,valor)),'acompañante PSX')
        need(actor['options']['c']==[valor] and actor['options']['p']==[-4500,0,3000],
             'Acompañante de PSX distinto al salir de la base')
        out.append(valor)
    return out


def _ultimas(s):
    ramas = uno((x['branches'] for x in s['main']['commands'] if x['cmd']=='if'
                 and any(condicion(r)==['==',{'var':P},292] for r in x['branches'])),
                'entrada al epílogo PSX')
    filas = []
    for fase, rama in zip((292,293),ramas[:2],strict=True):
        need(condicion(rama)==['==',{'var':P},fase] and
             [escritura(x) for x in rama['commands'] if x['cmd']=='eval'][0]
             ==['=',{'var':P},fase+1],'Falta avance del epílogo PSX')
        for valor in (0,1):
            evento, pruebas = uno(((x,c) for x,c in items(s['main'])
                                   if x['cmd']=='demo' and tests(c,fase,valor)),
                                  'escena del epílogo')
            test, lado = pruebas[-1]
            eleccion = p.decode_expr(test)
            need(eleccion==['==',{'var':F},0] and lado==(valor==0),
                 'El epílogo PSX cambia de acompañante')
            opt = evento['options']
            k = uno(opt['p'],'retorno del epílogo')['proc']
            fin = uno(s[k]['commands'],'acción del epílogo')
            need((fase==292 and fin['cmd']=='restart') or
                 (fase==293 and fin['cmd']=='load' and fin['args']==['roll']),
                 'El epílogo PSX no llega a los créditos')
            filas.append(dict(fase=fase, valor=valor, retorno_psx=k,
                              eleccion=eleccion if lado else ['!',0,eleccion],
                              fichero=uno(opt['f'],'DEMO PSX'), sector=uno(opt['s'],'sector PSX')))
    need(len({x['fichero'] for x in filas})==4,'Escenas repetidas en el cierre de PSX')
    return filas


def _cd(path):
    data = Path(path).read_bytes()
    lectores = {'s03b':_interrogatorio,'s03c':_visita,'s19a':_huida,'ending':_ultimas}
    out = {}
    for fila in p.stage_index(data):
        z = fila[0]
        if z not in lectores: continue
        claves = ('ea54','a242') if z=='ending' else ('ea54',)
        datos = [lectores[z](p.Reader(raw).script()) for k,t,raw in p.iter_stage(data,*fila)
                 if t==b'g' and k in claves]
        need(len(datos)==len(claves) and datos[0]==datos[-1],'Variantes de PSX distintas en '+z)
        out[z] = datos[0]
    need(set(out)==set(lectores),'Faltan decisiones de la ruta PSX')
    return out


def preparar(cd1,cd2):
    global _fuente
    _fuente = None
    a,b = _cd(cd1),_cd(cd2)
    for x,y in zip(a['ending'],b['ending'],strict=True):
        need(x['sector']==-1 and y['sector']>0,'Sectores de cierre PSX incorrectos')
        x['sector'] = y['sector']
    need(a==b,'Decisiones distintas entre CD')
    _fuente = b
    return deepcopy(b)


def _celda(bs):
    b = bs['325b8c']
    actor = uno(actores(b,hash24(0x96a1ec)),'actor de tortura PAL')
    opts = opciones(b,actor)
    need(opts['c']==[bytes.fromhex(N)],'Ronda PAL distinta')
    for valor, destino in enumerate(('e','s')):
        k = referencia(uno(opts[destino],'retorno de tortura PAL'))
        cuerpo = bs[k]
        aumento = bytes.fromhex('3c'+N+N+'c2a4b6a0')
        estados = [formula(['=',R,1])]*valor + [aumento,formula(['=','190003ec',1])]
        need([cuerpo.bytes(u) for u in cuerpo.kids[0][:len(estados)]]==estados and
             cuerpo.src.count(bytes.fromhex(R))==valor,
             'El retorno PAL cambia la decisión o el contador')
        t = 2*_fuente['s03b'][valor]['espera']
        temporizador = uno(actores(cuerpo,hash24(0xbd685b)),'retorno de la tortura')
        need(opciones(cuerpo,temporizador)['t']==[literal(t)],'Duración de salida de la tortura')
    def traducir(x):
        if type(x)==int: return x
        if isinstance(x,dict): return {F:R,RONDA:N,VISITA:V}[x['var']]
        return [x[0],traducir(x[1]),traducir(x[2])]
    pred = traducir(_fuente['s03c'])
    b = bs['8f8802']
    u = uno(b.find(formula(pred)),'visita en la celda PAL')
    padre = b.by[u][4][-1]
    need(b.ident(padre)==g.IF_COMMAND and b.bytes(b.kids[padre][1])==block(formula(['=',V,1])),
         'El actor de la celda no programa la visita')
    return [dict(decision=R, visita=pred, espera_gc=t)]


def _salida(bs):
    b = bs['a26bcc']
    ramas = [u for u in actores(b,hash24(0x3d24f7)) if b.bytes(b.kids[u][1])==hash24(0x2c157f)]
    need(len(ramas)==2 and len(bs['main'].find(proc('a26bcc')))==1,'Salida PAL sin dos acompañantes')
    for i,actor in enumerate(ramas):
        opts = opciones(b,actor)
        padre = uno((x for x in b.by[actor][4] if b.ident(x)==g.IF_COMMAND),'decisión de huida')
        need(b.bytes(b.kids[padre][0])==formula(['==',0,R]) and b.kids[padre][i+1] in b.by[actor][4]
             and opts['c']==[literal(_fuente['s19a'][i])] and opts['p'][::2]==[literal(-4500),literal(3000)]
             and opts['e']==[bytes.fromhex('08605f3b')],'Acompañante incorrecto en la huida')
    need(len(bs['c016a2'].find(b'\x07\x08area27b\0'))==2,'Huida PAL sin carrera')
    return [dict(acompanantes=_fuente['s19a'], destino='area27b')]


def _creditos(raw):
    # Las tres pantallas previas a los créditos tienen procedimientos con
    # hash repetido. Comprobar las seis variantes, incluida la castellana.
    tabla = cuerpos(raw)
    def cuerpo(k): return uno(tabla[k],'procedimiento '+k)
    b = cuerpo('main')
    u = uno(b.find(proc('1e18b0')),'inicio de créditos')
    padre = b.by[u][4][-2]
    need(b.ident(padre)==g.IF_COMMAND and
         b.bytes(b.kids[padre][0])==formula(['==','198015e4',1]) and
         b.bytes(b.kids[padre][2])==option('e',block(proc('c89ecf'))),
         'La campaña PAL no entra en los créditos')
    for k,destino in [('c89ecf','c89ed0'),('c89ed0','c89ed1'),('c89ed1','1e18b0')]:
        need(len(tabla[k])==6,'Falta una variante de créditos PAL')
        for b in tabla[k]:
            actor = uno(actores(b,hash24(0x2bbe3c)),'pantalla de créditos')
            need(referencia(uno(opciones(b,actor)['p'],'destino de pantalla'))==destino,
                 'Se perdió un retorno en los créditos')
    b = cuerpo('8bf7cd')
    u = uno(b.find(proc('67da5a')),'salida de campaña al recuento')
    padre = uno((x for x in b.by[u][4] if b.ident(x)==g.IF_COMMAND),'salida de los créditos')
    need(b.bytes(b.kids[padre][0])==formula(['==','198015e4',1]) and
         b.bytes(b.kids[padre][2])==option('e',block(proc('67da5a'))) and
         len(cuerpo('67da5a').find(proc('7016ca')))==1,'Salida PAL sin recuento de campaña')
    b = cuerpo('7016ca')
    u = uno(b.find(formula(['==',R,1])),'recuento del final')
    padre = b.by[u][4][-1]
    for valor,marca in enumerate(('1405014f','1404014f')):
        pc = uno(b.find(formula(['=',marca,1])),'marca de final')
        need(b.kids[padre][2-valor] in b.by[pc][4],'Se ha invertido la marca del final')
    return [dict(variantes=6, pantallas=3, destino='7016ca')]


def _retorno(bs,k,fase):
    b = bs[k]
    # Actor con el nombre del archivo y actor de reproducción por sector.
    nombres = actores(b,hash24(0x0ae380))
    sectores = actores(b,hash24(0x33a20f))
    need(len(nombres)==len(sectores)==2,'Falta una variante PAL de la escena '+k)
    for a,d in zip(nombres,sectores):
        rama = b.by[a][4][-2]
        need(b.ident(rama)==g.IF_COMMAND and rama in b.by[d][4] and
             opciones(b,a)['i']==opciones(b,d)['i'],'Sectores PAL de escena incompatibles')
    variantes = nombres+sectores
    nombres = {referencia(uno(opciones(b,a)['n'],'retorno de escena')) for a in variantes}
    nombre = uno(nombres,'retorno compartido')
    cb = bs[nombre]
    timer = uno(actores(cb,hash24(0xbd685b)),'espera después de la escena')
    need(cb.bytes(cb.kids[0][0])==formula(['=',G,fase]) and
         cb.kids[0][-2]==timer and opciones(cb,timer)['t']==[literal(1)],
         'La fase no corresponde al retorno '+nombre)
    return nombre, cb, timer


def _demos(z,bs,raw):
    main = bs['main']
    selector = uno((u for u in main.by if main.ident(u)==g.IF_COMMAND and
                    main.bytes(u).count(bytes.fromhex(G))>=4 and len(main.kids[u])>5),
                   'selector de '+z)
    cierre = main.kids[selector][-2]
    need(main.bytes(cierre)==option('e',block()),'Hay una salida predeterminada en '+z)
    entradas, cambios, filas = [],{},[]
    # Identificar la escena a través de su posición en el selector. El módulo
    # finales ya compiló los predicados externos de demo26a y demo51a/c.
    opciones_if = [main.kids[selector][1]] + [
        main.kids[u][1] for u in main.kids[selector][2:-2]]
    for inicio,fase,valor in PASOS[z]:
        patron = formula(['==',G,inicio])[1:-1]
        grupo = uno((u for u in opciones_if if patron in main.bytes(
                     main.kids[selector][0] if u==opciones_if[0] else
                     main.kids[main.by[u][4][-1]][0])),'rama de escena '+str(inicio))
        k = _llamada(main,uno(main.kids[grupo][:-1],'activación de escena'))
        nombre,cb,timer = _retorno(bs,k,fase)
        if z=='demo51b':
            fuente = [x for x in _fuente['ending'] if x['fase']==(292 if inicio==355 else 293)]
            need(all(bs[k].src.count(_archivo(x))==1 for x in fuente),
                 'Se ha omitido o duplicado una de las dos escenas finales')
            cambios[k] = _actor(bs[k],fuente)
            filas.extend(dict(x,entrada_gc=k,fase_gc=inicio,retorno_gc=nombre,
                              dmo_gc=_archivo(x)[:-1].decode()) for x in fuente)
        esperado = {338:'be1682',342:'be1682',348:'991407',354:'c8be47',
                    356:'e8ce86',358:'a6e88d'}[fase]
        need(esperado in bs and any(timer in cb.by[u][4] for u in cb.find(proc(esperado))),
             'Falta el avance de escena '+nombre)
        if z=='demo26a':
            need(len(bs[esperado].find(b'\x07\x08area27a\0'))==2,'Escena sin huida')
        else:
            need(bs[esperado].find(formula(['=',G,350 if fase==348 else fase+1])),
                 'Escena sin avance intermedio')
        # Solo el temporizador pendiente. La limpieza de la DEMO ya se hizo
        # antes de la pausa. A 338 la rama de Meryl entra por la radio.
        pred = ['==',G,fase]
        if valor is not None: pred = ['&&',pred,['==',R,valor]]
        pred = ['&&',pred,MODO]
        entradas.append(option('i',formula(pred),block(cb.bytes(timer))))
        filas.append(dict(reentrada=fase,condicion=pred,retorno_gc=nombre,siguiente=esperado))
    if z=='demo51b':
        need(bs['522cf8'].find(b'\x07\x07ending\0') and
             main.bytes(main.by[uno(main.find(formula(['==',G,359])),'fase de créditos')][4][-1])
             ==option('i',formula(['==',G,359]),block(proc('522cf8'))),
             'El montaje ya no carga los créditos')
    elif z in ('demo51a','demo51c'):
        need(len(bs['7f9eed'].find(b'\x07\x08demo51b\0'))==4 and
             len(bs['7f9eed'].find(b'\x07\x08otc_dmo\0'))==2,'No se llega al cierre correcto')
    out = edit_main(raw,main.change({cierre:b''.join(entradas)+main.bytes(cierre)}))
    for k,src in cambios.items(): out = edit_procedure(out,k,src)
    return out,filas


def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc): return raw,[]
    need(_fuente is not None,'Falta preparar las dos rutas de final')
    if name=='ending': return raw,_creditos(raw)
    bs = {k:Body(raw[slice(*r)]) for k,r in _table(raw)[1].items()}
    if name=='area16a': return raw,_celda(bs)
    if name=='area27a': return raw,_salida(bs)
    salida,cambios=_demos(name,bs,raw)
    if __debug__:
        from .pruebas_continuidad import verificar
        try:
            casos,recuperadas=verificar(name,raw,salida,_fuente)
        except AssertionError as fallo:
            raise ValueError('Selector de campaña o galería distinto en '+name) from fallo
        need(casos==2896 and recuperadas==(2 if name=='demo26a' else 4),
             'Prueba de retorno incompleta en '+name)
    return salida,cambios
