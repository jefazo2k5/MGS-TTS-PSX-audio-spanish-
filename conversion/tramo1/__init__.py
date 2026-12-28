"""Traducción del primer tramo de historia. Sólo el ABI de las acciones es de PAL."""
from pathlib import Path
from psx import gcx_psx as p
from historia.origen import items,vars_of
from historia.gcl import Body,proc,formula,block,gate,option,command,container,PROG as G,g,need,edit_main,edit_procedure,literal
from historia import sustituir
from reglas.reglas import _table
from radio_pal import parsed_stage
from secuencias import adaptar
from Narrativa_S22.darpa_stage_patch import hash24

P='1100000a'
TAG=0x06180720
DISC1={'area04a','demo04a','area06a','area06b','area07a','demo07a','area08a','demo08a','area09a','area10a','demo10a','area11a','demo11a'}
DISC1.update(('area02a','demo02a','demo09a','area20a'))
DISC2={'area20a','demo20b'}
HISTORIA=['&&',['!=','14040126',1],['==','198015e4',0]]
_guiones=None
def objetivos(disc):return {(n,TAG) for n in (DISC1 if disc==1 else DISC2)}

def expresa(t,tabla):
    if type(t)==int:return t
    if isinstance(t,dict):return tabla[t['var']]
    return [t[0],expresa(t[1],tabla),expresa(t[2],tabla)]
def eventos(sc,pr='main',cmd=None):
    for x,guards in items(sc[pr]):
        if not cmd or x['cmd']==cmd:
            yield x,[p.decode_expr(h) for h,ok in guards if ok]
def escribe(c,var):
    if c['cmd']=='eval' and c.get('args') and c['args'][0].get('writes')==var:
        return p.decode_expr(c['args'][0]['hex'])[2]
def radio(sc,voz,pr='main'):
    [(x,tests)]=[(x,tests) for x,tests in eventos(sc,pr,'radio')
                 if x['options'].get('c',[None,None])[1]==voz]
    freq,voz,activ=x['options']['c']
    need(activ==5 and tests,'No hay disparador de radio PSX')
    datos=dict(pc=x['at'],frecuencia=freq,voz=hex(voz),tests=tests)
    for d,_ in eventos(sc,pr,'delay'):
        if any(c['at']==x['at'] for e in d['options'].get('e',[]) for c,_ in items(e)):
            datos['t']=d['options']['t'][0]
    return datos
