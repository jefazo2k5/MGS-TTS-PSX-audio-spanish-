"""Salida de la persecución en ambas variantes de historia, s19b → area27b."""
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items
from historia.gcl import Body, formula, edit_main, edit_procedure, proc, option, block, g, need, PROG, FIN
from reglas.reglas import _table
from reglas.traducir import literal
from Narrativa_S22.darpa_stage_patch import hash24
from epilogo import actores, opciones, referencia

_OBJ=('area27b',0x06180720)
_origen=None


def _uno(xs,motivo):
    xs=list(xs)
    need(len(xs)==1,'Persecución, '+motivo+' no único')
    return xs[0]


def _leer(path):
    data=Path(path).read_bytes()
    row=_uno((r for r in p.stage_index(data) if r[0]=='s19b'),'escenario PSX')
    s=_uno((p.Reader(raw).script() for k,e,raw in p.iter_stage(data,*row)
            if k=='ea54' and e==b'g'),'guion PSX')
    rutas=[(x,c) for x,c in items(s['main']) if x.get('cmd')=='chara' and x['args'][0]==27208]
    need(len(rutas)==2,'s19b sin las dos variantes de la persecución')
    for i,(x,c) in enumerate(rutas):
        need(len(c)==1 and p.decode_expr(c[0][0])==['==',{'var':'1403005c'},0]
             and c[0][1]==(i==0) and x['args']==[27208,28487] and x['options']['c']==[i]
             and [q['proc'] for q in x['options']['e']]==['50d9','118b','4cf9'],
             's19b, selección de final o destino desconocido')
    seq=s['4cf9']['commands']
    need([c['cmd'] for c in seq]==['eval','sound','sound','delay'] and
         p.decode_expr(seq[0]['args'][0]['hex'])==['=',{'var':'1100000a'},286],
         's19b, secuencia de salida desconocida')
    opts=seq[-1]['options']
    fin=_uno(_uno(opts['e'],'salida PSX')['commands'],'continuación PSX')
    carga=s['65e3']['commands'][-1]
    need(opts['t']==[35] and fin['cmd']=='proc' and fin['proc']=='65e3'
         and carga['cmd']=='load' and carga['args']==['s20a'],'s19b sin transición a s20a')
    return dict(origen_psx='s19b/4cf9',pc=seq[-1]['at'],espera_psx=opts['t'][0],
                ramas_psx=[x['at'] for x,c in rutas],destino_psx='s20a')


def preparar(ps1,ps2):
    global _origen
    _origen=None
    a,b=_leer(ps1),_leer(ps2)
    need(a==b,'Las dos copias de la salida de s19b discrepan')
    _origen=b
    return dict(b,espera_gc=2*b['espera_psx'])


def objetivos(disc):
    return {_OBJ} if disc==2 else set()


def _verificar(bs):
    b=bs['a26bcc']
    need(len(bs['main'].find(proc('a26bcc')))==1,'Falta la persecución en main')
    pares=actores(b,hash24(0x16444A))
    need(len(pares)==2,'Se esperaban dos instancias alternativas')
    selector=_uno(b.find(formula(['==',0,FIN])),'selector del final')
    ic=b.by[selector][4][-1]
    need(b.ident(ic)==g.IF_COMMAND and b.kids[ic][0]==selector and
         b.bytes(b.kids[ic][2])==option('e',b.bytes(b.by[pares[1]][4][-1])),
         'area27b, selector PAL inesperado')
    for i,u in enumerate(pares):
        opts=opciones(b,u)
        need(b.kids[ic][i+1] in b.by[u][4] and b.bytes(b.kids[u][1])==hash24(0x34C4BD)
             and opts['c']==[bytes.fromhex(FIN)] and
             [referencia(q) for q in opts['e']]==['9f7034','58ae57','7af033'],
             'area27b, rama de persecución distinta')
    need(sum(len(q.find(bytes.fromhex('0833f07a')))+len(q.find(proc('7af033')))
             for q in bs.values())==2,'area27b, la continuación ya no es exclusiva')
    fin=bs['2f5978']
    need(fin.find(formula(['=',PROG,347])) and fin.find(proc('a69fd6'))
         and fin.find(proc('c841d7')) and bs['c841d7'].find(proc('a69fd6')),
         'area27b, final sin avance a la fase 347')
    salida=bs['a69fd6']
    sel=_uno(salida.find(formula(['!',0,FIN])),'selección de escena')
    ic=salida.by[sel][4][-1]
    need(salida.ident(ic)==g.IF_COMMAND,'area27b, falta la condición de salida')
    for i,nom in enumerate((b'demo51a',b'demo51c')):
        ids=salida.find(bytes([7,8])+nom+bytes(1))
        need(len(ids)==2 and all(salida.kids[ic][i+1] in salida.by[u][4] for u in ids),
             'area27b, destinos de las dos variantes inesperados')


def _timer(b,t):
    fade=_uno(actores(b,hash24(0x25D14B)),'fundido')
    u=_uno(actores(b,hash24(0xBD685B)),'espera')
    need(opciones(b,fade)['t']==[literal(60)] and b.by[fade][4]==b.by[u][4]==(0,)
         and fade<u==b.kids[0][-2] and b.bytes(b.kids[u][1])==hash24(0x0FF4D0)
         and opciones(b,u)=={'t':[literal(t)],'e':[block(proc('2f5978'))]},
         'area27b, el temporizador no sigue al fundido o ha cambiado su salida')
    return _uno((v for v in b.kids[u] if b.bytes(v)==option('t',literal(t))),'opción de tiempo')


def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_origen is not None,'Falta preparar las dos copias de s19b')
    bs={k:Body(raw[slice(*r)]) for k,r in _table(raw)[1].items()}
    _verificar(bs)
    b=bs['7af033']
    # Unidades nominales del guion, 30 Hz de PSX y 60 Hz en PAL.
    t=2*_origen['espera_psx']
    need(t>=60,'La espera no puede cortar el fundido PAL')
    new=b.change({_timer(b,60):option('t',literal(t))})
    rev=Body(new)
    need(rev.change({_timer(rev,t):option('t',literal(60))})==b.src,
         'area27b, el cambio de tiempo alteró otra instrucción')
    # Este guion PAL solo conserva tres bytes de pie. Completarlo con el
    # mismo main antes de trasladar posiciones y retirar el relleno extra.
    meta=_table(raw)[0]
    if len(raw)-meta['trailing_offset']<8:
        raw=edit_main(raw,bs['main'].src)
    result=edit_procedure(raw,'7af033',new)
    fin=_table(result)[0]['trailing_offset']
    while len(result)>=fin+40 and result[-32:]==bytes(32):result=result[:-32]
    post=_table(result)[1]
    need(all(result[slice(*r)]==(new if k=='7af033' else bs[k].src)
             for k,r in post.items()),'area27b, procedimiento alterado tras la escritura')
    return result,[dict(_origen,tipo='espera_salida_persecucion',procedimiento_gc='7af033',
                        antes_gc=60,espera_gc=t,fundido_gc=60,destinos_gc=['demo51a','demo51c'])]
