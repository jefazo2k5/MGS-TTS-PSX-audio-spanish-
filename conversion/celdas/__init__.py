"""Compilación de las decisiones de s03a/d/e sobre los actores de las celdas PAL."""
from copy import deepcopy
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body, formula, edit_main, edit_procedure, proc, option, block, g, command
from reglas.reglas import _table
from reglas.traducir import literal
from Narrativa_S22.darpa_stage_patch import hash24, need
from radio_pal import parsed_stage

P = '1100000a'
G = '118015de'
# El acceso GC conserva la indexación de la tabla de armas del juego.
SOCOM = '218002d8e5c4'
VARS = {P:G, '11800022':SOCOM, '1404009c':'140604bc',
        '1401004e':'14020040', '140403b4':'14000054'}
# Fronteras semánticas del progreso para el códec y el evento de vuelta.
FASES = {19:28,22:32,24:33,26:35,27:36,28:37,29:38,30:39,
         32:42,34:43,36:45,52:61,103:117,105:118,107:120,158:178,176:216}
TAG = 0x06180720
_zonas = ('s03a','s03d','s03e')
_guion = None

def objetivos(disc):
    return {(n,TAG) for n in {1:['area05a','demo05a'],2:['demo05b']}.get(disc,[])}

def _uno(items, contexto):
    valores = list(items)
    need(len(valores)==1, 'Celdas, se esperaba una coincidencia en '+contexto+' y hay '+str(len(valores)))
    return valores[0]

def _cond(rama):
    return p.decode_expr(rama['test']['hex'])

def _traducir(t, fases=FASES):
    if type(t)==int: return t
    if isinstance(t,dict): return VARS[t['var']]
    op,l,r=t
    if op=='neg':
        return p.calc(t,{})
    need(op in ('&&','||','!','==','!=','<','>','<=','>='),'Operador de celdas desconocido')
    a,b=_traducir(l,fases),_traducir(r,fases)
    if a==G: b=fases[b]
    if b==G: a=fases[a]
    return [op,a,b]

def _radio(c, tipo):
    r=c['options'][tipo]
    need(c['cmd']=='radio' and len(r)>=2,'Falta llamada PSX')
    return {'canal':r[0],'voz_psx':hex(r[1]),'modo':tipo}