def rama(x):return p.decode_expr(x['test']['hex'])
def leer(path):
    data=Path(path).read_bytes()
    from . import camion
    out={'camion':{}}
    for row in p.stage_index(data):
        z=row[0]
        if z not in ('s01a','s12c','s02a','s02b','s02c','s02d','s02e','s04a','s04b','s04c','s05a','s06a','s07a','s07c','s08a'):continue
        [raw]=[r for k,e,r in p.iter_stage(data,*row) if k=='ea54' and e==b'g']
        sc=p.Reader(raw).script()
        if z in camion.SALAS:out['camion'][z]=camion.extraer(z,sc)
        if z in ('s02d','s02e'):
            [base]=[c for c,_ in eventos(sc,'main','radio') if c['options'].get('b',[None])[0]==14015]
            pr=base['options']['p'][0]['proc']
            [(cmd,tests)]=[(c,t) for c,t in eventos(sc,pr,'eval') if escribe(c,P)!=None]
            freq,voz=base['options']['b']
            if z=='s02d':
                [t]=tests
                agent=t[1][1]
                cond=[t[0],t[1][2],t[2]]
            else:
                agent,cond=tests
                [espera]=[c['args'][0] for c,_ in eventos(sc,pr,'proc') if c['proc']=='c6ab']
                out['espera_meryl']=espera
            need(agent==['==',{'arg':2},freq],'Frecuencia de la llamada de Meryl sin comprobar')
            out[z+'_base']=dict(pc=cmd['at'],test=cond,fin=escribe(cmd,P),frecuencia=freq,voz=hex(voz))
            if z=='s02d':continue
        if z in ('s02a','s02b'):
            flag={'s02a':'1403005d','s02b':'1407005d'}[z]
            [(x,tests)]=[(x,ts) for x,ts in eventos(sc,cmd='delay') if any(flag in vars_of(t) for t in ts)]
            need(x['options'].get('p',[{}])[0].get('proc')=='ad2d' or
                 any(c.get('proc')=='ad2d' for e in x['options'].get('e',[]) for c,_ in items(e)),
                 'La ventilación ya no conduce a la DEMO')
            out[z]=dict(pc=x['at'],tests=tests,t=x['options']['t'][0])
            if z=='s02a':out['conducto']=radio(sc,0x10a39dc)
        elif z in ('s02c','s02e'):
            r=radio(sc,0x104960f)
            r['reintento']=radio(sc,0x104960f,'c6ab')
            [d]=[c for c,_ in eventos(sc,'c6ab','proc') if c.get('proc')=='c6ab']
            need(d['args'][0]>0 and r['t']>0,'Reintento PSX no válido')
            r['espera']=d['args'][0]
            out[z]=r
        elif z=='s04a':
            [x]=[x for x,t in eventos(sc,'f710','if') if not t and P in vars_of(rama(x['branches'][0]))]
            destinos=[]
            for arm in x['branches']:
                destinos.append([y['args'][0] for c,_ in items(arm) if c['cmd']=='proc'
                                 for y,_ in eventos(sc,c['proc'],'load')])
            need(destinos==[['s02a'],['s02e','s02c']],'Destinos de ascensor inesperados')
            out[z]=dict(pc=x['at'],test=rama(x['branches'][0]),destinos=destinos)
            for par in ('d','e'):
                aa,bb='44b'+par,'48b'+par
                [(d,tests)]=[(c,t) for c,t in eventos(sc,cmd='delay') if c['options'].get('p')==[{'proc':aa}]]
                [test]=tests
                [anterior]=[c for c in eventos(sc,cmd='if') if len(c[0]['branches'])==2 and
                            any(v['at']==d['at'] for v,_ in items(c[0]['branches'][0]))]
                need(any(v['cmd']=='delay' and v['options'].get('p')==[{'proc':bb}]
                          for v,_ in items(anterior[0]['branches'][1])) and
                     all(dest in [c['args'][0] for c,_ in eventos(sc,pr,'load')]
                         for pr,dest in ((aa,'s04b'),(bb,'s04c'))),'Acceso alternativo al armero desconocido')
                out[z][aa]=dict(pc=d['at'],test=test)
            need(out[z]['44bd']['test']==out[z]['44be']['test'],'Entradas del armero inconsistentes')
        elif z in ('s04b','s04c'):
            actos=[]
            for arm in [c for c in sc['main']['commands'] if c['cmd']=='if']:
                for rama0 in arm['branches']:
                    demos=[c for c,_ in items(rama0) if c['cmd']=='demo' and
                           c['options'].get('p',[{}])[0].get('proc') in ('e816','48c5')]
                    if not demos:continue
                    test=rama(rama0)
                    [fase]=[f for f in range(400) if p.calc(test,{P:f})]
                    [fin]=[escribe(c,P) for c in rama0['commands'] if escribe(c,P)!=None]
                    need(fin==fase+1,'La escena del armero no continúa en el estado adyacente')
                    actos.append(dict(pc=demos[0]['at'],test=test,fase=fase,fin=fin,
                                      demos=[c['options']['s'][0] for c in demos]))
            need(len(actos)==2,'Escenas de armería incompletas')
            [victoria]=[c for c in sc['97b5']['commands'] if escribe(c,P)==actos[1]['fase']]
            [wait]=[c for c in sc['97b5']['commands'] if c['cmd']=='delay' and c['at']>victoria['at']]
            actos[1].update(t=wait['options']['t'][0],victoria=victoria['at'])
            out[z]=actos
        elif z=='s05a':
            actos=[]
            for demo,tests in eventos(sc,cmd='demo'):
                if not tests or vars_of(tests[-1])!={P}:continue
                t=tests[-1]
                [fase]=[i for i in range(400) if p.calc(t,{P:i})]
                cb=demo['options']['p'][0]['proc']
                cadena=[]
                while cb not in cadena:
                    cadena.append(cb)
                    f=[escribe(x,P) for x in sc[cb]['commands'] if escribe(x,P)!=None]
                    if f:break
                    [cb]=[x['options']['p'][0]['proc'] for x in sc[cb]['commands'] if x['cmd']=='demo']
                need(f==[fase+1],'La DEMO del tanque no avanza')
                actos.append(dict(pc=demo['at'],test=t,fase=fase,fin=f[0],callbacks=cadena))
            need(len(actos)==2,'No están las dos escenas del tanque')
            for (pr,act) in zip(('main','2213'),actos):
                [w]=[x for x,_ in eventos(sc,pr,'eval') if escribe(x,P)==act['fase']]
                [delay]=[x for x,_ in eventos(sc,pr,'delay') if x['at']>w['at'] and
                         (any(y['cmd']=='restart' for a in x['options'].get('e',[]) for y,_ in items(a))
                          or any(y['cmd']=='restart' for cb in x['options'].get('p',[]) for y,_ in eventos(sc,cb['proc'])))]
                act.update(activar=w['at'],t=delay['options']['t'][0],pr=pr)
            out[z]=actos
        elif z=='s06a':out[z]=radio(sc,0x105966)
        elif z in ('s07a','s07c'):
            seq=sc['8eba']['commands']
            [x]=[c for c in seq if c['cmd']=='if' and '110003b2' in vars_of(rama(c['branches'][0]))]
            test=rama(x['branches'][0])
            [fase]=[escribe(c,P) for c in seq[:seq.index(x)] if escribe(c,P)!=None]
            need(test[:2]==['<',['-',{'var':'118000b4'},{'var':'110003b2'}]] and
                 any(escribe(c,'140403af')==1 for c,_ in items(x['branches'][0])) and
                 seq.index(x)<next(i for i,c in enumerate(seq) if c['cmd']=='delay'),
                 'No se mide la carrera antes de la transición')
            [(proc0,tests)]=[(c,t) for c,t in eventos(sc,cmd='proc') if c['proc']=='7656']
            [entry]=tests
            [avance,ultimo]=[escribe(c,P) for c in sc['7657']['commands'] if escribe(c,P)!=None]
            need(p.calc(entry,{P:fase}) and p.calc(entry,{P:ultimo}) and avance>fase,'Fases de Meryl incompletas')
            out[z]=dict(pc=x['at'],test=test,fase=fase,entry=entry,continuacion=avance,reinicio=proc0['at'])
        elif z=='s08a':
            r=radio(sc,0x1ac225)
            [intro]=[x for x,t in eventos(sc,cmd='demo') if x['options'].get('p')==[{'proc':'1e04'}]]
            need(sc['1e04']['commands'][0]['cmd']=='restart' and any(escribe(c,'1404013e')==1 and c['at']<intro['at'] for c,_ in eventos(sc)),'Falta cierre de la DEMO del pasillo')
            from . import electricidad
            out[z]=dict(r,intro=intro['at'],corriente=electricidad.leer(sc))
    for a,b in (('s02c','s02e'),('s07a','s07c')):
        def sinpc(d):return {k:sinpc(v) if type(v)==dict else v for k,v in d.items() if k not in ('pc','reinicio')}
        need(sinpc(out[a])==sinpc(out[b]),'Las variantes PSX discrepan en '+a)
    need(out['s04b']==out['s04c'] and sinpc(out['s02d_base'])==sinpc(out['s02e_base']),
         'Las variantes de armería y hangar no coinciden')
    need(len(out)==17 and set(out['camion'])==set(camion.SALAS),'Guiones PSX incompletos')
    return out

