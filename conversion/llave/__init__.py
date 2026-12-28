"""Viaje de la llave PAL. Dos direcciones del segundo montacargas y dos cambios térmicos directos."""
from pathlib import Path
import struct,hashlib
from historia import command_at,sustituir
from historia.origen import items
from historia.gcl import Body,formula,translate,PROG,LLAVE,JUGADOR,block,gate,proc as llamada_gc,option,literal
from radio_pal import parsed_stage,REL_SHA
from Narrativa_S22.darpa_stage_patch import need
from reglas.reglas import _table
from psx import gcx_psx as p

TAG=0x06180720
RUTAS=(
    # procedimiento PSX, entrada en plataforma PSX, frecuencia, llamada PSX, retorno PSX,
    # sentido PAL (hash), bloque de radio con su modo, procedimiento de retorno PAL.
    ('6f5c',11936,14180,0x02054f64,'1f0b',0x87fbae,0x050b80c3,'d9945d'),
    ('6f55',11929,14085,0x03055a5b,'e442',0x87fbab,0x0a0b8921,'ed15ba'))
TEMP='190001b4'
CAMBIOS=(('f728c8',10000),('470d79',-10000))
_origen=None
CICLOS={'area22b':('s14e',),'area24a':('s16a','s16b','s16c'),'area24b':('s16d',)}
def objetivos(disc):
    return {(n,TAG) for n in CICLOS} if disc==2 else set()
def comprobar_rel(raw):
    need(hashlib.sha256(raw).hexdigest()==REL_SHA,'REL PAL diferente')
    w=lambda pos:struct.unpack_from('>I',raw,pos)[0]
    need(w(0x2dfd94)==0x3860002a and w(0x2dfd98)==0x4bd2f771,'Falta la lectura del objeto 42')
    need(w(0x2dfdec)==0x4182000c and w(0x2dfdfc)==0x4be1369d,'Despacho de temperatura distinto')
    for key,high,low in [('470d79',0x2dfddc,0x2dfde4),('f728c8',0x2dfdf0,0x2dfdf4)]:
        a,b=w(high),w(low)
        need(a>>16==0x3c60 and b>>16==0x3863 and ((a&65535)<<16 | (b&65535))==int(key,16),'Callback de temperatura distinto')
    return True

def extraer(ruta):
    d=Path(ruta).read_bytes() if isinstance(ruta,(str,Path)) else ruta
    planes={}
    for z,*rest in p.stage_index(d):
        if z not in ('s14e','s16a','s16b','s16c','s16d'):continue
        [raw]=[raw for k,ext,raw in p.iter_stage(d,z,*rest) if k=='ea54' and ext==b'g']
        planes[z]=p.Reader(raw).script()
    need(len(planes)==5,'Faltan zonas PSX de la llave')
    w=planes['s14e']
    rutas={}
    for proc,dest,frec,voz,ret,_,_,_ in RUTAS:
        [caso]=[b for c in w['main']['commands'] for b in c.get('branches',[]) if any(x.get('proc')==proc for x in b['commands'])]
        ruta=caso['test']['hex']
        need(p.decode_expr(ruta)==['==',{'var':'16000008'},dest],'Dirección de plataforma PSX distinta')
        [(x,tests)]=[(x,tests) for x,tests in items(w[proc]) if x['cmd']=='radio' and x['options'].get('c')==[frec,voz,5]]
        need(x['options']['p']==[{'proc':ret}] and tests[-1][1],'Retorno PSX ausente')
        need(len(tests)==1 or len(tests)==2 and not tests[0][1] and p.decode_expr(tests[0][0])==['<',{'var':'1100000a'},208],'Condición PSX previa distinta')
        [espera]=[a for a,t in items(w[proc]) if a['cmd']=='delay' and
                  t==tests and a['options'].get('e',[{}])[0].get('commands')==[x]]
        [ticks]=espera['options']['t']
        need(0<ticks<960,'El reloj excede el viaje más corto')
        [retorno]=w[ret]['commands']
        rutas[proc]=dict(direccion=ruta,regla=tests[-1][0],ticks=ticks,pc_espera=espera['at'],retorno=retorno['args'][0]['hex'],pc=x['at'],llamada=hex(voz))
    cambios={}
    for z,s in planes.items():
        cambios[z]=[]
        for proc,tree in s.items():
            for x,_ in items(tree):
                if z!='s14e' and x['cmd']=='radio':
                    need(x['options'].get('c',[0,0])[1] not in (0x02054f64,0x03055a5b),'Radio de montacargas en otro escenario')
                if x['cmd']=='eval':
                    for expr in x.get('args',[]):
                        if isinstance(expr,dict) and expr.get('writes')=='11800082':
                            need(p.decode_expr(expr['hex'])==['=',{'var':'11800082'},0],'Asignación de temperatura en PSX no prevista')
                            cambios[z].append([proc,x['at']])
    ciclos={}
    for z,guion in planes.items():
        [(evento,reglas)]=[(x,g) for x,g in items(guion['main']) if x.get('proc')=='1c8a']
        [(comparar,cond)]=reglas
        need(cond,'Activación inversa del control de temperatura')
        ciclos[z]=dict(pc=evento['at'],cond=comparar)
    s=planes['s16d']
    control={}
    for tr in (x for x,g in items(s['main']) if x['cmd']=='ntrap' and x['options'].get('m')==[3538]):
        for bloque in tr['options'].get('e',[]):
            for x,guardas in items(bloque):
                if x.get('proc') not in ('021e','0150','3ac8'):continue
                pr=x['proc']
                [(alarma,requerido)]=guardas
                need(requerido and p.decode_expr(alarma)==['!=',{'var':'140601dc'},1],
                     'La entrada al terminal no comprueba el estado de alarma')
                [decision]=s[pr]['commands']
                desc,acepta,fallo=decision['branches']
                guardar,seguir=acepta['commands']
                need(not desc['commands'] and seguir.get('proc')=='7a0f' and
                     guardar['args'][0].get('writes')=='1100000a','Secuencia de lector desconocida')
                control[pr]=dict(pc=decision['at'],disparador=tr['args'][0],alarma=alarma,
                    descartar=desc['test']['hex'],aceptar=acepta['test']['hex'],
                    escritura=guardar['args'][0]['hex'])
    need(len(control)==3,'Terminal PAL PSX incompleto')
    return dict(rutas=rutas,reinicios=cambios,ciclos=ciclos,control=control)