def _leer(s):
    principal=s['main']['commands']
    ramas=_uno((c['branches'] for c in principal if len(c.get('branches',[]))==13),'selector s03')
    eventos=[]
    for rama in ramas:
        acciones=rama['commands']
        metas=[x for c in acciones if c['cmd']=='eval' for x in c['args'] if x.get('writes')==P]
        if not metas: continue
        destino=p.decode_expr(_uno(metas,'escritura de fase')['hex'])[2]
        guardia=_cond(rama)
        validos=[i for i in range(256) if p.calc(guardia,{P:i})]
        lo,hi=min(validos),max(validos)+1
        need(validos==list(range(lo,hi)) and destino>lo,'Selector PSX no lineal')
        evento=dict(pc=rama['at'],test=guardia,inicio=lo,fin=hi,escribe=destino)
        acto=_uno((c for c in acciones if c['cmd'] in ('demo','radio','if')),'acción s03')
        if acto['cmd']=='radio':
            evento.update(_radio(acto,'c'))
            need(acto['options']['c'][2]==1 and destino==hi,'Llamada sin avance')
        else:
            if acto['cmd']=='if':
                a,b=acto['branches']
                need(b['arm']=='else','Falta alternativa de SOCOM')
                evento['arma']=_cond(a)
                demos=[_uno(v['commands'],'acción de SOCOM') for v in (a,b)]
            else:
                demos=[acto]
            callbacks={c['options']['p'][0]['proc'] for c in demos if c['cmd']=='demo'}
            cb=_uno(callbacks,'continuación PSX')
            need(cb in s and s[cb]['commands'],'Fin de demo PSX sin continuación')
            evento.update(demos=[c['options']['s'][0] for c in demos],retorno=cb)
        eventos.append(evento)
    need(len(eventos)==8 and sum('demos' in e for e in eventos)==6,'Secuencia de celdas incompleta')
    # Localizar las llamadas de radio por la rama que registra el detector de la celda.
    candidatos=[c['branches'] for c in principal if len(c.get('branches',[]))==2
                 and any(x['cmd']=='if' and any(v['cmd']=='trap' and v['args'][0]==4886
                     for v in x['branches'][0]['commands']) for x in c['branches'][1]['commands'])]
    especial,normal=_uno(candidatos,'radio de la celda')
    nodos=normal['commands']
    salientes=[]
    for i,c in enumerate(nodos[1:7],start=1):
        for j,r in enumerate(c['branches']):
            if 'test' not in r: continue
            reg=dict(test=_cond(r),pc=r['at'],i=i,j=j)
            accion=_uno(r['commands'],'radio normal')
            if accion['cmd']=='radio':
                reg.update(_radio(accion,'b'))
            elif accion['cmd']=='delay':
                opt=accion['options']
                interno=opt['e'][0]['commands'][0]['branches'][0]
                reg.update(_radio(interno['commands'][0],'c'),espera=opt['t'][0],flag=_cond(interno))
            else:
                need(accion['cmd']=='proc' and i in (1,2),'Registro de radio inesperado')
            salientes.append(reg)
    need(len(salientes)==7 and 'espera' in salientes[-1],'Incompleta la radio normal')
    guarda=_uno((c['branches'][0] for c in nodos if c['cmd']=='if' and
        any(z['cmd']=='trap' and z['args'][0]==4886 for z in c['branches'][0]['commands'])),'sensor DARPA')
    entrada=_uno((c for c in guarda['commands'] if c['cmd']=='trap' and c['args'][:3]==[4886,8650,3538]),'entrada DARPA')
    aviso=entrada['args'][3]['commands'][1]['branches'][0]
    return dict(eventos=eventos,registro=salientes,especial=_cond(especial),
                darpa=_cond(guarda),oido=_cond(aviso),aviso=_radio(aviso['commands'][0],'c'))

def _cd(path):
    datos=Path(path).read_bytes()
    hallados={}
    for fila in p.stage_index(datos):
        nombre=fila[0]
        if nombre not in _zonas: continue
        gcx=_uno((d for k,t,d in p.iter_stage(datos,*fila) if k=='ea54' and t==b'g'),nombre)
        hallados[nombre]=_leer(p.Reader(gcx).script())
    need(set(hallados)==set(_zonas) and all(v==hallados['s03a'] for v in hallados.values()),
         'Los tres guiones de la celda no coinciden')
    return hallados['s03a']

def preparar(ps1,ps2):
    global _guion
    _guion=None
    a,b=_cd(ps1),_cd(ps2)
    for x,y in zip(a['eventos'],b['eventos']):
        if 'demos' in x:
            need(all(v>0 for v in x['demos']) and y['demos']==[-1]*len(x['demos']),
                 'Se requieren los dos STAGE.DIR de PSX ES en orden')
            y['demos']=x['demos']
    need(a==b,'Decisiones distintas entre CD de PSX')
    _guion=a
    return deepcopy(a)

def _gcl(body,pc):
    """Extrae una llamada GC sin argumentos, comprobando el formato exacto."""
    v=body.bytes(pc)
    k=v[1:4][::-1].hex()
    need(v==proc(k),'Llamada GC con argumentos no compatible')
    return k

