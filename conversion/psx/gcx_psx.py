"""Lector de s00a y evaluador sin efectos secundarios para GCL de PSX PAL."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
try:
    from .psx_extract import stage_index, iter_stage, hzm_areas
except ImportError:
    from psx_extract import stage_index, iter_stage, hzm_areas


class FormatError(ValueError):
    """Estructura truncada, incongruente o ajena a la variante esperada."""


class Unknown(ValueError):
    """Falta el estado, el contexto o un operador conocido."""


def need(ok, msg):
    if not ok:
        raise FormatError(msg)


def strcode(name):
    h = 0
    for byte in name.encode('ascii'):
        h = (((h << 5) | (h >> 11)) + byte) & 0xffff
    return f'{h:04x}'


COMMANDS = {strcode(x): x for x in (
    'if eval return foreach mesg trap chara map mapdef camera light start load radio '
    'restart demo ntrap delay pad varsave system sound menu rand func demodebug print jimaku'
).split()}
VARIANTS = {strcode(s): s+'.gcx' for s in ('scenerio', 'demo')}
EVENT = {'0dd2':'enter', 'd5cc':'leave', '14c9':'any'}
OPS = ('end', 'neg', '!', '~', '+', '-', '*', '/', '%', '==', '!=', '<',
       '<=', '>', '>=', '|', '&', '^', '||', '&&', '=')
WIDTHS = {1:2, 2:1, 3:1, 4:1, 6:2, 8:2, 9:4, 10:4, 0x20:1}


def num(data, at, n=2, signed=False):
    need(0 <= at and at+n <= len(data), f'Dato fuera de límites en {at:#x}')
    return int.from_bytes(data[at:at+n], 'big', signed=signed)


def scalar(data, at, end):
    need(at < end <= len(data), 'Token fuera de límites')
    token = data[at]
    if token in WIDTHS:
        stop = at + 1 + WIDTHS[token]
        value = num(data, at+1, WIDTHS[token], token in (1,9,10))
        if token == 0x20:
            value = {'arg':value}
    elif 0x10 <= token < 0x20:
        stop = at+4
        value = {'var':data[at:stop].hex()}
    elif token == 7:
        stop = at+2+num(data, at+1, 1)
        need(stop > at+2 and stop <= end and data[stop-1] == 0, 'Cadena sin terminador')
        value = data[at+2:stop-1].decode('latin1')
    else:
        raise Unknown(f'Tipo {token:02x} en {at:#x}')
    need(stop <= end, f'Token truncado en {at:#x}')
    return value, stop


def _var_limits(key):
    if not isinstance(key, str) or len(key) != 8:
        raise Unknown('Identificador de variable inválido')
    try:
        typ, bank = int(key[:2],16), int(key[2:4],16)
        address = int(key[4:],16)
    except ValueError as exc:
        raise Unknown(key) from exc
    bounds = {0x11:(-32768,32767), 0x12:(0,255), 0x13:(0,255),
              0x14:(0,1), 0x16:(0,65535), 0x18:(0,65535)}
    if typ not in bounds or bank >> 4 not in (0,8):
        raise Unknown(f'Variable desconocida {key}')
    bits = bank & 15
    if bits > (7 if typ == 0x14 else 0):
        raise Unknown(f'Bit incoherente {key}')
    width = 2 if typ in (0x11,0x16,0x18) else 1
    if address % width or address + width > (192 if bank >= 128 else 2048):
        raise Unknown(f'Dirección incoherente {key}')
    return bounds[typ]


def decode_expr(data):
    """Convierte una expresión completa 30 .. 31 00 a árbol, sin ejecutarla."""
    if isinstance(data, str):
        data = bytes.fromhex(data)
    need(len(data) >= 5 and data[0]==0x30 and data[1]+1==len(data),
         'Expresión de longitud inválida')
    stack = []
    pos = 2
    while pos < len(data):
        if data[pos] == 0x31:
            op = num(data,pos+1,1)
            pos += 2
            if op == 0:
                need(pos==len(data) and len(stack)==1, 'Pila GCL incompleta')
                return stack.pop()
            if op >= len(OPS):
                raise Unknown(f'Operador {op:02x}')
            need(len(stack) >= 2, 'Faltan operandos')
            right, left = stack.pop(), stack.pop()
            if op == 20 and not (isinstance(left,dict) and 'var' in left):
                raise Unknown('Asignación sin destino')
            stack.append([OPS[op],left,right])
        else:
            value, pos = scalar(data,pos,len(data))
            if isinstance(value,dict) and 'var' in value:
                _var_limits(value['var'])
            if isinstance(value,str):
                raise Unknown('Operando de texto')
            stack.append(value)
    raise FormatError('Operador END ausente')


def fmt(tree):
    if isinstance(tree,int):
        return str(tree)
    if isinstance(tree,dict):
        if 'var' in tree:
            return '$'+tree['var']
        return 'arg'+str(tree['arg']) if 'arg' in tree else '?'
    op,a,b = tree
    return (op+'('+fmt(b)+')' if op in OPS[1:4] else
            '('+fmt(a)+' '+op+' '+fmt(b)+')')


def expression(data):
    result = {'hex':data.hex()}
    try:
        tree = decode_expr(data)
        result['text'] = fmt(tree)
        if isinstance(tree,list) and tree[0]=='=':
            result['writes'] = tree[1]['var']
    except Unknown as exc:
        result['unknown'] = str(exc)
    return result


def signed32(n):
    return ((n + 0x80000000) & 0xffffffff) - 0x80000000


def calc(tree, state):
    if type(tree) == int:
        return tree
    if isinstance(tree,dict):
        if 'var' in tree:
            key = tree['var']
            lo,hi = _var_limits(key)
        elif 'arg' in tree:
            key = 'arg'+str(tree['arg'])
            lo,hi = -2147483648,2147483647
        else:
            raise Unknown('Operando desconocido')
        value = state.get(key)
        if type(value) not in (int,bool) or not lo <= value <= hi:
            raise Unknown(f'Falta {key} o su valor está fuera de rango')
        return int(value)
    op,left,right = tree
    if op=='=':
        raise Unknown('Asignación en predicado')
    a,b = calc(left,state),calc(right,state)
    if op in ('/','%'):
        if not b or (a == -2147483648 and b == -1):
            raise Unknown('División indefinida')
        q = abs(a)//abs(b)
        if (a<0)!=(b<0):
            q = -q
        return q if op=='/' else a-q*b
    return signed32({'neg':-b, '!':not b, '~':~b, '+':a+b, '-':a-b, '*':a*b,
                     '==':a==b, '!=':a!=b, '<':a<b, '<=':a<=b, '>':a>b, '>=':a>=b,
                     '|':a|b, '&':a&b, '^':a^b, '||':bool(a or b), '&&':bool(a and b)}[op])


def eval_expr(data, state):
    """Devuelve un entero o lanza Unknown/FormatError. No escribe en state."""
    return calc(decode_expr(data),state)


class Reader:
    def __init__(self,data):
        self.data = data

    def script(self):
        data = self.data
        start = 4
        records = []
        main = num(data,0,4)+8
        need(main+4 <= len(data), 'No hay espacio para main')
        while num(data,start,4):
            records.append((data[start:start+2].hex(),num(data,start+2)))
            start += 4
            need(start+4 <= main-4, 'Directorio de procedimientos truncado')
        start += 4
        first = start
        procs = {}
        for tag,off in records+[('main',main-first)]:
            if tag=='main':
                need(start==main-4, 'Límite de procedimientos incoherente')
                start += 4
            need(start == first+off and tag not in procs, 'Procedimientos solapados')
            block,start = self.block(start,len(data),0)
            procs[tag] = block
        need(start-main == num(data,main-4,4), 'Longitud de main incorrecta')
        return procs

    def block(self,start,limit,depth):
        d = self.data
        need(depth<64 and start+4<=limit and d[start]==0x40, f'Bloque inválido {start:#x}')
        end = start+1+num(d,start+1)
        need(start+4 <= end <= limit and d[end-1]==0, f'Bloque truncado {start:#x}')
        pos = start+3
        commands = []
        while pos < end-1:
            tag = d[pos]
            if tag == 0x60:
                stop = pos+1+num(d,pos+1)
                need(pos+7 <= stop < end and d[stop-1]==0, f'Comando truncado {pos:#x}')
                code = d[pos+3:pos+5].hex()
                item = {'at':pos,'cmd':COMMANDS.get(code, code)}
                if item['cmd']=='if':
                    item['branches'] = self.branches(pos+6,stop-1,depth+1)
                else:
                    self.payload(item,pos+6,stop-1,depth+1)
            elif tag == 0x70:
                stop = pos+1+num(d,pos+1,1)
                need(pos+5<=stop<end and d[stop-1]==0, 'Llamada truncada')
                item = {'at':pos,'cmd':'proc','proc':d[pos+2:pos+4].hex()}
                self.payload(item,pos+4,stop-1,depth+1)
            elif tag == 0x30:
                stop = pos+1+num(d,pos+1,1)
                need(stop<end, 'Expresión fuera de bloque')
                item = {'at':pos,'cmd':'eval','args':[expression(d[pos:stop])]}
            else:
                raise FormatError(f'Instrucción {tag:02x} en {pos:#x}')
            commands.append(item)
            pos = stop
        need(pos == end-1, f'Límite de bloque incorrecto {pos:#x}')
        return {'at':start, 'commands':commands}, end

    def branches(self,pos,end,depth):
        d = self.data
        rows = []
        while pos<end:
            arm = 'if'
            if rows:
                need(pos+3<=end and d[pos]==0x50 and d[pos+1] in (105,101),
                     f'Rama inválida {pos:#x}')
                arm = 'elif' if d[pos+1]==105 else 'else'
                pos += 3
            row = {'arm':arm}
            if arm!='else':
                test,pos = self.argument(pos,end,depth)
                row['test'] = test
            block,pos = self.block(pos,end+1,depth)
            if pos==end+1:
                row['cierre_compartido']=True
                pos=end
            row.update(block)
            rows.append(row)
            need(arm!='else' or pos==end, 'Rama posterior a else')
        need(rows and pos==end, 'IF vacío o desalineado')
        return rows

    def argument(self,pos,end,depth):
        d = self.data
        need(pos<end, 'Falta argumento')
        if d[pos] == 0x40:
            return self.block(pos,end,depth)
        if d[pos] == 0x30:
            stop = pos+1+num(d,pos+1,1)
            need(stop<=end, 'Expresión fuera de argumentos')
            return expression(d[pos:stop]),stop
        if d[pos] == 8:
            need(pos+3<=end,'Falta ID de procedimiento')
            return {'proc':d[pos+1:pos+3].hex()},pos+3
        try:
            return scalar(d,pos,end)
        except Unknown as exc:
            raise FormatError(str(exc)) from exc

    def payload(self,item,pos,end,depth):
        # El offset de opciones de un byte desborda en bloques largos. Recorremos
        # cada argumento por su longitud real hasta el final de su comando.
        d = self.data
        args = []
        dest = args
        while pos<end:
            if d[pos]==0x50:
                need(pos+3<=end,'Opción truncada')
                flag = chr(d[pos+1])
                options = item.setdefault('options',{})
                if flag in options:
                    item.setdefault('repetidas',[]).append({'flag':flag,'previous':options[flag],'at':pos})
                dest = options[flag] = []
                pos += 3
            else:
                obj,pos = self.argument(pos,end,depth)
                dest.append(obj)
        if args:
            item['args'] = args
        need(pos==end,'Desalineación de argumentos')


def _read_stage(path):
    stage = path if isinstance(path,bytes) else Path(path).read_bytes()
    matches = [i for i in stage_index(stage) if i[0]=='s00a']
    need(len(matches)==1,'No se encontró s00a')
    record = matches[0]
    _,first,_,end = record
    selected = {}
    for key,ext,raw in iter_stage(stage,*record):
        if not ((ext==b'g' and key in VARIANTS) or (ext==b'h' and key=='c661')):
            continue
        need(key not in selected,'Recurso duplicado')
        pos = stage.find(raw,first*2048,end*2048)
        need(pos>=0 and stage.find(raw,pos+1,end*2048)==-1, 'Offset no unívoco')
        selected[key] = (pos,raw)
    need(selected.keys()==set(VARIANTS)|{'c661'},'Falta GCX o HZM')
    return selected


def _zones(data):
    areas = list(hzm_areas(data,'s00a/c661'))
    need(len(areas)==1,'Número inesperado de áreas')
    count, = unpack_from('<H',data,28)
    start, = unpack_from('<I',data,44)
    result = []
    for i in range(count):
        off = start+i*32
        if data[off+29]==255: # Serie final de cámaras
            break
        name = data[off+16:off+29].split(b'\0')[0].decode('ascii').strip()
        a,b,c,_,x,y,z,_ = unpack_from('<8h',data,off)
        need(name and a<x and b<y and c<z,'Caja de activación no válida')
        result.append({'at':off,'name':name,'id':strcode(name),
                       'min_xzy':[a,b,c], 'max_xzy':[x,y,z]})
    return result


def zones_at(zones,x,z,y):
    """Nombres únicos, límites inferiores inclusivos, superiores exclusivos."""
    return list(dict.fromkeys(row['name'] for row in zones
        if all(a<=v<b for a,v,b in zip(row['min_xzy'],(x,z,y),row['max_xzy']))))


def _guards(arms):
    previous = []
    for arm in arms:
        current = list(previous)
        if 'test' in arm:
            pred = arm['test']
            need(isinstance(pred,dict) and 'hex' in pred,'Condición no expresada en GCL')
            current.append(dict(pred, expect=True))
            previous.append(dict(pred, expect=False))
        yield arm, current


def _nested(item, names):
    cmd = item['cmd']
    args = item.get('args',[])
    opts = item.get('options',{})
    if cmd=='if':
        for branch,guards in _guards(item['branches']):
            yield branch,guards,None
        return
    context = {'kind':cmd,'at':item['at']}
    if cmd in ('trap','ntrap'):
        trigger,entity = args[:2]
        mode = args[2] if cmd=='trap' else opts.get('m',[0x14c9])[0]
        code = f'{trigger:04x}'
        context.update(trigger=code,name=names.get(code),entity=f'{entity:04x}',
                       event=EVENT.get(f'{mode:04x}',f'{mode:04x}'))
        if cmd=='ntrap':
            context['filters'] = {k:v for k,v in opts.items() if k!='e'}
    if cmd=='delay':
        context['ticks'] = opts.get('t',[None])[0]
    for seq in [args,*opts.values()]:
        for arg in seq:
            if isinstance(arg,dict) and 'commands' in arg:
                yield arg,[],dict(context,block=arg['at'])


def walk(block,names,guards=(),context=()):
    for item in block['commands']:
        yield item,list(guards),list(context)
        for child,predicates,gate in _nested(item,names):
            if gate:
                gate['guards'] = list(guards)
                yield from walk(child,names,(),(*context,gate))
            else:
                yield from walk(child,names,(*guards,*predicates),context)


EFFECT = {'c':'incoming','b':'base','o':'override','m':'message','r':'reset',
          'd':'disable','e':'enable','a':'clear_table'}


def _radio(item):
    opts = item['options']
    names = list(opts)
    option = names[0]
    need(option in EFFECT and names in ([option],['c','p']), 'Opciones de radio desconocidas')
    values = opts[option]
    need(len(values)=={'c':3,'b':2,'o':3,'m':2}.get(option,0),'Argumentos de radio ambiguos')
    source = {'option':option,'effect':EFFECT[option], 'frequency':None, 'call':None,
              'high':None,'p':None,'time':None}
    if option in 'bco':
        j = int(option=='o')
        frequency,pointer = values[j:j+2]
        source.update(frequency=frequency,call=hex(pointer&0xffffff),high=(pointer>>24)&255)
        if option=='o':
            source['event'] = values[0]
        if option=='c':
            source['time'] = values[2]
        if 'p' in opts:
            source['p'] = opts['p'][0]['proc']
    elif option=='m':
        source.update(frequency=values[0],message=values[1])
    return source


def _route_csv(path, routes):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        rows = [r for r in csv.DictReader(stream,delimiter=';') if r['zona']=='s00a']
    need(len(routes)==len(rows),'El número de rutas de radio no coincide con el CSV')
    ids = set()
    for r,old in zip(routes,rows):
        route_id = int(old['ruta'])
        need(route_id not in ids, 'ID duplicado en el CSV')
        ids.add(route_id)
        fields = {'gcx':hex(int(r['variant'],16)),
                  'procedimiento':'main' if r['proc']=='main' else hex(int(r['proc'],16)),
                  'opcion':r['option'],'comando_CD1':r['cd1'],'comando_CD2':r['cd2'],
                  'radio_call':r['call'] or '', 'parametro_p':hex(int(r['p'],16)) if r['p'] else ''}
        if r['call'] is not None:
            fields.update(frecuencia_x100=str(r['frequency']),byte_alto=str(r['high']))
        for key,value in fields.items():
            need(old[key]==value,f'Ruta {route_id}, discrepancia en {key}')
        r['id'] = route_id


def extract(cd1,cd2,rutas=None):
    """Extrae únicamente s00a. Si se aporta el CSV comprueba y asigna sus ID."""
    left,right = _read_stage(cd1),_read_stage(cd2)
    need(left['c661'][1]==right['c661'][1], 'HZM distinto entre discos')
    zones = _zones(left['c661'][1])
    names = {r['id']:r['name'] for r in zones}
    need(len(names)==len(set(r['name'] for r in zones)), 'Colisión de nombres HZM')
    result = {'schema':1,'stage':'s00a','disc_differences':[],
              'zones':zones, 'routes':[], 'variants':{}, 'resources':{}}
    for key,(base,raw) in left.items():
        result['resources'][key] = {'sha256_cd1':sha256(raw).hexdigest(),
            'sha256_cd2':sha256(right[key][1]).hexdigest(),'bytes':len(raw),
            'cd1':hex(base),'cd2':hex(right[key][0])}
    for key in sorted(VARIANTS,key=lambda k:left[k][0]):
        base,raw = left[key]
        procs = Reader(raw).script()
        other = right[key][1]
        cd2procs = Reader(other).script()
        need(list(procs)==list(cd2procs),'Directorio distinto entre discos')
        rebuilt = bytearray(raw)
        for tag,block in procs.items():
            for node,_,_ in walk(block,names):
                if node['cmd']!='sound' or list(node.get('options',{}))!=['g']:
                    continue
                pos = node['at']
                if raw[pos:pos+10] != bytes.fromhex('60000e698d015067060a'):
                    continue
                a,b = num(raw,pos+10,4),num(other,pos+10,4)
                if a!=b:
                    result['disc_differences'].append(dict(variant=key,proc=tag,at=pos,
                        cmd='sound -g',cd1=a,cd2=b))
                    rebuilt[pos+10:pos+14] = other[pos+10:pos+14]
        need(rebuilt==other, f'Diferencias no explicadas en el guion {key}')
        stats = Counter()
        bindings,links = [],[]
        for proc,block in procs.items():
            for item,guards,context in walk(block,names):
                cmd,at = item['cmd'],item['at']
                stats[cmd] += 1
                if cmd in ('trap','ntrap'):
                    for child,_,gate in _nested(item,names):
                        bindings.append(dict(gate,proc=proc,guards=guards,context=context))
                if cmd=='radio':
                    info = _radio(item)
                    route = dict(id=None,variant=key,proc=proc,at=at,cd1=hex(base+at),
                                 cd2=hex(right[key][0]+at),guards=guards,context=context,**info)
                    result['routes'].append(route)
                if cmd=='proc':
                    links.append(dict(at=at,proc=proc,target=item['proc'],kind='proc',
                                      guards=guards,context=context))
                for flag,args in item.get('options',{}).items():
                    for arg in args:
                        if isinstance(arg,dict) and 'proc' in arg:
                            links.append(dict(at=at,proc=proc,target=arg['proc'],kind=cmd+' -'+flag,
                                              guards=guards,context=context))
        for link in links:
            link['resolved'] = link['target'] in procs
        result['variants'][key] = dict(script=VARIANTS[key], procedures=procs,bindings=bindings,
                                       calls=links,counts=dict(stats))
    if rutas is not None:
        _route_csv(rutas,result['routes'])
    return result


def evaluate(route,state):
    """Predicados de esta fase. True no demuestra por sí solo que el juego la haya iniciado."""
    if not isinstance(route, dict) or type(route.get('guards')) is not list:
        return None
    try:
        for predicate in route['guards']:
            if not isinstance(predicate, dict) or type(predicate.get('expect'))!=bool:
                return None
            value = eval_expr(predicate['hex'],state)
            if bool(value) != predicate['expect']:
                return False
    except (ValueError,TypeError,KeyError,AttributeError):
        return None
    return True


def _stored(var,value):
    lo,hi = _var_limits(var)
    if hi==1:
        return int(bool(value))
    return (value-lo)%(hi-lo+1)+lo


def _find_block(block, at):
    if block['at']==at:
        return block
    for cmd in block['commands']:
        for child,_,_ in _nested(cmd,{}):
            found = _find_block(child,at)
            if found:
                return found
    return None


def run_block(data,variant,entry,state,args=(),disc=1):
    """Simula un bloque aislado con copias del estado. Los efectos externos solo se anotan.

    entry es un ID de procedimiento o el offset relativo de un bloque 0x40.
    Un delay se registra, no se avanza implícitamente. Falta de datos -> Unknown.
    """
    if disc not in (1,2) or variant not in data['variants']:
        raise Unknown('Disco o variante inválidos')
    procs = data['variants'][variant]['procedures']
    routes = {r['at']:r for r in data['routes'] if r['variant']==variant}
    changes = {r['at']:r['cd2'] for r in data['disc_differences'] if r['variant']==variant}
    world = dict(state)
    effects = []
    calls = []

    def eff(item,kind,**props):
        effects.append(dict(at=item['at'],kind=kind,**props))

    def resolve(label):
        if type(label)==int:
            for proc in procs.values():
                found = _find_block(proc,label)
                if found is not None:
                    return found
        elif isinstance(label,str) and label in procs:
            return procs[label]
        raise Unknown(f'Bloque desconocido {label}')

    def run(block,params,depth=0):
        if depth>=40:
            raise Unknown('Recursión excesiva')
        def value(tree):
            return calc(tree,dict(world,**params))

        for item in block['commands']:
            cmd = item['cmd']
            options = item.get('options',{})
            values = item.get('args',[])
            if cmd=='if':
                for arm in item['branches']:
                    if arm['arm']=='else' or value(decode_expr(arm['test']['hex'])):
                        run(arm,params,depth+1)
                        break
            elif cmd=='proc':
                argv = [value(x) for x in values]
                calls.append(item['proc'])
                run(resolve(item['proc']),arguments(argv),depth+1)
            elif cmd=='eval':
                tree = decode_expr(values[0]['hex'])
                if not isinstance(tree,list) or tree[0]!='=':
                    raise Unknown('Expresión sin escritura explícita')
                key = tree[1]['var']
                world[key] = _stored(key,value(tree[2]))
                eff(item,'write',key=key,value=world[key])
            elif cmd=='varsave':
                for ref in values:
                    eff(item,'save',key=ref['var'],value=value(ref))
            elif cmd=='radio':
                route = routes[item['at']]
                action = _radio(item)
                if action['option']=='o':
                    event = value(action['event'])
                    if event not in (0x0dd2,0xd5cc):
                        raise Unknown('Evento de radio sin identificar')
                    action['event'] = EVENT[f'{event:04x}']
                    action['effect'] = 'override_set' if event==0x0dd2 else 'override_remove'
                eff(item,'radio',route=route['id'],**action)
            elif cmd=='delay':
                ticks = value(options['t'][0])
                if ticks<=0 or 'g' in options or ('p' in options)==('e' in options):
                    raise Unknown('Variante de delay no implementada')
                target = options['p'][0]['proc'] if 'p' in options else options['e'][0]['at']
                eff(item,'delay',ticks=ticks,target=target)
            elif cmd in ('trap','ntrap'):
                eff(item,'register',binding=item['at'])
            elif cmd in ('sound','map','mapdef','system','light','menu','pad','mesg','camera',
                         'chara','load','restart','func'):
                if disc==2 and item['at'] in changes:
                    options = {'g':[changes[item['at']]]}
                eff(item,'external',cmd=cmd,args=values,options=options)
            else:
                raise Unknown(f'Comando no simulado {cmd} en {item["at"]:#x}')

    def arguments(supplied):
        return {'arg'+str(i):v for i,v in enumerate([len(supplied),*supplied])}

    if any(str(key).startswith('arg') for key in state):
        raise Unknown('Pasar argumentos mediante args')
    run(resolve(entry),arguments(args))
    return {'state':world,'effects':effects,'calls':calls}


def trigger(data,variant,name,event,state,entity=0x21ca,xyz=(0,0,0),disc=1):
    """Dispara un handler trap ya registrado. No simula la detección física ni ntrap."""
    if event not in ('enter','leave') or len(xyz)!=3:
        raise Unknown('Evento o coordenadas inválidas')
    choices = [b for b in data['variants'][variant]['bindings'] if b['name']==name
               and b['event'] in (event,'any') and b['kind']=='trap'
               and b['entity'] in ('14c9',f'{entity:04x}')]
    if len(choices)!=1:
        raise Unknown('Se requiere exactamente un trap simple registrado')
    binding = choices[0]
    params = [int(binding['trigger'],16),entity,0x0dd2 if event=='enter' else 0xd5cc,*xyz,0]
    return run_block(data,variant,binding['block'],state,params,disc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cd1')
    parser.add_argument('cd2')
    parser.add_argument('--rutas',help='CSV de auditoría para verificar ID y offsets')
    parser.add_argument('-o','--output',type=Path,default=Path('s00a.json'))
    args = parser.parse_args()
    data = extract(args.cd1,args.cd2,args.rutas)
    payload = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if args.output.resolve() in [Path(p).resolve() for p in (args.cd1,args.cd2,args.rutas) if p]:
        parser.error('El destino coincide con un archivo de entrada')
    args.output.write_text(payload,encoding='utf-8')
    print(f"{len(data['routes'])} comandos radio, {len(data['zones'])} cajas, "
          f"{len(data['disc_differences'])} diferencias de sonido entre CD")
    for key,v in data['variants'].items():
        print(key,v['script'],len(v['procedures']),'bloques raíz,',
              sum(v['counts'].values()),'instrucciones,',len(v['bindings']),'registros trap/ntrap')


if __name__=='__main__':
    main()
