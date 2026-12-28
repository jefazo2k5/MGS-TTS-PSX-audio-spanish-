"""Llamadas entre DEMO del armero y el laboratorio. Requiere el selector de vídeos ya compilado."""
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body,proc,formula,block,gate,option,container,PROG as G,g,need,edit_procedure
from historia import sustituir
from reglas.reglas import _table
from radio_pal import parsed_stage
from secuencias import adaptar,pal

P='1100000a'
TAG=0x06180720
SALAS={'demo06b':'s04b','demo12b':'s08b'}
HISTORIA=['&&',['!=','14040126',1],['==','198015e4',0]]
_guiones=None

def objetivos(disc):
    return {(n,TAG) for n in SALAS} if disc==1 else set()

def fases(cmds):
    return [p.decode_expr(x['args'][0]['hex'])[2] for x in cmds if x['cmd']=='eval' and
            x.get('args') and isinstance(x['args'][0],dict) and x['args'][0].get('writes')==P]

def extraer(path):
    data=Path(path).read_bytes()
    out={}
    for row in p.stage_index(data):
        z=row[0]
        if z not in SALAS.values():continue
        [raw]=[r for k,e,r in p.iter_stage(data,*row) if k=='ea54' and e==b'g']
        sc=p.Reader(raw).script()
        llamadas=[]
        for cmd in sc['main']['commands']:
            arms=cmd.get('branches',[])
            for j,arm in enumerate(arms):
                for i,x in enumerate(arm['commands']):
                    if x['cmd']!='radio' or 'c' not in x['options']:continue
                    need(j>0 and 'test' in arm,'Radio PSX sin rama de escena')
                    prev=arms[j-1]['commands']
                    [intro]=[y for y in prev if y['cmd']=='demo']
                    [arranque]=fases(prev)
                    cb=intro['options']['p'][0]['proc']
                    need(sc[cb]['commands'][0]['cmd']=='restart','La DEMO PSX no vuelve al selector')
                    test=p.decode_expr(arm['test']['hex'])
                    vals=[k for k in range(400) if p.calc(test,{P:k})]
                    need(vals and vals==list(range(arranque,max(vals)+1)) and len(vals)<=4,
                         'La DEMO no continúa en el intervalo de radio')
                    volver=x['options']['p'][0]['proc']
                    sig=sc[volver]['commands']
                    antes=fases(arm['commands'][:i])
                    despues=fases(sig[:1])
                    need(bool(antes)!=bool(despues) and (not antes or sig[0]['cmd']=='restart'),
                         'Retorno PSX de códec inesperado')
                    [siguiente]=antes+despues
                    need(siguiente==vals[-1]+1,'La radio no avanza al final de la rama')
                    if antes:
                        need(p.calc(p.decode_expr(arms[j+1]['test']['hex']),{P:siguiente}) and
                             any(t['cmd']=='demo' for t in arms[j+1]['commands']),'Falta la DEMO posterior')
                    frecuencia,voz,modo=x['options']['c']
                    need(modo==1,'La radio no es obligatoria')
                    llamadas.append(dict(pc=x['at'],frecuencia=frecuencia,voz=hex(voz),test=test,
                        fases=vals,antes=bool(antes),siguiente=siguiente,retorno=volver))
        out[z]=llamadas
    need(set(out)==set(SALAS.values()) and len(out['s04b'])==1 and len(out['s08b'])==2,
         'Faltan las llamadas PSX del armero y el laboratorio')
    return out

def preparar(ps1,ps2):
    global _guiones
    _guiones=None
    a,b=extraer(ps1),extraer(ps2)
    need(a==b,'Difieren las llamadas de historia en los dos CD de PSX')
    _guiones=a
    return a

def selector(b):
    cierre=option('e',block())
    [u]=[j for j in b.by if b.ident(j)==g.IF_COMMAND and b.bytes(j).endswith(cierre+b'\0')
         and len(b.kids[j])>=6 and len(b.by[j][4])==4 and b.ident(b.by[j][4][1])==g.EVAL_COMMAND
         and b.src[b.by[b.by[j][4][2]][2]]==ord('s')]
    return u