def _sustituir_radio(body,guion,cambios,filas):
    # La trampa restaurada de DARPA sirve de ancla estructural. Su condición de
    # fase y su marca de escucha proceden del GCX de PSX.
    d=_uno(body.find(formula(['!',0,'14000054'])),'marca DARPA')
    ruta=body.by[d][4]
    trampa=_uno((u for u in ruta if body.ident(u)==bytes.fromhex('90d43b')
                 and hash24(0x6a8c32) in body.bytes(u)),'volumen DARPA')
    guard=_uno((u for u in body.by[trampa][4] if body.ident(u)==g.IF_COMMAND and
                body.bytes(body.kids[u][0])==formula(['<',G,33])),'fase DARPA')
    cambios[d]=formula(_traducir(guion['oido']))
    cambios[body.kids[guard][0]]=formula(_traducir(guion['darpa']))
    filas.append(dict(tipo='darpa',test=guion['darpa'],marca=guion['oido'],**guion['aviso']))
    registro=body.by[guard][4][-1]
    exterior=body.by[registro][4][-2]
    need(body.ident(exterior)==g.IF_COMMAND,'No se reconoce el registro general de radio')
    cambios[body.kids[exterior][0]]=formula(_traducir(guion['especial']))
    for regla in guion['registro']:
        pc=body.kids[registro][regla['i']]
        need(body.ident(pc)==g.IF_COMMAND,'Estructura del registro de radio distinta')
        if regla['j']:
            pc=body.kids[pc][1+regla['j']]
        pred,entrega=body.kids[pc][:2]
        accion=body.bytes(entrega)
        if 'canal' in regla:
            need(hash24(0x4acbcb) in accion and literal(regla['canal']) in accion,
                 'El canal GC no coincide con el de PSX')
        else:
            _gcl(body,body.kids[entrega][0])
        cambios[pred]=formula(_traducir(regla['test']))
        fila=dict(regla,tipo='registro_codec',predicado_gc=_traducir(regla['test']))
        if 'espera' in regla:
            def debajo(parte):
                return _uno((v for v in body.find(parte) if entrega in body.by[v][4]),'espera de combate')
            tiempo=debajo(literal(1800))
            need(body.bytes(body.by[tiempo][4][-1])==option('t',literal(1800)),
                 'La espera de combate no cuelga de la opción t')
            fila['espera_gc']=2*regla['espera']
            cambios[tiempo]=literal(fila['espera_gc'])
            cambios[debajo(formula(['!',0,'140604bc']))]=formula(_traducir(regla['flag']))
        filas.append(fila)

