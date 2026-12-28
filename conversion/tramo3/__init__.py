"""Traductor de decisiones desde el alto horno a los terminales de la tarjeta."""
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items
from historia import command_at,sustituir
from historia.gcl import Body,formula,PROG as G,proc,gate,g,need,block,option,literal,edit_main
from reglas.reglas import _table
from radio_pal import parsed_stage

P={'var':'1100000a'}
D={'var':'16000008'}
DR='160005c4'
CNT='110005c0'
PSX=None

def origen(cd):
    data=Path(cd).read_bytes()
    out={}
    for reg in p.stage_index(data):
        z=reg[0]
        if z not in ('s14e','s16d'):continue
        [raw]=[b for k,e,b in p.iter_stage(data,*reg) if k=='ea54' and e==b'g']
        sc=p.Reader(raw).script()
        def pasos(key,cmd):
            for a,h in items(sc[key]):
                if a['cmd']==cmd:yield a,[(p.decode_expr(t),ok) for t,ok in h]
        def exige(key,var,value):
            need(any(p.decode_expr(a['args'][0]['hex'])==['=',var,value] for a,h in pasos(key,'eval')),'Escritura distinta en '+key)
        if z=='s14e':
            [(_,ruta)]=[(a,h) for a,h in pasos('main','proc') if a['proc']=='6f55']
            need(ruta[-1]==(['==',D,11929],True),'Entrada de montacargas desconocida')
            [(delay,guard)]=[(a,h) for a,h in pasos('6f55','delay') if a['options'].get('p')==[{'proc':'c2c4'}]]
            [(voz,confirmar)]=list(pasos('c2c4','radio'))
            need(guard==confirmar==[(['<',P,208],True)] and delay['options']['t']==[850] and
                 voz['options']=={'c':[14180,0x51887,5],'p':[{'proc':'2af0'}]},'Cambio de ruta PSX al bajar')
            exige('c2c4',P,208)
            exige('2af0',P,209)
            out['viaje']=dict(pc=delay['at'],limite=guard[0][0][2],espera=delay['options']['t'][0],
                direccion=ruta[-1][0][2],frecuencia=voz['options']['c'][0],llamada=hex(voz['options']['c'][1]))
            contador={'var':'110003f4'}
            [(voz,h)]=list(pasos('958d','radio'))
            need(h==[(['>=',contador,3],True)] and voz['options']['c']==[14085,0xa8ee1,0],'Contador de llamadas distinto')
            exige('958d',contador,['+',contador,1])
            exige('958d',contador,0)
            out['contador']=dict(pc=voz['at'],umbral=h[0][0][2],origen=hex(voz['options']['c'][1]))
            [(ida,hi),(aviso,ha),(vuelta,hv)]=[(a,h) for a,h in pasos('61d8','radio') if 0x105beda in sum(a['options'].values(),[])]
            # El primer test compilado realmente contiene P P < 206 <.
            # No reemplazarlo por P<206, que sí corresponde al segundo aviso.
            need(hi==[(['&&',['<',['<',P,P],206],['==',D,8592]],True)] and
                 hv==[(['&&',['<',P,209],['==',D,8592]],True)] and ha[0][0][2]==['<',P,206] and
                 all(14112 in a['options'][k] for a,k in [(ida,'o'),(aviso,'c'),(vuelta,'o')]),'Bifurcación de pasarela distinta')
            out['ida']=dict(pc=ida['at'],llamada=hex(aviso['options']['c'][1]),frecuencia=aviso['options']['c'][0],direccion=hi[0][0][2][2],expr=p.fmt(hi[0][0]))
        if z=='s16d':
            [reg]=[a for a,h in pasos('main','radio') if a['options'].get('b')==[14112,0x1705d0b7]]
            need(reg['options']['p']==[{'proc':'63a2'}],'Sin retorno de frecuencia 141.12')
            [(auto,ramas)]=list(pasos('63a2','radio'))
            [(fin,hh)]=[(a,h) for a,h in pasos('63a2','proc') if a['proc']=='5064']
            need(ramas[:2]==hh[:2] and ramas[1]==(['&&',['<=',248,P],['<',P,251]],True)
                 and ramas[2]==({'var':'140301de'},True) and hh[2:]==[({'var':'140301de'},False),
                 (['&&',['==',{'arg':1},2],['==',{'arg':2},14112]],True)]
                 and auto['options']=={'c':[14112,0x5d02a,5],'p':[{'proc':'63a2'}]},'Desvío al terminar la llamada')
            exige('63a2',P,250)
            exige('5064',P,251)
            out['retorno']=dict(pc=fin['at'],registro=reg['at'],condicion=p.fmt(hh[-1][0]),
                 frecuencia=auto['options']['c'][0],llamada=hex(auto['options']['c'][1]))
    need(set(out)=={'viaje','contador','ida','retorno'},'Faltan zonas del CD')
    return out

def preparar(ps1,ps2):
    global PSX
    PSX=origen(ps2)
    need(PSX==origen(ps1),'Los guiones del alto horno difieren de un CD a otro')
    return PSX

def objetivos(disc):
    return {(z,0x06180720) for z in ('area22a','area22b','area22d','area24b')} if disc==2 else set()

def cuerpo(raw,k):
    return Body(command_at(raw,_table(raw)[1],k))

