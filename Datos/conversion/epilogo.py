"""Vídeos de ending en CD2 y DVD2. Verifica los dos guiones en cada instalación.

En PAL el primer actor se dispara durante una DEMO, con una condición y sin
continuación propia. El segundo se crea desde la continuación de esa DEMO.
El orden se deduce del guion. La equivalencia de imágenes y sonido requiere
reproducción de los clips del CD.
"""
from pathlib import Path
from collections import defaultdict
from psx import gcx_psx as p
from historia.gcl import Body, formula, proc, g, sf, need
from Narrativa_S22.darpa_stage_patch import hash24

CHARA=bytes.fromhex('a79265')
MOVIE=hash24(0xED6EA1)


def uno(rows, etiqueta):
    rows=list(rows)
    need(len(rows)==1, f'ending · {etiqueta} se encontró {len(rows)} veces')
    return rows[0]


def condicion(rama):
    return p.decode_expr(rama['test']['hex']) if 'test' in rama else None


def escritura(comando):
    if comando['cmd']!='eval':return None
    return p.decode_expr(comando['args'][0]['hex'])


def secuencia_psx(sc):
    fase={'var':'1100000a'}
    paso={'var':'120003ac'}
    ramas=uno((x['branches'] for x in sc['main']['commands'] if x['cmd']=='if'
              and any(condicion(r)==['==',fase,294] for r in x['branches'])),'fase 294')
    need([condicion(r) for r in ramas]==[['==',fase,n] for n in (292,293,294)],
         'ending · las fases de PSX cambiaron')
    cambios=[escritura(x) for x in ramas[1]['commands'] if x['cmd']=='eval']
    need(cambios==[['=',fase,294],['=',paso,0]],'ending · falta la inicialización de la secuencia')
    pasos=uno((x['branches'] for x in ramas[2]['commands'] if x['cmd']=='if'),'selector de películas')
    need([condicion(r) for r in pasos[:3]]==[['==',paso,n] for n in (0,1,2)],
         'ending · orden de disparo no reconocido en PSX')
    actores=[]
    for n,rama in enumerate(pasos[:2]):
        comandos=rama['commands']
        need([x['cmd'] for x in comandos]==['eval','chara'] and
             escritura(comandos[0])==['=',paso,n+1],'ending · la película PSX no avanza al paso siguiente')
        actor=comandos[1]
        need(len(actor['args'])==2 and actor['args'][0]==0x3453,
             'ending · tipo de actor de PSX inesperado')
        opciones=actor['options']
        need(opciones['i']==[30] and opciones['o']==[30],'ending · fundidos PSX inesperados')
        fin=uno(opciones['p'],'continuación PSX')['proc']
        need([x['cmd'] for x in sc[fin]['commands']]==['restart'],
             'ending · continuación de película PSX sin reinicio')
        actores.append((f"{actor['args'][1]:04X}",fin))
    need(actores==[('22B4','ad2d'),('EE52','ad2d')],'ending · películas PSX distintas o invertidas')
    need([x['cmd'] for x in pasos[2]['commands']]==['eval','sound'] and
         escritura(pasos[2]['commands'][0])==['=',paso,3],
         'ending · continuación de voz de PSX inesperada')
    return [k for k,_ in actores]


def leer_psx(cd2):
    data=Path(cd2).read_bytes()
    fila=uno((r for r in p.stage_index(data) if r[0]=='ending'),'escenario PSX')
    scripts=[secuencia_psx(p.Reader(raw).script()) for k,e,raw in p.iter_stage(data,*fila)
             if e==b'g' and k in ('ea54','a242')]
    need(len(scripts)==2 and scripts[0]==scripts[1],'ending · variantes PSX incoherentes')
    return scripts[0]


def guion_gc(stage):
    fila=uno((s for s in sf.stage_index(stage) if s['name']=='ending'),'escenario GC')
    return uno((raw[r['offset']:r['end']] for grupo,raw in sf._groups(stage,fila)
                for r in grupo['resources'] if r['tag']==0x06180720),'guion GC')


def cuerpos(raw):
    q=sf.parse_gcx_payload(raw)
    # Hay nombres repetidos en ending. Nunca reducir a un diccionario por hash.
    filas=sorted((q['code_offset']+r['offset'],r['hash'][-6:]) for r in q['procedure_table'])
    limites=[x[0] for x in filas[1:]]+[q['main_length_offset']]
    tabla=defaultdict(list)
    for (a,k),b in zip(filas,limites):
        need(a<b,'ending · procedimientos superpuestos')
        tabla[k].append(Body(raw[a:b]))
    tabla['main'].append(Body(raw[q['main_offset']:q['trailing_offset']]))
    return tabla


