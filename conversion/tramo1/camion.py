"""Traslados en caja. El destino se resuelve desde los callbacks del actor PSX."""
from . import eventos,escribe,need,p,P,cuerpo,unico,proc,formula,adaptar,cambia,g,hash24
from reglas.reglas import _table
from historia.origen import items
SALAS=('s01a','s06a','s12c')
AREAS=('area02a','area09a','area20a')
DEMOS=('demo02a','demo09a','demo20b')
CAJAS={2:16,3:22,4:23}
EQUIPO='1180012e'
CONTADOR='190006e0'
PROCS=(('655a20',{22:'fe5e5f',23:'fe61cf'}),
       ('655b00',{16:'fe95ef',23:'fe99cf'}),
       ('6561e0',{16:'004df0',22:'004e60'}))
def extraer(z,sc):
    [(actor,alta)]=[(c,t) for c,t in eventos(sc,cmd='chara') if c['args'][:2]==[0xcb3a,0x24de]]
    rutas=[]
    for j,obj in enumerate(actor['options']['e']):
        cb=obj['proc']
        if cb=='2631' or not sc[cb]['commands']:
            need(j==SALAS.index(z),'El camión vuelve al origen')
            continue
        [(setdest,guardas)]=[(c,t) for c,t in eventos(sc,cb,'eval') if escribe(c,'12000075')!=None]
        dest=escribe(setdest,'12000075')
        need(dest==j and any(escribe(c,'1405006e')==1 for c,_ in eventos(sc,cb,'eval')) and
             any(c['cmd']=='restart' for c,_ in eventos(sc,cb)),'Sin cambio de estado de transporte')
        def activo(pruebas):
            return all(bool(p.calc(p.decode_expr(h),{'12000075':dest}))==ok for h,ok in pruebas)
        [siguiente]=[c['proc'] for c,pa in items(sc['4751']) if c['cmd']=='proc' and activo(pa)]
        saltos=[e['proc'] for x,_ in eventos(sc,siguiente,'delay') for e in x['options'].get('p',[])]
        saltos.extend(c['proc'] for c,_ in eventos(sc,siguiente,'proc'))
        [ret]=saltos
        [load]=[c for c,_ in eventos(sc,ret,'load')]
        [asig]=[c for c,_ in eventos(sc,ret,'eval') if escribe(c,'1180001e')!=None]
        caja=escribe(asig,'1180001e')
        need(load['args'][0]==SALAS[dest] and caja==dest+2 and asig['at']<load['at'],
             'Caja y destino del transporte en desacuerdo')
        rutas.append(dict(origen=z,proc=ret,pc=asig['at'],caja=caja,destino=SALAS[dest],guardas=guardas))
    [tiempo]=actor['options']['t']
    need(len(rutas)==2 and 0<tiempo<500,'Camión PSX incompleto')
    return dict(pc=actor['at'],t=tiempo,rutas=rutas,alta=alta)
def ajustar(d,k,b,cambios):
    # La mayoría de las sustituciones del camión sólo cambian un operador
    # o un literal. Así no se completa un pie GCX corto de forma innecesaria.
    if any(len(nuevo)!=len(b.bytes(pos)) for pos,nuevo in cambios.items()):
        return cambia(d,k,b,cambios)
    a,z=_table(d)[1][k]
    dst=bytearray(d)
    for pos,nuevo in cambios.items():
        dst[a+pos:a+pos+len(nuevo)]=nuevo
    need(dst[a:z]==b.change(cambios) and len(dst)==len(d),'Sustitución del camión fuera de límites')
    return bytes(dst)

def compilar(d,name,origen,out):
    idx=AREAS.index(name) if name in AREAS else DEMOS.index(name)
    z=SALAS[idx]
    x=origen[z]
    inicio,procs=PROCS[idx]
    cajas=[]
    estados=[]
    for r in x['rutas']:
        caja=CAJAS[r['caja']]
        id=procs[caja]
        cajas.append(['==',EQUIPO,caja])
        guard=cajas[-1]
        if r['guardas']:
            [test]=r['guardas']
            need(z=='s06a' and r['destino']=='s12c' and test==['>=',{'var':P},198],
                 'Fase de la ruta del camión sin equivalencia')
            guard=['&&',guard,adaptar(test,45)]  # fin de Wolf, 198 -> 243
        estados.append(guard)
        # Ambos cargadores originales sólo comparan la caja equipada. PSX
        # la equipa de nuevo antes de cargar el destino. El callback PAL ya
        # ha seleccionado esa caja y se conservan el mapa y el DVD nativos.
        b=cuerpo(d,id)
        u=unico(b,formula(cajas[-1]))
        area=AREAS[SALAS.index(r['destino'])]
        need(b.by[u][4]==(0,) and b.kids[0][1]==u and b.src.count(area.encode()+b'\0')==2,
             'El destino de la caja PAL es diferente')
        if name in DEMOS:
            vuelta=cuerpo(d,'6ba1cd')
            j=unico(vuelta,proc(id))
            need(any(formula(cajas[-1]) in vuelta.bytes(i) for i in vuelta.by[j][4] if
                     vuelta.ident(i)==g.IF_COMMAND) and cuerpo(d,'6877f3').find(formula(cajas[-1])),
                 'La escena del camión no entrega el control al cargador de esa caja')
            need(cuerpo(d,'main').find(proc('6877f3')),'Escena de camión no invocable')
        else:
            need(hash24(int(id,16)) in cuerpo(d,'b78c9f').src,'Camión sin ruta de carga directa')
        d=ajustar(d,id,b,{u:formula(['=',EQUIPO,caja])})
        out.append(dict(tipo='equipar_caja_en_carga',origen_psx=z+'/'+r['proc'],pc=r['pc'],
                        caja_psx=r['caja'],caja_gc=caja,destino_psx=r['destino'],destino_gc=area,cargador=id))
    if name in DEMOS:return d
    # El bloqueo de la ruta se comprueba antes del contador. Una caja
    # inválida usa la vía de reinicio nativa y nunca llega a bloquear el pad.
    k='2ee609'
    b=cuerpo(d,k)
    u=unico(b,formula(['||',*cajas]))
    v=unico(b,formula(['>',CONTADOR,480]))
    j=unico(b,proc('b78c9f'))
    need(all(b.by[pr][4][-1] in b.by[j][4] for pr in (u,v)) and
         cuerpo(d,'b78c9f').find(proc(inicio)) and cuerpo(d,inicio).find(proc('9ffde0')) and
         cuerpo(d,'9ffde0').find(proc('f6cd01')) and
         DEMOS[idx].encode()+b'\0' in cuerpo(d,'f6cd01').src and
         cuerpo(d,'9ffde0').find(formula(['=','140706c3',1])),
         'El inicio de la escena no depende de la trampa de transporte')
    for bit in range(3):
        need(cuerpo(d,inicio).find(formula(['=','140'+str(4+bit)+'06c3',int(bit==idx)])),
             'Origen del transporte PAL no reconocido')
    # Ambos motores tienen un contador de permanencia. Se traduce el t del
    # actor a la cadencia de GC ya contrastada con los temporizadores de radio.
    pred=['||',*estados]
    cambios={v:formula(['>',CONTADOR,x['t']*2])}
    if pred!=['||',*cajas]:cambios[u]=formula(pred)
    out.append(dict(tipo='espera_camion',origen_psx=z+'/main',pc=x['pc'],ticks_psx=x['t'],
                    ticks_gc=x['t']*2,condicion_gc=pred,conserva_alta_gc=True))
    return ajustar(d,k,b,cambios)
