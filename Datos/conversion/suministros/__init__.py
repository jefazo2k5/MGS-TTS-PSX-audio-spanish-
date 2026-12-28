"""Recogidas de campaña. Aplica las decisiones del CD tras el reparto de suelo."""
from collections import Counter
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items, PROG as FASE_PS
from historia.gcl import Body, formula, PROG, edit_procedure, edit_main, literal, g
from Narrativa_S22.darpa_stage_patch import need
from reglas.reglas import _table
from jugable import suelo as s
from equipo import PARTIDA
from tramo2 import H

# Zona PAL, zona PSX, clase de arma PSX. Los valores de entrega salen del CD.
RUTA = {
    'area02a': ('s01a', (0,)),
    'area04a': ('s02a', (0,)),
    'area06a': ('s04a', (9,3)),
    'area10a': ('s07a', (3,)),
    'area17a': ('s11a', ()),
    'area17e': ('s11i', (4,)),
}
# Actores de arma, no los de munición. Validar también la rama de arma ya adquirida.
ARMAS = {
    0: ('SOCOM', '0b8279', (2,3,13,0x684911), '8a425d', '11800022'),
    3: ('Nikita', '6dba7b', (2,6,10,0x638ad1), 'ad19d9', '11800028'),
    4: ('Stinger', '600f9c', (2,7,10,0x68cf91), '019da3', '1180002a'),
    9: ('PSG1', '5e6852', (2,4,21,0x65c791), '482894', '11800034'),
}
PSG='218002d8e5c5'
_fuente=None

def objetivos(disc):
    return {(n,s.GCL) for n in RUTA if disc==(2 if n.startswith('area17') else 1)}

def _uno(lista,m):
    r=list(lista)
    need(len(r)==1,'Suministros, '+m)
    return r[0]

def _fuentes(ruta):
    data=Path(ruta).read_bytes()
    out={}
    for row in p.stage_index(data):
        z=row[0]
        if z not in {a for a,_ in RUTA.values()}:continue
        cd=_uno((p.Reader(d).script() for k,t,d in p.iter_stage(data,*row)
                 if k=='ea54' and t==b'g'), z)
        entradas=[]
        for c,guardas in items(cd['main']):
            if c['cmd']!='chara' or c['args'][0]!=34663:continue
            o=c['options']
            if not all(k in o for k in ('i','b','m','p')):continue
            tipo=o['b'][0],o['i'][0]
            tests=[p.decode_expr(h) for h,ok in guardas if ok]
            entradas.append((tipo, o.get('n',[None])[0], c['at'], tests))
        out[z]=entradas
    result={}
    for n,(z,armas) in RUTA.items():
        src=result[n]={'psx':z,'cargas':{}}
        for a in armas:
            neces=[v for tipo,*v in out[z] if tipo==(0,a) and
                   ['<',{'var':ARMAS[a][-1]},0] in v[-1]]
            cantidad=_uno({v[0] for v in neces},'sin carga única en '+z)
            need(0<cantidad<63,'Cantidad inesperada en '+z)
            src['cargas'][str(a)]=dict(n=cantidad,pc=[v[1] for v in neces])
        if n=='area06a':
            fases=[(t,pc) for tipo,_,pc,tests in out[z] if tipo in ((0,9),(2,9))
                   for t in tests if isinstance(t,list) and t[:2]==['>=',{'var':FASE_PS}]]
            need(len(fases)==6,'La armería ya no condiciona las seis ramas del PSG1')
            fase=_uno({t[2] for t,_ in fases},'fase del PSG1')
            need(H[fase]==162,'Falta la continuación de Wolf')
            src.update(fase_psx=fase,fase_gc=H[fase],pc=[pc for _,pc in fases])
        if n=='area17a':
            balas=[(v,pc) for tipo,v,pc,tests in out[z] if tipo==(2,1) and tests==[{'var':'14040001'}]]
            src.update(cajas=len(balas),balas=_uno({v for v,_ in balas},'munición de la torre'),
                       pc=[pc for _,pc in balas])
            need(len(balas)==9,'Distribución de FA-MAS inesperada')
        if n=='area17e':
            umbrales=[(t[2],pc) for tipo,_,pc,tests in out[z] if tipo==(2,9)
                      for t in tests if isinstance(t,list) and t[:2]==['<=',{'var':'11800034'}]]
            need(len(umbrales)==2,'Falta un umbral de la cornisa')
            src.update(umbral=_uno({v for v,_ in umbrales},'umbral de PSG1'),pc=[pc for _,pc in umbrales])
    return result

def preparar(ps1,ps2):
    global _fuente
    _fuente=None
    a,b=_fuentes(ps1),_fuentes(ps2)
    need(a==b,'Difieren las condiciones y entregas de los dos CD')
    _fuente=a
    return a

def _arma(k,src,procs,cuenta,rows):
    nombre,proc,original,municion,_=ARMAS[k]
    body=Body(procs[proc])
    valor,u=_uno(s.plantilla(body.src),'actor '+nombre)
    inv='218002d8e5'+literal(original[1]).hex()
    [modo,fin]=body.kids[0]
    pred,si,no,cierre=body.kids[modo]
    need(cuenta[proc]==5 and valor==original and body.ident(modo)==g.IF_COMMAND and
         body.bytes(pred)==formula(['==',inv,-1]) and si in body.by[u][4] and
         bytes.fromhex(municion)[::-1]+b'ABCDE\0' in body.bytes(no),
         'Cambió la recogida inicial de '+nombre)
    fila=src['cargas'][str(k)]
    nuevo=fila['n']
    need(body.bytes(u)==literal(original[2]) and nuevo!=original[2],
         'No se reconoce la carga del arma')
    out=body.change({u:literal(nuevo)})
    need(Body(out).change({u:literal(original[2])})==body.src,'Cambió el retorno de '+nombre)
    rows.append(dict(tipo='carga_inicial_arma',origen_psx=src['psx'],pc=fila['pc'],
                     arma=nombre,antes=original[2],despues=nuevo,procedimiento=proc,
                     recarga_gc=municion))
    return proc,out

