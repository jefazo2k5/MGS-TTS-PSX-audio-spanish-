"""Interpreta las dos condiciones y los actores de salida en los dos DVD."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import argparse,operator,json
from collections import Counter
import stage,estatuas
from . import preparar,aplicar,TAG,DESTINO,DERROTA,MODO,PARES,MARCA,PROG
from historia.gcl import g,Body,need
from reglas.reglas import _table
from radio_pal import number
from epilogo import CHARA
from jugable.verificar import comprobar as validar_rel
from zonas.analisis import recursos

OPS={0xab:operator.eq,0xaf:operator.gt,0xb0:operator.ge,0xb4:lambda a,b:a or b,0xb5:lambda a,b:a and b}


def rel(raw):
    validar_rel(raw)
    palabras={0x468c88:0xd0f066,0x41364:0x38600066,0x4136c:0x480b1051,0x41384:0x480b1139,
              0x4138c:0x418200dc,0x413ac:0x2c1f0002,0x413b0:0x41800014,0x413bc:0x38848000,
              0x413c0:0x4bffe41d,0x413cc:0x2c1f0003,0x413d8:0x38800100,0x413dc:0x4bffe401}
    need(all(raw[i:i+4]==v.to_bytes(4,'big') for i,v in palabras.items()),'Cambió la opción f del actor')
    return len(palabras)


@lru_cache(maxsize=128)
def leer(raw):
    t,i,end=g.token(raw,0,len(raw))
    need(t>>4==3 and raw[end-1]==0xa0 and end==len(raw),'Expresión no interpretable')
    valores=[]
    while i<end-1:
        t,a,z=g.token(raw,i,end-1)
        if t in (0x11,0x12,0x14,0x19):v=raw[i:z].hex()
        elif t in OPS:v=OPS[t]
        elif t==0xb6:v='='
        else:
            v=number(raw,(i,t,a,z,()))
            need(type(v)==int,'Operando inesperado')
        valores.append(v)
        i=z
    return tuple(valores)


def ejecutar(b,u,mem,creados):
    def valor(v):return mem[v] if type(v)==str else v
    def evalua(q):
        pila=[]
        for t in leer(b.bytes(q)):
            if callable(t):
                der=valor(pila.pop())
                pila.append(t(valor(pila.pop()),der))
            elif t=='=':
                der=valor(pila.pop())
                mem[pila.pop()]=der
                pila.append(der)
            else:pila.append(t)
        [r]=pila
        return valor(r)
    if b.ident(u)==g.IF_COMMAND:
        pred,entonces,*opts,z=b.kids[u]
        if evalua(pred):
            ejecutar(b,entonces,mem,creados)
        else:
            for opt in opts:
                [otro]=b.kids[opt]
                ejecutar(b,otro,mem,creados)
    elif b.ident(u)==CHARA:
        ident=number(b.src,b.by[b.kids[u][1]])
        [arg]=[b.kids[q][0] for q in b.kids[u] if b.by[q][1]>>4==5 and b.src[b.by[q][2]]==ord('f')]
        v=number(b.src,b.by[arg])
        creados.append((ident,mem[b.bytes(arg).hex()] if v is None else v))
    elif b.by[u][1]>>4==8:
        for q in b.kids[u][:-1]:ejecutar(b,q,mem,creados)
    elif b.by[u][1]>>4==3:evalua(u)
    else:raise ValueError('Acción inesperada en la selección de estatuas')


def probar(antes,despues):
    def partes(raw):
        return {k:raw[slice(*r)] for k,r in _table(raw)[1].items()}
    originales,finales=partes(antes),partes(despues)
    need(set(originales)==set(finales) and [k for k in originales if originales[k]!=finales[k]]==[DESTINO],
         'Se alteró otro procedimiento de la sala')
    a=Body(originales[DESTINO])
    b=Body(finales[DESTINO])
    lista=[(x,y) for x,y in zip(a.kids[0],b.kids[0],strict=True) if a.bytes(x)!=b.bytes(y)]
    need(len(lista)==2 and b.change({y:a.bytes(x) for x,y in lista})==a.src,'Cambios exteriores al selector')
    indices=[a.kids[0].index(x) for x,y in lista]
    ramas=[b.kids[0][q] for n in indices for q in (n,n+1)]
    s=Counter()
    derrota=Body(finales[DERROTA])
    [pc]=[i for i in derrota.by if derrota.ident(i)==g.IF_COMMAND and
          bytes.fromhex('12000021') in derrota.bytes(derrota.kids[i][0])]
    for cuenta,previa in product((0,1,4,5,6,255),(0,1)):
        mem={'12000021':cuenta,MARCA:previa}
        ejecutar(derrota,pc,mem,[])
        need(mem[MARCA]==int(previa or cuenta>=5),'Error en la marca de reintento')
        s['umbral']+=1
    for valores in product((0,1),repeat=6):
        especial,galeria,otro,marca,rota1,rota2=valores
        campaña=not(especial or galeria or otro)
        for intentos in product((2,3),repeat=4):
            for fase in (149,150):
                mem={'140100c4':especial,'14040126':galeria,'198015e4':otro,MARCA:marca,PROG:fase,
                     '1100002e':rota1,'11000030':rota2}
                mem.update(zip(('11000032','11000028','11000024','110003a0'),intentos))
                creados=[]
                for q in ramas:ejecutar(b,q,mem,creados)
                permiso=marca if campaña else (max(intentos)>2 or fase>=150)
                esperado=[(rota,3) if mem[v] else (normal,0 if permiso else 2) for normal,rota,v,cb in PARES.values()]
                need(creados==esperado,'Estatua duplicada, omitida o en estado erróneo')
                s['campaña' if campaña else 'modos_especiales']+=1
    return s


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('cd1','cd2','dvd1','dvd2','rel'):parser.add_argument(k,type=Path)
    a=parser.parse_args()
    preparar(a.cd1,a.cd2)
    cuenta=Counter(palabras_rel=rel(a.rel.read_bytes()))
    for i,dvd in enumerate((a.dvd1,a.dvd2),1):
        base=dvd.read_bytes()
        [(_,_,hzm,previo)]=recursos(base,{'area13a'})
        salida,info=stage.rebuild(base,i,(estatuas,))
        del base
        [(_,_,nuevo,actual)]=recursos(salida,{'area13a'})
        del salida
        need(nuevo==hzm,'Se modificó el HZM de Mantis')
        cuenta.update(probar(previo,actual))
        cuenta['recursos_releidos']+=info['recursos_releidos']
        try:aplicar(i,'area13a',TAG,actual)
        except ValueError:cuenta['reaplicaciones_rechazadas']+=1
        else:raise ValueError('No se rechazó la segunda aplicación')
    print(json.dumps(cuenta,ensure_ascii=False))


if __name__=='__main__':main()
