"""Verifica los selectores de escenas y la prioridad de las respuestas de error PAL."""
import itertools,sys
from pathlib import Path
from inicio.pruebas import probar
from . import preparar,aplicar,objetivos,selector,Body,need,_table,proc,block,formula
from Narrativa_S22 import stage_full as sf
from radio_pal import parsed_stage

def codigo(d):
    b=Body(d[slice(*_table(d)[1]['main'])])
    ks=b.kids[selector(b)]
    need(b.bytes(ks[0])==formula('19000574') and proc('964200') in b.bytes(ks[1]),
         'La escena de rechazo ha perdido prioridad')
    return b.bytes(ks[1]),[tuple(b.bytes(k) for k in b.kids[o]) for o in ks[2:-2]]

def correr(dvd2,final=False):
    data=Path(dvd2).read_bytes()
    [(z,t,raw)]=[(m['name'],int(m['resource_tag'],16),d)
              for m,d in sf.iter_gcx(data) if (m['name'],int(m['resource_tag'],16)) in objetivos(2)]
    if not final:
        nuevo,filas=aplicar(2,z,t,raw)
        need(len(filas)==8,'Faltan ramas de s16d')
        need(len(parsed_stage(raw,z)['opaque'])==len(parsed_stage(nuevo,z)['opaque']),'Órdenes opacas')
        need(codigo(raw)[0]==codigo(nuevo)[0],'Se ha alterado la gestión de errores')
    else:nuevo=raw
    rechazo,ramas=codigo(nuevo)
    need(len(ramas)==9,'Cantidad de alternativas de escena')
    demos={279:'687873',287:'6878b3',290:'686875',292:'686c75',298:'686877'}
    radios={284:'412b9b',285:'412b9b',299:'612b1b',300:'612b1b'}
    destinos={280:'5a6d8c',286:'e2f69e'}
    total=avisos=escenas=reactivadas=fallos=0
    for fase,gal,modo,error in itertools.product(range(-1,401),range(2),range(2),(0,1,2,4)):
        candidatas=[] if error else [a for k,a in ramas if probar(k,fase,gal,modo)]
        need(len(candidatas)<=1,'Doble activación en sala de control')
        real=rechazo if error else (candidatas[0] if candidatas else block())
        esperado=block()
        if error:
            esperado=rechazo;fallos+=1
        elif fase in demos:
            esperado=block(proc(demos[fase]));escenas+=1
        elif not (gal or modo):
            if fase in radios:
                esperado=block(proc('795729'),proc(radios[fase]));avisos+=1
            if fase in destinos:
                esperado=block(proc(destinos[fase]));reactivadas+=1
        need(real==esperado,f'{fase}, galería {gal}, modo {modo}, error {error}')
        total+=1
    return dict(casos=total,escenas=escenas,radios=avisos,recuperaciones=reactivadas,errores=fallos)

if __name__=='__main__':
    preparar(*sys.argv[1:3])
    print(correr(sys.argv[3],'--final' in sys.argv))
