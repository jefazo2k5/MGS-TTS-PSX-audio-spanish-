"""Cruce del interruptor del suelo eléctrico de B2 con la radio de la planta baja."""
from psx import gcx_psx as p
from historia.origen import items
from historia.gcl import Body,g,need,formula,command,block,option,gate,PROG,literal
from Narrativa_S22.darpa_stage_patch import hash24
from epilogo import actores,opciones
from zonas.analisis import id24

PSX='14050037'
PAL='14050019'


def leer(sc):
    # La trampa r_cleaner registra 140.15 mientras haya corriente y en la salida.
    tag=int(p.strcode('r_cleaner'),16)
    [tr]=[x for x,_ in items(sc['main']) if x['cmd']=='trap' and x['args'][:3]==[tag,0x21ca,0x14c9]]
    [(radio,ts)]=[(x,ts) for x,ts in items(tr['args'][3]) if x['cmd']=='radio']
    fase,cond=[p.decode_expr(h) for h,ok in ts if ok]
    prog={'var':'1100000a'}
    need(fase==['&&',['<=',52,prog],['<',prog,107]]
         and cond==['||',['!',0,{'var':PSX}],['==',{'arg':3},0xd5cc]]
         and radio['options']['o']==[{'arg':3},14015,0x1000299],'Trampa eléctrica de B2 distinta en PSX')
    [actor]=[x for x,_ in items(sc['main']) if x['cmd']=='chara' and x['args']==[5788,25712]]
    [cb]=actor['options']['e']
    seq=sc[cb['proc']]['commands']
    need(cb['proc']=='ffd4' and p.decode_expr(seq[0]['args'][0]['hex'])==['=',{'var':PSX},1]
         and any(x['cmd']=='varsave' for x,_ in items(sc[cb['proc']])),
         'No se guarda la desconexión de la corriente en PSX')
    return dict(marca_psx=PSX,pc_trampa=tr['at'],pc_interruptor=seq[0]['at'],
                retorno_psx=cb['proc'],zona='r_cleaner',canal=radio['options']['o'][1])


def verificar(cuerpo,datos):
    # El tercer argumento de la misma trampa identifica la salida de la caja.
    radio=command(g.EVAL_COMMAND,[hash24(0x4acbcb)],
                  [option('o',b'\x43',literal(datos['canal']),bytes.fromhex('0a85a50904'))])
    cond=['||',['!',0,PAL],['==','43',hash24(0x346d94).hex()]]
    fase=['&&',['<=',61,PROG],['<',PROG,120]]
    trampa=command(bytes.fromhex('90d43b'),[hash24(id24(datos['zona'])),hash24(0xf6d542)],
                   [option('m',hash24(63)),option('e',block(gate(fase,gate(cond,radio))))])
    need(len(cuerpo('main').find(trampa))==1,'Radio de r_cleaner sin correspondencia en B2')
    b=cuerpo('44d70d')
    [u]=actores(b,hash24(0x98da67))
    need(opciones(b,u)['b']==[bytes.fromhex('086cf2a8')] and
         any(b.ident(q)==g.IF_COMMAND and b.bytes(b.kids[q][0])==formula(['==',PAL,0])
             and b.kids[q][1] in b.by[u][4] for q in b.by[u][4]),'Interruptor de B2 incompatible')
    cb=cuerpo('a8f26c')
    [escribe]=cb.find(formula(['=',PAL,1]))
    [guarda]=cb.find(command(g.EVAL_COMMAND,[hash24(0x5b316e)]))
    need(escribe<guarda and escribe in cb.kids[0] and guarda in cb.kids[0],
         'El interruptor PAL no guarda el corte de corriente')
