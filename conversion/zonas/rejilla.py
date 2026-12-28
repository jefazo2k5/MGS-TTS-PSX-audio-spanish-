"""Transfiere límites de activación de radio de HZM PSX a la rejilla PAL."""
from collections import Counter, defaultdict
from pathlib import Path
import struct
from jugable.geometria import celdas
from Narrativa_S22.darpa_stage_patch import sha


def comprobar(ok,msg):
    if not ok: raise ValueError('HZM de radio. '+msg)

def toca(v,origen,paso):
    # La cabecera ordena el centro como XZY, pero el tamaño y las cajas como XYZ.
    # La rejilla de PAL replica el máximo que cae sobre el comienzo de otra celda.
    return all(2*(v[i]-origen[i])<paso[i] and 2*(v[i+3]-origen[i])>=-paso[i] for i in range(3))

def grabar(origen,v,tag):
    # El motor recorta los extremos cuyo valor local sobrepasa las 32000 unidades.
    # El recorte siempre queda fuera de esta celda y de su zona de consulta.
    a,b,c,d,e,f=[max(-32000,min(32000,x-y)) for x,y in zip(v,origen*2)]
    comprobar(a<d and b<e and c<f,'Caja degenerada')
    return struct.pack('>8hI',a,b,c,0,d,e,f,0,tag)

def registros(datos,inicio,num):
    return [datos[inicio+20*k:inicio+20*(k+1)] for k in range(num)]
def identificador(r):return int.from_bytes(r[16:],'big')
def separados(lista,filtros):
    return ([r for r in lista if identificador(r) not in filtros],
            Counter(r for r in lista if identificador(r) in filtros))

def convertir(raw,grupos):
    planes=defaultdict(list)
    filtros=set()
    for grupo in grupos:
        tag=int(grupo['id'],16)
        comprobar(tag not in filtros,'ID repetido')
        filtros.add(tag)
        for capa,*v in grupo['cajas']:
            comprobar(len(v)==6 and all(v[i]<v[i+3] for i in range(3)),'Geometría de origen inválida')
            planes[capa].append((tag,tuple(v)))
    out=bytearray(raw)
    lecturas=list(celdas(raw))
    esperado={};visitadas=set();tocadas=Counter();previos=Counter();finales=Counter()
    for capa,j,off,o,p,inicio,n in lecturas:
        vieja=registros(raw,inicio,n)
        otra,antiguas=separados(vieja,filtros)
        nuevas=defaultdict(list)
        for tag,v in planes[capa]:
            if toca(v,o,p):
                nuevas[tag].append(grabar(o,v,tag))
                visitadas.add((capa,tag,v))
        destinos=Counter(r for regs in nuevas.values() for r in regs)
        esperado[capa,j]=otra,destinos
        previos.update(identificador(r) for r in vieja if identificador(r) in filtros)
        finales.update(identificador(r) for r in destinos.elements())
        if antiguas==destinos:continue
        for r in (antiguas-destinos)+(destinos-antiguas):tocadas[identificador(r)]+=1
        # Conservar la posición relativa de todas las entradas no implicadas y
        # reutilizar los huecos originales de cada ID antes de ampliar la tabla.
        libres=defaultdict(list)
        for r in vieja:
            tag=identificador(r)
            if tag in filtros and r in nuevas[tag]:
                libres[tag].append(r);nuevas[tag].remove(r)
        lista=[]
        for r in vieja:
            tag=identificador(r)
            if tag not in filtros:lista.append(r)
            elif r in libres[tag]:
                lista.append(r);libres[tag].remove(r)
            elif nuevas[tag]:lista.append(nuevas[tag].pop(0))
        for tag in sorted(nuevas):lista.extend(nuevas[tag])
        comprobar(separados(lista,filtros)==esperado[capa,j],'Incoherencia al redistribuir la celda')
        bloque=b''.join(lista)
        if len(lista)!=n:struct.pack_into('>H',out,off+28,len(lista))
        if len(lista)>n:
            struct.pack_into('>I',out,off+48,len(out));out+=bloque
        else:
            out[inicio:inicio+len(bloque)]=bloque
    if len(out)>len(raw):out+=bytes(-len(out)%32)
    comprobar(visitadas=={(capa,tag,v) for capa,vs in planes.items() for tag,v in vs},'Fuera de la rejilla')
    resultado=bytes(out)
    for capa,j,off,o,p,inicio,n in celdas(resultado):
        actual=registros(resultado,inicio,n)
        comprobar(separados(actual,filtros)==esperado.pop((capa,j)),'Se alteraron eventos no previstos')
    comprobar(not esperado,'Faltan celdas')
    informe=[]
    for grupo in grupos:
        t=int(grupo['id'],16)
        informe.append(dict(nombre=grupo['nombre'],id_gc=grupo['id'],psx=grupo['psx'],
                      cajas_psx=len({tuple(v[1:]) for v in grupo['cajas']}),
                      entradas_antes=previos[t],entradas_despues=finales[t],
                      estado='coincide' if not tocadas[t] else 'restaurada' if not previos[t] else 'convertida',
                      criterios=grupo['criterios']))
    return resultado,informe
