"""Traducción de órdenes de radio. Se conservan las direcciones externas y los textos de los DVD."""
import struct
from historia.gcl import g,sf,need,Body,proc,formula,PROG
from . import _sha,_voz,_wav,_mezclador
from .bifurcaciones import ramas_gc,ramas_psx

def intervalo(buf,packed):
    base=(packed&0xffffff)*16
    need(buf[base:base+4]==sf.STAMP,'Falta la cabecera de la llamada')
    fin=buf.find(sf.STAMP,base+4)
    while fin!=-1 and fin%16:fin=buf.find(sf.STAMP,fin+4)
    return base,fin if fin!=-1 else len(buf)

def abrir(d):
    q=sf.parse_gcx_payload(d)
    need(not any(d[q['trailing_offset']:]),'Pie desconocido en CODEC')
    c=q['code_offset']
    starts=sorted({r['offset'] for r in q['procedure_table']})
    need(starts and not starts[0],'Hueco inicial en CODEC')
    end=dict(zip(starts,starts[1:]+[q['code_bytes']]))
    funcs={r['hash']:d[c+r['offset']:c+end[r['offset']]] for r in q['procedure_table']}
    need(len(funcs)==len(q['procedure_table']),'Identificador de guion ambiguo')
    funcs['main']=d[q['main_offset']:q['trailing_offset']]
    return q,funcs

def compilar(d,cambios):
    # En CODEC las llamadas pueden compartir cuerpo entre idiomas.
    # Desplazar una sola vez cada cuerpo y verificar todas las referencias.
    q,original=abrir(d)
    need(set(cambios)<=set(original),'No existe la función del códec')
    c=q['code_offset']
    dst=bytearray(d[:c])
    # Al cambiar solo el castellano, separar la entrada de las otras
    # traducciones que apuntaban al mismo cuerpo. Conservar los alias idénticos.
    claves=[];direcciones={}
    for r in q['procedure_table']:
        k=r['hash']
        claves.append((r['offset'],cambios.get(k,original[k])))
    for clave in sorted(dict.fromkeys(claves),key=lambda par:par[0]):
        direcciones[clave]=len(dst)-c
        dst.extend(clave[1])
    for i,clave in enumerate(claves):
        struct.pack_into('>I',dst,8+8*i,direcciones[clave])
    struct.pack_into('<I',dst,c-4,len(dst)-c)
    main=cambios.get('main',original['main'])
    dst+=struct.pack('<I',len(main))+main
    need(len(dst)<=len(d),'El guion no cabe en el bloque CODEC')
    dst=bytes(dst)+bytes(len(d)-len(dst))
    q2,rec=abrir(dst)
    need(rec=={**original,**cambios} and d[q['strings_offset']:c-4]==dst[q2['strings_offset']:c-4],
         'Se ha desviado un procedimiento o un texto')
    for k in cambios:
        need(not Body(rec[k]).opaque,'Sección ilegible en el nuevo programa de radio')
    return dst

def uno(xs):
    xs=list(xs)
    need(len(xs)==1,'Anclaje de radio ausente o repetido')
    return xs[0]

def escalera(b):
    pos=uno(b.find(proc('c5364d')))
    parent=b.by[pos][4][-1];i=b.kids[parent].index(pos)
    need(i>0 and b.bytes(b.kids[parent][i-1])==proc('d5683a') and
         b.bytes(b.kids[parent][i+1])==formula(['=','14020068',1]),'Orden distinto en la escalera')
    return b.change({pos:b''})

def apagados(b):
    u=uno(i for i in b.by if b.ident(i)==g.IF_COMMAND)
    test,gas,no,fin=b.kids[u]
    need(b.bytes(test)==formula(['>=','11800142',1]) and b.bytes(b.kids[gas][0])==proc('29433b') and
         b.bytes(b.kids[b.kids[no][0]][0])==proc('b1b6e6'),'Aviso de sensores inesperado')
    return b.change({u:proc('b1b6e6')})

