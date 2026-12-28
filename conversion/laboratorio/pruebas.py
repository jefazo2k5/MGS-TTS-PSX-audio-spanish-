"""Evalúa los selectores completos tras la traducción de películas, en historia y modos especiales."""
from pathlib import Path
import itertools,sys
from inicio.pruebas import probar
from . import preparar,aplicar,objetivos,selector,Body,need,_table,formula,G,g,proc,block
from Narrativa_S22 import stage_full as sf
from radio_pal import parsed_stage

def cuerpo(d,k):
    return Body(d[slice(*_table(d)[1][k])])

def ramas(d):
    b=cuerpo(d,'main')
    ks=b.kids[selector(b)]
    return [tuple(b.bytes(k) for k in par) for par in [ks[:2]]+[b.kids[x] for x in ks[2:-2]]]

def elegir(opciones,f,gal,modo):
    activas=[v for t,v in opciones if probar(t,f,gal,modo)]
    need(len(activas)<=1,'Dos ramas del selector activas')
    return activas[0] if activas else None

def probar_dvd(path,final=False):
    data=Path(path).read_bytes()
    vistas=set()
    casos=0;reentradas=0;previas=0
    for m,raw in sf.iter_gcx(data):
        z,t=m['name'],int(m['resource_tag'],16)
        if (z,t) not in objetivos(1):continue
        vistas.add((z,t))
        if final:
            nuevo=raw
        else:
            nuevo,filas=aplicar(1,z,t,raw)
            need(len(filas)==(1 if z=='demo06b' else 2),'Faltan radios PSX')
            need(len(parsed_stage(raw,z)['opaque'])==len(parsed_stage(nuevo,z)['opaque']),'Órdenes opacas')
        refs=parsed_stage(nuevo,z)['references']
        activo=ramas(nuevo)
        anterior=activo[:-len(refs)] if final else ramas(raw)
        need(anterior==activo[:-len(refs)],'El selector de DEMO y vídeos cambió de contenido')
        planes={'demo06b':[((57,),61,'812b77')],'demo12b':[((92,93),95,'b12b97'),((112,113),115,'c12b17')]}[z]
        for f,gal,modo in itertools.product(range(-1,401),range(2),range(2)):
            original=elegir(anterior,f,gal,modo)
            real=elegir(activo,f,gal,modo)
            blanco=original
            for fases,dest,actor in planes:
                permitido=bool(f in fases and not gal and not modo)
                if permitido:
                    need(not original,'Reentrada ocupada')
                    blanco=block(proc('795729'),proc(actor))
                    reentradas+=1
                if z=='demo12b':
                    b=cuerpo(nuevo,actor)
                    u=b.kids[0][0]
                    need(b.ident(u)==g.IF_COMMAND,'Falta la asignación previa a la llamada')
                    pred,accion=b.kids[u][:2]
                    need(probar(b.bytes(pred),f,gal,modo)==permitido and
                         b.bytes(accion)==block(formula(['=',G,dest])),'Fase previa incorrecta')
                    previas+=1
            need(real==blanco,f'{z}, fase {f}: destino erróneo de la reentrada')
            casos+=1
    need(vistas==objetivos(1),'Faltan escenarios')
    return dict(selectores=casos,entradas=reentradas,escrituras_evaluadas=previas)

if __name__=='__main__':
    preparar(*sys.argv[1:3])
    print(probar_dvd(sys.argv[3],'--final' in sys.argv))
