"""Transiciones de la primera emboscada y del duelo en el DVD 1 PAL."""
from historia.gcl import Body, formula, edit_procedure, PROG, command, block, g, option, proc
from Narrativa_S22.darpa_stage_patch import sha,need,hash24
from reglas.reglas import _table
TAG=0x06180720
ARMAS=('218002d8e5c5','218002d8e5d4')
VENTANA=['&&',['==','16000150','06ba214c'],['&&',['>=',PROG,162],['<',PROG,165]]]
NORMAL=['&&',['==','140100c4',0],['&&',['==','14040126',0],['==','198015e4',0]]]
RETIRADA=['&&',VENTANA,NORMAL]
ORIGINAL=['||',['&&',['==',ARMAS[0],-1],['==',ARMAS[1],-1]],['>',PROG,165]]
CIERRE=['&&',['||',['!=',ARMAS[0],-1],['!=',ARMAS[1],-1]],['<=',PROG,165]]
ENTRADA=['==','43','0618dd88']
PRIMERA=['&&',NORMAL,['||',['==',PROG,162],['==',PROG,163]]]
VICTORIA=['&&',NORMAL,['==',PROG,165]]
FIRMAS={
 '8f8802':'df8f76ead158f7564a5762461401d51d551e12844ee5afb4914d34000e130a24',
 '1cfa9f':'adb4d879673b13c2c247f449aa545fef2f98cddee31ab82ca2baff2e03147e1a',
 '808cbc':'cc38ff11c4fe7573c156d95eae3bfaccfc522b4b293f704f66aea49b3f417c84',
 'be125a':'f2152e9384f6f91f87c8f85e9ea2150248e8b7aefc46e0f173fc337db441ee85',
 '195ade':'a322dbbf2892c8f7035e0abbf7d311a07a307a3798a4ff39506f0f97fd0cae11',
 'fe1259':'70f92b3060f6d6f06366516dd11324bef066256d1ee8e59990138159f764d431',
 '1064b6':'b2e1b6047ef2d8a0ed3f639deec9a670e943a2f607c162c3bdbf12d9767d69ff'}
def objetivos(n):return {('area15a',TAG)} if n==1 else set()
def cuerpos(raw):
    return {k:raw[i:j] for k,(i,j) in _table(raw)[1].items()}
def uno(items):
    need(len(items)==1,'Ancla de retorno inesperada')
    return items[0]
def si(t,accion):
    return command(g.IF_COMMAND,[formula(t),block(accion)])

def preparar(*cds):
    return dict(dvd=1,sala='area15a',fase_retirada=[162,163,164],fase_victoria=165)