def sensores(b):
    # La condición del cigarrillo y el aviso final de consulta de equipo sí existen en PSX.
    outer,interior=[i for i in b.by if b.ident(i)==g.IF_COMMAND]
    cond,fuma,extra,otro,fin=b.kids[outer]
    need(b.bytes(cond)==formula(['&&',['&&',['==','1180012e',17],['!',0,'14010038']],['<',PROG,268]]),
         'La rama de cigarrillos ha cambiado')
    need(b.bytes(b.kids[fuma][0])==proc('3a5566') and b.bytes(b.kids[fuma][1])==formula(['=','14010038',1]),
         'Falta la marca de cigarrillos')
    need(b.bytes(b.kids[b.kids[extra][-1]][0])==proc('29433b'),'Rama extra distinta')
    normal=uno(b.kids[otro])
    aviso,sub,ultima,fin=b.kids[normal]
    need(b.bytes(aviso)==proc('266720') and sub==interior and b.bytes(ultima)==proc('4a2e5a'),
         'Flujo de sensores desconocido')
    return b.change({extra:b'',interior:b''})

def gas(b):
    paso=uno(b.find(proc('286797')))
    need(b.kids[0][:2]==[uno(b.find(proc('29433b'))),paso],'Orden de máscara diferente')
    return b.change({paso:b''})