def _escenas(raw,body,bounds,refs,guion,cambios,filas):
    def cuerpo(k):
        return Body(raw[slice(*bounds[k])])
    u=_uno(body.find(formula(['==',G,24])),'selector de escenas')
    sel=body.by[u][4][-1]
    need(body.ident(sel)==g.IF_COMMAND,'Selector de escenas inválido')
    hijos=body.kids[sel]
    base=hijos[2]
    cierre=hijos[-2]
    need(body.bytes(cierre)==option('e',block()) and
         body.bytes(body.kids[base][0])==formula(['==',G,26]),
         'Las vistas del conducto han cambiado')
    # Los dos puntos de vista del conducto y la reproducción especial se
    # conservan. Se extrae la acción PAL asociada a cada entrada de secuencia.
    opciones=[body.bytes(base)]
    nativas=hijos[3:-3]
    usadas=set()
    actualizaciones={}
    for e in guion['eventos']:
        lo,hi=FASES[e['inicio']],FASES[e['fin']]
        fila=dict(e,tipo='escena' if 'demos' in e else 'llamada')
        if 'demos' in e:
            rama=_uno((v for v in nativas if body.bytes(body.kids[v][0])==formula(['==',G,lo])),
                      'inicio de demo '+str(lo))
            usadas.add(rama)
            bloque=body.kids[rama][1]
            k=_gcl(body,body.kids[bloque][0])
            need(k in bounds and body.bytes(bloque)==block(proc(k)),'Entrada GC desconocida')
            # Los pasos intermedios que también escribe el reproductor PAL
            # pertenecen a la continuación y no deben reiniciar la misma demo.
            guarda=_traducir(e['test'],{e['inicio']:lo,e['fin']:lo+1})
            opciones.append(option('i',formula(guarda),body.bytes(bloque)))
            fila.update(entrada_gc=k,predicado_gc=guarda)
            if 'arma' in e:
                b=cuerpo(k)
                prueba=_uno(b.find(formula(['<',SOCOM,0])),'bifurcación de SOCOM')
                bif=b.by[prueba][4][-1]
                need(b.ident(bif)==g.IF_COMMAND and len(b.kids[bif])==4,'Falta ruta alternativa de SOCOM')
                pred=_traducir(e['arma'])
                actualizaciones[k]=b.change({prueba:formula(pred)})
                fila['arma_gc']=pred
        else:
            # Buscar las continuaciones por la fase que escriben y por la
            # frecuencia de su actor. Sin direcciones de procedimiento fijadas.
            need(hi==lo+2,'Número de estados de llamada inesperado')
            pre=_uno((k for k in bounds if k!='main' and
                      formula(['=',G,lo]) in raw[slice(*bounds[k])] and
                      formula(['=',G,lo+1]) in raw[slice(*bounds[k])]),'antesala de llamada')
            b=cuerpo(pre)
            r=_uno((v for v in refs if v['kind']=='c' and v['frequency']==e['canal']
                    and v['callback'] in bounds and v['procedure']!='main'
                    and b.find(proc(v['procedure']))),'llamada de historia')
            llamada=r['procedure']
            fin=r['callback']
            need(cuerpo(fin).find(formula(['=',G,hi])),'La radio no avanza a la fase esperada')
            pos=_uno(b.find(proc(llamada)),'actor de voz')
            pasos=b.kids[b.by[pos][4][-1]]
            i=pasos.index(pos)
            need(i>=2 and b.bytes(pasos[i-2])==formula(['=',G,lo+1]),'Preparación de llamada distinta')
            antes=_gcl(b,pasos[i-1])
            need(antes in bounds,'Falta procedimiento preparador de radio')
            test=_traducir(e['test'])
            # Aplicar el predicado PSX también a la continuación ordinaria.
            # En modo galería el reproductor ya desvía el flujo por otra rama.
            actualizaciones[pre]=b.change({pos:command(g.IF_COMMAND,[formula(test),block(proc(llamada))])})
            guardia=['&&',test,['&&',['!=','14040126',1],['==','198015e4',0]]]
            fase=command(g.IF_COMMAND,[formula(['==',G,lo]),block(proc(pre))],
                         [option('e',block(proc(antes),proc(llamada)))])
            opciones.append(option('i',formula(guardia),block(fase)))
            fila.update(entrada_gc=pre,radio_gc=llamada,retorno_gc=fin,inicio_gc=lo,
                        fin_gc=hi,predicado_gc=test)
        filas.append(fila)
    need(usadas==set(nativas),'Se perderían escenas del selector')
    opciones.extend([body.bytes(hijos[-3]),body.bytes(cierre)])
    cambios[sel]=command(g.IF_COMMAND,[body.bytes(u),body.bytes(hijos[1])],opciones)
    return actualizaciones

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc): return raw,[]
    need(_guion is not None,'Falta preparar los guiones PSX de celdas')
    _,bounds=_table(raw)
    body=Body(raw[slice(*bounds['main'])])
    cambios,filas={},[]
    refs=parsed_stage(raw,name)['references']
    _sustituir_radio(body,_guion,cambios,filas)
    proc_edits={}
    if name.startswith('demo'):
        proc_edits=_escenas(raw,body,bounds,refs,_guion,cambios,filas)
    out=edit_main(raw,body.change(cambios))
    for k,data in proc_edits.items():
        out=edit_procedure(out,k,data)
    def voces(rs):
        return [(r['procedure'],r['kind'],r['frequency'],r['packed'],r['callback']) for r in rs]
    need(voces(refs)==voces(parsed_stage(out,name)['references']),'Cambio de referencias de voz PAL')
    return out,filas
