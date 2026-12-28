"""Restituye el criterio que habilita las estatuas de Mantis tras reintentar."""
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items
from historia.gcl import Body,g,formula,command,block,option,gate,proc,edit_main,edit_procedure,PROG,need
from reglas.reglas import _table
from Narrativa_S22.darpa_stage_patch import hash24
from epilogo import actores,opciones
from radio_pal import number
from equipo import PARTIDA

TAG=0x06180720
DESTINO='fb11f1'
DERROTA='50e88e'
MARCA='14010672'
MODO='1200002b'
ORIGEN=None
# Identificadores de las versiones íntegra y rota, su marca y su retorno PAL.
PARES={
    64806:(0x7fcffa,0x592934,'1100002e','2f7c3c'),
    64807:(0x7fcffb,0x592935,'11000030','2f843c'),
}
VAR={'11000218':'110005b8','11000246':'110005c2','1400021a':'1406001d',
     '12000244':'12000021','14040128':MARCA}
NATIVA=['>=',PROG,150]
_REINTENTOS=['||',['||',['||',['>','11000032',2],['>','11000028',2]],
                               ['>','11000024',2]],['>','110003a0',2]]
NATIVA=['||',_REINTENTOS,NATIVA]


def objetivos(disc):
    return {('area13a',TAG)} if disc in (1,2) else set()


def _uno(vals,m):
    r=list(vals)
    need(len(r)==1,'Mantis. '+m)
    return r[0]


def _exp(x):
    return p.decode_expr(x['args'][0]['hex'])


def _leer(path):
    data=Path(path).read_bytes()
    r=_uno((row for row in p.stage_index(data) if row[0]=='s07b'),'Falta el despacho en PSX')
    s=_uno((p.Reader(d).script() for k,t,d in p.iter_stage(data,*r) if k=='ea54' and t==b'g'),
           'Guion de Mantis ausente')
    muerte=[(x,ts) for x,ts in items(s['9c2b']) if x['cmd'] in ('eval','varsave')]
    (reintentar,base),(habilitar,cond),(guardar,cierre)=muerte[:3]
    need(len(base)==1 and base==cierre==cond[:-1] and base[0][1] and cond[-1][1] and
         p.decode_expr(base[0][0])==['&&',['<=',129,{'var':'1100000a'}],['<',{'var':'1100000a'},130]],
         'La derrota no pertenece a la fase de combate de Mantis')
    need(_exp(reintentar)==['=',{'var':'11000218'},['+',{'var':'11000218'},1]] and
         _exp(habilitar)==['=',{'var':'14040128'},1] and guardar['cmd']=='varsave' and
         [q['var'] for q in guardar['args']]==list(VAR),'El reintento de Mantis no conserva la marca PSX')
    contador=p.decode_expr(cond[-1][0])
    need(contador==['>=',{'var':'12000244'},5],'Ha cambiado el umbral en PSX')
    ramas={}
    asignaciones={}
    for x,ts in items(s['main']):
        if x['cmd']=='eval':
            arg=x['args'][0]
            if isinstance(arg,dict) and arg.get('writes') in ('12000133','12000138'):
                asignaciones.setdefault(arg['writes'],[]).append((x,ts))
        if x['cmd']!='chara' or x['args'][0]!=28941 or x['args'][1] not in PARES:continue
        clave=x['args'][1]
        [(h,activa)]=ts
        test=p.decode_expr(h)
        need(test==['==',{'var':'14040128'},1] and (clave,activa) not in ramas,
             'El actor de la estatua no depende de la marca de reintento')
        ramas[clave,activa]=x,ts,test
    resultado=[]
    for clave in PARES:
        a,ts,test=ramas[clave,True]
        b,_,otro=ramas[clave,False]
        op=a['options']
        v=op['f'][0]['var']
        [cb]=op['e']
        [cbx]=s[cb['proc']]['commands']
        signo=_exp(cbx)
        need(signo[0]=='=' and signo[2]=={'arg':1},'No se reconoce la marca de rotura de la estatua')
        rota=signo[1]['var']
        need(test==otro and b['options']['p']==op['p'] and b['options']['f']==[2,0,0,5,0,1] and
             op['f'][1:]==b['options']['f'][1:] and 'e' not in b['options'],'Variantes PSX incompatibles')
        need(len(asignaciones[v])==2,'Selector PSX de estatua incompleto')
        for (c,guard),estado in zip(asignaciones[v],(1,3),strict=True):
            need(c['at']<a['at'] and guard[:-1]==ts and guard[-1][1]==(estado==1)
                 and p.decode_expr(guard[-1][0])==['==',{'var':rota},0]
                 and _exp(c)==['=',{'var':v},estado],'Modelo PSX de estatua no reconocido')
        resultado.append(dict(id=clave,posicion=op['p'],pc_psx=[a['at'],b['at']],
                              marca_rotura=rota,retorno_psx=cb['proc']))
    return dict(origen_psx='s07b',derrota_psx='9c2b',umbral=contador[2],pc_guardado=guardar['at'],
                condicion_psx=test,estatuas=resultado)