def preparar(ps1,ps2):
    global _guiones
    _guiones=None
    a,b=leer(ps1),leer(ps2)
    # Los dos CD conservan las mismas ramas, pero CD2 no tiene sus DEMO.
    # En los guiones del segundo disco esos números aparecen como -1.
    for z in ('s04b','s04c'):
        for i,j in zip(a[z],b[z]):
            need(all(v>=0 for v in i['demos']) and j['demos']==[-1]*len(i['demos']),
                 'Segmentos de DEMO de Ocelot no identificados')
            j['demos']=i['demos']
    need(a==b,'Difieren las escenas de los dos discos PSX')
    _guiones=a
    return a

def cuerpo(raw,k):
    return Body(raw[slice(*_table(raw)[1][k])])
def unico(b,d):
    matches=b.find(d)
    need(len(matches)==1,'Objetivo GCX ambiguo o ausente '+d.hex()[:64])
    return matches[0]
def cambia(raw,k,b,jobs):
    return sustituir(raw,k,[(u,b.bytes(u),d) for u,d in jobs.items()])
def registro(tipo,z,x,test,cond,**more):
    r=dict(tipo=tipo,origen_psx=z,pc=x['pc'],condicion_psx=p.fmt(test),condicion_gc=cond,**more)
    if 'voz' in x:r.update(llamada=x['voz'],frecuencia=x['frecuencia'])
    return r