def aplicar(disc,name,tag,raw):
    need(PSX and (name,tag) in objetivos(disc),'Falta origen de las reglas')
    rs=parsed_stage(raw,name)['references']
    rows=[]
    def editar(key,b,u,nueva):
        nonlocal raw
        raw=sustituir(raw,key,[(u,b.bytes(u),nueva)])
    if name=='area22a':
        b=cuerpo(raw,'main')
        [r,s,t]=[r for r in rs if r['frequency']==14112 and r['packed']==0x20942ac]
        need([r['kind'],s['kind'],t['kind']]==['o','c','o'],'Pasarela sin tres avisos')
        ida,vuelta=b.find(bytes.fromhex(r['command_hex']))
        def test(pc):
            [n]=[k for k in b.by[pc][4] if b.ident(k)==g.IF_COMMAND]
            return b.kids[n][0]
        x=test(ida)
        direccion=['==',DR,'06a2fb87']
        need(b.bytes(x)==formula(['<',G,251]) and b.bytes(test(vuelta))==formula(['&&',['<',G,256],direccion]),
             'La dirección de vuelta PAL ha cambiado')
        editar('main',b,x,formula(direccion))
        rows.append(dict(tipo='sentido_pasarela',origen_psx='s14e/61d8',**PSX['ida'],packed=hex(s['packed']),gc=direccion,
                         conserva='espera y límite del segundo aviso, límite de salida'))
    if name in ('area22b','area22d'):
        key='389833'
        q,bounds=_table(raw)
        if len(raw)-q['trailing_offset']<8:raw=edit_main(raw,command_at(raw,bounds,'main'))
        b=cuerpo(raw,key)
        sala=['||',['==','118015b4',33],['==','118015b4',35]]
        limite=['>=',CNT,PSX['contador']['umbral']]
        actual=limite
        for i in [254,293,295]:actual=['&&',actual,['!=',G,i]]
        [x]=b.find(formula(['&&',actual,sala]))
        [r]=[r for r in rs if r['procedure']==key and r['frequency']==14085 and r['packed']==0x103a3af]
        rama=b.bytes(b.by[x][4][-1])
        need(bytes.fromhex(r['command_hex']) in rama and formula(['=',CNT,0]) in rama,'Falta comunicación o reinicio')
        nueva=['&&',limite,sala]
        editar(key,b,x,formula(nueva))
        rows.append(dict(tipo='contador_sin_exclusiones_de_fase',origen_psx='s14e/958d',**PSX['contador'],gc=nueva,frase=hex(r['packed']),llamada=PSX['contador']['origen'],frecuencia=14085,packed=hex(r['packed'])))
    if name=='area22b':
        m=PSX['viaje']
        b=cuerpo(raw,'main')
        [x]=b.find(formula(['==',254,G]))
        [r]=[r for r in rs if r['procedure']=='c59dd9' and r['frequency']==m['frecuencia'] and r['callback']=='9736a2']
        limite=['<',G,m['limite']+47]
        decision=['&&',['==',DR,'06abfb87'],limite]
        sub=cuerpo(raw,'c59dd9')
        need(b.find(proc('c59dd9')) and proc('c59dd9') in b.bytes(b.by[x][4][-1]) and
             literal(m['espera']) in b.bytes(b.by[x][4][-1]) and
             any(bytes.fromhex('160005c406abfb87ab160005c406aefb87abb4') in b.bytes(k) for k in b.by[x][4]) and
             sub.find(formula(limite)) and sub.find(formula(['=',G,255])) and
             cuerpo(raw,'9736a2').find(formula(['=',G,256])),'No se puede confirmar el retorno del montacargas')
        editar('main',b,x,formula(decision))
        rows.append(dict(tipo='bajada_montacargas',origen_psx='s14e/6f55',**m,gc=decision,packed=hex(r['packed']),retorno_gc='9736a2'))
    if name=='area24b':
        key='0572bf'
        b=cuerpo(raw,key)
        otro=cuerpo(raw,'874958')
        [r]=[r for r in rs if r['kind']=='b' and r['frequency']==14112 and r['callback']==key]
        [voz]=[r for r in rs if r['procedure']==key and r['callback']=='874958' and r['frequency']==14112]
        [x]=b.find(formula('14020093'))
        exterior=formula(['&&',['<=',299,G],['<',G,302]])
        [n]=b.find(exterior)
        parent=b.by[x][4][-1]
        need(b.by[n][4][-1] in b.by[x][4] and b.ident(parent)==g.IF_COMMAND and
             otro.find(exterior) and otro.find(proc('f4191e')) and
             cuerpo(raw,'f4191e').find(formula(['=',G,302])),'Retorno PAL incompatible')
        # Sólo al concluir la frecuencia 14112 con el paso anterior ya
        # confirmado. Nunca habilitar la puerta al entrar en G299/300.
        nuevo=gate(['==',G,301],proc('f4191e'))
        from historia.gcl import command
        hijos=b.kids[parent]
        need(len(hijos)==3 and hijos[0]==x,'La rama manual ya tiene alternativa')
        cond=command(g.IF_COMMAND,[b.bytes(x),b.bytes(hijos[1])],[option('e',block(nuevo))])
        editar(key,b,parent,cond)
        rows.append(dict(tipo='retorno_manual_con_paso_anterior_confirmado',origen_psx='s16d/63a2',**PSX['retorno'],
                         gc='G301 con 0093.2 a cero',packed=hex(voz['packed']),retorno_gc='f4191e'))
    return raw,rows
