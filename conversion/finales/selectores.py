"""Prueba las expresiones binarias de los selectores de escenas, sin emular la consola.

python -B -m finales.selectores CD1 CD2 DARPA1 DARPA2
"""
from pathlib import Path
import celdas,finales,torres,secuencias
from radio_pal import number
from Narrativa_S22.stage_full import iter_gcx
from historia.gcl import g,formula,Body,PROG as G
from reglas.reglas import _table
import sys

def part(d,u,e):
 t,a,b=g.token(d,u,e)
 return t,a,b

def pred(src,u,env):
 t,a,b=part(src,u,len(src)); assert t>>4==3
 stack=[]
 while a<b:
  t,i,j=part(src,a,b)
  if t==0xa0:
   assert len(stack)==1 and j==b
   return stack[0]
  elif 0xa0<t<=0xb7:
   r=stack.pop()
   l=stack.pop()
   stack.append({0xa2:not r,0xab:l==r,0xac:l!=r,0xad:l<r,0xae:l<=r,0xaf:l>r,0xb0:l>=r,0xb4:l or r,0xb5:l and r}[t])
  elif t>>4==1: stack.append(env[src[a:j].hex()])
  else:
   k=number(src,(a,t,i,j,()))
   assert k is not None
   stack.append(k)
  a=j
 raise ValueError('expresión no terminada')

mods=[celdas,finales,torres]
def probar(n,raw):
 _,bs=_table(raw)
 b=Body(raw[slice(*bs['main'])])
 base={
 'demo05a':(24,[24,26,28,32,36,38,42,117,263],[33,34,43,44]),
 'demo15a':(155,[155,159,166,202],[160,*range(203,209)]),
 'demo23a':(257,[257,259,261,265],[266,267]),
 'demo26a':(333,[333,335,337],[330]),
 'demo51a':(350,[347,350,353],[351])}
 if n=='demo05b': n='demo05a'
 if n=='demo23b': n='demo23a'
 if n=='demo51c': n='demo51a'
 phase,fijos,radio=base[n]
 # Ubicar selector por número y estructura de alternativas del IF.
 sels=[u for u in b.by if b.ident(u)==g.IF_COMMAND and len(b.kids[u])>5 and
       b.bytes(u).count(bytes.fromhex(G))>=5]
 assert len(sels)==1,(n,sels)
 ks=b.kids[sels[0]]
 exprs=[ks[0]]+[b.kids[v][0] for v in ks[2:-2]]
 ini=330 if n=='demo26a' else 0
 total=0
 for flag in (0,1):
  for gal,visor in ((0,0),(1,0),(0,1)):
   for i in range(ini,360):
    env={G:i,'14000044':flag,'14040126':gal,'198015e4':visor}
    a=sum(pred(b.src,u,env) for u in exprs)
    valido=(i in fijos or (i in radio and not (gal or visor)))
    if n=='demo26a':
     valido |= bool(i==338 and not (flag or gal or visor) or (i==341 and (not flag or gal or visor)))
    assert a==int(valido),(n,i,flag,gal,visor,a,valido)
    total+=1
 return total
def contrastar(cd1,cd2,dvd1,dvd2):
 for m in mods+[secuencias]:
  m.preparar(Path(cd1),Path(cd2))
 cnt=0
 for d,dvd in enumerate((dvd1,dvd2),1):
  for meta,raw in iter_gcx(Path(dvd).read_bytes()):
   n,t=meta['name'],int(meta['resource_tag'],16)
   if not n.startswith('demo'):continue
   for m in mods:
    if (n,t) not in m.objetivos(d):continue
    previo,_=secuencias.aplicar(d,n,t,raw)
    res,_=m.aplicar(d,n,t,previo)
    total=probar(n,res)
    print(n,total)
    cnt+=total
 print('total',cnt)
 assert cnt==15300
if __name__=='__main__':
 contrastar(*sys.argv[1:])