def ref(refs,x,packed,k):
    [r]=[y for y in refs if y['kind']=='c' and y['frequency']==x['frecuencia'] and
         y['packed']==packed and y['procedure']==k]
    return bytes.fromhex(r['command_hex'])
def ventana(t):
    # La fase 80 sucede a la escena, y 82 a la comunicación y su callback.
    return expresa(t,{'1404013e':['>=',G,80],'1406013e':['>=',G,82]})
def conductos(raw,n,refs,out):
    x=_guiones['conducto']
    t=x['tests'][-1]
    pred=expresa(t,{'14010081':'14050854','14050081':'14050096'})
    b=cuerpo(raw,'main')
    u=unico(b,ref(refs,x,0x40a07c2,'main'))
    [a,c]=[b.kids[j][0] for j in b.by[u][4] if b.ident(j)==g.IF_COMMAND][-2:]
    need([b.bytes(j) for j in (a,c)]==[formula(j) for j in pred[1:]],'Marcas de radio cambiadas')
    # La llamada opcional de entrada comparte las dos marcas con la forzada.
    # El evento de salida sigue cancelando la oferta en todos los casos.
    raw=cambia(raw,'main',b,{a:formula(pred)})
    out.append(registro('oferta_conducto','s02a/main',x,t,pred,packed=hex(0x40a07c2)))
    if n=='demo04a':return raw
    k='1cfa9f'
    b=cuerpo(raw,k)
    jobs={}
    arma='218002d8e5c4'
    for z,cb in (('s02a','df69ac'),('s02b','bca487')):
        x=_guiones[z]
        if z=='s02a':
            [t]=x['tests']
            cond=expresa(t,{'11800022':arma,'1403005d':'19000258'})
            old=['&&',['&&',['==','19000258',0],['==',arma,-1]],['<',G,38]]
        else:
            fase,marca=x['tests']
            t=['&&',fase,marca]
            cond=['&&',adaptar(fase,5),expresa(marca,{'1407005d':'1900025c'})]
            old=['&&',['==','1900025c',0],['<',G,27]]
        u=unico(b,proc(cb))
        [padre]=[j for j in b.by[u][4] if b.ident(j)==g.IF_COMMAND and b.bytes(b.kids[j][0])==formula(old)]
        jobs[b.kids[padre][0]]=formula(cond)
        wait=2*x['t']
        waits=[j for j in b.find(option('t',literal(70))) if padre in b.by[j][4]]
        need(len(waits)==2 and 0<wait<=90,'Transición de conducto no identificada')
        for j in waits:jobs[j]=option('t',literal(wait))
        out.append(registro('entrada_ventilacion',z+'/main',x,t,cond,cargador=cb,ticks_gc=wait))
    return cambia(raw,k,b,jobs)

def ascensor(raw,out):
    k='af523f'
    b=cuerpo(raw,k)
    x=_guiones['s04a']
    test=x['test']
    guard=adaptar(test,9)
    u=unico(b,formula(['>',G,47]))
    padre=b.by[u][4][-1]
    _,first,alt,_=b.kids[padre]
    [last]=b.kids[alt]
    a,c=b.bytes(first),b.bytes(last)
    need(hash24(0xbe0e72) in a and hash24(0xfe0e71) in c,'Ascensor PAL sin destino')
    out.append(registro('ascensor_armeria','s04a/f710',x,test,guard,destinos=x['destinos']))
    raw=cambia(raw,k,b,{u:formula(guard),first:c,last:a})
    # El cargador anterior al combate va por 1064b6, no por una llamada al
    # hash de puerta. Tras la pelea cambia de mapa y de actores.
    k='1cfa9f'
    b=cuerpo(raw,k)
    x=x['44bd']
    guard=adaptar(x['test'],9)
    u=unico(b,formula(['>',G,46]))
    _,first,alt,_=b.kids[b.by[u][4][-1]]
    [last]=b.kids[alt]
    a,c=b.bytes(first),b.bytes(last)
    rutas=cuerpo(raw,'1064b6')
    need(hash24(0x820e72) in a and hash24(0x800e72) in c and rutas.find(proc('2e922e')) and
         rutas.find(proc('820e72')) and b'area06b\0' in cuerpo(raw,'2e922e').src and
         b'area06c\0' in cuerpo(raw,'820e72').src,'Falta una variante del escenario del armero')
    out.append(registro('acceso_armero','s04a/main',x,x['test'],guard,destinos=['area06b','area06c']))
    return cambia(raw,k,b,{u:formula(guard),first:c,last:a})

