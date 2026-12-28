"""Ejecutar como python -B -m celdas.pruebas CD1 CD2 DARPA1 DARPA2."""
import sys
import json
from pathlib import Path
from Narrativa_S22.stage_full import iter_gcx
from . import preparar, objetivos, aplicar, _table, Body, formula, option, literal, G, SOCOM

def probar(c1,c2,d1,d2):
    fuentes=preparar(c1,c2)
    assert len(fuentes['eventos'])==8
    for dvd,ruta in enumerate((d1,d2),1):
        vistos=set()
        for meta,raw in iter_gcx(Path(ruta).read_bytes()):
            n,t=meta['name'],int(meta['resource_tag'],16)
            if (n,t) not in objetivos(dvd):
                continue
            assert (n,t) not in vistos
            vistos.add((n,t))
            data,reglas=aplicar(dvd,n,t,raw)
            assert aplicar(dvd,n,t+1,raw)==(raw,[])
            assert aplicar(dvd,n,t,raw)==(data,reglas)
            json.dumps(reglas)
            _,a=_table(raw)
            _,b=_table(data)
            assert set(a)==set(b)
            tocados={k for k in a if raw[slice(*a[k])]!=data[slice(*b[k])]}
            assert len(tocados)==(4 if n.startswith('demo') else 1)
            principal=Body(data[slice(*b['main'])])
            assert principal.find(option('t',literal(2*fuentes['registro'][-1]['espera'])))
            assert not principal.find(option('t',literal(1800)))
            if n.startswith('demo'):
                for fila in reglas:
                    if fila['tipo']=='escena':
                        assert principal.find(formula(fila['predicado_gc']))
                        if 'arma' in fila:
                            arma=Body(data[slice(*b[fila['entrada_gc']])])
                            assert arma.find(formula(['==',SOCOM,-1]))
                            assert not arma.find(formula(['<',SOCOM,0]))
                    if fila['tipo']=='llamada':
                        pre=Body(data[slice(*b[fila['entrada_gc']])])
                        assert pre.find(formula(fila['predicado_gc']))
                        fin=Body(data[slice(*b[fila['retorno_gc']])])
                        assert fin.find(formula(['=',G,fila['fin_gc']]))
            print(n,len(reglas),'reglas, cambios en',sorted(tocados))
        assert vistos==objetivos(dvd)

if __name__=='__main__':
    probar(*sys.argv[1:])
