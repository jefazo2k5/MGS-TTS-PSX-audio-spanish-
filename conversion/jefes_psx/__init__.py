"""Parámetros de campaña de cinco jefes. Lee ambos CD antes de editar el GCX PAL."""
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items,vars_of
from historia.gcl import Body,formula,command,block,option,edit_main,edit_procedure,proc,g,need,literal
from Narrativa_S22.darpa_stage_patch import hash24
from reglas.reglas import _table
from radio_pal import number
from epilogo import actores
from equipo import PARTIDA,DIF_GC,DIF_PS

TAG=0x06180720
# Disco de la campaña, escenario y procedimiento, clase, nombre de instancia y retorno GC.
ACTORES={
    'area06b':(1,'s04b','e576c0',0x8c801c,0x29b7da,'9adf15'),
    'area08a':(1,'s05a','138de8',0x465a47,0x74,'fd3a6d'),
    'area20a':(2,'s12a','e4e299',0xe20c49,0xa93cf7,'1cd07f'),
    'area23a':(2,'s15a','234e5a',0xbd71bd,0xf33038,'491bb8'),
}
RAVEN=['110006e6','110006ec','110006ee','110006f0','110006f2']
DIFICULTAD={10:0,20:0,30:1,40:2,50:3}
FUENTES={}


def _uno(xs,m):
    r=list(xs)
    need(len(r)==1,'Jefes. '+m)
    return r[0]


def objetivos(disc):
    return {(n,TAG) for n,(d,*_) in ACTORES.items() if d==disc} | ({('area25a',TAG)} if disc==2 else set())


def _nivel(ts):
    # La fase de historia se comprueba por la ruta del actor. Para esta tabla
    # se aíslan únicamente las condiciones que dependen de la dificultad.
    ramas=[]
    for h,ok in ts:
        t=p.decode_expr(h)
        if DIF_PS in vars_of(t):
            need(vars_of(t)=={DIF_PS},'La selección de dificultad tiene otras condiciones')
            ramas.append((t,ok))
    return _uno((d for d in range(4) if all(bool(p.calc(t,{DIF_PS:d}))==ok for t,ok in ramas)),
                'Dificultad PSX no única')


def _tabla(b,variables,u):
    puestos={}
    for c,ts in items(b):
        if c['cmd']!='eval':continue
        arg=c['args'][0]
        v=arg.get('writes') if isinstance(arg,dict) else None
        if v not in variables: continue
        op,x,y=p.decode_expr(arg['hex'])
        need(op=='=' and x=={'var':v} and type(y)==int and c['at']<u,
             'El actor de campaña no recibe la tabla esperada')
        d=_nivel(ts)
        need((d,v) not in puestos,'Escritura PSX duplicada')
        puestos[d,v]=y
    need(len(puestos)==4*len(variables),'Tabla de dificultad PSX incompleta')
    return [[puestos[d,v] for v in variables] for d in range(4)]


def _extras(sc,par,procedure='main'):
    return [(x,ts) for x,ts in items(sc[procedure]) if x['cmd']=='chara' and x['args']==list(par)]


def _leer_area(z,sc):
    if z in ('s17a','s17ar'):
        from . import rex
        return rex.leer_area(sc)
    if z in ('s04b','s04br'):
        x,_=_uno(_extras(sc,(0x05af,0x09fb)),'Ocelot de PSX')
        o=x['options']
        need(o['e']==[{'proc':'97b5'}] and o['h']==[{'var':'11000436'}] and '97b5' in sc,
             'Ocelot PSX perdió el enlace de vida o el de salida')
        vida=[r[0] for r in _tabla(sc['main'],['11000436'],x['at'])]
        need(all(0<a<b for a,b in zip(vida,vida[1:])),'Escala de Ocelot desconocida')
        return dict(actor='Ocelot',pc=x['at'],vida=vida)
    if z=='s05a':
        tabla={}
        for x,ts in _extras(sc,(0x9d71,0xd4b9)):
            o=x['options']
            if 'o' not in o:continue # La versión del regreso carece de esta opción.
            d=_nivel(ts)
            need(d not in tabla and len(o['o'])==6 and o['z']==[{'proc':'273d'},{'proc':'2213'}]
                 and o['o'][:2]==[2,4] and o['p']==[500,0,-17000,0,0,0,0,1,2000,0,-3000,1,0,-70,0,1,-1,-110,0,1,10,60,-160],
                 'La configuración de combate del tanque es distinta')
            tabla[d]=x['at'],o['o'][3]
        need(len(tabla)==4 and all(0<r[1]<32768 for r in tabla.values()),'Distancias del tanque incompletas')
        return dict(actor='Tanque',pc=[tabla[i][0] for i in range(4)],distancias=[tabla[i][1] for i in range(4)])
    if z=='s12a':
        x,_=_uno(((x,ts) for x,ts in _extras(sc,(0x962c,0x4499)) if x['options']['u']==[19]),
                 'Wolf II de PSX')
        o=x['options']
        need(o['k']==[1] and o['h']==[{'var':'11000428'}] and o['e']==[{'proc':'3142'}]
             and o['g']==[200] and len(o['m'])==19 and len(o['p'])==57 and len(o['o'])==1,
             'No se reconoce la secuencia de posiciones de Wolf II')
        vida=[r[0] for r in _tabla(sc['main'],['11000428'],x['at'])]
        return dict(actor='Wolf II',pc=x['at'],vida=vida,puntos=o['p'],modos=o['m'],umbral=o['o'][0])
    need(z in ('s15a','s15c'),'Área de jefe desconocida')
    x,_=_uno(_extras(sc,(0x9ff5,0x5b01),'aa35'),'Raven de PSX')
    o=x['options']
    vs=[v['var'] for key in ('h','p','q') for v in o[key]]
    need(vs==['11000428','1200042a','1200042b','1200042c','1200042d']
         and o['n']==[{'proc':'ee8d'}] and o['i']==[{'proc':'8205'}],
         'Parámetros de Raven PSX no reconocidos')
    return dict(actor='Raven',pc=x['at'],filas=_tabla(sc['aa35'],vs,x['at']))