def meryl(raw,refs,out):
    x=_guiones['s02c']
    pred=adaptar(x['tests'][0],9)
    k='9f6ea6'
    b=cuerpo(raw,k)
    [j]=b.find(ref(refs,x,0x30b288a,k))
    [u]=[j for j in b.by[j][4] if b.ident(j)==g.IF_COMMAND]
    # Ambas entradas programan el mismo actor. La fase puede cambiar por
    # otra llamada o por el final de la apertura de la puerta.
    need(literal(x['espera']*2) in b.bytes(u) and
         cuerpo(raw,'main').find(option('t',literal(2*x['t']))) and
         cuerpo(raw,'1164d4').find(formula(pred)),'Ventana de Meryl sin retorno')
    nuevo=gate(pred,b.bytes(u))
    raw=cambia(raw,k,b,{u:nuevo})
    out.append(registro('revalidar_radio_puerta','s02c/main',x,x['tests'][0],pred,
                        reintento=x['reintento']['pc'],otra_fuente='s02e/main',packed=hex(0x30b288a)))
    # 6b1aa6 está enlazado exclusivamente al final de la llamada base
    # 14015. Sólo aquí se puede omitir la prueba PSX de arg2.
    k='6b1aa6'
    z=_guiones['s02d_base']
    [r]=[y for y in refs if y['callback']==k]
    need(r['kind']=='b' and r['frequency']==z['frecuencia'] and r['procedure']=='main' and
         r['packed']==0x1209ddf2,'No se puede asociar el callback a una única frecuencia')
    b=cuerpo(raw,k)
    fase=z['fin']+9
    test=adaptar(z['test'],9)
    need(b.find(formula(['==',G,fase])) and literal(_guiones['espera_meryl']*2) in b.src,
         'Falta el temporizador de la llamada de vuelta')
    pre=gate(test,formula(['=',G,fase]))
    out.append(registro('contacto_meryl','s02d/0af7',z,z['test'],test,otra_fuente='s02e/856b',
                        packed=hex(r['packed']),fase_gc=fase))
    return edit_procedure(raw,k,block(pre,b.src[b.by[0][2]:-1]))

def ocelot(raw,out):
    k='8f8802'
    b=cuerpo(raw,k)
    u=unico(b,formula(['<',G,46]))
    j=b.by[u][4][-1]
    _,_,a,z,_=b.by[j]
    ks=b.kids[j]
    need(b.src[b.by[ks[-2]][2]]==ord('e'),'Falta cierre de armería')
    extras=[]
    for x,cb in zip(_guiones['s04b'],('f22d5b','504949')):
        cond=['&&',adaptar(x['test'],9),['&&',HISTORIA,['==','140100c4',0]]]
        loader=cuerpo(raw,cb)
        need(loader.find(formula(['=',G,x['fase']+9])) and b'demo06b\0' in loader.src,
             'Falta el cargador de la escena del armero')
        extras.append(option('i',formula(cond),block(proc(cb))))
        out.append(registro('reentrada_armero','s04b/main',x,x['test'],cond,cargador=cb,
                            estado_gc=x['fase']+9,otra_fuente='s04c/main'))
    nuevo=container(6,b.src[a:ks[-2]]+b''.join(extras)+b.src[ks[-2]:z])
    raw=cambia(raw,k,b,{j:nuevo})
    # PSX ya ha ganado cuando arranca el fundido. Se adelanta la escritura
    # al primer bloque de victoria sin alterar el camino de Boss Survival.
    k='9adf15'
    x=_guiones['s04b'][1]
    b=cuerpo(raw,k)
    v=unico(b,formula(['==','140100c4',0]))
    raiz=b.kids[b.by[v][4][-1]][1]
    bb=Body(b.bytes(raiz))
    fase=formula(['=',G,x['fase']+9])
    cierre=unico(bb,block(fase,proc('504949')))
    waits=bb.find(option('t',literal(70)))
    need(len(waits)==2,'Falta el fundido del armero')
    ed={pos:option('t',literal(2*x['t'])) for pos in waits}
    ed[cierre]=block(proc('504949'))
    accion=bb.change(ed)
    out.append(dict(tipo='victoria_armero',origen_psx='s04b/97b5',pc=x['victoria'],
                    fase_psx=x['fase'],fase_gc=x['fase']+9,ticks_psx=x['t'],ticks_gc=2*x['t']))
    return cambia(raw,k,b,{raiz:block(fase,accion[Body(accion).by[0][2]:-1])})

