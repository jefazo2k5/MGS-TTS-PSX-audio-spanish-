"""python -B -m tramo2.pruebas STAGE1.DIR STAGE2.DIR stage1.dat stage2.dat

Los dos STAGE PAL deben llevar aplicada la primera conversión de historia.
"""
import json
import sys
from pathlib import Path
import tramo2 as t
from Narrativa_S22.stage_full import iter_gcx
from stage import rebuild

def ejecutar(b,u,estado):
    """Lector independiente del subconjunto de expresiones generado."""
    d=b.src
    _,tag,i,end,_=b.by[u]
    assert tag>>4==3
    pila=[]
    while i<end:
        tag,a,z=t.g.token(d,i,end)
        if tag==0xa0:
            assert len(pila)==1 and z==end
            return pila[0]
        if 0xa1<=tag<=0xb7:
            y,x=pila.pop(),pila.pop()
            pila.append({0xa2:not y,0xab:x==y,0xac:x!=y,0xad:x<y,0xae:x<=y,0xaf:x>y,
                         0xb0:x>=y,0xb4:x or y,0xb5:x and y}[tag])
        elif tag>>4 in (1,2):
            if tag>>4==2:
                _,_,z=t.g.token(d,z,end)
            pila.append(estado[d[i:z].hex()])
        else:
            num=t.number(d,(i,tag,a,z,()))
            assert num is not None
            pila.append(num)
        i=z
    raise AssertionError('Expresión incompleta')

def predicados(b,pc):
    hijos=b.kids[pc]
    return [hijos[0]]+[b.kids[v][0] for v in hijos[2:-1]
           if b.by[v][1]>>4==5 and b.src[b.by[v][2]]==ord('i')]

def seleccion(b,pc,estado):
    return next((i for i,u in enumerate(predicados(b,pc)) if ejecutar(b,u,estado)),None)

def verificar_demos(nombre,raw,out):
    a=t.Sala(nombre,raw)
    b=t.Sala(nombre,out)
    familia=nombre[4:6]
    fase={'12':83,'13':133,'14':151,'15':166,'16':178,'17':217,'18':225,'19':230,'20':241}[familia]
    _,k,selector=a.selector(fase)
    def buscar(sala):
        return t.unico((pc for pc in sala.b.by if sala.b.ident(pc)==t.g.IF_COMMAND and
                        t.proc(k) in sala.b.bytes(pc) and len(predicados(sala.b,pc))>=len(predicados(a.b,selector))),
                        'selector editado')
    nuevo=buscar(b)
    rescate={'15':range(167,171),'16':[179,180],'19':[232],'20':[242]}.get(familia,[])
    contador=0
    for galeria,visor in ((0,0),(1,0),(0,1)):
        for f in range(360):
            estado={'14040126':galeria,'198015e4':visor,t.G:f,'14000044':0,'140706c3':0}
            anterior=seleccion(a.b,selector,estado)
            actual=seleccion(b.b,nuevo,estado)
            if f in rescate and not (galeria or visor):
                assert anterior is None and actual is not None,(nombre,f)
            else:
                assert anterior==actual,(nombre,f,anterior,actual)
            contador+=1
    if familia=='16':
        inner=t.unico((u for u in b.b.by if b.b.ident(u)==t.g.IF_COMMAND and nuevo in b.b.by[u][4]
                      and t.formula(['==',t.G,197]) in b.b.bytes(u)),'rama si se cedió')
        for f in rescate:
            for paso in range(4):
                estado={'14040126':0,'198015e4':0,t.G:f,'14000044':1,'190003e4':paso}
                assert seleccion(b.b,nuevo,estado)==0
                actual=seleccion(b.b,inner,estado)
                assert actual==(paso if paso<3 else 5)
    if familia=='17':
        actor=b.cuerpo(k)
        u=t.unico(actor.find(t.formula(['!=',t.CUERDA,0])),'rama de cuerda')
        for en_bolsa in (0,1):
            assert ejecutar(actor,u,{t.CUERDA:en_bolsa})==bool(en_bolsa)
    return contador

def probar(c1,c2,r1,r2):
    json.dumps(t.preparar(c1,c2))
    pruebas=0
    for dvd,ruta in enumerate((r1,r2),1):
        vistos=set()
        data=Path(ruta).read_bytes()
        for meta,raw in iter_gcx(data):
            n,tag=meta['name'],int(meta['resource_tag'],16)
            if (n,tag) not in t.objetivos(dvd):continue
            assert (n,tag) not in vistos
            vistos.add((n,tag))
            out,filas=t.aplicar(dvd,n,tag,raw)
            assert raw!=out and filas
            assert t.aplicar(dvd,n,tag,raw)==(out,filas)
            assert t.aplicar(dvd,n,tag+1,raw)==(raw,[])
            json.dumps(filas)
            if n.startswith('demo'):
                pruebas+=verificar_demos(n,raw,out)
            if n=='area17a':
                fila=next(x for x in filas if x['canal']==14112)
                b=t.Sala(n,out).b
                pc=t.unico(b.find(t.formula(fila['predicado_gc'])),'tarjeta')
                for item in (0,18,20):
                    assert ejecutar(b,pc,{t.G:210,t.ITEM:item,'1405005d':0,'14070040':0})==(item==18)
            if n in ('area18a','area19a'):
                row=filas[0]
                b=t.Sala(n,out).cuerpo(row['proc_gc'])
                pc=t.unico(b.find(t.formula(row['predicado_gc'])),'entrada de azotea')
                assert row['espera_gc']==64
                if n=='area18a':
                    for arma in (-2,-1,0,1):
                        for escena in (0,1):
                            for estado in (224,225):
                                env={t.G:estado,'1402040c':escena,t.V['1180002a']:arma}
                                assert ejecutar(b,pc,env)==(arma>=0 and escena and estado<225)
            if n=='area13a':
                row=next(x for x in filas if 'espera_gc' in x)
                assert row['espera_gc']==120
                assert len(t.Sala(n,out).cuerpo(row['proc_gc']).find(t.option('t',t.literal(700))))==2
        assert vistos==t.objetivos(dvd)
        result,informe=rebuild(data,dvd,[t])
        assert informe['recursos_modificados']==len(vistos)
        print(dvd,len(vistos),informe['recursos_releidos'],informe['diferencia_bytes'])
        del result,data
    print('Evaluaciones de los selectores',pruebas)

if __name__=='__main__':
    probar(*sys.argv[1:])
