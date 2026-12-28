"""Traduce al selector PAL las dos ramas de d18a y s20a y las llamadas de paso.

Se empareja cada .dmo del GCX de PSX con la opción -d del actor PAL. El GCX
de PSX determina el sentido de cada bifurcación y si se debe llamar al códec.
"""
from pathlib import Path
from copy import deepcopy
from historia.gcl import Body, formula, edit_main, edit_procedure, proc, option, block, g, command
from reglas.reglas import _table
from Narrativa_S22.darpa_stage_patch import need
from psx import gcx_psx as p
from radio_pal import parsed_stage

P,F='1100000a','1403005c'
G,R='118015de','14000044'
# Las fases de emisión GC y los valores a los que salta el callback PAL son
# distintos. Por ejemplo, 338 inicia la llamada y 340 cierra el códec.
FASES={273:330,275:333,278:337,279:338,281:341,286:350,288:351,290:353}
TAG=0x06180720
DISC2={'demo26a':'d18a','demo51a':'s20a','demo51c':'s20a'}
_fuente=None

def objetivos(disc):
    return {(n,TAG) for n in DISC2} if disc==2 else set()

def _unico(seq,motivo):
    v=list(seq)
    need(len(v)==1,'Finales, '+motivo+' ('+str(len(v))+')')
    return v[0]

def _cond(rama):
    return p.decode_expr(rama['test']['hex'])

def _conjuncion(guardas):
    expr=guardas[0]
    for g2 in guardas[1:]:
        expr=['&&',expr,g2]
    return expr

def _pal(test):
    if type(test)==int: return test
    if isinstance(test,dict): return {P:G,F:R}[test['var']]
    op,l,r=test
    need(op in ('==','!=','<','>','>=','<=','&&','||','!'),'Operador PSX inesperado')
    a,b=_pal(l),_pal(r)
    if a==G: b=FASES[b]
    if b==G: a=FASES[a]
    return [op,a,b]

def _leer(script,zona):
    def escribir(cs):
        return [p.decode_expr(x['hex'])[2] for c in cs if c['cmd']=='eval'
                for x in c['args'] if x.get('writes')==P]
    def visitar(cs,guardas,anotadas,pila):
        for c in cs:
            if c['cmd']=='if':
                for rama in c['branches']:
                    if 'test' in rama:
                        t=_cond(rama)
                    else:
                        need(len(c['branches'])==2,'La elección de tortura no es binaria')
                        t=['!',0,_cond(c['branches'][0])]
                    visitar(rama['commands'],guardas+[t],anotadas+escribir(rama['commands']),pila)
            elif c['cmd']=='proc':
                k=c['proc']
                need(len(pila)==1 and k in script,'Salto psx final sin resolver')
                seq=script[k]['commands']
                visitar(seq,guardas,anotadas+escribir(seq),pila+[k])
            elif c['cmd'] in ('radio','demo'):
                fase=_unico((t[2] for t in guardas if t[:2]==['==',{'var':P}]),'fase PSX')
                eleccion=[t for t in guardas if F in str(t)]
                pred=_conjuncion(guardas)
                evento=dict(fase=fase,origen_psx=zona+'/'+pila[-1],pc=c['at'],
                            test=pred,eleccion=eleccion[0] if eleccion else None,
                            tipo=c['cmd'],escribe=anotadas)
                opt=c['options']
                cb=opt['p'][0]['proc']
                need(cb in script,'Falta continuación PSX')
                retorno=script[cb]['commands']
                evento.update(retorno=cb,escribe_al_salir=escribir(retorno))
                if c['cmd']=='demo':
                    dmo=opt['f'][0]
                    need(dmo.endswith('.dmo') and dmo.startswith('s'),'Nombre inválido de película')
                    evento.update(fichero=dmo,sector=opt['s'][0])
                else:
                    canal,ref,modo=opt['c']
                    need(modo==1 and retorno[0]['cmd']=='restart' and anotadas,'Radio PSX sin reinicio')
                    evento.update(canal=canal,voz_psx=hex(ref))
                filas.append(evento)

    filas=[]
    esperado=(273,275,278,279,281) if zona=='d18a' else (286,288,290)
    principal=script['main']['commands']
    selector=_unico((c['branches'] for c in principal if c['cmd']=='if'
                  and any(_cond(r)==['==',{'var':P},esperado[0]]
                          for r in c['branches'] if 'test' in r)),'selector de '+zona)
    for rama in selector:
        test=_cond(rama)
        if test[1]=={'var':P} and test[2] in esperado:
            visitar(rama['commands'],[test],escribir(rama['commands']),['main'])
    need({f['fase'] for f in filas}==set(esperado),'Despacho incompleto en '+zona)
    for fase in esperado:
        for eleccion in (0,1):
            activos=[v for v in filas if p.calc(v['test'],{P:fase,F:eleccion})]
            total=0 if eleccion==1 and fase in (279,281) else 1
            need(len(activos)==total,'Ruta PSX inconsistente '+str((fase,eleccion)))
    return filas