def tanque(raw,n,out):
    actos=_guiones['s05a']
    if n=='demo08a':
        x=actos[1]
        b=cuerpo(raw,'main')
        u=unico(b,formula(['==',G,76]))
        cond=['||',['==',G,76],['&&',HISTORIA,adaptar(x['test'],9)]]
        need(proc('686bff') in b.bytes(b.by[u][4][-1]) and cuerpo(raw,'686bff').find(proc('acdc9b')) and cuerpo(raw,'acdc9b').find(formula(['=',G,x['fin']+9])),
             'DEMO de victoria no encontrada')
        out.append(registro('continuacion_tanque','s05a/main',x,x['test'],cond,entrada='686bff'))
        return cambia(raw,'main',b,{u:formula(cond)})
    k='8f8802'
    b=cuerpo(raw,k)
    jobs={}
    for x,cb,carga in zip(actos,('14957c','bdf444'),(74,76)):
        test=x['test']
        pred=adaptar(test,9)
        u=unico(b,formula(pred))
        _,v=b.kids[b.by[u][4][-1]]
        need(b.bytes(v)==block() and cuerpo(raw,cb).find(formula(['=',G,carga])) and
             b'demo08a\0' in cuerpo(raw,cb).src,'No se ha podido enlazar la DEMO del tanque')
        jobs[v]=block(gate(HISTORIA,proc(cb)))
        out.append(registro('reanudar_tanque','s05a/main',x,test,pred,entrada=cb,
                            estado_gc=x['fase']+9,cargador_gc=carga,despues_gc=x['fin']+9))
    raw=cambia(raw,k,b,jobs)
    # PSX selecciona la escena al cruzar el límite, antes de perder el
    # control. El actor PAL retiene el fundido y la llamada a su cargador.
    x=actos[0]
    k='f3d259'
    b=cuerpo(raw,k)
    setfase=formula(['=',G,x['fase']+9])
    z=unico(b,block(setfase,proc('14957c')))
    [padre]=[u for u in b.by[z][4] if b.by[u][1]>>4==8 and u!=0]
    antes=b.bytes(padre)
    tmp=Body(antes)
    limpia=tmp.change({unico(tmp,b.bytes(z)):block(proc('14957c'))})
    nuevo=block(setfase,limpia[Body(limpia).by[0][2]:-1])
    raw=cambia(raw,k,b,{padre:nuevo})
    out.append(dict(tipo='activar_tanque_al_entrar',origen_psx='s05a/main',pc=x['activar'],
                    fase_psx=x['fase'],fase_gc=x['fase']+9))
    # La victoria ya fue confirmada por fd3a6d antes de la espera.
    x=actos[1]
    need(cuerpo(raw,'fd3a6d').find(formula(['=',G,x['fase']+9])),'Sin victoria confirmada')
    k='d37415'
    b=cuerpo(raw,k)
    u=unico(b,option('t',literal(70)))
    need(proc('bdf444') in b.bytes(b.by[u][4][-1]),'Falta la salida de victoria')
    out.append(dict(tipo='espera_victoria',origen_psx='s05a/'+x['pr'],pc=x['activar'],
                    ticks_psx=x['t'],ticks_gc=2*x['t']))
    return cambia(raw,k,b,{u:option('t',literal(x['t']*2))})