def preparar(ps1,ps2):
    global ORIGEN
    ORIGEN=None
    a,b=_leer(ps1),_leer(ps2)
    need(a==b,'Las estatuas de Mantis difieren entre los dos CD')
    ORIGEN=a
    return a


def _derrota(b):
    contador=gate(['>=',VAR['12000244'],ORIGEN['umbral']],formula(['=',MARCA,1]))
    u=_uno(b.find(contador),'El umbral de reintento difiere en PAL')
    ruta=b.by[u][4]
    need(len(ruta)==5 and all(b.ident(q)==g.IF_COMMAND and b.bytes(b.kids[q][0])==formula(t)
         for q,t in zip((ruta[1],ruta[3]),(['==','140100c4',0],['&&',['<=',142,PROG],['<',PROG,143]]))),
         'La marca no pertenece al combate PAL')
    hermanos=b.kids[ruta[-1]]
    need(b.bytes(hermanos[0])==bytes.fromhex('3c110005b8110005b8c2a4b6a0'),'Falta el incremento de reintentos')
    guardar=_uno((q for q in hermanos if q>u and b.ident(q)==g.EVAL_COMMAND and
                  b.bytes(b.kids[q][0])==hash24(0x5b316e) and
                  all(bytes.fromhex(v) in b.bytes(q) for v in VAR.values())),
                 'La derrota de Mantis no conserva el estado')
    return guardar


def _op(b,u,k):
    v=_uno((q for q in b.kids[u] if b.by[q][1]>>4==5 and b.src[b.by[q][2]]==ord(k)),k)
    return [number(b.src,b.by[q]) for q in b.kids[v]]


def _modo(test):
    return command(g.IF_COMMAND,[formula(test),block(formula(['=',MODO,0]))],
                   [option('e',block(formula(['=',MODO,2])))])


def _comprobar(b,cuerpos,estatua):
    normal,rota,estado,cb=PARES[estatua['id']]
    partes=actores(b,hash24(0xd0f066))
    def localizar(ident,destruida):
        u=_uno((q for q in partes if b.bytes(b.kids[q][1])==hash24(ident)),'Actor de estatua ambiguo')
        ruta=b.by[u][4]
        need(len(ruta)==3 and b.ident(ruta[1])==g.IF_COMMAND and b.kids[ruta[1]][1]==ruta[2] and
             b.bytes(b.kids[ruta[1]][0])==formula(['==',estado,destruida]) and
             _op(b,u,'p')==estatua['posicion'],'La envoltura o la posición de las estatuas cambió')
        return u,b.kids[ruta[2]]
    u,lista=localizar(normal,0)
    v,otra=localizar(rota,1)
    need(len(lista)==3 and lista[1]==u and len(otra)==2 and otra[0]==v and
         opciones(b,u)['f']==[bytes.fromhex(MODO),b'\xc1',b'\xc1',b'\xc6',b'\xc1',b'\xc2',b'\xc2'] and
         _op(b,v,'f')==[3,0,0,5,0,1,0] and _op(b,u,'e')==[int(cb,16)] and 'e' not in opciones(b,v)
         and cuerpos[cb]==block(formula(['=',estado,1])),'La exclusión de estatua destruida cambió')
    need(b.bytes(lista[0])==_modo(NATIVA),'La selección de PAL cambió o ya se adaptó')
    return lista[0]


def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(ORIGEN is not None,'Falta leer las estatuas de ambos CD')
    _,tabla=_table(raw)
    cuerpos={k:raw[slice(*r)] for k,r in tabla.items()}
    guardado=_derrota(Body(cuerpos[DERROTA]))
    b=Body(cuerpos[DESTINO])
    need(len(Body(cuerpos['main']).find(proc(DESTINO)))==1,'Falta la construcción de la sala')
    op,marca,valor=ORIGEN['condicion_psx']
    prueba=[op,VAR[marca['var']],valor]
    original=_modo(NATIVA)
    nuevo=command(g.IF_COMMAND,[formula(PARTIDA),block(_modo(prueba))],[option('e',block(original))])
    cambios={}
    filas=[]
    for ficha in ORIGEN['estatuas']:
        q=_comprobar(b,cuerpos,ficha)
        cambios[q]=nuevo
        normal,rota,estado,cb=PARES[ficha['id']]
        filas.append(dict(ficha,tipo='estatua_mantis',origen_psx='s07b',condicion_psx=ORIGEN['condicion_psx'],
                          condicion_gc=prueba,umbral=ORIGEN['umbral'],procedimiento_gc=DESTINO,offset=q,
                          guardado_gc=guardado,actor_gc=f'{normal:06x}',rota_gc=f'{rota:06x}',estado_gc=estado))
    editado=Body(b.change(cambios))
    rutas=editado.find(nuevo)
    need(len(rutas)==len(cambios)==2 and editado.change({q:original for q in rutas})==b.src,
         'Se modificaron otros elementos de la sala')
    if len(raw)-tabla['main'][1]<8:raw=edit_main(raw,cuerpos['main'])
    result=edit_procedure(raw,DESTINO,editado.src)
    _,limites=_table(result)
    cuerpos[DESTINO]=editado.src
    need(cuerpos=={k:result[slice(*r)] for k,r in limites.items()},'Cambios fuera de las dos estatuas')
    return result,filas
