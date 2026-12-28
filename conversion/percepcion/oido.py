"""Traslada la distancia de reacción al ruido de los directores de patrulla."""
import struct
from .parchear import _exigir

ORIGEN = '11000418'
DESTINO = '110000b2'
PAL = {10:5000, 20:6000, 30:8000, 40:8000, 50:8000}


def perfil(overlay, script, zona, constructor):
    from psx import gcx_psx as p
    import sigilo
    # Verifica que -y llega al mismo dato que usan los dos filtros.
    [actor] = [ctor-0x800c4380 for tipo,ctor in struct.iter_unpack('<II',overlay[:0x300])
               if tipo == 0xc6d7]
    d = actor-0xdc14
    w = constructor-0x1ea0
    def palabra(pc):
        return struct.unpack_from('<I',overlay,pc)[0]
    _exigir(palabra(d+0xd950)==0x0c0083ac and palabra(d+0xd954)==0x24040079 and
            palabra(d+0xd960)==0x0c0083cd and palabra(d+0xd968)==0x3c01800e and
            palabra(d+0xd96c)>>16==0xac22, 'Opción y desconocida en '+zona)
    bajo = palabra(d+0xd96c)&0xffff
    for pc in (w+0x69e4,d+0xcbd4):
        _exigir(palabra(pc-8)==0x0c005be8 and palabra(pc)==0x3c03800e and
                palabra(pc+4)==0x8c630000+bajo and palabra(pc+12)==0x0043102a,
                'Distancia de reacción al ruido incompatible en '+zona)
    ficha = sigilo._perfil(script,zona)
    for c in sigilo._actores(script,0xc6d7):
        if c['at'] in ficha['directores']:
            _exigir(c['options'].get('y')==[{'var':ORIGEN}], 'Sin radio de ruido en '+zona)
    [selector] = [c for c in script['main']['commands'] if c['at']==ficha['selector']]
    radios = []
    for nivel,rama in enumerate(selector['branches']):
        [x] = [x for c in rama['commands'] if c['cmd']=='eval' for x in c['args']
               if x.get('writes')==ORIGEN]
        arbol = p.decode_expr(x['hex'])
        _exigir(arbol[:2]==['=',{'var':ORIGEN}], 'Asignación de ruido no reconocida')
        radio = p.calc(arbol[2],{'11800002':nivel})
        _exigir(type(radio)==int and 5000<=radio<=10000, 'Distancia PSX fuera de rango')
        radios.append(radio)
    _exigir(len(radios)==4,'Faltan ramas de dificultad de PSX')
    return radios


def _destinos(raw,nombre):
    import sigilo
    from historia.gcl import Body, formula
    from reglas.reglas import _table
    _, tablas = _table(raw)
    clases = {}
    opcion = bytes.fromhex('5568'+DESTINO)
    for a,b in tablas.values():
        cuerpo = raw[a:b]
        if not any(k in cuerpo for k in sigilo.GUARDIAS):
            continue
        body = Body(cuerpo)
        for pc in body.by:
            if body.ident(pc)!=b'\xa7\x92\x65':
                continue
            args = body.kids[pc]
            tipo = body.bytes(args[0])
            if tipo not in sigilo.GUARDIAS:
                continue
            h = [body.bytes(q) for q in args if body.by[q][1]>>4==5 and cuerpo[body.by[q][2]]==104]
            _exigir(h==[opcion], 'Oído de guardia desconocido en '+nombre)
            clase = sigilo.GUARDIAS[tipo]
            clases[clase] = clases.get(clase,0)+1
    n = sum(clases.values())
    _exigir(n and raw.count(bytes.fromhex(DESTINO))==n+5,'Uso adicional del alcance auditivo en '+nombre)
    a,b = tablas['main']
    body = Body(raw[a:b])
    puntos = {}
    for nivel,var,pc,_ in sigilo._ramas(body):
        if var!=sigilo.DESTINO[0]:
            continue
        bloque = body.by[pc][4][-1]
        q = body.kids[bloque][3]
        expr = body.bytes(q)
        valor = int.from_bytes(expr[6:8],'little')
        _exigir(expr==formula(['=',DESTINO,valor]) and 5000<=valor<=10000,
                'Expresión de distancia de oído desconocida')
        puntos[nivel] = (a+q+6,valor)
    _exigir(puntos.keys()==PAL.keys(),'Faltan ramas de dificultad de PAL')
    return clases,puntos


def convertir(nombre,raw,perfiles):
    import sigilo
    from alerta_psx import _SALAS
    zona = _SALAS[nombre]
    radios = perfiles[zona]['oido']
    clases,puntos = _destinos(raw,nombre)
    esperado = {nivel:radios[idx] for nivel,idx in sigilo.NIVELES.items()}
    valores = {nivel:x[1] for nivel,x in puntos.items()}
    if esperado == valores:
        return raw,[]
    _exigir(valores==PAL,'Radios de oído PAL incompatibles o parcialmente modificados en '+nombre)
    salida = bytearray(raw)
    cambios = []
    for nivel,(pos,v) in puntos.items():
        radio = esperado[nivel]
        if radio==v:
            continue
        struct.pack_into('<h',salida,pos,radio)
        cambios.append(dict(offset=pos,dificultad_pal=nivel,dificultad_psx=sigilo.NIVELES[nivel],
                            antes=v,despues=radio))
    nuevo = bytes(salida)
    _exigir(_destinos(nuevo,nombre)==(clases,{k:(p[0],esperado[k]) for k,p in puntos.items()}),
            'No se ha podido comprobar el oído en '+nombre)
    return nuevo,[dict(tipo='oido_guardias',zona_psx=zona,actores=clases,distancias=cambios)]