def _origen(path):
    data=Path(path).read_bytes()
    out={}
    for fila in p.stage_index(data):
        z=fila[0]
        if z not in DISC2.values(): continue
        raw=_unico((d for k,t,d in p.iter_stage(data,*fila) if k=='ea54' and t==b'g'),z)
        out[z]=_leer(p.Reader(raw).script(),z)
    need(set(out)==set(DISC2.values()),'Faltan zonas del final en el STAGE.DIR de PSX')
    return out

def preparar(ps1,ps2):
    global _fuente
    _fuente=None
    a,b=_origen(ps1),_origen(ps2)
    for z in a:
        for x,y in zip(a[z],b[z]):
            if 'sector' in x:
                need(x['sector']==-1 and y['sector']>0,'Discos PSX ES ausentes o en otro orden')
                x['sector']=y['sector']
    need(a==b,'Los CD no comparten las mismas decisiones de final')
    _fuente=b
    return deepcopy(b)

def _llamada(b,u):
    original=b.bytes(u)
    k=original[1:4][::-1].hex()
    need(original==proc(k),'Llamada de final con argumentos desconocidos')
    return k

def _archivo(v):
    nombre=v['fichero'][:-4]
    return (nombre[:3]+'_'+nombre[3:]).encode('ascii')+b'\0'

def _actor(b,filas):
    # Verificación de ambos destinos en las variantes con y sin archivo.
    if not filas[0]['eleccion']:
        need(len(filas)==1 and _archivo(filas[0]) in b.src,'El actor no corresponde al DMO de PSX')
        return None
    pc=_unico(b.find(formula(R))+b.find(formula(['!',0,R])),'selector de actor')
    padre=b.by[pc][4][-1]
    test,si,no,fin=b.kids[padre]
    need(test==pc and b.ident(padre)==g.IF_COMMAND and b.bytes(fin)==b'\0',
         'Condicional de actor desconocido')
    por_lado=[]
    for lado in (si,no):
        candidatos=[v for v in filas if _archivo(v) in b.bytes(lado)]
        need(len(candidatos)<=1,'Más de un DMO en la misma rama GC')
        por_lado.append(candidatos[0] if candidatos else None)
    a,d=por_lado
    need(sum(bool(x) for x in por_lado)==len(filas) and d is not None and a is not d,
         'No se ha enlazado el DMO a su actor')
    # En el cierre de Meryl la alternativa PAL es una escena vacía. Se deja
    # para el selector externo de escenas y se evita en el modo historia.
    if a is None:
        need(len(filas)==1 and b's26_03c1\0' in b.bytes(si),'Falta DMO alternativo')
    test=_pal(a['eleccion']) if a else ['!',0,_pal(d['eleccion'])]
    return b.change({pc:formula(test)})

