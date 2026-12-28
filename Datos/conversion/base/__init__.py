"""Escenas de la sala de control, desde la llegada hasta la confirmación de las tres llaves."""
from pathlib import Path
from psx import gcx_psx as p
from historia.gcl import Body,proc,formula,block,option,command,LLAVE,PROG as G,g,need
from historia import sustituir
from reglas.reglas import _table
from radio_pal import parsed_stage
from secuencias import adaptar,pal

P={'var':'1100000a'}
TAG=0x06180720
MODO=['&&',['!=','14040126',1],['==','198015e4',0]]
_fuente=None

def objetivos(disc):
    return {('demo24b',TAG)} if disc==2 else set()

def escritos(comandos):
    return [p.decode_expr(x['args'][0]['hex'])[2] for x in comandos if x['cmd']=='eval' and
            isinstance(x.get('args',[None])[0],dict) and x['args'][0].get('writes')==P['var']]

def entrada(b):
    return p.decode_expr(b['test']['hex'])

def leer(archivo):
    data=Path(archivo).read_bytes()
    [reg]=[x for x in p.stage_index(data) if x[0]=='s16d']
    [d]=[v for k,e,v in p.iter_stage(data,*reg) if k=='ea54' and e==b'g']
    s=p.Reader(d).script()
    [ramas]=[x['branches'] for x in s['main']['commands'] if x['cmd']=='if' and
             sum(a['cmd']=='demo' for r in x['branches'] for a in r['commands'])==5]
    ejec=[]
    for i,rama in enumerate(ramas[1:],1):
        t=entrada(rama)
        # En s16d la primera DEMO tiene un límite superior. Su límite inferior
        # lo fija la rama previa, que realiza la entrada jugable en la sala.
        if i==1:
            antes=entrada(ramas[0])
            need(antes[:2]==t[:2]==['<',P],'Rama de entrada PSX no conocida')
            t=['&&',['<=',antes[2],P],t]
        vals=[x for x in range(400) if p.calc(t,{P['var']:x})]
        need(vals and vals==list(range(t[1][1],t[2][2])),'Intervalo PSX ambiguo')
        cs=rama['commands']
        a=cs[-1]
        tipo=a['cmd']
        x=dict(pc=a['at'],tipo=tipo,test=t,fases=vals)
        if tipo=='demo':
            [nombre]=a['options']['f']
            [x['avance']]=escritos(cs)
            cb=a['options']['p'][0]['proc']
            x.update(nombre=nombre.split('.')[0],retorno=cb)
            if s[cb]['commands'][0]['cmd']!='restart':
                need(any(c['cmd']=='eval' and c['args'][0].get('writes')=='11800082'
                         for c in s[cb]['commands']),'Falta la pérdida de la llave')
                x['quita_llave']=True
        elif tipo=='radio':
            frec,voz,modo=a['options']['c']
            cb=a['options']['p'][0]['proc']
            retorno=s[cb]['commands']
            if retorno[0]['cmd']=='if':
                rama_fin=retorno[0]['branches'][0]
                control=entrada(rama_fin)
                need(control[1][1]==['&&',['==',{'arg':2},frec],['==',{'arg':1},2]],
                     'La continuación no depende de la respuesta PSX esperada')
                need(all(p.calc(control,{P['var']:f,'arg2':frec,'arg1':2}) for f in vals),
                     'El retorno no puede completar esta conversación')
                x['aceptacion_psx']=control
                retorno=rama_fin['commands']
            [x['avance']]=escritos(retorno)
            x.update(frecuencia=frec,voz=hex(voz),modo=modo,retorno=cb)
        elif tipo=='proc':
            need(s[a['proc']]['commands'][0]['cmd']=='restart','No es una recarga PSX')
            [x['avance']]=escritos(cs)
            x['retorno']=a['proc']
        else:raise ValueError('Acción de sala de control no admitida')
        ejec.append(x)
    need([v['tipo'] for v in ejec]==['demo','radio','proc','demo','demo','demo','demo','radio'],
         'Montaje de las terminales PSX distinto')
    for i in (0,6):
        need(ejec[i]['avance']==ejec[i+1]['fases'][0],'La DEMO PSX no llega a la llamada')
    need(ejec[1]['avance']==ejec[2]['avance']==ejec[3]['fases'][0],'Reinicio PSX fuera de fase')
    return ejec

def preparar(ps1,ps2):
    global _fuente
    _fuente=None
    a,b=leer(ps1),leer(ps2)
    need(a==b,'Divergencia entre los dos guiones de s16d')
    _fuente=a
    return a

def selector(b):
    [u]=[j for j in b.by if b.ident(j)==g.IF_COMMAND and
         b.bytes(b.kids[j][0])==formula('19000574') and
         proc('964200') in b.bytes(b.kids[j][1]) and len(b.kids[j])>=8]
    return u

def escrituras(body):
    return [i for i in range(400) if body.find(formula(['=',G,i]))]

def actor(src,nombre):
    clave=(nombre[:3]+'_'+nombre[3:]).encode()+b'\0'
    [k]=[k for k,d in src.items() if clave in d]
    body=Body(src[k])
    retornos=[body.src[a+2:b][::-1].hex() for _,t,a,b,_ in body.by.values() if
              t>>4==5 and body.src[a:a+2]==b'n\x08' and b-a==5]
    need(len(retornos)==2 and len(set(retornos))==1,'Fin de DEMO PAL ambiguo')
    return k,retornos[0]

