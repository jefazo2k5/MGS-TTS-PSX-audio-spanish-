"""Escalones de vida, raciones y munición extraídos de los GCX de PSX."""

from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items,vars_of
from historia.gcl import Body,formula,gate,command,block,option,proc,edit_main,edit_procedure,need,g,literal,PROG
from Narrativa_S22.darpa_stage_patch import hash24
from reglas.reglas import _table

TAG=0x06180720
# Adaptadores de las victorias PAL. Las cantidades proceden de cada script de PSX.
JEFES={
 'area01a':(1,'init','8f8802'),
 'area06b':(1,'s04b','9adf15'),
 'area08a':(1,'s06a','d37415'),
 'area12b':(1,'s08b','b55045'),
 'area13a':(1,'s07b','15d48f'),
 'area15a':(1,'s10a','100399'),
 'area19a':(2,'s11h','449c2c'),
 'area20a':(2,'s12a','1cd07f'),
 'area23a':(2,'s15a','491bb8'),
}
# Variables de máximos de PSX -> nombre, índice GC en tabla de armas o de objetos.
ARMAS={
 '11800036':('SOCOM',3), '11800038':('FAMAS',18),
 '1180003a':('Granadas',17),'1180003c':('Nikita',6),'1180003e':('Stinger',7),
 '11800040':('Claymore',8),'11800042':('C4',9),
 '11800044':('Aturdidoras',11),'11800046':('Chaff',10),'11800048':('PSG1',4),
}
RACION='1180007a'
OBJETOS={RACION:('Raciones',1),'1180007e':('Diazepam',5)}
NIVEL='11000044'
MAX_PS='11800018'
DIF_PS='11800002'
MAX_GC='11800124'
DIF_GC='11800018'
PARTIDA=['&&',['==','140100c4',0],['&&',['==','14040126',0],['==','198015e4',0]]]
_curvas=None

def objetivos(disc):
    return {(n,TAG) for n,(d,_,_) in JEFES.items() if d==disc}

def _uno(xs,m):
    r=list(xs)
    need(len(r)==1,m)
    return r[0]

def _escritura(c):
    if c['cmd']!='eval' or not c.get('args') or not isinstance(c['args'][0],dict):return None
    return c['args'][0].get('writes')

def _valor(c):
    op,izq,der=p.decode_expr(c['args'][0]['hex'])
    need(op=='=' and izq=={'var':_escritura(c)} and type(der)==int,'Máximo de PSX no literal')
    return der

def _fila(sc,dificultad):
    fila={}
    for c,ts in items(sc):
        v=_escritura(c)
        if v not in ARMAS and v not in OBJETOS and v not in (NIVEL,MAX_PS):continue
        # init tiene también un ramal de Nikita para un modo alternativo.
        # No se extrapola a la historia una condición de modo sin equivalente.
        tests=[(p.decode_expr(h),ok) for h,ok in ts]
        if any(vars_of(t)-{DIF_PS} for t,ok in tests):
            need(v=='1180003c' and all('140002cc' in vars_of(t) for t,ok in tests),
                 'Condición PSX de capacidad sin equivalencia')
            continue
        if all(bool(p.calc(t,{DIF_PS:dificultad}))==ok for t,ok in tests):
            fila[v]=_valor(c)
    # No convertir un tope nulo en prohibición de uso de un objeto nativo.
    return {k:x for k,x in fila.items() if x>0}