def _distribucion(n,src,procs,calls,rows):
    b=Body(procs[s.SUELO])
    cambios={}
    if n=='area06a':
        # No borrar el objeto si una partida de GameCube ya lo trae equipado.
        # La guarda solo controla el alta de los actores de este almacén.
        regla=['>=',PROG,src['fase_gc']]
        original=formula(s.VER)
        nueva=formula(['&&',s.VER,['||',['!',0,PARTIDA],regla]])
        for k,pos,args,f in calls:
            if k not in ('5e6852','482894'):continue
            u=_uno((u for u in b.find(original) if b.by[u][2]==f and
                    b.by[u][4][-1] in args[0][4]),'alta del PSG1')
            cambios[u]=nueva
        need(len(cambios)==15,'Falta alguna de las tres cajas del PSG1 en una dificultad')
        rows.append(dict(tipo='aparicion_psg1',origen_psx=src['psx'],pc=src['pc'],
                         fase_psx=src['fase_psx'],regla_gc=regla,altas=len(cambios)))
    elif n=='area17e':
        # La segunda caja cuelga de la primera. PSX aplica la misma condición
        # a las dos. No se toca el rifle tranquilizante de la versión PAL.
        regla=['<=',PSG,src['umbral']]
        for viejo in (40,21):
            originales=b.find(formula(['<',PSG,viejo]))
            need(len(originales)==5,'Falta un umbral de la cornisa')
            for u in originales:
                rama=b.by[u][4][-1]
                afectados=[k for k,_,args,_ in calls if rama in args[0][4]]
                need(afectados==['482894']*(2 if viejo==40 else 1),'Rama compartida con otro objeto')
                cambios[u]=formula(regla)
        rows.append(dict(tipo='umbral_psg1',origen_psx=src['psx'],pc=src['pc'],
                         regla_gc=regla,altas=len(cambios)))
    elif n=='area17a':
        # Reutilizar la posición, ID y condiciones de cada caja de munición.
        # No desplazar los puntos de recogida entre pisos de distinta altura.
        m9,famas='9d94f0','058c9b'
        for k,val in ((m9,s.ID_EXTRA[m9]),(famas,s.PARES[famas][0])):
            need(_uno(s.plantilla(procs[k]),'caja de la escalera')[0]==val,'Actor de escalera desconocido')
        need(src['balas']==s.PARES[famas][0][2],'Balas por paquete incompatibles')
        for k,pos,args,f in calls:
            if k!=m9:continue
            u=args[0][4][-1]
            antes=b.bytes(u)
            a=b.by[u][2]-u
            need(f and antes[a:a+3]==bytes.fromhex(m9)[::-1] and b.by[u][1]>>4==7,'Caja M9 desconocida')
            cambios[u]=antes[:a]+bytes.fromhex(famas)[::-1]+antes[a+3:]
        prev=Counter(k for k,_,_,_ in calls)
        need(len(cambios)==10 and prev[famas]+len(cambios)==5*src['cajas'],'Reparto de FA-MAS incoherente')
        rows.append(dict(tipo='municion_escalera',origen_psx=src['psx'],pc=src['pc'],
                         antes='Munición M9',despues='Munición FA-MAS',cajas_por_dificultad=src['cajas'],
                         reasignadas=len(cambios),cantidad=src['balas']))
    out=b.change(cambios)
    nuevos=list(s.llamadas(out))
    need(len(nuevos)==len(calls) and all(pos==p and (k==h or
         n=='area17a' and (k,h)==('9d94f0','058c9b')) for (k,pos,*_),(h,p,*_) in zip(calls,nuevos)),
         'Se alteraron las coordenadas de las cajas')
    return out

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_fuente is not None,'Falta leer las recogidas de campaña')
    src=_fuente[name]
    _,tab=_table(raw)
    procs={k:raw[slice(*bounds)] for k,bounds in tab.items()}
    calls=list(s.llamadas(procs[s.SUELO]))
    cuenta=Counter(k for k,*_ in calls)
    rows=[]
    cambios=dict(_arma(k,src,procs,cuenta,rows) for k in RUTA[name][1])
    if name in ('area06a','area17a','area17e'):
        cambios[s.SUELO]=_distribucion(name,src,procs,calls,rows)
    # Si no varía el tamaño, no mover la tabla de procedimientos ni su pie.
    out=bytearray(raw)
    for k,d in cambios.items():
        if len(d)==len(procs[k]):
            a,b=tab[k]
            out[a:b]=d
    out=bytes(out)
    for k,d in cambios.items():
        if len(d)!=len(procs[k]):
            if len(out)-tab['main'][1]<8:out=edit_main(out,procs['main'])
            out=edit_procedure(out,k,d)
    _,tabla=_table(out)
    need(set(tabla)==set(tab) and all(out[slice(*v)]==cambios.get(k,procs[k]) for k,v in tabla.items()),
         'Se modificó otro procedimiento de la sala')
    return out,rows