def _leer(cd):
    data=Path(cd).read_bytes()
    nombres={s for _,s,*_ in ACTORES.values()}|{'s04br','s15c','s17a','s17ar'}
    resultado={}
    for row in p.stage_index(data):
        z=row[0]
        if z not in nombres:continue
        s=_uno((p.Reader(r).script() for k,t,r in p.iter_stage(data,*row) if t==b'g' and k=='ea54'),
               'Guion de jefe ausente '+z)
        resultado[z]=_leer_area(z,s)
    need(set(resultado)==nombres,'Faltan escenarios PSX')
    need(resultado['s04b']==resultado['s04br'] and resultado['s15a']==resultado['s15c']
         and resultado['s17a']==resultado['s17ar'],
         'Diferencias de comportamiento entre variantes PSX')
    return resultado


def preparar(ps1,ps2):
    FUENTES.clear()
    a,b=_leer(ps1),_leer(ps2)
    need(a==b,'Las tablas de dificultad de los jefes cambian entre CD')
    FUENTES.update(a)
    return a


def _op(b,u,k):
    return _uno((v for v in b.kids[u] if b.by[v][1]>>4==5 and b.src[b.by[v][2]]==ord(k)),
                'Opción PAL no única '+k)


def _val(b,u,k):
    return [number(b.src,b.by[q]) for q in b.kids[_op(b,u,k)]]


def _selector(casos,original):
    # Solo se ejecuta una rama. La última conserva los desafíos y la galería.
    condiciones=[(['&&',PARTIDA,t],block(accion)) for t,accion in casos]
    t,s=condiciones[0]
    return command(g.IF_COMMAND,[formula(t),s],
                   [option('i',formula(q),a) for q,a in condiciones[1:]]+[option('e',block(original))])


def _copia(b,u,edits):
    # Cambia exclusivamente los operandos del constructor ya existente.
    simple=Body(block(b.bytes(u)))
    ini=simple.kids[0][0]
    offsets={k-u+ini:n for k,n in edits.items()}
    new=Body(simple.change(offsets))
    return new.bytes(new.kids[0][0])


def _raven(b,u,x):
    for k,vs in [('h',RAVEN[:1]),('p',RAVEN[1:3]),('q',RAVEN[3:])]:
        need(b.bytes(_op(b,u,k))==option(k,*map(bytes.fromhex,vs)),'Raven no recibe la tabla de campaña')
    def serie(row):
        return b''.join(formula(['=',v,n]) for v,n in zip(RAVEN,row,strict=True))
    filas=list(map(serie,x['filas']))
    def tabla(keys):
        return command(g.IF_COMMAND,[formula(keys[0]),block(filas[0])],
                       [option('i',formula(t),block(r)) for t,r in zip(keys[1:],filas[1:],strict=True)])
    old=tabla([[op,DIF_GC,d] for op,d in [('==',10),('==',20),('==',30),('>=',40)]])
    oldpc=b.kids[0][0]
    need(b.bytes(oldpc)==old and oldpc<u,'Las cuatro filas de Raven ya no coinciden con las de los CD')
    tests=[['<=',DIF_GC,20],['==',DIF_GC,30],['==',DIF_GC,40],['==',DIF_GC,50]]
    campana=['&&',PARTIDA,['&&',['>=',DIF_GC,10],['<=',DIF_GC,50]]]
    nuevo=command(g.IF_COMMAND,[formula(campana),block(tabla(tests))],[option('e',block(old))])
    return oldpc,nuevo,dict(variables=RAVEN,tabla_psx=x['filas'],filas_antes=[0,1,2,3,3],filas_gc=[0,0,1,2,3])