def _sacar(z,s):
    if z=='init':
        pr='c8cf'
        need(s['2151']['commands'][0].get('proc')==pr,'Inicializador PSX inesperado')
        src=dict(origen_psx=z+'/'+pr,pc=s[pr]['commands'][0]['at'])
    else:
        k,actor=_uno(((k,c) for k,b in s.items() for c,_ in items(b)
                      if c['cmd']=='chara' and c['args'][0]==0x711f),
                     'Falta el actor de subida de vida de '+z)
        cb=actor['options']['e'][0]['proc']
        pr=_uno((c['proc'] for c,_ in items(s[cb]) if c['cmd']=='proc' and
                 any(_escritura(v)==NIVEL for v in s[c['proc']]['commands'])),
                'No hay retorno único de subida de nivel en '+z)
        src=dict(origen_psx=z+'/'+pr,pc=actor['at'],actor_psx=k,retorno_psx=cb,
                 vida_actor=actor['options']['m'][0])
        cierre=s[pr]['commands'][-1]
        need(cierre['cmd']=='proc','Falta cierre de nivel en '+z)
        [guardar]=s[cierre['proc']]['commands']
        need(guardar['cmd']=='varsave' and {v['var'] for v in guardar['args']}.issuperset(
             {NIVEL,MAX_PS,*ARMAS,*OBJETOS}),'No se guardan las capacidades en '+z)
    filas=[_fila(s[pr],dif) for dif in range(4)]
    base=filas[0].copy()
    base.pop(RACION)
    for fila in filas:
        need(base=={v:x for v,x in fila.items() if v!=RACION},
             'Variación de munición por dificultad no prevista')
    nivel=base.pop(NIVEL)
    vida=base.pop(MAX_PS)
    need(src.get('vida_actor',vida)==vida and 1<=nivel<=9 and 0<vida<32768,
         'No coincide la vida del actor y el máximo guardado')
    return dict(src,nivel=nivel,vida_psx=vida,topes_psx=base,raciones=[r[RACION] for r in filas])

def _leer(path):
    data=Path(path).read_bytes()
    nombres={s for _,s,_ in JEFES.values()}|{'s15c','select'}
    resumen={}
    for row in p.stage_index(data):
        z=row[0]
        if z not in nombres:continue
        sc=_uno((p.Reader(r).script() for k,e,r in p.iter_stage(data,*row) if k=='ea54' and e==b'g'),
                'Guion de capacidades PSX incompleto')
        if z=='select':
            # Contraste independiente del inicializador y las tablas de campaña.
            menu={i:[_fila(sc['8a5'+str(i)],dif) for dif in range(4)] for i in range(1,10)}
        else:resumen[z]=_sacar(z,sc)
    need(set(resumen)==nombres-{'select'},'Faltan escalones de vida de PSX')
    for x in resumen.values():
        for dif,control in enumerate(menu[x['nivel']]):
            real={**x['topes_psx'],RACION:x['raciones'][dif],NIVEL:x['nivel'],MAX_PS:x['vida_psx']}
            need(all(control.get(k)==v for k,v in real.items()),'La tabla del selector no coincide con '+x['origen_psx'])
    a,b=resumen['s15a'],resumen['s15c']
    need(all(a[k]==b[k] for k in ('nivel','vida_psx','topes_psx','raciones')),
         'Las dos variantes del último ascenso de vida discrepan')
    return resumen

def preparar(ps1,ps2):
    global _curvas
    _curvas=None
    a,b=_leer(ps1),_leer(ps2)
    need(a==b,'Difieren los escalones de vida y equipo entre CD')
    need([a[s]['nivel'] for _,s,_ in JEFES.values()]==list(range(1,10)),
         'Faltan niveles de campaña')
    anterior=0
    for _,s,_ in JEFES.values():
        x=a[s]
        # El valor base de PAL es 100. Preservar cada proporción de PSX
        # sin reducir el margen inicial de vida del motor de GameCube.
        x['vida_gc'],resto=divmod(100*x['vida_psx'],a['init']['vida_psx'])
        need(resto==0 and anterior<x['vida_gc']<32768,'Escala de vida no representable')
        anterior=x['vida_gc']
    _curvas=a
    return a

def indices(v):
    armas=v in ARMAS
    nombre,idx=(ARMAS if armas else OBJETOS)[v]
    cifra=literal(idx).hex()
    actual=('218002d8e5' if armas else '21800368f1')+cifra
    maximo=('21800320e5' if armas else '218003c8f1')+cifra
    return nombre,actual,maximo

def _tope(v,x):
    _,actual,cap=indices(v)
    need(type(x)==int and 0<x<32768,'Tope inválido de inventario')
    # Si un guardado de GC ya supera la capacidad PSX se respeta su tope
    # actual. Nunca se reduce munición ni se borra un arma del inventario.
    return gate(['<=',actual,x],formula(['=',cap,x]))

def _raciones(valores):
    facil,normal,dificil,extrema=valores
    need(facil==normal,'La escala de raciones PAL requiere revisar Fácil')
    # Las dos variantes de fácil comparten la rama normal de raciones.
    return command(g.IF_COMMAND,[formula(['>=',DIF_GC,50]),block(_tope(RACION,extrema))],
                   [option('i',formula(['==',DIF_GC,40]),block(_tope(RACION,dificil))),
                    option('e',block(_tope(RACION,normal)))])