def nota(v,tipo,cond,**otros):
    return dict(tipo=tipo,origen_psx='s16d/main',pc=v['pc'],condicion_psx=p.fmt(v['test']),
                condicion_gc=cond,retorno_psx=v['retorno'],**otros)

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_fuente is not None,'Faltan lecturas originales de s16d')
    refs=parsed_stage(raw,name)['references']
    _,bounds=_table(raw)
    src={k:raw[i:j] for k,(i,j) in bounds.items()}
    b=Body(src['main'])
    u=selector(b)
    ks=b.kids[u]
    head=[b.bytes(z) for z in ks[:2]]
    cierre=option('e',block())
    opts=[b.bytes(z) for z in ks[2:-2]]
    need(len(opts)==5 and b.bytes(ks[-2])==cierre and
         b.bytes(u)==command(g.IF_COMMAND,head,opts+[cierre]),'Selector de terminales PAL distinto')
    filas=[]
    callbacks={}
    delta=None
    fases=set()
    # La primera rama queda intacta. Lleva la máscara de errores del lector
    # a la escena de rechazo que corresponda aunque coincida la fase normal.
    for j,v in enumerate(x for x in _fuente if x['tipo']=='demo'):
        k,ret=actor(src,v['nombre'])
        a,accion=b.kids[ks[2+j]]
        n=pal(b,a)
        need(n is not None and b.bytes(accion)==block(proc(k)),'Imagen PAL no enlazada al selector')
        if delta is None:delta=n-v['fases'][0]
        need([n]==[q+delta for q in v['fases']],'Fase de DEMO sin equivalencia')
        cond=adaptar(v['test'],delta)
        opts[j]=option('i',formula(cond),b.bytes(accion))
        fases.add(n)
        pre=Body(src[ret])
        pasos=escrituras(pre)
        need(pasos[-1]==v['avance']+delta,'La escena no vuelve a la fase de PSX')
        if v.get('quita_llave'):
            need(pre.find(formula(['=',LLAVE,0])) and b'area24a\0' in src['8516e9']
                 and proc('8516e9') in pre.src,'Pérdida de la llave PAL o vuelta a la base alterada')
        callbacks[v['nombre']]=(ret,pasos)
        filas.append(nota(v,'demo_llave',cond,entrada=k,nombre=v['nombre'],retorno=ret,
                          avance=pasos[-1],pasos=pasos))
    def agregar(cond,accion,vals):
        need(not fases.intersection(vals),'Otra escena ocupa la fase de reentrada')
        fases.update(vals)
        pred=['&&',cond,MODO]
        opts.append(option('i',formula(pred),block(accion)))
        return pred
    for i,v in enumerate(_fuente):
        if v['tipo']!='radio':continue
        antes=_fuente[i-1]
        ret,pasos=callbacks[antes['nombre']]
        [ref]=[r for r in refs if r['kind']=='c' and r['frequency']==v['frecuencia'] and r['activation']==4]
        a=ref['procedure']
        cb=ref['callback']
        inicio=proc('795729')+proc(a)
        need(src[a]==block(bytes.fromhex(ref['command_hex'])) and inicio in src[ret],
             'Preparación de radio de la sala no reconocida')
        valores=[q+delta for q in v['fases']]
        need(valores[0]==pasos[-1],'Desfase al enlazar la DEMO con la radio')
        puente=None
        if len(pasos)>1:
            # La primera escena PAL completa los pasos intermedios en un
            # actor diferido de un tick. Al retomar su entrada se llama al
            # mismo procedimiento, una sola vez, respetando la cámara.
            need(pasos==list(range(pasos[0],pasos[-1]+1)) and option('t',b'\xc2') in src[ret],
                 'Preparación diferida de códec desconocida')
            agregar(['==',G,pasos[0]],proc(ret),[pasos[0]])
            puente=dict(fase=pasos[0],entrada=ret)
        cond=agregar(adaptar(v['test'],delta),inicio,valores)
        salidas=escrituras(Body(src[cb]))
        if 'aceptacion_psx' in v:
            need(salidas==[v['avance']+delta] and proc('af051d') in src[cb] and
                 b'area24b\0' in src['af051d'],'Falta retorno de radio al control de REX')
        else:
            recarga=_fuente[i+1]
            [f]=salidas
            need(f==recarga['fases'][0]+delta,'Fase de recarga incorrecta')
            [continuar]=[k for k,d in src.items() if k!='main' and
                         src[cb]==block(formula(['=',G,f]),proc(k))]
            need(b'demo24b\0' in src[continuar] and
                 formula(['=',G,recarga['avance']+delta]) in src[continuar],
                 'La recarga no conserva los recursos de la siguiente DEMO')
            pred=agregar(adaptar(recarga['test'],delta),proc(continuar),[f])
            filas.append(nota(recarga,'recarga_llave',pred,entrada=continuar,
                              avance=recarga['avance']+delta))
        filas.append(nota(v,'reentrada_radio',cond,entrada=a,retorno=cb,puente=puente,
                          llamada=v['voz'],packed=hex(ref['packed']),frecuencia=v['frecuencia'],
                          fases_gc=valores,avance=v['avance']+delta))
    nuevo=command(g.IF_COMMAND,head,opts+[cierre])
    out=sustituir(raw,'main',[(u,b.bytes(u),nuevo)])
    _,after=_table(out)
    need(all(out[slice(*after[k])]==d for k,d in src.items() if k!='main'),
         'Se ha alterado un actor o continuación de demo24b')
    return out,filas