def aplicar(n,name,tag,raw):
    if (name,tag) not in objetivos(n):return raw,[]
    src=cuerpos(raw)
    need(set(FIRMAS).union({"100399","bca133"})<=set(src),"Faltan procedimientos del pasillo")
    for k,h in FIRMAS.items():
        need(sha(src[k])==h,'Variante de guion no reconocida en '+k)
    need(b'area14a\0' in src['fe1259'],'No se reconoce la salida')
    gate=Body(src['1cfa9f']);lock=Body(src['195ade']);doors=Body(src['bca133'])
    prev=uno(gate.find(formula(ORIGINAL)))
    close=uno(lock.find(formula(CIERRE)))
    # El cargador nativo conserva posición, orientación, destino y fundido.
    paso=uno([u for u in gate.by if gate.by[u][1]>>4==7 and hash24(0xfe1259) in gate.bytes(u)])
    need(gate.by[prev][4][-1] in gate.by[paso][4],'La salida ya no depende de la guarda prevista')
    transition=gate.bytes(paso)
    need(transition.startswith(bytes.fromhex('7d15d2a9cd')) and hash24(0xfe1259) in transition,
         'Transición distinta')
    # Ambos paneles de la puerta de cuevas comparten este único sensor de Snake.
    sensor=uno([u for u in doors.by if doors.ident(u)==bytes.fromhex('90d43b') and
                [doors.bytes(j) for j in doors.kids[u][:2]]==[hash24(0x4ac2cc),hash24(0xf6d542)]])
    ops=[doors.bytes(u) for u in doors.kids[sensor][2:-1]]
    need(len(ops)==2 and ops[0]==option('m',hash24(63)),'Máscara de puerta inesperada')
    body=uno(doors.kids[doors.kids[sensor][-2]])
    seq=doors.kids[body]
    need(len(seq)==3 and doors.bytes(seq[-1])==b'\0','Sensor no canónico')
    for actor,cmd in zip((0x4ac2cc,0x4ac2cd),seq):
        def msg(i):
            return command(bytes.fromhex('c72238'),[hash24(actor),hash24(i),b'\x42'])
        expected=command(g.IF_COMMAND,[formula(ENTRADA),block(msg(1))],[option('e',block(msg(2)))])
        need(doors.bytes(cmd)==expected,'Ha cambiado una hoja de la puerta')
    # En el retorno desde la llamada, adelantar el mismo cambio a la aproximación.
    # Dejar inactivo el segundo disparo en el umbral durante esa misma ventana.
    fuera=['==',RETIRADA,0]
    need(b'area17a\0' in src['be125a'] and b'demo15a\0' in src['808cbc'] and
         formula(['=',PROG,166]) in src['808cbc'] and
         len(Body(src['100399']).find(formula(['=',PROG,165])))==1,'La secuencia de victoria PAL ha cambiado.')
    b=Body(src['8f8802'])
    # El primer grupo de combate se ejecuta en 159..163. Antes de que
    # escriba 163 aún se puede distinguir la salida de la llamada, 162.
    inicio=uno(b.find(formula(['=',PROG,163])))
    padre=b.by[inicio][4][-1]
    need(b.kids[padre][0]==inicio and b.bytes(b.kids[padre][1])==proc('e4e299') and
         b.bytes(b.kids[b.by[padre][4][-1]][0])==formula(['<',PROG,164]),'Rama de Wolf inesperada')
    sensores=[u for u in b.by if b.ident(u)==bytes.fromhex('90d43b') and
              [b.bytes(j) for j in b.kids[u][:2]]==[hash24(0x29badf),hash24(0xf6d542)]]
    need(len(sensores)==2 and b.bytes(sensores[0])==b.bytes(sensores[1]),'Sensores PAL distintos')
    # Conservar la acción original, su fundido y la llamada diferida a 808cbc.
    sensor=b.bytes(sensores[0])
    guard=uno([u for u in b.find(formula(['<',PROG,178])) if sensores[0] in b.by[u][4]])
    need(proc('808cbc') in sensor and option('m',hash24(0x88dd18)) in sensor,'Entrada no reconocida')
    temp=Body(b.change({guard:formula(['==',PROG,165])}))
    variante=temp.bytes(sensores[0])
    need(variante==sensor.replace(formula(['<',PROG,178]),formula(['==',PROG,165])),'Cambio inesperado en la captura')
    extra=si(PRIMERA,variante)
    mod=b.change({inicio:extra+b.bytes(inicio)})
    check=Body(mod)
    need(check.change({uno(check.find(extra)):b''})==b.src,'Cambio no reversible del selector')
    # Evitar una petición de la torre durante la transición de victoria.
    # Conservar los accesos posteriores a la prisión.
    puerta=gate
    salto=uno([u for u in puerta.by if puerta.by[u][1]>>4==7 and hash24(0xbe125a) in puerta.bytes(u)])
    need(any(puerta.ident(k)==bytes.fromhex('90d43b') and
             puerta.bytes(puerta.kids[k][0])==hash24(0x704c1f) for k in puerta.by[salto][4]),
             'La transición de la torre no coincide.')
    antiguo=puerta.bytes(salto)
    nuevo=si(['==',VICTORIA,0],antiguo)

    # Las dos salidas comparten procedimiento. Usar los índices originales
    # de ambos nodos y reconstruir sus contenedores una sola vez.
    reemplazo=formula(['&&',ORIGINAL,fuera])
    carga=gate.change({prev:reemplazo,salto:nuevo})
    vista=Body(carga)
    inversa={uno(vista.find(nuevo)):antiguo,uno(vista.find(reemplazo)):formula(ORIGINAL)}
    need(vista.change(inversa)==gate.src,'No se pudo revertir la edición conjunta de las salidas')
    edits={'1cfa9f':carga,'8f8802':mod,
           '195ade':lock.change({close:formula(['&&',CIERRE,fuera])}),
           'bca133':doors.change({body:block(b"".join(doors.bytes(k) for k in seq[:-1]),
                                 si(['&&',ENTRADA,RETIRADA],transition))})}
    need(doors.bytes(body)==block(*(doors.bytes(k) for k in seq[:-1])),'Longitud de sensor incorrecta')
    out=raw
    for k,v in edits.items():out=edit_procedure(out,k,v)
    check=cuerpos(out)
    need(set(src)==set(check) and {k for k in src if src[k]!=check[k]}==set(edits),'Se alteró otro procedimiento')
    after=Body(check['bca133'])
    need(after.change({uno(after.find(block(*(doors.bytes(k) for k in seq[:-1]),
          si(['&&',ENTRADA,RETIRADA],transition)))):doors.bytes(body)})==src['bca133'],'Falló la reversión del sensor')
    for k,old in [('195ade',CIERRE)]:
        view=Body(check[k])
        need(view.change({uno(view.find(formula(['&&',old,fuera]))):formula(old)})==src[k],
             'Guarda alterada fuera de la ventana')

    need(all(check[k]==v for k,v in edits.items()),'Error al releer los cuatro procedimientos')
    return out,[dict(tipo='retorno_cuevas',fase=[162,163,164]),
                dict(tipo='duelo_directo',fase_entrada=[162,163],fase_victoria=165)]