def opciones(b,u):
    resultado={}
    for k in b.kids[u]:
        _,tag,inicio,_,_=b.by[k]
        if tag>>4!=5:continue
        clave=chr(b.src[inicio])
        need(clave not in resultado,'ending · opción duplicada')
        resultado[clave]=[b.bytes(a) for a in b.kids[k]]
    return resultado


def actores(b,ident):
    return [u for u in b.by if b.ident(u)==CHARA and b.kids[u] and b.bytes(b.kids[u][0])==ident]


def referencia(dato):
    need(len(dato)==4 and dato[0]==8,'ending · referencia de procedimiento inválida')
    return dato[1:][::-1].hex()


def secuencia_gc(raw):
    tabla=cuerpos(raw)
    def leer(k):return uno(tabla.get(k,[]),'procedimiento '+k)
    principal=leer('main')
    llamada=uno(principal.find(proc('1e18b0')),'llamada a la DEMO de cierre')
    ruta=principal.by[llamada][4]
    need(len(ruta)==3 and principal.ident(ruta[1])==g.IF_COMMAND and
         principal.kids[ruta[1]][1]==ruta[2] and
         principal.bytes(principal.kids[ruta[1]][0])==formula(['==','198015e4',1]),
         'ending · la DEMO no pertenece a la rama principal esperada')
    demo=leer('1e18b0')
    comando=uno(actores(demo,hash24(0xAC7CA7)),'actor de DEMO')
    opciones_demo=opciones(demo,comando)
    marcas=[referencia(x) for x in opciones_demo['s']]
    cierre=referencia(uno(opciones_demo['p'],'continuación de la DEMO'))
    need(marcas==['11001d','abf16f','885e9c','c8356d'] and cierre=='79ded9',
         'ending · cronología de la DEMO alterada')
    for marca in marcas:leer(marca)
    need(sum(len(actores(b,MOVIE)) for lista in tabla.values() for b in lista)==2,
         'ending · número inesperado de vídeos en el guion')
    resultado=[]
    for i,k in enumerate([marcas[2],cierre]):
        b=leer(k)
        u=uno(actores(b,MOVIE),'actor de película '+k)
        nombre=b.bytes(b.kids[u][1])
        need(nombre==hash24((0x2E0E3A,0x2E7998)[i]),'ending · instancia de actor inesperada')
        opts=opciones(b,u)
        sector=uno(opts['f'],'sector del vídeo')
        need(len(sector)==5 and sector[0]==10,'ending · formato de sector desconocido')
        sector=int.from_bytes(sector[1:],'little')
        need(sector==(0x6205,0x8A80)[i],'ending · sector del DVD fuera de la edición PAL')
        if i==0:
            # La DEMO sigue activa. El actor carece de opción p.
            ruta=b.by[u][4]
            need('p' not in opts and len(ruta)==3 and b.ident(ruta[1])==g.IF_COMMAND and
                 b.kids[ruta[1]][1]==ruta[2] and
                 b.bytes(b.kids[ruta[1]][0])==bytes.fromhex('37c111800006a2a0'),
                 'ending · el primer vídeo ya no es concurrente o cambió su condición')
            callback=0
        else:
            need(b.by[u][4]==(0,) and b.kids[0][-2]==u,'ending · vídeo fuera del cierre de la DEMO')
            fin=referencia(uno(opts['p'],'continuación del vídeo final'))
            need(fin=='8bf7cd' and len(actores(leer(fin),hash24(0xBD685B)))==4,
                 'ending · continuación final inesperada')
            callback=int(fin,16)
        resultado.append((sector,callback))
    return resultado


def enlaces(cd2,stage):
    """Comprueba ambos lados y devuelve los dos enlaces o falla sin emitir un mapa parcial."""
    try:
        ids=leer_psx(cd2)
        gc=secuencia_gc(guion_gc(stage))
    except (KeyError,IndexError,TypeError) as error:
        raise ValueError('ending · falta un campo del guion PAL') from error
    return [dict(dvd=2,cd=2,sector=sector,callback=callback,id=key,
                 escena='ending',concurrente=callback==0)
            for key,(sector,callback) in zip(ids,gc)]