def _compilar(raw,name,fuente):
    _,bounds=_table(raw)
    def cuerpo(k):
        return Body(raw[slice(*bounds[k])])
    main=cuerpo('main')
    refs=parsed_stage(raw,name)['references']
    actos={}
    for v in fuente:
        actos.setdefault(v['fase'],[]).append(v)
    selector=None
    cambios={}
    registros=[]
    reemplazos={}
    entradas=[]
    for fase,filas in actos.items():
        if filas[0]['tipo']!='demo': continue
        gc=FASES[fase]
        pos=_unico(main.find(formula(['==',G,gc])),'escena PAL '+str(gc))
        opt=main.by[pos][4][-1]
        padre=main.by[opt][4][-1]
        need(main.ident(padre)==g.IF_COMMAND and (selector is None or padre==selector),
             'Selector no reconocido en '+name)
        selector=padre
        bloque=main.kids[opt][1]
        k=_llamada(main,main.kids[bloque][0])
        need(main.bytes(bloque)==block(proc(k)),'Más de una acción de final')
        nuevo=_actor(cuerpo(k),filas)
        if nuevo is not None: reemplazos[k]=nuevo
        # Dos actores con idéntica fase conservan el test exterior. El segundo
        # test se ejecuta en el procedimiento asociado al nombre de la demo.
        pred=_pal(filas[0]['test'])
        if len(filas)==2:
            pred=['||',pred,_pal(filas[1]['test'])]
        elif filas[0]['eleccion']:
            # El visor de escenas de GC puede entrar en la variante vacía.
            pred=['||',pred,['&&',['==',G,gc],['||',['==','14040126',1],['!=','198015e4',0]]]]
        cambios[pos]=formula(pred)
        registros.extend(dict(v,selector_gc=pred,entrada_gc=k,dmo_gc=_archivo(v)[:-1].decode()) for v in filas)

    for fase,filas in actos.items():
        if filas[0]['tipo']!='radio': continue
        v=_unico(filas,'llamada del final')
        gc=FASES[fase]
        ref=_unico((r for r in refs if r['kind']=='c' and r['frequency']==v['canal']
                    and r['callback'] in bounds and r['procedure']!='main'),'actor de radio')
        llamada=ref['procedure']
        cb=ref['callback']
        pre=_unico((k for k in bounds if k!='main' and proc(llamada) in raw[slice(*bounds[k])]
                    and formula(['=',G,gc]) in raw[slice(*bounds[k])]),'inicio de radio')
        b=cuerpo(pre)
        posiciones=b.find(proc(llamada))
        # La preparación precede a la invocación o al condicional común si
        # el modo historia y el visor tienen sus propias salidas.
        comunes=[u for u in b.by[posiciones[0]][4] if b.by[u][1]>>4==8
                 and all(u in b.by[v][4] for v in posiciones)]
        contenedor=comunes[-1]
        grupo=b.kids[contenedor]
        paso=_unico((v for v in grupo if all(v==w or v in b.by[w][4] for w in posiciones)),
                    'punto de llamada')
        i=grupo.index(paso)
        need(i>0,'Falta preparación de radio')
        preparador=_llamada(b,grupo[i-1])
        need(preparador in bounds,'Recurso de radio desconocido')
        espera=FASES[v['escribe'][-1]]-1
        need(cuerpo(cb).find(formula(['=',G,espera])),'La radio no llega al siguiente paso')
        pred=_pal(v['test'])
        edits={}
        if v['eleccion']:
            # La llamada de Otacon a Snake se oye solo si se rescató a Meryl.
            # El otro camino reutiliza las salidas nativas, incluso en galería.
            need(len(posiciones)==2,'Se esperaban dos salidas para la llamada de Meryl')
            for pos in posiciones:
                condicion=_unico((x for x in b.by[pos][4] if b.ident(x)==g.IF_COMMAND
                                  and b.bytes(b.kids[x][0])==formula(R)),'decisión de la llamada')
                old,si,no,_=b.kids[condicion]
                need(b.bytes(no)==option('e',block(proc(llamada))),'Radio en la rama incorrecta')
                edits[old]=formula(['!',0,_pal(v['eleccion'])])
        else:
            pos=_unico(posiciones,'llamada compartida')
            edits[pos]=command(g.IF_COMMAND,[formula(pred),block(proc(llamada))])
        need(pre not in reemplazos,'Solapamiento de continuación de radio')
        reemplazos[pre]=b.change(edits)
        guard=['&&',pred,['&&',['!=','14040126',1],['==','198015e4',0]]]
        need(formula(['==',G,gc]) not in main.bytes(selector),'La fase ya está ocupada')
        entradas.append(option('i',formula(guard),block(proc(preparador),proc(llamada))))
        registros.append(dict(v,entrada_gc=pre,predicado_gc=pred,radio_gc=llamada,
                              retorno_gc=cb,fin_gc=espera,fase_gc=gc))
    cierre=main.kids[selector][-2]
    need(main.bytes(cierre)==option('e',block()),'Hay una salida final desconocida')
    cambios[cierre]=b''.join(entradas)+main.bytes(cierre)
    out=edit_main(raw,main.change(cambios))
    for k,data in reemplazos.items():
        out=edit_procedure(out,k,data)
    def voces(rs):
        return [(r['procedure'],r['kind'],r['frequency'],r['packed'],r['callback']) for r in rs]
    need(voces(refs)==voces(parsed_stage(out,name)['references']),'Cambio de referencias de voz PAL')
    return out,registros

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc): return raw,[]
    need(_fuente is not None,'Finales sin preparar desde los dos CD')
    return _compilar(raw,name,_fuente[DISC2[name]])
