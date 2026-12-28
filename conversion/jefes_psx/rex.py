"""Escala la vida de las dos fases de REX con respecto al combate normal PAL."""
from . import _uno,_extras,_tabla,_op,_val,DIFICULTAD,DIF_GC,PARTIDA
from historia.gcl import Body,proc,formula,command,block,option,edit_main,edit_procedure,g,need,literal
from reglas.reglas import _table
from Narrativa_S22.darpa_stage_patch import hash24
from epilogo import actores
from equipo import _insertar

VARIABLES=('1100073e','11000740')
PROCEDIMIENTO='ed7cd4'


def leer_area(sc):
    x,_=_uno(_extras(sc,(0x4754,0x4754)),'REX de campaña')
    op=x['options']
    v={'var':'1100042e'}
    need(op['d']==[v,20,v,60,1,150] and op['z']==[{'proc':'1e04'}]*2 and '1e04' in sc,
         'El actor de REX ha cambiado en PSX')
    vida=[r[0] for r in _tabla(sc['main'],[v['var']],x['at'])]
    need(all(0<a<b for a,b in zip(vida,vida[1:])),'Tabla de vida PSX no reconocida')
    return dict(actor='REX',pc=x['at'],vida_psx=vida)


def _base(raw):
    _,tabla=_table(raw)
    main=Body(raw[slice(*tabla['main'])])
    b=Body(raw[slice(*tabla[PROCEDIMIENTO])])
    u=_uno(actores(b,hash24(0xa50ab8)),'Constructor de REX PAL')
    a,c=VARIABLES
    need(b.bytes(b.kids[u][1])==hash24(0x2eebab) and _val(b,u,'z')==[0x5b23a3]*2
         and '5b23a3' in tabla and b.bytes(_op(b,u,'d'))==option('d',bytes.fromhex(a),literal(20),
         bytes.fromhex(c),literal(60),literal(1),literal(150)),'No se reconoce la salida o el enlace de vida de REX')
    llamada=_uno(main.find(proc(PROCEDIMIENTO)),'Llamada de combate a REX')
    ini=main.find(formula(['=',a,100]))
    bloque=_uno(ini,'Inicio de la tabla de REX')
    control=main.by[bloque][4][-2]
    need(control in main.kids[0] and main.ident(control)==g.IF_COMMAND and control<llamada,
         'La tabla de REX no precede al combate')
    first,then,*otros,zero=main.kids[control]
    pares=[(first,then)]+[tuple(main.kids[o]) for o in otros]
    valores=[]
    for dif,(q,r) in zip(DIFICULTAD,pares,strict=True):
        need(main.bytes(q)==formula(['==',DIF_GC,dif]),'Rama de dificultad de REX no reconocida')
        par=[main.bytes(t) for t in main.kids[r][:2]]
        valor=_uno((n for n in range(100,181,20) if par==[formula(['=',v,n]) for v in VARIABLES]),
                   'La vida de ambas fases de REX no coincide')
        valores.append(valor)
    need(valores==[100,120,140,160,180] and all(raw.count(bytes.fromhex(v))==6 for v in VARIABLES),
         'La vida de REX cambió o se comparte con otra función')
    return b,u,valores


def aplicar(raw,fuente):
    b,u,valores=_base(raw)
    vida=fuente['vida_psx']
    normal=vida[1]
    gc=[(valores[2]*v+normal//2)//normal for v in vida]
    cambios=[]
    for indice,(dif,i) in enumerate(DIFICULTAD.items()):
        if gc[i]==valores[indice]:continue
        t=['&&',PARTIDA,['==',DIF_GC,dif]]
        asignar=block(*(formula(['=',v,gc[i]]) for v in VARIABLES))
        cambios.append((formula(t),asignar))
    nuevo=command(g.IF_COMMAND,list(cambios[0]),[option('i',*s) for s in cambios[1:]])
    editado=_insertar(b.src,u,nuevo)
    if len(raw)-_table(raw)[0]['trailing_offset']<8:
        raw=edit_main(raw,raw[slice(*_table(raw)[1]['main'])])
    result=edit_procedure(raw,PROCEDIMIENTO,editado)
    return result,[dict(fuente,origen_psx='s17a/s17ar',tipo='vida_rex',procedimiento_gc=PROCEDIMIENTO,
                        vida_pal_original=valores,vida_gc=gc,referencia_normal=valores[2],
                        fases_gc=list(VARIABLES))]
