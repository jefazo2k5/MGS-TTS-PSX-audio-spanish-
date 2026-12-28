"""Traslada puntos de guardia de HZM PSX a la malla de rutas del HZM PAL."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import math
from struct import unpack_from as u, pack_into
from .geometria import celdas

def verificar(ok, mensaje):
    if not ok:
        raise ValueError("Patrullas. " + mensaje)

def sha(b):
    return sha256(b).hexdigest()

def extraer_psx(b):
    # HZM de PlayStation. Coordenadas X, Z, Y y orden. El perfil usa solo X, Z.
    version=u('<H',b,0)[0]
    n=u('<H',b,14)[0]
    pos=u('<I',b,24)[0]
    cursor=pos+8*n
    verificar(version in (1,2) and cursor<=len(b),'Cabecera PSX no admitida')
    rutas={}
    for i in range(n):
        k,ini=u('<II',b,pos+8*i)
        verificar(ini==cursor and ini+8*k<=len(b),'Directorio de rutas PSX incorrecto')
        rutas[i]=[u('<3hH',b,ini+8*j) for j in range(k)]
        cursor+=k*8
    return rutas

def extraer_pal(b):
    version,capas,n=u('>HHH',b)
    pos,ini,fin,limite=u('>4I',b,40)
    verificar(version==5 and capas and pos==64 and pos+n*12<=fin<=ini<=limite<=len(b),
              'Cabecera HZM PAL no admitida')
    cursor=ini
    rutas={}
    for i in range(n):
        k,p,extra=u('>H2xII',b,pos+i*12)
        verificar(not extra and p==cursor and p+40*k<=limite,'Directorio de rutas PAL incorrecto')
        rutas[i]=[(p+40*j,u('>6fhh4BII',b,p+40*j)) for j in range(k)]
        cursor+=40*k
    verificar(0<=limite-cursor<16,'Datos de trayectos no reconocidos')
    return rutas

def geometria(b):
    """Polígonos de suelo y líneas de pared en coordenadas globales X,Z,Y."""
    plantas=defaultdict(set)
    muros=defaultdict(set)
    for nivel,_,off,(x,y,z),_,_,_ in celdas(b):
        for modo in [0,1]:
            k=u('>H',b,off+20+modo*2)[0]
            start=u('>I',b,off+32+modo*4)[0]
            verificar(start+32*k<=len(b),'Tabla de polígonos truncada')
            for j in range(k):
                pos=start+32*j
                n=u('>H',b,pos+6)[0]
                m,r=u('>HI',b,pos+14)
                verificar(n>=2 and r+8*n<=len(b),'Polígono incompleto')
                pts=[]
                for l in range(n):
                    a,c,d,h=u('>4h',b,r+8*l)
                    pts.append((x+a,z+d,y+c,h))
                if not modo:
                    muros[nivel].update(zip(pts,pts[1:]))
                else:
                    verificar(m in (3,4) and n%m==0,'Cara de suelo no reconocida')
                    for l in range(0,n,m):
                        tri=pts[l:l+m]
                        if max(v[2] for v in tri)-min(v[2] for v in tri)>50:
                            continue
                        for f in range(1,m-1):
                            plantas[nivel].add((tri[0],tri[f],tri[f+1]))
    return plantas,muros

def lado(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def cubre(a,b,tri):
    """Intervalo [0,1] de la recta a-b dentro de un triángulo."""
    area=lado(*tri)
    if not area:
        return None
    lo,hi=0.,1.
    signo=1 if area>0 else -1
    for p,q in zip(tri,tri[1:]+tri[:1]):
        ini=signo*lado(p,q,a)
        fin=signo*lado(p,q,b)
        if ini<0 and fin<0:
            return None
        if ini<0:
            lo=max(lo,ini/(ini-fin))
        if fin<0:
            hi=min(hi,ini/(ini-fin))
    return (lo,hi) if lo<=hi else None

def distancia(p,a,b):
    x,z=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*x+(p[1]-a[1])*z)/(x*x+z*z or 1)))
    return math.hypot(p[0]-a[0]-t*x,p[1]-a[1]-t*z)

def distancia_muro(a,b,p,q):
    if lado(a,b,p)*lado(a,b,q)<0 and lado(p,q,a)*lado(p,q,b)<0:
        return 0
    return min(distancia(a,p,q),distancia(b,p,q),distancia(p,a,b),distancia(q,a,b))

def entorno(datos):
    plantas,muros=geometria(datos)
    @lru_cache(None)
    def planos(y):
        return [(nivel,[t for t in caras if all(abs(p[2]-y)<=125 for p in t)],
                [(p,q) for p,q in muros[nivel] if
                 min(p[2],q[2])<y+1800 and max(p[2]+p[3],q[2]+q[3])>y+40])
                for nivel,caras in plantas.items()]
    @lru_cache(None)
    def libre(a,b):
        if a[2]!=b[2]:
            return frozenset()
        posible=set()
        x0=min(a[0],b[0]);x1=max(a[0],b[0])
        z0=min(a[1],b[1]);z1=max(a[1],b[1])
        for nivel,caras,paredes in planos(a[2]):
            if not caras:continue
            for p,q in paredes:
                if max(p[0],q[0])<x0-325 or min(p[0],q[0])>x1+325:continue
                if max(p[1],q[1])<z0-325 or min(p[1],q[1])>z1+325:continue
                if distancia_muro(a,b,p,q)<325:break
            else:
                tramos=[]
                for t in caras:
                    s=cubre(a,b,t)
                    if s:tramos.append(s)
                fin=0.
                for lo,hi in sorted(tramos):
                    if lo>fin+1e-8:break
                    fin=max(fin,hi)
                if fin>=1.-1e-8:
                    posible.add(nivel)
        return frozenset(posible)
    return libre

def planear(lista,ps,desfase,libre):
    """Combina los cambios de forma que todos los tramos alterados sigan transitables."""
    base=[v[:3] for _,v in lista]
    if len(lista)<3:
        return []
    dx,dy,dz=desfase
    def apto(i,a,b):
        p,q=base[i-1:i+1]
        if (p,q)==(a,b):
            return True
        capa=lista[i][1][-1]
        if capa!=lista[i-1][1][-1]:
            return False
        d=math.dist(p,q);nd=math.dist(a,b)
        if d<425:
            if (a[0]-p[0],a[1]-p[1])!=(b[0]-q[0],b[1]-q[1]):
                return False
        else:
            if not .72*d<=nd<=1.28*d:
                return False
            cos=((p[0]-q[0])*(a[0]-b[0])+(p[1]-q[1])*(a[1]-b[1]))/(d*nd)
            if cos<.94:
                return False
        return all(capa in libre(x,y) for x,y in ((p,q),(a,b),(p,a),(q,b)))
    # Los giros de PAL pueden usar varios puntos a escasos centímetros entre sí.
    # Se trasladan en bloque o se dejan intactos, sin comprimir los intervalos.
    grupos=[]
    for i,p in enumerate(base):
        if not i or math.dist(p,base[i-1])>=425:
            grupos.append([])
        grupos[-1].append(i)
    candidatos=[]
    for grupo in grupos:
        pre=[base[i] for i in grupo]
        opciones=[(pre,0,None)]
        candidatos.append(opciones)
        if 0 in grupo or len(base)-1 in grupo or len(grupo)>3:
            continue
        def protegido(i):
            v=lista[i][1]
            return any(v[3:7]+v[9:13]) or not 0<v[7]<=300 or v[8]>16
        if any(protegido(i) for i in grupo):
            continue
        if len(grupo)>1 and not all(float(q).is_integer() for p in pre for q in p[:2]):
            continue
        vecinos={}
        for j,(x,z,y,_) in enumerate(ps):
            if abs(y+dy-pre[0][2])>1050:
                continue
            meta=(x+dx,z+dz,pre[0][2])
            d=math.dist(pre[0],meta)
            if d==0:
                vecinos.clear()
                break
            if d<=950 and meta not in vecinos:
                mx,mz=meta[0]-pre[0][0],meta[1]-pre[0][1]
                fin=[meta]+[(a+mx,b+mz,c) for a,b,c in pre[1:]]
                if all(apto(i,a,b) for i,a,b in zip(grupo[1:],fin,fin[1:])):
                    vecinos[meta]=(fin,1100-d,j)
        opciones.extend(sorted(vecinos.values(),key=lambda x:-x[1])[:2])
    estados=[(0,[])]
    for k in range(1,len(grupos)):
        grupo=grupos[k]
        nuevos=[]
        for meta,valor,j in candidatos[k]:
            mejor=(-1,None)
            for (prev,_,_),(suma,historial) in zip(candidatos[k-1],estados):
                if historial is None or not apto(grupo[0],prev[-1],meta[0]):
                    continue
                if suma+valor>mejor[0]:
                    cambios=[(i,j,m,grupo[0]) for i,m in zip(grupo,meta)] if j is not None else []
                    mejor=(suma+valor,historial+cambios)
            nuevos.append(mejor)
        estados=nuevos
    return estados[0][1]

def convertir(raw,perfil):
    rutas=extraer_pal(raw)
    libre=entorno(raw)
    salida=bytearray(raw)
    informe=[]
    for r,s in perfil['pares']:
        ps=perfil['psx'][str(s)]
        lista=rutas[r]
        cambios=planear(lista,ps,perfil['desfase'],libre)
        if not cambios:continue
        filas=[]
        for i,j,fin,lider in cambios:
            off,v=lista[i]
            pack_into('>ff',salida,off,*fin[:2])
            filas.append(dict(punto_gc=i,punto_psx=j,ancla_gc=lider,xz_antes=v[:2],xz_despues=fin[:2],
                              altura_gc=v[2],offset=off))
        informe.append(dict(tipo='patrulla',psx=perfil['origen'],ruta_psx=s,ruta_gc=r,
                             puntos=len(filas),anclas=sum(f["ancla_gc"]==f["punto_gc"] for f in filas),detalle=filas))
    return bytes(salida),informe


from Narrativa_S22 import gcl_principal as g,stage_full as sf
from psx import gcx_psx as p,psx_extract as ext
from radio_pal import number
# Tablas de ruta revisadas por altura, recorrido XZ y actor. No es una tabla global de enemigos.
PARES={
 'area01a':('s00a',{13:[0,10,20,30,40],17:[1,11,21,31,41]}),
 'area02a':('s01a',{17:[1,11,21,31,41],18:[2,12,22,32,42]}),
 'area04a':('s02a',{27:[1,10,20,30,40],16:[2,11,21,31,41],22:[3,12,22,32,42]}),
 'area06a':('s04a',{2:[1,10,13,20,23,33,43],1:[2,11,21,31,41],4:[12,22,32,42],0:[30,40]}),
 'area07a':('s02c',{33:[1,10,20,30,40],54:[2,11,21,31,41]}),
 'area09a':('s06a',{11:[1,10,20,30,40],10:[2,11,21,31,41,42],12:[3,12,22,32,43]}),
 'area10a':('s07a',{5:[6]}),
 'area21a':('s13a',{0:[1,10,20,30,40]}),
 'area23a':('s15a',{0:[1,10,20,21,30,31,40,41],2:[2,11,22,32,42,43]}),
 'area24a':('s16c',{0:[1,10,20,32,42]}),
}

def referencias_ps(gc):
    actores=set();mensajes=[]
    refs=defaultdict(list)
    for cod,seq in p.Reader(gc).script().items():
        for item,_,_ in p.walk(seq,{}):
            args=item.get('args',[])
            if item['cmd']=='chara' and args[0]==0x6e9a:
                actores.add(args[1])
                row=item['options']['r'][0]
                refs[row].append([cod,item['at'],'chara',args[1]])
            if item['cmd']=='mesg' and len(args)>=3 and args[1]==0x430f:
                mensajes.append((cod,item['at'],args[0],args[2]))
    for cod,at,who,row in mensajes:
        if who in actores:
            refs[row].append([cod,at,'mesg',who])
    return refs

def referencias_gc(gc):
    info=sf.parse_gcx_payload(gc)
    refs=defaultdict(list)
    top={info['code_offset']+g['offset']:g['hash'][-6:] for g in info['procedure_table']}
    top[info['main_offset']]='main'
    for pos,cod in sorted(top.items()):
        _,_,end=g.token(gc,pos,len(gc))
        datos=gc[pos:end]
        nodos,_=g.nodes(datos)
        ch=defaultdict(list)
        for n in nodos:ch[n[4]].append(n)
        for i,t,a,b,c in nodos:
            if t>>4!=6 or datos[a:a+3]!=bytes.fromhex('a79265'):continue
            sub=ch[c+(i,)]
            if not sub or sub[0][1]!=6:continue
            actor=number(datos,sub[0])
            if actor not in (0x455f00,0xab5915):continue
            for oi,ot,oa,ob,oc in sub:
                if ot>>4==5 and datos[oa]==ord('r'):
                    vals=ch[oc+(oi,)]
                    if len(vals)!=1:continue
                    row=number(datos,vals[0])
                    refs[row].append([cod,pos+i,f'{actor:06x}'])
    return refs

def perfiles_cd(raw):
    datos={}
    for entry in ext.stage_index(raw):
        name=entry[0]
        if name not in {n for n,_ in PARES.values()}:continue
        for tag,k,d in ext.iter_stage(raw,*entry):
            if k==b'h' or (k==b'g' and tag=='ea54'):
                datos[name,tag]=d
    return datos

