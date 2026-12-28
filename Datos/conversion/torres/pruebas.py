"""python -B -m torres.pruebas STAGE1 STAGE2 DARPA1 DARPA2"""
import json
import sys
from pathlib import Path
from Narrativa_S22.stage_full import iter_gcx
from . import preparar, objetivos, aplicar, _table, Body, formula, option, literal, G

def probar(c1,c2,d1,d2):
    fuentes=preparar(c1,c2)
    assert len(fuentes['s10a']['avisos'])==3
    for dvd,ruta in enumerate((d1,d2),1):
        vistos=set()
        for meta,raw in iter_gcx(Path(ruta).read_bytes()):
            n,t=meta['name'],int(meta['resource_tag'],16)
            if (n,t) not in objetivos(dvd): continue
            assert (n,t) not in vistos
            vistos.add((n,t))
            data,reglas=aplicar(dvd,n,t,raw)
            assert aplicar(dvd,n,t+1,raw)==(raw,[])
            assert aplicar(dvd,n,t,raw)==(data,reglas)
            assert data!=raw
            json.dumps(reglas)
            _,a=_table(raw)
            _,b=_table(data)
            assert set(a)==set(b)
            main=Body(data[slice(*b['main'])])
            if n=='demo15a':
                assert main.find(formula(['==',G,166]))
            for v in reglas:
                if v['tipo']=='llamada':
                    pre=Body(data[slice(*b[v['entrada_gc']])])
                    assert pre.find(formula(v['predicado_gc']))
                    fin=Body(data[slice(*b[v['retorno_gc']])])
                    assert fin.find(formula(['=',G,v['fin_gc']]))
                    assert raw[slice(*a[v['radio_gc']])]==data[slice(*b[v['radio_gc']])]
                    assert raw[slice(*a[v['retorno_gc']])]==fin.src
                else:
                    assert main.find(formula(v['predicado_gc']))
                    if v.get('espera'):
                        assert main.find(option('t',literal(2*v['espera'])))
            print(dvd,n,len(reglas),'enlaces, delta',len(data)-len(raw))
        assert vistos==objetivos(dvd)

if __name__=='__main__':
    probar(*sys.argv[1:])