def origen():
    need(_origen is not None,'Falta leer las dos copias PSX de la llave')
    return _origen

def preparar(ps1,ps2):
    global _origen
    _origen=None
    a,b=extraer(ps1),extraer(ps2)
    need(a==b,'Condiciones de la llave diferentes entre los CD de PSX')
    _origen=a
    return a

def condicion_viaje(direccion,regla):
    return formula(['&&',['==','160005c4','06'+direccion.to_bytes(3,'little').hex()],regla])

def plataforma(raw):
    _,partes=_table(raw)
    main=Body(command_at(raw,partes,'main'))
    radios=parsed_stage(raw,'area22b')['references']
    cambios=[];informe=[]
    for proc,dest,frec,voz,ret,direccion,packed,cb in RUTAS:
        datos=origen()['rutas'][proc]
        ps=p.decode_expr(datos['regla']);regla=translate(ps)
        if proc=='6f5c':
            original=['&&',['<=',293,PROG],['<',PROG,294]]
            need(regla==original,'Fase de subida distinta')
        else:
            original=['&&',['&&',['<=',295,PROG],['<=',PROG,296]],['==',LLAVE,2]]
            need(regla==['&&',['&&',['<=',295,PROG],['<',PROG,296]],['==',LLAVE,3]],'Fase de bajada distinta')
        [r]=[x for x in radios if x['packed']==packed and x['procedure']=='main' and x['kind']=='c']
        need(r['frequency']==frec and r['callback']==cb and r['activation']==3,'Destino PAL equivocado')
        retorno=translate(p.decode_expr(datos['retorno']))
        need(command_at(raw,partes,cb)==block(formula(retorno)),'Fase de continuación GC distinta')
        [pos]=main.find(formula(original))
        parent=main.by[pos][-1][-1]
        entrada=main.bytes(parent)
        [radio]=main.find(bytes.fromhex(r['command_hex']))
        [actor]=[k for k in main.by[radio][4] if main.ident(k)==bytes.fromhex('a79265')]
        [espera]=[k for k in main.kids[actor] if main.by[k][1]>>4==5 and main.src[main.by[k][2]]==ord('t')]
        need(entrada[main.by[parent][2]-parent]==ord('i') and parent in main.by[actor][4] and
             main.bytes(espera)==option('t',literal(800)),'Temporizador PAL desconocido')
        # El actor PAL de la plataforma ya emplea 800. Obtener ese valor del
        # delay original permite transferir el reloj sin duplicar la espera.
        reloj=option('t',literal(datos['ticks']))
        if reloj!=main.bytes(espera):cambios.append((espera,main.bytes(espera),reloj))
        need(any(bytes.fromhex('160005c406abfb87ab160005c406aefb87abb4') in main.bytes(k) for k in main.by[pos][-1]),'Falta la bifurcación por plataforma')
        cambios.append((pos,formula(original),condicion_viaje(direccion,regla)))
        informe.append(dict(tipo='sentido_montacargas',origen_psx='s14e/'+proc,entrada_psx=dest,packed=hex(r['packed']),llamada=datos['llamada'],
                            frecuencia=frec,condicion_psx=p.fmt(ps),condicion_gc=regla,pc=datos['pc'],
                            espera_psx=datos['ticks'],espera_gc=datos['ticks'],pc_espera=datos['pc_espera'],
                            direccion_gc=hex(direccion),continua=retorno[-1],retorno_gc=cb))
    return sustituir(raw,'main',cambios),informe

