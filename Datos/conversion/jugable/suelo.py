"""Traslada paquetes y posiciones sobre los procedimientos PAL de recogida."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from Narrativa_S22 import gcl_principal as g, stage_full as sf

planes={}
GCL = 0x06180720
SUELO = '6e0a3e'
VER = '14070126'  # 0x0126.7, evaluación de aparición
NUNCA = '0240c1ab'  # u8(64), compacto(0), ==

def exigir(ok, texto):
    if not ok:
        raise ValueError('Objetos PAL. ' + texto)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def procedimientos(raw):
    q = sf.parse_gcx_payload(raw)
    for row in q['procedure_table']:
        h = row['hash'][-6:]
        off = q['code_offset'] + row['offset']
        t, _, end = g.token(raw, off, len(raw))
        exigir(t >> 4 == 8, 'Cabecera inválida en ' + h)
        yield h, (off, bytes(raw[off:end]))

def aplicar(disc, name, tag, raw):
    data = planes[disc].get(name)
    if tag != GCL or data is None:
        return raw, []
    procs = dict(procedimientos(raw))
    out, rows = bytearray(raw), []
    for proc, ficha in data.items():
        exigir(proc in procs, 'Falta ' + proc + ' en ' + name)
        base, d = procs[proc]
        exigir(sha(d) == ficha['antes'], 'Procedimiento incompatible ' + name + '/' + proc)
        previo = -1
        for offset, antes, despues, info in ficha['cambios']:
            a, b = bytes.fromhex(antes), bytes.fromhex(despues)
            exigir(previo <= offset and a != b and len(a) == len(b) and d[offset:offset+len(a)] == a,
                   'Edición inesperada en ' + name + '/' + proc)
            pos = base + offset
            out[pos:pos+len(a)] = b
            rows.append(dict(info, procedimiento=proc, offset_gc=pos))
            previo = offset + len(a)
        nuevo = bytes(out[base:base+len(d)])
        exigir(sha(nuevo) == ficha['despues'], 'Resultado incompatible en ' + name)
        _, opaco = g.nodes(nuevo)
        exigir(not opaco, 'Orden no interpretada en ' + name)
    exigir(len(raw) == len(out), 'Longitud del guion cambiada')
    return bytes(out), rows

import collections,math,struct
from psx import gcx_psx as p, psx_extract as ext
from .geometria import celdas
from radio_pal import number
CD = ('2f47ad0aaf12ef6bba457fb0ac60e95eaf3c095a19b47ddd3f34db2fbd202eb5',
      '66bbd49ee162d0b40bbc4f91bd05f80636c77be4b3c42d9df2ea9ea04af2e9a9')
# hash de procedimiento -> (f,i,n,l de la caja PAL), (b,i de PSX), nombre
# Vínculos inferidos del tipo, etiqueta, coordenadas y uso del inventario de ambas versiones.
PARES = {
    '16fa06': ((0, 1, 1, 0x67d151), (4, 13), 'Ración'),
    '8a425d': ((1, 3, 12, 0x3dfcd1), (2, 0), 'Munición SOCOM'),
    '058c9b': ((1, 18, 25, 0x3d31e9), (2, 1), 'Munición FA-MAS'),
    '482894': ((1, 4, 20, 0x3dd4b9), (2, 9), 'Munición PSG1'),
    'ad19d9': ((1, 6, 10, 0x3db0ed), (3, 3), 'Misiles Nikita'),
    '019da3': ((1, 7, 10, 0x3e0539), (3, 4), 'Misiles Stinger'),
    '657a5d': ((2, 10, 2, 0x586a51), (0, 8), 'Granada chaff'),
    '63d2d6': ((2, 11, 2, 0x686a51), (0, 7), 'Granada aturdidora'),
    '79cd09': ((2, 17, 5, 0x5cbf11), (0, 2), 'Granada'),
    'd055d8': ((2, 9, 1, 0x586251), (0, 6), 'C4'),
    '819faf': ((0, 5, 5, 0xefa25d), (5, 15), 'Diazepam'),
}
# Proteger el suministro local requerido en los combates y en el recorrido del misil.
RESERVA = {('area08a','79cd09'), ('area08b','79cd09'), ('area11a','ad19d9'),
           ('area15a','482894'), ('area18a','019da3'), ('area20a','482894')}
EXTRAS = {'area01a': {'d0571d':'M9', '9d94f0':'Munición M9', '63d2d6':'Granada aturdidora'},
          'area02a': {'d0571d':'M9'}}
ID_EXTRA = {'d0571d':(2, 1, 16, 0x60ea51), '9d94f0':(1, 1, 15, 0x3d86e5)}

def origen(cd1, cd2, atlas):
    lista, unidades = {}, collections.defaultdict(set)
    firmas = {}
    for disco, path in enumerate([cd1, cd2], 1):
        data = path.read_bytes()
        exigir(sha(data) == CD[disco-1], 'CD de otra revisión')
        for row in ext.stage_index(data):
            if row[0] not in {m['PSX'] for m in atlas}: continue
            for tag, kind, raw in ext.iter_stage(data, *row):
                if kind != b'g' or tag != 'ea54': continue
                registros = []
                for key, block in p.Reader(raw).script().items():
                    for x, guards, _ in p.walk(block, {}):
                        if x['cmd'] != 'chara' or x.get('args', [None])[0] != 34663: continue
                        opts = x.get('options', {})
                        if not all(k in opts for k in ('b','i','p','m')): continue
                        tipo = opts['b'][0], opts['i'][0]
                        n = opts.get('n',[None])[0]
                        # Excluir el brazo alternativo del selector al buscar coordenadas.
                        if any(t.get('text') == '($14000387 != 1)' and not t['expect'] for t in guards): continue
                        registros.append((tipo, n, opts['m'][0], opts['p'], key, x['at']))
                        unidades[tipo].add(n)
                firma = [(a,b,c,d) for a,b,c,d,_,_ in registros]
                if row[0] in firmas:
                    exigir(firma == firmas[row[0]], 'Variantes CD en ' + row[0])
                firmas[row[0]] = firma
                lista[disco, row[0]] = registros
    cantidades = {}
    for _, tipo, nombre in PARES.values():
        u = unidades[tipo]
        exigir(len(u) == 1 and isinstance(next(iter(u)), int), 'Cantidad no única ' + nombre)
        cantidades[tipo] = next(iter(u))
    return lista, cantidades

def plantilla(d):
    ns, op = g.nodes(d)
    if op: return
    sub = collections.defaultdict(list)
    for node in ns:
        if node[4]: sub[node[4][-1]].append(node)
    for i, t, a, b, _ in ns:
        if t >> 4 != 6 or d[a:a+3] != bytes.fromhex('a79265'): continue
        if d[g.command_args(d,a,b):][:5] != bytes.fromhex('060db94241'): continue
        opts = {chr(d[p]): (k, u, p, q) for k, u, p, q, _ in sub[i] if u >> 4 == 5}
        if 'b' not in opts or 'p' not in opts: continue
        if d[opts['b'][2]+1:opts['b'][3]] != b'\xc1': continue
        if d[opts['p'][2]+1:opts['p'][3]] != b'BCD': continue
        hijos = [sub[opts[k][0]] for k in 'finl']
        exigir(all(len(z) == 1 for z in hijos), 'Parámetro de objeto ambiguo')
        cod = tuple(number(d, z[0]) for z in hijos)
        yield cod, hijos[2][0][0]

def llamadas(d):
    ns, op = g.nodes(d)
    exigir(not op, 'Orden opaca en la distribución')
    hijos = collections.defaultdict(list)
    por = {n[0]:n for n in ns}
    for node in ns:
        if node[4]: hijos[node[4][-1]].append(node)
    for i,t,a,b,c in ns:
        if t >> 4 != 7: continue
        h = d[a:a+3][::-1].hex()
        args = hijos[i]
        if len(args)!=6 or args[0][1]!=6 or args[-1][1]!=0: continue
        xyz = tuple(number(d,z) for z in args[1:4])
        if None in xyz: continue
        # La guarda solo puede alterarse si contiene una única llamada independiente.
        flag = None
        if len(c)>=2 and por[c[-1]][1]>>4==8 and por[c[-2]][1]>>4==6:
            padre = por[c[-2]]
            h0 = hijos[c[-2]]
            if (d[padre[2]:padre[2]+3] == g.IF_COMMAND and len(h0)==3
                and h0[1][0]==c[-1] and h0[2][1]==0 and d[i:b]+b'\0' == d[por[c[-1]][2]:por[c[-1]][3]]
                and d[h0[0][0]:h0[0][3]].hex() == '35'+VER+'a0'):
                flag = h0[0][2]
        yield h, xyz, args[1:4], flag

def capas(raw):
    muros = collections.defaultdict(set)
    caras = collections.defaultdict(set)
    u = struct.unpack_from
    for layer, _, off, (x,y,z), *_ in celdas(raw):
        for kind in (0,1):
            n = u('>H',raw,off+20+2*kind)[0]
            base = u('>I',raw,off+32+4*kind)[0]
            for j in range(n):
                b = u('>hhhHhhhHII',raw,base+32*j)
                size, stride, ptr = b[3],b[7],b[8]
                pts = [(x+a,y+h,z+c,w) for a,h,c,w in struct.iter_unpack('>hhhh',raw[ptr:ptr+8*size])]
                if kind==0:
                    muros[layer].update(zip(pts,pts[1:]))
                else:
                    exigir(stride in (3,4) and size%stride==0, 'Polígono inesperado')
                    for j0 in range(0,size,stride):
                        verts = pts[j0:j0+stride]
                        if all(p[1]==verts[0][1] for p in verts):
                            caras[layer,verts[0][1]].add(tuple((p[0],p[2]) for p in verts))
    return muros,caras

def dentro(poly, x, z):
    c = [(b-a)*(z-v) - (w-v)*(x-a) for (a,v),(b,w) in zip(poly,poly[1:]+poly[:1])]
    return (min(c)>=0 and max(c)>0) or (max(c)<=0 and min(c)<0)

def distancia(x,z,a,b):
    vx,vz=b[0]-a[0],b[2]-a[2]
    t=max(0,min(1,((x-a[0])*vx+(z-a[2])*vz)/(vx*vx+vz*vz or 1)))
    return math.hypot(x-a[0]-t*vx, z-a[2]-t*vz)

def camino(geo, ini, fin):
    """Exige apoyo continuo y que el trayecto corto no atraviese una pared."""
    x,y,z = ini
    m, c = geo
    pasos = max(1, math.ceil(math.dist(ini,fin)/100))
    for (layer,h), faces in sorted(c.items()):
        if not (0<=y-h<=60): continue
        pts = [(x+(fin[0]-x)*t/pasos,z+(fin[2]-z)*t/pasos) for t in range(pasos+1)]
        if any(not any(dentro(f,a,b) for f in faces) for a,b in pts):continue
        if any(not any(dentro(f,fin[0]+u,fin[2]+v) for f in faces) for u in (-125,125) for v in (-125,125)): continue
        paredes = [(a,b) for a,b in m[layer] if min(a[1],b[1])<y+600 and max(a[1]+a[3],b[1]+b[3])>y]
        if any(distancia(u,v,a,b) < 225 for u,v in pts for a,b in paredes): continue
        return layer
    return None

def asignar(dvd, name, llamadas_gc, hzm, atlas, ps):
    puntos = collections.defaultdict(dict)
    for r in atlas:
        if r['GC']!=name: continue
        s = r['PSX']
        cd = dvd if (dvd,s) in ps else 1
        delta = tuple(int(r['pared_d'+a]) for a in 'XYZ')
        for tipo, n, _, v, key, at in ps[cd,s]:
            if len(v)!=3 or not all(type(a)==int for a in v): continue
            w = tuple(a+b for a,b in zip(v,delta))
            puntos[tipo].setdefault(w, (cd,s,key,at))
    gc = collections.defaultdict(set)
    ocupadas = set()
    for h,xyz,*_ in llamadas_gc:
        gc[h].add(xyz)
        ocupadas.add(xyz)
    def proximo(p, sitios):
        r = sorted((math.dist(p,q),q) for q in sitios if abs(p[1]-q[1])<=5)
        if not r or r[0][0]>1350 or (len(r)>1 and r[1][0]-r[0][0]<160):return
        return r[0][1]
    destinos = {}
    geom = [(t,capas(raw)) for t,raw in hzm]
    for h,(code,tipo,nombre) in PARES.items():
        if (name,h) in RESERVA: continue
        for v in sorted(gc[h]):
            w = proximo(v,puntos[tipo])
            if not w or proximo(w,gc[h])!=v: continue
            fin = w[0],v[1],w[2]  # la altura del suelo pertenece a GC
            if v==fin: continue
            if any(math.dist(q,fin)<550 for q in ocupadas if q!=v): continue
            if any(math.dist(q,fin)<550 for q,_ in destinos.values()): continue
            for tag,gcgeo in geom:
                capa=camino(gcgeo,v,fin)
                if capa is not None:
                    cd,s,k,at=puntos[tipo][w]
                    destinos[h,v] = fin,dict(cd=cd, psx=s, proc_psx=k, offset_psx=at, hzm=f'{tag:08x}', capa=capa)
                    break
    return destinos

def codificar(t, valor):
    if t >= 192 and -1<=valor<=62:return bytes([193+valor])
    if t == 1 and -32768<=valor<=32767:return b'\x01'+valor.to_bytes(2,'little',signed=True)
    if t == 2 and 0<=valor<=255:return bytes([2,valor])
    if t == 9:return b'\x09'+valor.to_bytes(4,'little',signed=True)

def plan(dvd,name,raw,hzm,atlas,ps,cant):
    procs=dict(procedimientos(raw))
    if SUELO not in procs:return {}
    d=procs[SUELO][1]
    calls=list(llamadas(d))
    dest=asignar(dvd,name,calls,hzm,atlas,ps)
    cambios=collections.defaultdict(list)
    def editar(k,i,a,b,info):
        exigir(i>=0 and a!=b and len(a)==len(b) and procs[k][1][i:i+len(a)]==a,'Cambio inválido')
        cambios[k].append([i,a.hex(),b.hex(),info])
    for h in sorted({h for h,*_ in calls}):
        if h not in PARES and h not in EXTRAS.get(name,{}): continue
        proc = procs[h][1]
        [(val,npos)] = list(plantilla(proc))
        esperado = ID_EXTRA[h] if h in ID_EXTRA else PARES[h][0]
        exigir(val==esperado, 'Procedimiento no identificado '+name+'/'+h)
        if h in EXTRAS.get(name,{}):
            for target,v,_,flag in calls:
                if target!=h: continue
                exigir(flag is not None, 'Cambio de condición de aparición')
                editar(SUELO,flag,bytes.fromhex(VER),bytes.fromhex(NUNCA),
                       dict(tipo='omitir_recogida',objeto=EXTRAS[name][h],posicion=v,actor=h))
        elif h in PARES and (name,h) not in RESERVA:
            (_,_,old,_),tipo,nombre=PARES[h]
            nuevo=cant[tipo]
            if old!=nuevo:
                editar(h,npos,bytes([193+old]),bytes([193+nuevo]),
                       dict(tipo='cantidad_objeto',objeto=nombre,antes=old,despues=nuevo,clase_psx=tipo))
    for h,v,args,flag in calls:
        if (h,v) not in dest or h in EXTRAS.get(name,{}): continue
        fin,info=dest[h,v]
        i,j=args[0][0],args[2][3]
        partes=[codificar(z[1],q) for z,q in zip(args,fin)]
        if None in partes:continue
        editar(SUELO,i,d[i:j],b''.join(partes),dict(tipo='posicion_objeto',objeto=PARES[h][2],
               antes=v,despues=fin,actor=h,**info))
    resumen={}
    for k,ed in sorted(cambios.items()):
        ini=procs[k][1]
        dst=bytearray(ini)
        for i,a,b,info in sorted(ed):
            dst[i:i+len(bytes.fromhex(b))]=bytes.fromhex(b)
        exigir(not g.nodes(bytes(dst))[1],'Objeto mal escrito')
        resumen[k]=dict(antes=sha(ini),despues=sha(dst),cambios=sorted(ed))
    return resumen