def nuclear(raw,refs,out):
    b=cuerpo(raw,'main')
    x=_guiones['s06a']
    u=unico(b,ref(refs,x,0x3033ef2,'main'))
    [j]=[j for j in b.find(option('t',literal(1))) if b.by[j][4][-1] in b.by[u][4]]
    visto='1400001c'
    zona='14070019'
    t=x['tests'][0][1][1]
    marca=expresa(t,{'140700f8':visto})
    need(any(j in b.by[u][4] for j in b.by[unico(b,formula(marca))][4] if b.ident(j)==g.IF_COMMAND)
         and all(b.find(formula(['=',zona,val])) for val in (1,0)),'Zona de seguridad no identificada')
    from . import electricidad
    [psx]=x['tests']
    cruce=_guiones['s08a']['corriente']
    need(psx[1][2]==['!',0,{'var':cruce['marca_psx']}],'La trampa no comprueba el estado de B2')
    regla=expresa(psx,{'140700f8':visto,'1405006e':'140706c3',cruce['marca_psx']:electricidad.PAL})
    pred=['&&',['==',zona,1],regla]
    out.append(registro('aviso_almacen_nuclear','s06a/main',x,psx,pred,
        ticks_gc=2*x['t'],packed=hex(0x3033ef2),corriente=dict(cruce,marca_gc=electricidad.PAL,
        retorno_gc='a8f26c'),pruebas_sin_equivalencia=[]))
    return cambia(raw,'main',b,{u:gate(pred,b.bytes(u)),j:option('t',literal(x['t']*2))})

def reentrada(raw,k,cond0,cond,acciones):
    b=cuerpo(raw,k)
    u=unico(b,formula(cond0))
    j=b.by[u][4][-1]
    cierre=option('e',block())+b'\0'
    _,_,a,z,_=b.by[j]
    need(b.ident(j)==g.IF_COMMAND and b.bytes(j).endswith(cierre),'Selector de escena sin cierre')
    insert=option('i',formula(['&&',HISTORIA,cond]),block(acciones))
    nuevo=container(6,b.src[a:z-len(cierre)]+insert+cierre)
    return cambia(raw,k,b,{j:nuevo})

def encuentro(raw,n,out):
    x=_guiones['s07a']
    e=adaptar(x['entry'],13)
    fin=x['continuacion']+13
    inicio=x['fase']+13
    if n=='demo10a':
        # El primer actor ha terminado. El segundo necesita cargar el modelo
        # de uniforme. El cargador de 127 se ejecuta en lugar de invocar el
        # segundo actor con los recursos de la variante de 125.
        cond=['&&',e,['&&',['>',G,inicio],['<',G,fin]]]
        need(cuerpo(raw,'539b43').find(proc('20b0d7')) and
             cuerpo(raw,'20b0d7').find(formula(['=',G,fin])) and
             cuerpo(raw,'539b43').find(formula(['=',G,inicio+1])),'No están los dos actores de Meryl')
        out.append(registro('reentrada_segundo_acto','s07a/main',dict(pc=x['reinicio']),x['entry'],cond,
                        cargador='20b0d7',fase_gc=fin))
        return reentrada(raw,'main',['==',G,inicio],cond,proc('20b0d7'))
    # El reloj nativo distingue las dos cargas de modelo. Se congela al
    # iniciar la transición, como en la prueba anterior al delay de PSX.
    # No se presupone que los ticks de este actor sean segundos de PSX.
    carga='71cbbe'
    k='77b059'
    reloj=formula(['=','19000330','198015d4'])
    fase=formula(['=',G,inicio])
    b=cuerpo(raw,carga)
    c=cuerpo(raw,k)
    need(raw.count(proc(carga))==1 and c.find(proc(carga)) and b.find(formula(['<','19000330',190])) and
         b.src.count(reloj)==1 and fase+reloj in b.src,'Captura de variante no reconocida')
    [u]=b.find(reloj)
    a=b.bytes(0)
    nuevo=block(*(b.bytes(pos) for pos in b.kids[0] if pos!=u and b.by[pos][1]))
    need(nuevo==block(a[b.by[0][2]:-1].replace(reloj,b'',1)),'Cambio de cargador ambiguo')
    raw=edit_procedure(raw,carga,nuevo)
    need(c.src[c.by[0][2]:].startswith(fase),'Inicio de Meryl sin cambio de fase')
    raw=edit_procedure(raw,k,block(fase,reloj,c.src[c.by[0][2]+len(fase):-1]))
    out.append(registro('captura_antes_fundido','s07a/8eba',x,x['test'],['<','19000330',190],
                       umbral_nativo_gc=190,otra_fuente='s07c/8eba'))
    # Al volver al área antes de la primera DEMO no se vuelve a leer el reloj.
    sel='8f8802'
    m=cuerpo(raw,sel)
    pos=unico(m,formula(['<',G,inicio]))
    j=m.by[pos][4][-1]
    _,_,a,z,_=m.by[j]
    ks=m.kids[j]
    need(m.bytes(ks[1])==block() and proc('90ab10') in m.bytes(ks[2]),'Acceso de Meryl inesperado')
    cond=['&&',e,['==',G,inicio]]
    add=option('i',formula(['&&',HISTORIA,cond]),block(proc(carga)))
    nuevo=container(6,m.src[a:ks[2]]+add+m.src[ks[2]:z])
    out.append(registro('reentrada_encuentro','s07a/main',dict(pc=x['reinicio']),x['entry'],cond,
                        cargador=carga))
    return cambia(raw,sel,m,{j:nuevo})

