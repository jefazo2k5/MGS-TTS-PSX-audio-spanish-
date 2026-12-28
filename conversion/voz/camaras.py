"""Empareja las dos frecuencias de las cámaras por el sensor físico y sus órdenes de radio."""
from pathlib import Path
import mmap
import zonas
from zonas.analisis import gc_traps,id24
from psx import gcx_psx as p
from historia.origen import items
from historia.gcl import sf,need

SALAS=(('s01a','area02a','r_camera',3),('s02a','area04a','r_scamera',3),('s02c','area07a','r_scamera',2))
CANALES=(14085,14152)


def _origen(raw,codigos):
    sc=p.Reader(raw).script()
    tabla={}
    for x,_ in items(sc['main']):
        if x['cmd']!='trap' or x['args'][0] not in codigos:continue
        filas=[]
        for sub,_,_ in p._nested(x,{}):
            for rec,_ in items(sub):
                if rec['cmd']=='radio':
                    arg,f,pt=rec['options']['o']
                    need(arg=={'arg':3} and type(pt)==int,'Aviso de cámara PSX con argumento ajeno')
                    filas.append((f,pt&0xffffff))
        if not filas:continue
        nombre=codigos[x['args'][0]]
        need(x['args'][1:3]==[0x21ca,0x14c9] and tuple(v[0] for v in filas)==CANALES
             and nombre not in tabla,'Actor o frecuencias de cámara PSX distintos')
        tabla[nombre]=dict(filas)
    need(set(tabla)==set(codigos.values()),'Faltan cámaras PSX')
    return tabla


def _destino(raw,codigos):
    tabla={}
    for t,actor,trig,radio,cmds,pos,datos in gc_traps(raw):
        if t not in codigos or not radio:continue
        nombre=codigos[t];filas=[]
        for letra,h in radio:
            s=bytes.fromhex(h)
            need(letra=='o' and len(s)==9 and s[:2]==b'\x43\x01' and s[4]==10,
                 'Aviso de cámara PAL desconocido')
            filas.append((int.from_bytes(s[2:4],'little'),int.from_bytes(s[5:9],'little')))
        need(actor=='f6d542' and trig=='00003f' and tuple(v[0] for v in filas)==CANALES
             and nombre not in tabla,'Actor o frecuencias de cámara PAL distintos')
        tabla[nombre]=dict(filas)
    need(set(tabla)==set(codigos.values()),'Faltan cámaras PAL')
    return tabla


def vincular(psx,gc,user):
    pedidos={(x['z'],x['frecuencia'],x['call']) for x in psx if x['modo']=='o'}
    ofertas={(x['z'],x['frecuencia'],x['packed']) for x in gc if x['modo']=='o'}
    salida=[]
    with (Path(user)/'mods/RebuildNarrativa/disc1/stage.dat').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        areas={r['name']:r for r in sf.stage_index(data)}
        for z,area,prefijo,n in SALAS:
            sensores=[prefijo+str(i+1) for i in range(n)]
            codigos={int(p.strcode(k),16):k for k in sensores}
            ref=_origen(zonas.fuentes[1][z,'ea54'],codigos)
            need(ref==_origen(zonas.fuentes[2][z,'ea54'],codigos),'Las cámaras difieren entre CD')
            [raw]=[blob[res['offset']:res['end']] for grupo,blob in sf._groups(data,areas[area])
                   for res in grupo['resources'] if res['tag']==0x06180720]
            pal=_destino(raw,{id24(k):k for k in sensores})
            for nombre in sensores:
                for canal in CANALES:
                    pc=ref[nombre][canal];pk=pal[nombre][canal]
                    need((z,canal,pc) in pedidos and (area,canal,pk) in ofertas,
                         'La orden de la cámara no quedó registrada')
                    salida.append(dict(frecuencia=canal,call=pc,packed=pk,sensor=nombre,psx=z,area=area))
    need(len({x['call'] for x in salida})==len({x['packed'] for x in salida})==16,
         'Registro duplicado de cámara')
    return salida
