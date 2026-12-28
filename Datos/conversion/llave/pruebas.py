"""Verifica los guiones reales y evalúa las expresiones de transporte y temperatura reconstruidas."""
import json,operator,sys,itertools
from pathlib import Path
from functools import lru_cache
from Narrativa_S22 import gcl_principal as g,stage_full as sf
from Narrativa_S22.darpa_stage_patch import need
from reglas.reglas import _table
from radio_pal import number,parsed_stage

from . import (Body,command_at,aplicar,origen,preparar,comprobar_rel,
               PROG,LLAVE,TEMP,TAG,p,RUTAS)
RUTA=['area21a','area22a','area22b','area22c','area22b','area22d','area23a','area23b','area24a','area24b']
ZONA='118015b4'
SENTIDO='160005c4'
OPS={0xa2:lambda a,b:not b,0xa4:operator.add,0xab:operator.eq,0xac:operator.ne,
     0xad:operator.lt,0xae:operator.le,0xaf:operator.gt,0xb0:operator.ge,
     0xb4:lambda a,b:bool(a or b),0xb5:lambda a,b:bool(a and b)}

@lru_cache(maxsize=256)
def leer(d):
    t,pc,end=g.token(d,0,len(d))
    need(t>>4==3 and end==len(d) and d[-1]==0xa0,'Expresión truncada')
    inst=[]
    while pc<end-1:
        tag,a,b=g.token(d,pc,end-1)
        if tag==0x21:
            b=pc+6
            need(d[pc:b]==bytes.fromhex(LLAVE),'Índice de objeto desconocido')
            inst.append(LLAVE)
        elif tag in (0x11,0x14,0x16,0x19):inst.append(d[pc:b].hex())
        elif tag==0xb6:inst.append('=')
        elif tag in OPS:inst.append(OPS[tag])
        else:
            v=number(d,(pc,tag,a,b,()))
            need(v is not None,'Literal de prueba desconocido')
            inst.append(v)
        pc=b
    return tuple(inst)
def ejecutar(d,mem):
    stk=[]
    def valor(q):return mem[q] if isinstance(q,str) else q
    for op in leer(d):
        if callable(op):
            der=valor(stk.pop());izq=valor(stk.pop())
            stk.append(op(izq,der))
        elif op=='=':
            val=valor(stk.pop());key=stk.pop()
            need(isinstance(key,str),'Asignación no reconocida')
            mem[key]=val;stk.append(val)
        else:stk.append(op)
    [q]=stk
    return valor(q)

def correr(b,raiz,mem):
    for k in b.kids[raiz]:
        _,tag,a,fin,_=b.by[k]
        if tag==0:break
        if tag>>4==3:
            ejecutar(b.bytes(k),mem)
            continue
        hijos=b.kids[k]
        if b.ident(k)==g.IF_COMMAND:
            if ejecutar(b.bytes(hijos[0]),mem):correr(b,hijos[1],mem)
            else:
                for o in hijos[2:-1]:
                    sub=b.kids[o]
                    if len(sub)==1 or ejecutar(b.bytes(sub[0]),mem):
                        correr(b,sub[-1],mem)
                        break
        elif b.ident(k)==bytes.fromhex('c92b08'):
            need([b.bytes(x).hex() for x in hijos[:3]]==['067282d2','21800368f1','eb'],'No es la llave PAL')
            mem[LLAVE]=number(b.src,b.by[hijos[3]])
        elif b.ident(k)==bytes.fromhex('98e38b'):
            need(number(b.src,b.by[hijos[0]])==60,'Cadencia térmica distinta')
        else:raise ValueError('Comando fuera del modelo térmico '+b.bytes(k).hex())
def proc(d,k):
    return Body(command_at(d,_table(d)[1],k))