def pasillo(raw,n,refs,out):
    x=_guiones['s08a']
    t=x['tests'][0]
    cond=ventana(t)
    if n=='demo11a':
        need(cuerpo(raw,'4249ad').find(formula(['=',G,80])) and
             proc('795729')+proc('6fd84b') in cuerpo(raw,'4249ad').src and
             b'area11a\0' in cuerpo(raw,'6fd84b').src,'La DEMO no vuelve al pasillo')
        out.append(registro('volver_pasillo','s08a/main',dict(pc=x['intro']),t,cond,cargador='6fd84b'))
        return reentrada(raw,'main',['==',G,79],cond,proc('795729')+proc('6fd84b'))
    from . import electricidad
    electricidad.verificar(lambda k:cuerpo(raw,k),x['corriente'])
    k='267488'
    b=cuerpo(raw,k)
    j=unico(b,formula(['<',G,82]))
    need(proc('0633c5') in b.bytes(b.by[j][4][-1]),'Acceso de la llamada no identificado')
    raw=cambia(raw,k,b,{j:formula(cond)})
    k='0633c5'
    b=cuerpo(raw,k)
    c=ref(refs,x,0x20bd0c7,k)
    need(b.src==block(formula(['=',G,81]),c) and cuerpo(raw,'333d5b').find(formula(['=',G,82])),
         'Falta la devolución de control después de la llamada')
    # Se usa el mismo tipo de temporizador que el pasillo y un identificador
    # separado para no cancelar el desbloqueo de la cámara.
    actor=bytes.fromhex('a79265')
    nombre=hash24(0x71d2ce)
    tiempo=option('t',literal(x['t']*2))
    need(hash24(0xbd685b)+hash24(0x4e1135)+tiempo in cuerpo(raw,'ba2bed').src and
         nombre not in raw,'No se puede aislar la espera de radio')
    delay=command(actor,[hash24(0xbd685b),nombre],[tiempo,option('e',block(c))])
    out.append(registro('radio_tras_pasillo','s08a/main',x,t,cond,ticks_gc=x['t']*2,packed=hex(0x20bd0c7)))
    return cambia(raw,k,b,{unico(b,c):delay})

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_guiones is not None,'No se han leído los guiones PSX del primer tramo')
    refs=parsed_stage(raw,name)['references']
    from . import camion
    if name not in camion.AREAS+camion.DEMOS and len(raw)-_table(raw)[1]['main'][1]<8:
        raw=edit_main(raw,cuerpo(raw,'main').src)
    out=[]
    if name.endswith('04a'):raw=conductos(raw,name,refs,out)
    elif name=='area06a':raw=ascensor(raw,out)
    elif name=='area06b':raw=ocelot(raw,out)
    elif name.endswith('07a'):raw=meryl(raw,refs,out)
    elif name.endswith('08a'):raw=tanque(raw,name,out)
    elif name=='area09a':raw=nuclear(raw,refs,out)
    elif name.endswith('10a'):raw=encuentro(raw,name,out)
    elif name.endswith('11a'):raw=pasillo(raw,name,refs,out)
    if name in camion.AREAS+camion.DEMOS:raw=camion.compilar(raw,name,_guiones['camion'],out)
    need(out and [x['command_hex'] for x in refs]==[x['command_hex'] for x in parsed_stage(raw,name)['references']],
         'Cambió una referencia de radio en '+name)
    return raw,out