def base(raw):
    registros=[]
    for key,valor in CAMBIOS:
        _,bounds=_table(raw)
        cuerpo=command_at(raw,bounds,key)
        antes=formula(['=',TEMP,valor])
        despues=formula(['=',TEMP,TEMP])
        need(cuerpo==block(antes),'Procedimiento de temperatura inesperado')
        [pc]=Body(cuerpo).find(antes)
        raw=sustituir(raw,key,[(pc,antes,despues)])
        need(command_at(raw,_table(raw)[1],key)==block(despues),'No se conserva la temperatura anterior')
        registros.append(dict(tipo='temperatura_base',procedimiento=key,antes=valor,despues='conservar',objeto=42))
    return raw,registros
def ciclo(raw,name):
    salas=CICLOS[name]
    [test]={origen()['ciclos'][z]['cond'] for z in salas}
    activa=p.decode_expr(test)
    cond=translate(activa)
    need(cond[0]=='&&' and cond[1][0]=='<=' and cond[2][0]=='<','Intervalo de temperatura inesperado')
    q,b=_table(raw)
    main=Body(command_at(raw,b,'main'))
    arranque=llamada_gc('6cb188')
    antes=gate(cond[1],arranque)
    [pc]=main.find(antes)
    need('6cb188' in b and len(main.find(arranque))==1,'Inicio térmico PAL ambiguo')
    despues=gate(cond,arranque)
    r=sustituir(raw,'main',[(pc,antes,despues)])
    return r,dict(tipo='ciclo_llave_pal',origen_psx='/'.join(salas),
                  pc=origen()['ciclos'][salas[0]]['pc'],condicion_psx=p.fmt(activa),condicion_gc=cond)

def terminales(raw):
    q,b=_table(raw)
    key='8f8802'
    body=Body(command_at(raw,b,key))
    jobs=[]
    rows=[]
    for i,(pr,ret) in enumerate((('021e','c40a23'),('0150','b1e99d'),('3ac8','283c3b'))):
        info=origen()['control'][pr]
        fuera,aceptar,escribir=[p.decode_expr(info[k]) for k in ('descartar','aceptar','escritura')]
        need(aceptar[0]=='&&' and aceptar[2]==['!',0,{'var':'140601dc'}],
             'Estado de alarma inesperado')
        # PSX hace return antes de comparar la forma. En particular el primer
        # terminal acepta P238, pero P237 ya se descartó en la rama anterior.
        # El control de alarma y la cámara siguen en el motor PAL.
        elegible=['!',0,translate(fuera)]
        correcto=translate(aceptar[1])
        avance=translate(escribir)
        idx=avance[-1]
        carta=correcto[2][2]
        need(carta==i+1 and correcto[2][:2]==['==',LLAVE] and correcto[1][2]==['<',PROG,idx],
             'Orden de los terminales PSX incompatible con los actores PAL')
        base=formula(['==',JUGADOR,42])
        tipico=formula(['&&',['==',LLAVE,carta],['<',PROG,291] if i==0 else ['>=',PROG,correcto[1][1][1]]])
        [pos]=body.find(tipico)
        [exterior]=[k for k in body.find(base) if body.by[k][4][-1] in body.by[pos][4]]
        [w]=body.find(formula(avance))
        [registro]=[k for k in body.find(formula(['<',PROG,idx])) if body.by[k][4][-1] in body.by[exterior][4]]
        need(body.by[pos][4][-1] in body.by[w][4] and
             body.bytes(body.by[w][4][-1]).find(formula(avance)+llamada_gc(ret))>=0 and
             formula(avance) in command_at(raw,b,ret) and b'demo24b\0' in command_at(raw,b,ret),
             'Continuación PAL fuera de la decisión')
        # Las condiciones se aplican dentro de la trampa, no a las demás
        # entradas del programa ni a la rama de inserción incorrecta.
        jobs.extend([(exterior,base,formula(elegible)),(pos,tipico,formula(correcto))])
        rows.append(dict(tipo='terminal_pal',origen_psx='s16d/'+pr,pc=info['pc'],
             descarte_psx=p.fmt(fuera),aceptacion_psx=p.fmt(aceptar),
             entrada=elegible,aceptacion=correcto,progreso=idx,forma=carta,
             activacion_gc=['<',PROG,idx],bloqueo='PAL',procedimiento=key,continua=ret))
    return sustituir(raw,key,jobs),rows

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    origen()
    fn={'area22b':plataforma,'area24a':base,'area24b':terminales}[name]
    out,filas=fn(raw)
    out,fila=ciclo(out,name)
    need([v['command_hex'] for v in parsed_stage(raw,name)['references']]==
         [v['command_hex'] for v in parsed_stage(out,name)['references']],
         'Cambios inesperados en las comunicaciones de la llave')
    return out,filas+[fila]