def comprobar_viajes(d):
    main=proc(d,'main')
    direcciones={0x87fbae:11936,0x87fbab:11929,0x87fba2:11920,0x87fba8:11928}
    formas={0:1,1:3,2:2,-1:0}
    total=0
    for pr,dest,frec,voz,ret,dirgc,packed,cb in RUTAS:
        datos=origen()['rutas'][pr]
        [r]=[x for x in parsed_stage(d,'area22b')['references'] if x['packed']==packed]
        [pos]=main.find(bytes.fromhex(r['command_hex']))
        opts=[k for k in main.by[pos][4] if main.by[k][1]>>4==5 and main.src[main.by[k][2]]==ord('i')]
        need(len(opts)==2,'Falta la selección por dirección')
        tests=[main.bytes(main.kids[o][0]) for o in opts]
        for estado,(accion,direccion),(forma,llave) in itertools.product(range(237,251),direcciones.items(),formas.items()):
            ps={'1100000a':estado,'11800082':forma,'16000008':direccion}
            gc={PROG:estado+51,LLAVE:llave,SENTIDO:accion}
            legal=p.eval_expr(datos['direccion'],ps) and p.eval_expr(datos['regla'],ps)
            ok=all(ejecutar(e,gc) for e in tests)
            need(bool(legal)==ok,'Diferencia entre PSX y GC en la plataforma')
            if legal:
                correr(proc(d,cb),0,gc)
                need(gc[PROG]==p.decode_expr(datos['retorno'])[-1]+51,'Se desvía la fase de retorno')
            total+=1
        [actor]=[k for k in main.by[pos][4] if main.ident(k)==bytes.fromhex('a79265')]
        [espera]=[k for k in main.kids[actor] if main.by[k][1]>>4==5 and main.src[main.by[k][2]]==ord('t')]
        [lit]=main.kids[espera]
        ticks=number(main.src,main.by[lit])
        need(ticks==datos['ticks'],'Plazo del actor de montacargas distinto al de PSX')
    return total

def check_card(d):
    # Se evalúan los predicados tal como quedaron codificados en el GCX.
    # El estado de alarma se mantiene en el motor nativo y aquí se presupone libre.
    body=proc(d,'8f8802')
    total=0
    for j,key in enumerate(('021e','0150','3ac8')):
        num=0x2846fe+j
        [pos]=body.find(bytes([6])+num.to_bytes(3,'little'))
        trap=body.by[pos][4][-1]
        pcs=[u for u in body.by if body.by[u][1]>>4==3 and trap in body.by[u][4]
             and body.bytes(u)[-2]==0xb6 and bytes.fromhex(PROG) in body.bytes(u)]
        [pc]=pcs
        ruta=body.by[pc][4]
        [registro,habilitado,acierto]=[body.bytes(body.kids[k][0]) for k in ruta if body.ident(k)==g.IF_COMMAND][-3:]
        opcion=next(k for k in ruta if body.by[k][1]>>4==5 and body.src[body.by[k][2]]==ord('i'))
        limite=body.bytes(body.kids[opcion][0])
        x=origen()['control'][key]
        for fase,equipo,forma in itertools.product(range(237,252),(0,1),(-1,0,1,2)):
            ps={'1100000a':fase,'1180001e':16 if equipo else -1,'11800082':forma,'140601dc':0}
            gc={PROG:fase+51,'1180012e':42 if equipo else 0,LLAVE:{-1:0,0:1,1:3,2:2}[forma]}
            activo=all(ejecutar(t,gc) for t in (limite,registro,habilitado))
            valido=activo and ejecutar(acierto,gc)
            aceptado=not p.eval_expr(x['descartar'],ps) and p.eval_expr(x['aceptar'],ps)
            need(bool(valido)==bool(aceptado),'Desvío de lector '+key)
            if valido:
                ejecutar(body.bytes(pc),gc)
                need(gc[PROG]==p.decode_expr(x['escritura'])[2]+51,'Destino de lector incorrecto')
            total+=1
    return total

