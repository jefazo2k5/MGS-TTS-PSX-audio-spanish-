"""Traslada resistencia y desmayo del guardia normal de PSX a los dos actores PAL."""
from pathlib import Path
import struct
from historia.gcl import Body, formula, gate, edit_main, need
from reglas.reglas import _table
from psx import gcx_psx as p
from equipo import PARTIDA
from equipo.pruebas import ejecutar
from sigilo import SALAS, GUARDIAS, DESTINO, objetivos, _actores, _uno, _ramas, _actores_pal
from .parchear import parchear, verificar

VIDA='110000b4'
ATURD='110000b6'
# 7F206780 descuenta 1.000 unidades por impacto normal en el torso.
# Se contrasta el valor contra el EXE y los dos constructores de guardias.
UNIDAD=1000
BASE=64
_perfiles=None

def motor(exe,rel):
    ins=struct.unpack_from('<10I',exe,0x80077a40-struct.unpack_from('<I',exe,24)[0]+2048)
    need(ins[0:2]==(0x24020001,0x16620007) and ins[3:7]==(0x3c03800b,0x84635f44,0x24020009,0x14620002)
         and ins[2]==ins[7]==0x24020000+BASE and ins[8]==0x24020000+4*BASE and ins[9]==0xae020154,
         'PSX. No se reconoce el daño de la bala del jugador')
    for pos,val in {0x35b938:0x3860006c,0x35b950:0x38600066,0x1fa210:0x3860006c,0x1fa228:0x38600066,
                    0x1ba0cc:0xb0830eec,0x1ba0e4:0xb0a30eee,0x1ba0d8:0xb0830ef4,
                    0x206780:0x38060000-UNIDAD,0x206784:0xb01f0f04,
                    0x38afa0:0x39400003,0x383cf0:0x39000004,0x37b868:0x7d5ff02e}.items():
        need(struct.unpack_from('>I',rel,pos-0x8000)[0]==val,'Cambio en guardia PAL en 7F%06X'%pos)
    need(struct.unpack_from('>4I',rel,0x48b094)==(1,2,3,18),'Falta el identificador de FA-MAS')
    return dict(bala=ins[7]&65535,psg1=ins[8]&65535,unidad_pal=UNIDAD,psx='80077A40')

def _extraer(ruta):
    data=Path(ruta).read_bytes()
    indice=p.stage_index(data)
    perfil={}
    for zona in [s for s,_ in SALAS.values()]+['s15c']:
        r=_uno((r for r in indice if r[0]==zona),zona)
        gcx=_uno((v for k,t,v in p.iter_stage(data,*r) if (k,t)==('ea54',b'g')),zona)
        actores=list(_actores(p.Reader(gcx).script(),0x6e9a))
        pares=set()
        for c in actores:
            opts=c['options']
            pares.add(tuple(_uno(opts.get(k,[]),zona+' -'+k) for k in 'lf'))
        vida,fatiga=_uno(pares,zona)
        need(vida in (128,192,256) and fatiga==7,'Guion de resistencia no compatible en '+zona)
        perfil[zona]=dict(vida_psx=vida,desmayo=fatiga,impactos=vida//BASE,
                          vida_pal=vida*UNIDAD//BASE,actores_psx=len(actores))
    need(perfil.pop('s15c')==perfil['s15a'],'Discrepancia entre la escena y la patrulla del almacén')
    return perfil

def preparar(cd1,cd2):
    global _perfiles
    _perfiles=None
    a,b=_extraer(cd1),_extraer(cd2)
    need(a==b,'Discrepancia de la resistencia entre CD')
    _perfiles=a
    return a

def _leer(raw,name,perfil,final):
    _,bounds=_table(raw)
    clases=_actores_pal(raw,bounds,name)
    n=sum(clases.values())
    for k,var in zip('lf',(VIDA,ATURD)):
        key=bytes.fromhex(var)
        need(raw.count(key)==n+(10 if final else 5) and
             raw.count(bytes([0x55,ord(k)])+key)==n,'Uso adicional de resistencia en '+name)
    for a,z in bounds.values():
        src=raw[a:z]
        if not any(k in src for k in GUARDIAS):continue
        actor=Body(src)
        for pc in actor.by:
            if actor.ident(pc)!=b'\xa7\x92\x65':continue
            ar=actor.kids[pc]
            if actor.bytes(ar[0]) in GUARDIAS:
                for k,v in zip('lf',(VIDA,ATURD)):
                    opt=bytes([0x55,ord(k)])+bytes.fromhex(v)
                    need(sum(actor.bytes(j)==opt for j in ar)==1,'Sin enlace del actor '+name)
    a,z=bounds['main']
    b=Body(raw[a:z])
    cambios={}
    casos=0
    for nivel,var,pc,_ in _ramas(b):
        if var!=DESTINO[0]:continue
        parent=b.by[pc][4][-1]
        xs=b.kids[parent]
        oldlife,oldf= {10:(3000,3),20:(3000,7),30:(3000,9),40:(4000,14),50:(6000,19)}[nivel]
        need([b.bytes(j) for j in xs[4:6]]==[formula(['=',VIDA,oldlife]),formula(['=',ATURD,oldf])],
             'Resistencia PAL desconocida en '+name)
        accion=gate(PARTIDA,formula(['=',VIDA,perfil['vida_pal']])+formula(['=',ATURD,perfil['desmayo']]))
        if final:
            need(b.bytes(xs[6])==accion,'La regla no quedó en la rama esperada')
            for flags in range(8):
                mem={'140100c4':flags&1,'14040126':(flags>>1)&1,'198015e4':flags>>2}
                ejecutar(b,parent,mem)
                need((mem[VIDA],mem[ATURD])==((oldlife,oldf) if flags else
                     (perfil['vida_pal'],perfil['desmayo'])),'Error en la rama de guardias '+name)
                casos+=1
        else:cambios[xs[5]]=b.bytes(xs[5])+accion
    return b,cambios,dict(clases=clases,casos=casos,ubicaciones=n)

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_perfiles is not None,'Faltan los dos CD españoles')
    zona=SALAS[name][0]
    perfil=_perfiles[zona]
    b,cambios,_=_leer(raw,name,perfil,False)
    need(len(cambios)==5,'Faltan dificultades de guardias')
    nuevo=edit_main(raw,b.change(cambios))
    _,_,info=_leer(nuevo,name,perfil,True)
    return nuevo,[dict(tipo='resistencia',origen_psx=zona,**info,**perfil)]

def comprobar_disco(disc,datos,perfiles):
    from stage import assets
    from historia.gcl import sf
    obs={}
    for r in sf.stage_index(datos):
        n=r['name']
        if n not in SALAS or disc not in SALAS[n][1]:continue
        for offset,bloque in sf._groups(datos,r):
            for tag,raw in assets(bloque,offset):
                if (n,tag) not in objetivos(disc):continue
                need(n not in obs,'Duplicado de guardias '+n)
                _,_,obs[n]=_leer(raw,n,perfiles[SALAS[n][0]],True)
    need(set(obs)=={n for n,_ in objetivos(disc)},'Faltan áreas de resistencia en el DVD')
    return obs