def _curar():
    return command(g.EVAL_COMMAND,[hash24(0x86e21f)],
        [option('t',literal(0)),option('m',literal(1)),option('v',bytes.fromhex(MAX_GC))])

def _ascenso(x):
    primero=x['nivel']==1
    pred=['&&',['<',PROG,6],['==',MAX_GC,x['vida_gc']]] if primero else ['<',MAX_GC,x['vida_gc']]
    # El campo de máximo identifica los niveles que ya se han otorgado.
    dificultad=['&&',['>=',DIF_GC,10],['<=',DIF_GC,50]]
    cond=['&&',['&&',PARTIDA,dificultad],pred]
    partes=[] if primero else [formula(['=',MAX_GC,x['vida_gc']])]
    partes.extend(_tope(v,n) for v,n in x['topes_psx'].items())
    partes.append(_raciones(x['raciones']))
    if x['nivel']==6:
        # El primer duelo de Wolf carece de la cura que traen los otros siete.
        # Usar el mismo comando del jugador que las demás victorias de GC.
        partes.append(_curar())
    return gate(cond,b''.join(partes)),cond

def _insertar(src,j,nuevo):
    b=Body(src)
    padre=b.by[j][4][-1]
    _,tag,a,z,_=b.by[padre]
    need(tag>>4==8 and src[z-1]==0,'La acción de victoria PAL está fuera del bloque')
    despues=block(src[a:j],nuevo,src[j:z-1])
    if padre==0:
        q=despues
    else:q=b.change({padre:despues})
    # Eliminar únicamente la instrucción insertada debe recuperar la entrada exacta.
    r=Body(q)
    u=_uno(r.find(nuevo),'No se puede invertir el cambio de equipo')
    k=r.by[u][4][-1]
    _,_,a,z,_=r.by[k]
    previo=block(q[a:u],q[u+len(nuevo):z-1])
    need((previo if k==0 else r.change({k:previo}))==src,'Se alteraron acciones originales de PAL')
    return q

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_curvas is not None,'Falta leer las progresiones de PSX')
    _,z,k=JEFES[name]
    x=_curvas[z]
    _,tab=_table(raw)
    src=raw[slice(*tab[k])]
    b=Body(src)
    if x['nivel']==1:
        j=b.kids[0][0]
        need(b.find(formula(['<',PROG,6])) and b.find(formula(['=','110001a2',0])),
             'No se reconoce la entrada del muelle')
    elif x['nivel']==6:
        j=_uno(b.find(formula(['=',PROG,165])),'No se reconoce el primer duelo de Wolf')
        need(not b.find(_curar()),'Ya hay una recuperación en el primer duelo')
    else:j=_uno(b.find(_curar()),'Falta la recuperación original en '+name)
    if x['nivel']>1 and name!='area08a':
        opuesto=int(name=='area12b')
        need(any(b.ident(i)==g.IF_COMMAND and b.bytes(b.kids[i][0])==formula(['==','140100c4',opuesto])
                 and b.kids[i][1+opuesto] in b.by[j][4] for i in b.by[j][4]),
             'No se distingue Supervivencia en '+name)
    elif name=='area08a':
        padre=Body(raw[slice(*tab['fd3a6d'])])
        need(padre.find(proc(k)) and padre.find(formula(['==','140100c4',0])),'Sin confirmación del tanque')
    entrada,cond=_ascenso(x)
    actualizado=_insertar(src,j,entrada)
    if len(raw)-tab['main'][1]<8:raw=edit_main(raw,raw[slice(*tab['main'])])
    d=edit_procedure(raw,k,actualizado)
    datos=dict(tipo='progresion_equipo',origen_psx=x['origen_psx'],pc=x['pc'],nivel=x['nivel'],
               condicion_gc=cond,procedimiento=k,vida_psx=x['vida_psx'],vida_gc=x['vida_gc'],
               raciones_psx=x['raciones'],maximos={indices(v)[0]:n for v,n in x['topes_psx'].items()},
               conserva_cura_gc=x['nivel'] not in (1,6))
    return d,[datos]