def escrituras(cuerpo):
    b=Body(cuerpo)
    return [n for n in range(400) if b.find(formula(['=',G,n]))]

def ruta(raw,r):
    _,bounds=_table(raw)
    src={k:raw[i:j] for k,(i,j) in bounds.items()}
    actor=r['procedure']
    need(src[actor]==block(bytes.fromhex(r['command_hex'])) and r['callback'] in src,'La radio no es autónoma')
    # Se reutiliza el bloque que deja preparado el códec tras terminar la DEMO.
    # No se vuelve a ejecutar el cierre de la cámara de una escena ya terminada.
    arranque=proc('795729')+proc(actor)
    [prev]=[k for k,d in src.items() if k!='main' and block(arranque) in d]
    [fase]=escrituras(src[prev])
    ret=r['callback']
    if not escrituras(src[ret]):
        [ret]=[k for k in src if k!='main' and src[ret]==block(proc(k))]
    [destino]=escrituras(src[ret])
    need(fase<destino,'El retorno no hace avanzar la campaña')
    return fase,destino,arranque

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_guiones is not None,'Faltan los guiones PSX del laboratorio')
    z=SALAS[name]
    llamadas=_guiones[z]
    refs=parsed_stage(raw,name)['references']
    need(len(refs)==len(llamadas),'Conjunto distinto de comunicaciones PAL')
    main=Body(raw[slice(*_table(raw)[1]['main'])])
    u=selector(main)
    ks=main.kids[u]
    ramas=[ks[:2]]+[main.kids[k] for k in ks[2:-2]]
    reservadas={pal(main,k):main.bytes(b) for k,b in ramas if pal(main,k) is not None}
    extras=[]
    filas=[]
    usados=set()
    for x in llamadas:
        [r]=[v for v in refs if v['kind']=='c' and v['activation']==4 and v['frequency']==x['frecuencia']]
        fase,destino,arranque=ruta(raw,r)
        delta=fase-x['fases'][0]
        cond=adaptar(x['test'],delta)
        candidatos=[k+delta for k in x['fases']]
        # El selector PAL de la armería carga una DEMO específica en un
        # estado intermedio. Nunca se intercepta una entrada ya asignada.
        for n in candidatos:
            if n in reservadas:cond=['&&',cond,['!=',G,n]]
        activos=[n for n in candidatos if n not in reservadas]
        need(fase in activos and max(activos)<destino and not usados.intersection(activos),
             'Ramas de radio solapadas')
        usados.update(activos)
        pred=['&&',cond,HISTORIA]
        extras.append(option('i',formula(pred),block(arranque)))
        if x['antes']:
            need(destino in reservadas and b'demo12b\0' in raw,'La continuación del laboratorio no es una DEMO')
            # PSX ya avanzó la fase cuando inicia la llamada de s08b.
            # El callback de PAL conserva la recarga y confirma la misma fase.
            actor=r['procedure']
            cmd=bytes.fromhex(r['command_hex'])
            cuerpo=block(gate(pred,formula(['=',G,destino])),cmd)
            check=Body(cuerpo)
            need(len(check.find(cmd))==1,'La llamada perdió su destino PAL')
            raw=edit_procedure(raw,actor,cuerpo)
        filas.append(dict(tipo='reentrada_radio',origen_psx=z+'/main',pc=x['pc'],
                       llamada=x['voz'],frecuencia=x['frecuencia'],condicion_psx=p.fmt(x['test']),
                       fases_psx=x['fases'],fases_gc=activos,condicion_gc=pred,entrada=r['procedure'],
                       retorno_psx=x['retorno'],retorno=r['callback'],packed=hex(r['packed']),
                       avance_psx=x['siguiente'],avance_gc=destino,antes_de_radio=x['antes']))
    cierre=option('e',block())+b'\0'
    _,_,a,e,_=main.by[u]
    nuevo=container(6,main.src[a:e-len(cierre)]+b''.join(extras)+cierre)
    out=sustituir(raw,'main',[(u,main.bytes(u),nuevo)])
    need([v['command_hex'] for v in parsed_stage(out,name)['references']]==
         [v['command_hex'] for v in refs],'La conversión cambió llamadas o sus callbacks')
    return out,filas
