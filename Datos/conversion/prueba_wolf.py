"""Comprueba el guion compartido con datos locales. No escribe en los discos.
python -B prueba_wolf.py stage.dat
"""
from itertools import product
from pathlib import Path
import sys
import stage,wolf as w
from jugable import puertas
from historia.gcl import Body, formula, PROG
from radio_pal import number
from Narrativa_S22.darpa_stage_patch import need

def evaluar(cuerpo,test):
    b=Body(cuerpo)
    candidatos=b.find(formula(test))
    if test==['==',PROG,165]:
        candidatos=[u for u in candidatos if any(b.ident(v)==bytes.fromhex('90d43b') and
                      w.proc('808cbc') in b.bytes(v) for v in b.by[u][4])]
    [pc]=candidatos
    _,_,i,end,_=b.by[pc]
    operaciones=[]
    while i<end:
        tag,a,z=w.g.token(cuerpo,i,end)
        if tag==0xa0:
            need(z==end,'Terminador prematuro')
            break
        if tag>>4 in (1,2,4):
            if tag>>4==2:_,_,z=w.g.token(cuerpo,z,end)
            operaciones.append(('var',cuerpo[i:z].hex()))
        elif 0xab<=tag<=0xb5:operaciones.append(('op',tag))
        else:
            numero=number(cuerpo,(i,tag,a,z,()))
            need(numero is not None,'Literal desconocido')
            operaciones.append(('num',numero))
        i=z
    def ejecutar(estado):
        pila=[]
        for tipo,v in operaciones:
            if tipo=='var':pila.append(estado[v])
            elif tipo=='num':pila.append(v)
            else:
                y,x=pila.pop(),pila.pop()
                pila.append({0xab:x==y,0xac:x!=y,0xad:x<y,0xae:x<=y,0xaf:x>y,
                             0xb0:x>=y,0xb4:bool(x or y),0xb5:bool(x and y)}[v])
        need(len(pila)==1,'Expresión incompleta')
        return bool(pila[0])
    return ejecutar

def probar(raw):
    args=(1,'area15a',w.TAG)
    out,rows=w.aplicar(*args,raw)
    assert w.aplicar(2,*args[1:],raw)==(raw,[])
    assert w.aplicar(1,'area14a',w.TAG,raw)==(raw,[])
    assert len(rows)==2 and len(out)%32==len(raw)%32
    assert stage.signature(stage.parsed_stage(raw,'area15a'))==stage.signature(stage.parsed_stage(out,'area15a'))
    for malo in [out, w.edit_procedure(raw,'1064b6',w.cuerpos(raw)['195ade'])]:
        try:w.aplicar(*args,malo)
        except (ValueError,RuntimeError):pass
        else:raise AssertionError('Guion inesperado aceptado')
    p=w.cuerpos(out)
    fuera=['==',w.RETIRADA,0]
    pruebas=[evaluar(p[k],t) for k,t in [
        ('1cfa9f',['&&',w.ORIGINAL,fuera]),('195ade',['&&',w.CIERRE,fuera]),
        ('bca133',['&&',w.ENTRADA,w.RETIRADA]),('8f8802',w.PRIMERA),
        ('8f8802',['==',PROG,165]),('1cfa9f',['==',w.VICTORIA,0])]]
    casos=0
    for f,origen,accion,arma1,arma2,a,b,c in product(
          (0,158,159,161,162,163,164,165,166,167,177,178,202,220,300),
          (0,0x4c21ba),(0x88dd18,0x346d94),(-1,0,5),(-1,0,5),(0,1),(0,1),(0,1)):
        estado={PROG:f,'16000150':origen,'43':accion,w.ARMAS[0]:arma1,w.ARMAS[1]:arma2,
                '140100c4':a,'14040126':b,'198015e4':c}
        normal=not (a or b or c)
        atajo=normal and origen==0x4c21ba and f in (162,163,164)
        rifle=arma1>=0 or arma2>=0
        esperado=[(not rifle or f>165) and not atajo,rifle and f<=165 and not atajo,
                  accion==0x88dd18 and atajo,normal and f in (162,163),f==165,not(normal and f==165)]
        assert [test(estado) for test in pruebas]==esperado,estado
        casos+=1
    return casos

def verificar(datos):
    [raw]=[x for r in stage.sf.stage_index(datos) if r['name']=='area15a'
           for g,b in stage.sf._groups(datos,r) for t,x in stage.assets(b,g) if t==w.TAG]
    casos=probar(raw)
    spec=puertas.identificar(raw)
    assert spec
    puertas.planes[1]={'area15a':spec}
    manual,_=puertas.aplicar(1,'area15a',w.TAG,raw)
    casos+=probar(manual)
    print('Wolf · dos perfiles de tarjeta y',casos,'combinaciones de estado verificadas')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Ejecuta sin -O')
    verificar(Path(sys.argv[1]).read_bytes())