def comprobar_ruta(salas):
    ids={'area'+k:n for n,k in enumerate(['21a','22a','22b','22c','22d','23a','23b','24a','24b'],31)}
    enlaces=0;actores={}
    for zona,datos in salas.items():
        b=proc(datos,'6cb188')
        [actor]=[k for k in b.kids[0] if b.ident(k)==bytes.fromhex('a79265')]
        [efecto]=[k for k in b.kids[actor] if b.by[k][1]>>4==5 and b.src[b.by[k][2]]==101]
        actores[zona]=(b,b.kids[efecto][0])
        main=proc(datos,'main')
        [init]=main.find(bytes.fromhex('7488b16c00'))
        [guarda]=[main.bytes(main.kids[k][0]) for k in main.by[init][4] if main.ident(k)==g.IF_COMMAND][-1:]
        need(all(ejecutar(guarda,{PROG:s}) for s in (291,293,295,297)),'El servicio no se inicia en '+zona)
        if zona in ('area24a','area24b','area22b'):
            sala={'area22b':'s14e','area24a':'s16a','area24b':'s16d'}[zona]
            cd=origen()['ciclos'][sala]['cond']
            for f in range(237,252):
                need(bool(ejecutar(guarda,{PROG:f+51}))==bool(p.eval_expr(cd,{'1100000a':f})),
                     'La temperatura se controla en fases distintas')
    for x,y in sorted(set(zip(RUTA,RUTA[1:])) | set(zip(RUTA[1:],RUTA))):
        salto=bytes.fromhex('37118015b4')+bytes([193+ids[y]])+bytes.fromhex('b6a0')
        _,limites=_table(salas[x])
        need(any(salto in salas[x][a:b] and y.encode()+b'\0' in salas[x][a:b] for a,b in limites.values()),'Sin enlace '+x+' → '+y)
        enlaces+=1
    def ciclos(estado,zona,n):
        estado[ZONA]=ids[zona]
        for _ in range(n):correr(*actores[zona],estado)
    cambios=0
    for fase,partida,inicio,destino,temperatura in ((291,1,'area23a',2,0),(295,2,'area21a',3,-9000)):
        m={PROG:fase,LLAVE:partida,TEMP:temperatura,'190001ac':0}
        for tick in range(1,221):
            ciclos(m,inicio,1)
            if m[LLAVE]==destino:break
        need(m[LLAVE]==destino,'No es posible transformar la llave')
        cambios+=1
        # Simulación con diez actualizaciones por tramo intermedio. El tiempo real depende del jugador.
        for sala in RUTA[RUTA.index(inicio)+1:]:
            ciclos(m,sala,10)
            need(m[LLAVE]==destino,'La llave perdió su forma en el ensayo de trayecto')
    for pr in ('f728c8','470d79'):
        b=proc(salas['area24a'],pr)
        for t in range(-9000,9001):
            m={TEMP:t};correr(b,0,m);need(m=={TEMP:t},'El atajo cambia la temperatura')
    return dict(enlaces=enlaces,servicios=len(actores),transformaciones=cambios,atajos=36002)

def probar(dvd2,convertido=False):
    salas={}
    for meta,raw in sf.iter_gcx(Path(dvd2).read_bytes()):
        z=meta['name']
        if z not in RUTA or meta['resource_tag']!='06180720':continue
        if not convertido:
            raw2,registros=aplicar(2,z,TAG,raw)
            if registros:
                try:aplicar(2,z,TAG,raw2)
                except ValueError:pass
                else:raise ValueError('Conversión duplicada')
            raw=raw2
        salas[z]=raw
    return dict(viajes=comprobar_viajes(salas['area22b']),lectores=check_card(salas['area24b']),**comprobar_ruta(salas))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dvd2')
    parser.add_argument('--final',action='store_true')
    parser.add_argument('--psx',nargs=2,required=True)
    parser.add_argument('--rel')
    a=parser.parse_args()
    preparar(*a.psx)
    if a.rel:comprobar_rel(Path(a.rel).read_bytes())
    print(json.dumps(probar(a.dvd2,a.final),indent=2))