def _ocelot(b,u,x):
    [h]=b.kids[_op(b,u,'h')]
    base=number(b.src,b.by[h])
    need(base==60 and _val(b,u,'p')==[-5500,100,2050],'Ocelot PAL no corresponde al combate')
    normal=x['vida'][1]
    # Redondeo al entero más próximo. Normal conserva las 60 unidades de PAL.
    vida=[(v*base+normal//2)//normal for v in x['vida']]
    casos=[]
    for t,i in ((['<=',DIF_GC,20],0),(['==',DIF_GC,40],2),(['==',DIF_GC,50],3)):
        if i==0:t=['&&',['>=',DIF_GC,10],t]
        casos.append((t,_copia(b,u,{h:literal(vida[i])})))
    return u,_selector(casos,b.bytes(u)),dict(vida_psx=x['vida'],vida_gc=vida,
                                                vida_gc_original=base,divisor_normal=normal)


def _tanque(b,u,x):
    # Los dos controles del cañón (-w), las posiciones y la salida se quedan
    # intactos. Solo se transporta el cuarto valor de -o, la distancia.
    need(_val(b,u,'o')==[2,4,140,x['distancias'][0],2,1] and _val(b,u,'z')==[0xd66a64,0xfd3a6d],
         'Tanque PAL sin los parámetros de campaña')
    distancia=b.kids[_op(b,u,'o')][3]
    casos=[(['==',DIF_GC,d],_copia(b,u,{distancia:literal(x['distancias'][i])}))
           for d,i in ((30,1),(40,2),(50,3))]
    return u,_selector(casos,b.bytes(u)),dict(distancias_psx=x['distancias'],antes_gc=x['distancias'][0])


def _wolf(b,u,x):
    need(_val(b,u,'u')==[19] and _val(b,u,'k')==[1] and _val(b,u,'m')==x['modos']
         and _val(b,u,'g')==[200] and _val(b,u,'o')==[14000]
         and b.bytes(_op(b,u,'h'))==option('h',bytes.fromhex('110006c0')),
         'No se reconoce el segundo duelo de Wolf')
    for nivel,i in DIFICULTAD.items():
        prueba=formula(['==',DIF_GC,nivel])
        regla=formula(['=','110006c0',2*x['vida'][i]])
        need(prueba+block(regla) in b.bytes(b.kids[0][0]),'Cambió la proporción de resistencia de Wolf')
    viejo=_val(b,u,'p')
    need(len(viejo)==57,'Faltan posiciones PAL de Wolf')
    ediciones={}
    cambios=[]
    for j in range(19):
        q=j*3
        a,y,z=viejo[q:q+3]
        aa,yy,zz=x['puntos'][q:q+3]
        need(a==aa and y==-16275 and yy==1600,'Desfase de la planta del duelo de Wolf')
        if zz!=z:
            cambios.append([j,a,y,z,zz])
            ediciones[b.kids[_op(b,u,'p')][q+2]]=literal(zz)
    need([c[0] for c in cambios]==[3,5,6,9,11,12,16],'Han variado las posiciones de Wolf')
    ediciones[b.kids[_op(b,u,'o')][0]]=literal(x['umbral'])
    perfil=_copia(b,u,ediciones)
    nuevo=command(g.IF_COMMAND,[formula(PARTIDA),block(perfil)],[option('e',block(b.bytes(u)))])
    return u,nuevo,dict(posiciones_x_y_z_antes_z_psx=cambios,umbral_psx=x['umbral'],
        umbral_gc_original=14000,umbral_rel_en_dificil_extremo=16000,vida_psx=x['vida'],factor_vida_gc_conservado=2)


def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    if name=='area25a':
        from . import rex
        need('s17a' in FUENTES,'Falta leer las tablas de REX de PSX')
        return rex.aplicar(raw,FUENTES['s17a'])
    _,zona,k,clase,alias,salida=ACTORES[name]
    need(zona in FUENTES,'Falta leer las tablas de jefes de PSX')
    x=FUENTES[zona]
    _,bounds=_table(raw)
    b=Body(raw[slice(*bounds[k])])
    u=_uno(actores(b,hash24(clase)),'Constructor de '+name)
    need(u in b.kids[0] and b.bytes(b.kids[u][1])==hash24(alias) and salida in bounds and
         b'\x08'+bytes.fromhex(salida)[::-1] in b.bytes(u),'No se reconoce el retorno de victoria de '+name)
    fn={'s04b':_ocelot,'s05a':_tanque,'s12a':_wolf,'s15a':_raven}[zona]
    inicio,nuevo,datos=fn(b,u,x)
    updated=b.change({inicio:nuevo})
    rev=Body(updated)
    pos=_uno(rev.find(nuevo),'Rama nueva ambigua')
    need(rev.change({pos:b.bytes(inicio)})==b.src,'Se alteraron acciones exteriores al jefe')
    if len(raw)-bounds['main'][1]<8:raw=edit_main(raw,raw[slice(*bounds['main'])])
    result=edit_procedure(raw,k,updated)
    final=_table(result)[1]
    need(all(result[slice(*r)]==(updated if t==k else raw[slice(*bounds[t])]) for t,r in final.items()),
         'Un procedimiento PAL ajeno al jefe se modificó')
    return result,[dict(tipo='combate_jefe',actor=x['actor'],origen_psx=zona,pc=x['pc'],
                        procedimiento_gc=k,retorno_gc=salida,**datos)]
