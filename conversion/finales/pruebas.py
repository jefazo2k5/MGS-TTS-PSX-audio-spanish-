"""python -B -m finales.pruebas STAGE1 STAGE2 DARPA2"""
import json
import sys
from pathlib import Path
from Narrativa_S22.stage_full import iter_gcx
from . import preparar, objetivos, aplicar, _table, Body, formula, G, P, F, p, FASES, R


def probar(c1,c2,d2):
    import secuencias
    secuencias.preparar(Path(c1),Path(c2))
    fuente=preparar(c1,c2)
    assert not objetivos(1)
    vistos=set()
    for meta,raw in iter_gcx(Path(d2).read_bytes()):
        n,t=meta['name'],int(meta['resource_tag'],16)
        if (n,t) not in objetivos(2): continue
        vistos.add((n,t))
        assert aplicar(1,n,t,raw)==(raw,[])
        previo,_=secuencias.aplicar(2,n,t,raw)
        final,reglas=aplicar(2,n,t,previo)
        assert aplicar(2,n,t,previo)==(final,reglas)
        assert len(reglas)==len(fuente['d18a' if n=='demo26a' else 's20a'])
        json.dumps(reglas)
        _,a=_table(previo)
        _,b=_table(final)
        assert set(a)==set(b)
        main=Body(final[slice(*b['main'])])
        for v in reglas:
            if v['tipo']=='demo':
                assert main.find(formula(v['selector_gc']))
                assert v['dmo_gc'].encode()+b'\0' in final[slice(*b[v['entrada_gc']])]
            else:
                destino=Body(final[slice(*b[v['retorno_gc']])])
                assert destino.find(formula(['=',G,v['fin_gc']]))
                assert previo[slice(*a[v['radio_gc']])]==final[slice(*b[v['radio_gc']])]
                assert previo[slice(*a[v['retorno_gc']])]==destino.src
                for valor in (0,1):
                    assert p.calc(v['test'],{P:v['fase'],F:valor})==(v['fase']!=279 or valor==0)
        if n=='demo26a':
            for fase in range(317,330,2):
                patron=formula(['==',G,fase])
                assert previo.count(patron)==final.count(patron)
        print(n,len(reglas),'enlaces, delta',len(final)-len(previo))
    assert vistos==objetivos(2)

if __name__=='__main__':
    probar(*sys.argv[1:])