def preparar(codec,psx,gc,radios,vox,user,src,decoder):
    matriz=_mezclador(src)
    fuente={(r['frecuencia'],r['call']) for r in psx}
    destino={(r['frecuencia'],r['packed']) for r in gc}
    anterior=_sha(codec);informe=[]
    def origen(pc):
        need((14085,pc) in fuente,'No se ha encontrado la orden de radio de PSX')
        return ramas_psx(radios,pc,14085)
    def pal(pk):
        need((14085,pk) in destino,'No se ha encontrado el destino de GameCube')
        return ramas_gc(codec,pk,14085)
    def contrastar(voz,objetivo):
        cd,s=next(iter(voz[1].items()))
        dvd,ms,archivo=matriz[objetivo[0]]
        need(_voz(vox[cd],s,decoder)==_wav(user/'psx_audio'/f'CD{dvd}'/archivo,ms),
             'El diálogo de salida no coincide con los sectores de PSX')
    def emitir(pk,origen_psx,motivo,cambios):
        nonlocal codec
        i,j=intervalo(codec,pk)
        raw=codec[i:j];d=compilar(raw,cambios)
        need(raw!=d and len(raw)==len(d),'Conversión nula o desbordamiento de CODEC')
        codec=codec[:i]+d+codec[j:]
        informe.append(dict(packed=pk,psx=origen_psx,cambio=motivo,inicio=i,fin=j,antes=_sha(raw),despues=_sha(d)))
    for pc,pk,modificar,motivo,previas in [
      (0x103d38,0x0103af29,escalera,'Escalera. Una sola instrucción de Campbell.',2),
      (0x1036f3,0x010337a4,apagados,'Sensores desactivados. Retirar la advertencia de gas ajena.',2),
      (0x103de0,0x0402a222,sensores,'Láser. Comprobar cigarrillo, memoria de aviso y progreso.',7)]:
        sec=origen(pc);antes=pal(pk)
        need(len(antes)==previas,'Secuencia PAL distinta')
        if pc==0x103de0:
            fumador=['&&',['&&',['==',{'var':'1180001e'},0],['!',0,{'var':'140701e9'}]],['<',{'var':'1100000a'},219]]
            need([x[2] for x in sec]==[[(fumador,True)],[(fumador,False)],[(fumador,False),(['<=',{'var':'11000010'},0],True)]],
                 'La condición PSX de sensores difiere')
        else:
            need(len(sec)==1 and not sec[0][2],'La llamada no es incondicional en PSX')
            if pc==0x103d38:
                for v in antes:
                    need(not v[2],'Las dos voces ya son excluyentes')
                    contrastar(sec[0],v)
        i,j=intervalo(codec,pk);q,t=abrir(codec[i:j])
        emitir(pk,[pc],motivo,{'main':modificar(Body(t['main']))})
        nuevos=pal(pk)
        for v,w in zip(sec,nuevos,strict=True):contrastar(v,w)
        if pc==0x103de0:
            need([r[2] for r in nuevos]==[antes[0][2],[(antes[0][2][0][0],False)],[(antes[0][2][0][0],False),(formula(['<=','11000008',0]).hex(),True)]],
                 'Las ramas de sensores no conservan el orden')
        else:need(not nuevos[0][2],'Permanecen condiciones añadidas al aviso')
    # La intervención sobre la máscara en 140.15 no forma parte del aviso de Campbell.
    # La porción común de RADIO repite exactamente los sectores, la voz y las condiciones.
    ejemplo=origen(0x102837)[:3]
    cond=['&&',{'var':'1407039e'},['==',{'var':'1680000c'},18267]]
    need(ejemplo[0][2]==[(cond,True)] and len(ejemplo)==3,'Cambió la regla de gas de PSX')
    def firma(sec):return [(x[1],x[2]) for x in sec]
    llamadas=[]
    for f,pc in sorted(fuente):
        if f!=14085 or int.from_bytes(radios[1][pc:pc+2],'big')!=f:continue
        ramas=origen(pc)
        if any(firma(ramas[n:n+3])==firma(ejemplo) for n in range(len(ramas)-2)):llamadas.append(pc)
    need(0x102837 in llamadas and 0xc4cd0 in llamadas,'No se ha detectado el patrón común de gas')
    copia=None;editados=0
    for f,pk in sorted(destino):
        if f!=14085:continue
        i,j=intervalo(codec,pk);raw=codec[i:j]
        if proc('29433b')+proc('286797') not in raw:continue
        q,t=abrir(raw)
        need('00b0b2ba' in t,'Falta el procedimiento compartido de gas')
        antes=pal(pk)
        u=uno(k for k,a in enumerate(antes) if a[1]=='286797')
        need(u>0 and [x[0] for x in antes[u-1:u+3]]==[0x4754,0x477a,0x47f2,0x4786],'Estructura de gas distinta')
        for s,w in zip(ejemplo,[antes[u-1],antes[u+1],antes[u+2]],strict=True):contrastar(s,w)
        aux=t['00b0b2ba']
        if copia is None:copia=aux
        need(copia==aux,'Variación en la función compartida de gas')
        cambio={'00b0b2ba':gas(Body(aux))}
        if pk==0x0500aaf3:
            # Una asignación PAL sustituía a la comparación de sala que hace PSX.
            m=Body(t['main']);test=uno(m.find(formula(['&&','198015c8',['=','118015b4',12]])))
            cambio['main']=m.change({test:formula(['&&','198015c8',['==','118015b4',12]])})
        emitir(pk,llamadas,'Gas. Aplicar la secuencia PSX de Campbell y conservar las otras frecuencias.',cambio)
        nuevos=pal(pk)
        need([a[:2] for a in nuevos]==[a[:2] for a in antes[:u]+antes[u+1:]],'Desvío de las otras voces')
        editados+=1
    need(editados==12,'Número de guiones de gas inesperado')
    # El director conserva el contador de reintentos y el punto en que se
    # aconsejó cambiar el puerto. 50e88e guarda ambas palabras al perder.
    from . import mantis
    from historia.gcl import block,command,option
    cseg=origen(0xa6ee1)
    need(len(cseg)==8,'Otro número de pistas de Mantis')
    def traducir(t):
        variables={'11000246':'110005c2','11000218':'110005b8','1400021a':'1406001d','1401021a':'1401002a',
                   '12000244':'12000021'}
        if isinstance(t,int): return t
        if isinstance(t,dict):return variables[t['var']]
        return [t[0],traducir(t[1]),traducir(t[2])]
    from psx import gcx_psx as p
    def escrituras(r,pc):
        # Leer cada instrucción FF40, fuera de las voces. El bloque está acotado
        # por los mismos límites que ramas_psx y se compara en los dos discos.
        raw=r[pc+8:pc+9+int.from_bytes(r[pc+9:pc+11],'big')]
        import re
        ret=[]
        for m in re.finditer(rb'\xff\x40\x00(.)\x30(.)',raw,re.S):
            n=m[1][0];size=m[2][0]
            need(size+3==n,'Longitud de escritura radio PSX')
            ret.append(p.decode_expr(raw[m.start()+4:m.start()+2+n].hex()))
        return ret
    asignaciones=escrituras(radios[1],0xa6ee1)
    need(asignaciones==escrituras(radios[2],0xa6ee1) and len(asignaciones)==5,'Cambió el controlador de Mantis')
    x,y,z=map(traducir,asignaciones[-3:])
    need([x,y,z]==[['=','110005c2','110005b8'],['=','1406001d',1],['=','1401002a',1]],'Variables de pistas desconocidas')
    pista=traducir(cseg[4][2][-1][0])
    estatuas=traducir(cseg[5][2][-1][0])
    need(pista==['||',['>=','110005c2','110005b8'],['!',0,'1406001d']] and estatuas==['!',0,'1401002a'],
         'Cambió la regla de los consejos de PSX')
    def si(t,yes,no=b''):
        return command(g.IF_COMMAND,[formula(t),block(yes)],[option('e',block(no))] if no else [])
    consejo=proc('11ffc5')+si(pista[2],formula(x)+formula(y))
    segunda=si(estatuas,proc('37cbba')+proc('0167d5')+formula(z))+proc('b5366d')
    ayuda=block(si(pista,consejo,segunda))
    mantis.probar(ayuda)
    for pc,pk in [(0xa6ee1,0x050352c7),(0x10e4c0,0x06034600),(0xaa00b,0x2f000109)]:
        serie=origen(pc)
        inicio=uno(n for n,v in enumerate(serie) if v[1]==cseg[0][1] and [row[1] for row in serie[n:n+8]]==[row[1] for row in cseg])
        for r,v in zip(serie[inicio:inicio+8],cseg,strict=True):
            need(r[2][-len(v[2]):]==v[2],'Rama de radio con otra condición en Mantis')
        a,b=intervalo(codec,pk)
        _,t=abrir(codec[a:b])
        m=Body(t['00105410'])
        umbral=uno(m.find(formula(traducir(cseg[4][2][-2][0]))))
        opt=m.by[umbral][4][-1]
        test,body=m.kids[opt]
        need(test==umbral and m.bytes(body)[0]>>4==8 and m.bytes(body).count(proc('0167d5'))==1,
             'Falta la rama de las estatuas de Mantis')
        for n in range(3):
            need(len(m.find(formula(traducir(cseg[n+1][2][-1][0]))))==1,'Orden de las pistas iniciales inesperado')
        if pc==0xa6ee1:
            need(formula(traducir(asignaciones[0]))+proc('105410') in t['main'],'Falta inicialización de Mantis')
        antes=pal(pk)
        cambio=m.change({body:ayuda})
        emitir(pk,[pc],'Mantis. Consejos según el último reintento y el cambio de puerto.',{'00105410':cambio})
        ahora=pal(pk)
        start=uno(n for n,r in enumerate(ahora) if r[1]=='9b6567')
        loc=ahora[start:start+9]
        need([r[0] for r in loc]==[0x4b9f,0x4bfd,0x4c21,0x4c41,0x4c74,0x4c8d,0x4c9a,0x4cdb,0x4c50] and
             [v[:2] for v in antes[:start]+antes[start+18:]]==[v[:2] for v in ahora[:start]+ahora[start+9:]],
             'Cambio fuera del consejo de Mantis')
        for n in (0,1,2,3,4,6,7):contrastar(cseg[n],loc[n+int(n>5)])
        pcm,hz,ch=_voz(vox[1],cseg[5][1][1],decoder)
        partes=[]
        for ident,_,guard in loc[5:7]:
            cd,ms,archivo=matriz[ident]
            data,h,c=_wav(user/'psx_audio'/f'CD{cd}'/archivo,ms)
            need((h,c)==(hz,ch) and guard==loc[5][2],'Dos tomas distintas para un consejo')
            partes.append(data)
        need(b''.join(partes)==pcm,'Se pierde parte de la pista de las estatuas')
    # Avisos de ayuda del muelle y el helipuerto. En el retorno PAL hay un sorteo
    # que no existe en RADIO. Conservar el resto de la llamada, incluidas las
    # ramas de sala, el registro de lo ya escuchado y las rutinas de subtítulos.
    from historia.gcl import block,gate
    a=['&&',['<',{'var':'1100000a'},24],{'var':'1407005d'}]
    sala=['||',['==',{'var':'1680000c'},18139],['==',{'var':'1680000c'},18140]]
    primera=['!',0,{'var':'14020212'}]
    def guardas(a,s,f):
        ruta=[(a,False),(s,True)]
        resto=[(a,False),(s,False)]
        return [[(a,True)],ruta+[(f,True)],ruta+[(f,True)],ruta,resto,resto+[(f,True)]]
    for pc,pk in ((0x0bedd9,0x0300bc6b),(0x10da4b,0x0300b813)):
        voces=origen(pc)
        need([v[2] for v in voces]==guardas(a,sala,primera),'Primeros avisos de PSX distintos')
        for cd in (1,2):
            r=radios[cd]
            escrito=bytes.fromhex('ff40000e300b14020212020131143100')
            inicio=pc+8;fin=pc+9+int.from_bytes(r[pc+9:pc+11],'big')
            need(r[inicio:fin].count(escrito)==2 and r[voces[-1][0]:fin].count(escrito)==1,
                 'Cambió la memoria del aviso inicial en PSX')
        b=Body(abrir(codec[slice(*intervalo(codec,pk))])[1]['0054cb0c'])
        root,fin=b.kids[0]
        principal,especial,caso,resto,_=b.kids[root]
        salon,local=b.kids[caso]
        [otro]=b.kids[resto]
        repetida,fin=b.kids[otro]
        condicion,par,sorteo,fin=b.kids[repetida]
        p1,p2,marca,fin=b.kids[par]
        iflocal,salida,fin=b.kids[local]
        f=['!',0,'14010001']
        grabar=formula(['=','14010001',1])
        need(b.ident(root)==b.ident(repetida)==b.ident(iflocal)==g.IF_COMMAND and
             b.bytes(b.kids[iflocal][1])==b.bytes(par) and b.bytes(condicion)==formula(f) and
             b.bytes(p1)==proc('eef1b3') and b.bytes(p2)==proc('63579e') and b.bytes(marca)==grabar and
             b.bytes(salida)==proc('609794') and len(pal(pk))==8,'Rama de ayuda inicial de PAL distinta')
        cambio=block(b.bytes(p1),gate(f,b.bytes(p2)+grabar))
        emitir(pk,[pc],'Aviso inicial. Conservar el primer consejo al repetir y reservar el segundo para la primera consulta.',
               {'0054cb0c':b.change({otro:cambio})})
        nuevos=pal(pk)
        need([v[2] for v in nuevos]==guardas(b.bytes(principal).hex(),b.bytes(salon).hex(),formula(f).hex()),
             'Cambió el orden de los avisos iniciales')
        for x,y in zip(voces,nuevos,strict=True):contrastar(x,y)
        for especial in (True,False):
            for misma_sala in (True,False):
                for inicial in (True,False):
                    for caso,claves in ((voces,[a,sala,primera]),(nuevos,[b.bytes(principal).hex(),b.bytes(salon).hex(),formula(f).hex()])):
                        estados=[especial,misma_sala,inicial]
                        activos=[i for i,v in enumerate(caso) if all(estados[claves.index(t)]==valor for t,valor in v[2])]
                        objetivo=([0] if especial else ([1,2,3] if inicial else [3]) if misma_sala else [4,5] if inicial else [4])
                        need(activos==objetivo,'La nueva consulta no coincide con PSX')
    from . import campbell,mei,otacon,nastasha,miller,miller_extra
    for m,cantidad in ((campbell,14),(otacon,5),(mei,13),(nastasha,20),(miller,1),(miller_extra,2)):
        print('Convirtiendo guiones de radio de',m.__name__.split('.')[-1].capitalize(),flush=True)
        codec,filas=m.aplicar(codec,psx,gc,radios,vox,user,src,decoder)
        need(len(filas)==cantidad,'Faltan programas de radio en '+m.__name__)
        for fila in filas:fila['familia']=m.__name__.split('.')[-1]
        informe.extend(filas)
    return codec,dict(antes=anterior,despues=_sha(codec),cambios=informe)
