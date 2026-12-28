"""Restauración de los consejos que dependen de la iniciativa del jugador."""
from functools import lru_cache
from historia.gcl import Body,g,need,block,proc,gate,command,option,formula,literal
from . import _sha,_voz,_wav,_mezclador
from .guion import abrir,intervalo,compilar,uno
from .bifurcaciones import ramas_gc,ramas_psx
from . import dialogo,camaras,pausas

# La función nativa usa la variable de retorno inmediata 40 y la guarda
# en una variable temporal para evaluar los intervalos.
def azar(pesos,acciones,var='1100000a'):
    need(len(pesos)==len(acciones)>1 and sum(pesos)<=100 and min(pesos)>0,'Rango de sorteo inválido')
    arg=bytes.fromhex('0624923a')
    extraer=command(bytes.fromhex('c92b08'),[arg,literal(sum(pesos))])
    guardar=formula(['=',var,'40'])
    return extraer+guardar+ramas([['<',var,sum(pesos[:j+1])] for j in range(len(pesos)-1)],acciones)
def ramas(pruebas,acciones):
    need(len(pruebas)+1==len(acciones),'Opciones de radio incompletas')
    opts=[option('i',formula(t),block(a)) for t,a in zip(pruebas[1:],acciones[1:-1],strict=True)]
    return command(g.IF_COMMAND,[formula(pruebas[0]),block(acciones[0])],opts+[option('e',block(acciones[-1]))])
def ocelot(t,origen):
    b=Body(t['000f4a90'])
    root,_=b.kids[0]
    cond,primer,*otros=b.kids[root]
    need(len(otros)==7 and len(origen)==11 and b.bytes(cond)==formula(['==','12000055',0]),'Cambió la consulta de Ocelot')
    temario=[proc(k) for k in ('7d3df6','7d3df7','7d3df8','7d3df9','7d3dfa')]
    pesos=[]
    for j,(_,_,guard) in enumerate(origen[-5:]):
        lim=guard[-1][0]['sorteo']
        need(lim==[j*20,(j+1)*20,100] and guard[-1][1] and
             guard[:-1]==[(['==',{'var':'12000229'},k],False) for k in range(5)],'Sorteo diferente en PSX')
        pesos.append(lim[1]-lim[0])
    extra=otros[4];suerte=otros[5]
    need(b.bytes(b.kids[extra][0])==formula(['==','12000055',5]) and proc('62a0ee') in b.bytes(extra)
         and proc('62a0ee') in b.bytes(suerte) and all(voz in b.bytes(suerte) for voz in temario),
         'La pista exclusiva de GC ha cambiado')
    return b.change({extra:b'',suerte:option('e',block(azar(pesos,temario)))})
def conductos(t):
    b=Body(t['0054cb0c'])
    [raiz,fin]=b.kids[0]
    [otro]=b.kids[b.kids[raiz][3]]
    f=['!',0,'14010001']
    need(proc('eef1b3') in b.bytes(otro) and proc('63579e') in b.bytes(otro),'Consejo de ventilación distinto')
    return b.change({otro:block(proc('eef1b3'),gate(f,proc('63579e')+formula(['=','14010001',1])))})
def temas(t,curso):
    # La misma lista está incluida en la llamada del muelle, las ocho
    # cámaras y la frecuencia manual del primer disco.
    need(len(curso)==60,'El temario de PSX ha cambiado')
    codigos=[(1,0),(2,2),(3,3),(4,11),(5,13),(6,19),(7,21),(8,24),(9,25),(10,26),(11,27)]
    for num,idx in codigos:
        need((['==',{'var':'11000222'},num],True) in curso[idx][2],'Orden de lecciones desconocido')
    sorteos=[]
    for _,_,guard in curso[30:]:
        v=next(x['sorteo'] for x,si in reversed(guard) if si and 'sorteo' in x and x['sorteo'][2]==100
               and x['sorteo'][1]-x['sorteo'][0]<=10)
        if v not in sorteos:sorteos.append(v)
    need(sorteos==[[0,10,100]]+[[10+9*i,19+9*i,100] for i in range(10)],'Sorteo final no reconocido')
    # Once marcas que hasta ahora solo consumía la selección de los
    # tutoriales PAL. Se reutilizan sin tocar los bits de historia.
    marcas=['14%02x00%02x'%(j%8,14+j//8) for j in range(11)]
    for m in marcas:
        need(formula(['=',m,1]) in t['006debe0'] and not any(
             bytes.fromhex(m) in v for k,v in t.items() if k!='006debe0' and (k=='main' or k.startswith('00'))),
             'Marca del tutorial compartida con otra rutina')
    # Las acciones que, según la consulta, solo se dan una vez mantienen
    # marcas independientes del lugar que ocupa esa consulta en la serie.
    lecciones=[proc('cad7a5')+proc('cad7a6'),proc('cad7a7'),proc('05d4c6'),
        proc('7c4c71'),proc('54cb0c'),
        proc('43049e')+gate(['!',0,'14020001'],proc('43049f')+formula(['=','14020001',1])),
        proc('9dce9e')+gate(['!',0,'14060000'],proc('9dce9f')+proc('e29385')+proc('9dcea0')+formula(['=','14060000',1])),
        proc('175b1e'),proc('177aa9'),proc('146ee3'),proc('51203d')+
        gate(['!',0,'14040000'],ramas([['>=','21800368f1de',0]],[proc('1ddeac'),proc('1d808b')])+formula(['=','14040000',1]))]
    for k in ('e79eab','e79eac','e79ead','e79eae','1ddeac','1d808b','9dce9f','43049f','175b1e','177aa9'):
        need('05'+k in t,'Falta una rutina de lección PAL')
    repetir=azar([b-a for a,b,n in sorteos],[lecciones[i-1] for i in (3,7,1,4,5,6,2,8,9,10,11)],'1100000c')
    cuerpo=ramas([['!',0,m] for m in marcas],[x+formula(['=',m,1]) for m,x in zip(marcas,lecciones)]+[repetir])
    b=Body(t['0005d4c6'])
    # Probabilidades originales del recordatorio de combate sin armas.
    s=[v[2][-1][0]['sorteo'] for v in curso[8:11]]
    need(s==[[0,34,100],[34,67,100],[67,100,100]],'Cambio en las pistas de cuerpo a cuerpo')
    segundo=b.kids[0][1]
    sub=b.kids[segundo][-2]
    need(b.bytes(b.kids[segundo][0])==formula(['!',0,'14050000']) and
         proc('e79eae') in b.bytes(segundo) and b.bytes(sub)[2:3]==b'e','Cuerpo a cuerpo diferente')
    dados=azar([y-x for x,y,_ in s],[proc(k) for k in ('e79eab','e79eac','e79ead')])
    return {'006debe0':block(cuerpo),'0054cb0c':conductos(t),'0005d4c6':b.change({sub:option('e',block(dados))})}

def mision(t,origen):
    b=Body(t['0041d05a'])
    args=[x for x in origen if x[2] and x[2][-1]==(['!',0,{'var':'14040212'}],True)]
    need(len(args)==1 and args[0][2][-2]==(['>',{'var':'1180009c'},0],True),
         'La intervención de la cámara no depende de la máscara esperada')
    need(proc('6ed57c') in b.src and b.src.count(proc('37b224'))==2 and
         formula(['>','11800142',0]) in b.src and formula(['=','14070012',1]) in b.src,
         'Otro código de respuesta a la cámara')
    def aviso(bandera,accion):
        return gate(['!',0,bandera],proc(accion)+formula(['=',bandera,1]))
    return block(proc('37b224'),gate(['>','11800142',0],aviso('14070012','08a554')),aviso('14000013','922c76'))

def principal(t,segundo):
    b=Body(t['main']);ed={}
    for k in ('9fea76','63f345','63f346'):
        llamada=uno(b.find(proc(k)))
        padre=b.by[llamada][4][-2]
        need(b.by[padre][1]>>4==5 and b.src[b.by[padre][2]]==ord('i') and
             b.ident(b.by[padre][4][-1])==g.IF_COMMAND,'Consulta extra no aislada')
        ed[padre]=b''
    if segundo:
        # En el rápel, PSX devuelve siempre la misma intervención. PAL
        # escoge también consejos sobre la barra de agarre.
        a,z=b.find(proc('0d006b'))
        [u]=[j for j in b.by[a][4] if b.ident(j)==g.IF_COMMAND and j in b.by[z][4] and
             b.bytes(b.kids[j][0])==formula(['!',0,'14040041'])]
        need(all(proc(k) in b.bytes(u) for k in ['1d1618','f480a1','5d3412']),'Rápel diferente')
        ed[u]=proc('0d006b')
    return b.change(ed)

def francotiradora(t,origen):
    b=Body(t['00593b1f'])
    test=uno(b.find(formula(['!',0,'14060039'])))
    u=b.by[test][4][-1]
    test,primera,otra,resto,fin=b.kids[u]
    a,p,marca,efecto,fin=b.kids[primera]
    need(b.bytes(a)==proc('6e6fd7') and b.bytes(p)==proc('60ff7e') and
         b.bytes(marca)==formula(['=','14060039',1]) and proc('a47e48') in b.bytes(otra) and
         proc('6d3efa') in b.bytes(resto) and origen[20][2][-1]==(['!',0,{'var':'1404021a'}],True)
         and origen[21][2][-1]==(origen[20][2][-1][0],False),'Cambió el consejo del PSG1')
    # Conservar la acción de marcar la frecuencia y el contacto previo.
    nuevo=b.bytes(a)+ramas([['!',0,'14060039']],[b.bytes(p)+b.bytes(marca)+b.bytes(efecto),proc('a47e48')])
    return b.change({u:nuevo})

def corregir_textos(raw,t,cambios,entradas):
    # Ampliación relativa a la cabecera del bloque, sin mover el siguiente.
    textos=[txt for _,_,pags in entradas for _,txt in pags]
    if not textos:return raw
    raw,indice=dialogo.ampliar(raw,textos)
    for k,n,pags in entradas:
        v=t[k]
        if k=='05d58bd1':
            need(v==block(proc('863594')),'El diálogo de la torre dejó de estar vacío')
            v=t['05bfb358']
        cambios[k]=dialogo.parlamento(v,n,pags,indice)
        indice+=len(pags)
    return raw

def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    refs=camaras.vincular(psx,gc,user)
    objetivos={r['packed']:r['call'] for r in refs if r['frecuencia']==14085}
    objetivos.update({0x1600c4d6:0xbf85c,0x2f000109:0xaa00b})
    need(len(objetivos)==10,'No están todas las lecciones')
    mensajes,pistas=dialogo.instalar(codec,radios,vox,user,src,decoder)
    tabla=_mezclador(src)
    fuente={(x['frecuencia'],x['call'])for x in psx}
    destino={(x['frecuencia'],x['packed'])for x in gc}
    @lru_cache(None)
    def huella(cd,s):return _sha(_voz(vox[cd],s,decoder)[0])
    @lru_cache(None)
    def sonido(n):
        cd,ms,f=tabla[n]
        return _sha(_wav(user/'psx_audio'/f'CD{cd}'/f,ms)[0])
    def igual(a,b):
        need(len(a)==len(b) and all(sonido(n)==huella(cd,s) for (_,se,_),(n,_,_) in zip(a,b) for cd,s in se.items()),
             'Una voz de Campbell no corresponde a su orden PSX')
    filas=[]
    todos={**objetivos,0x0402a97a:0x104428,0x130361f7:0x106080,0x0303a6f7:0xa9381,0x24005df9:0xb515d}
    for pk,pc in todos.items():
        need((14085,pc) in fuente and (14085,pk) in destino,'Falta un extremo del aviso de Campbell')
        origen=ramas_psx(radios,pc,14085)
        i,j=intervalo(codec,pk)
        raw=codec[i:j];q,t=abrir(raw)
        cambios={};entradas=[]
        if pk in objetivos:
            start=uno(k for k,(_,s,_) in enumerate(origen) if s.get(1)==38889 and
                      (['==',{'var':'11000222'},1],True) in origen[k][2])
            curso=origen[start:start+60]
            cambios=temas(t,curso)
            if pc!=0xbf85c:cambios['0041d05a']=mision(t,origen)
            if pc==0xaa00b:cambios['main']=principal(t,False)
            for k,n in [('cad7a5',0x6c0),('cad7a6',0x6d0),('cad7a7',0x6e0),('e79eae',0x6f0),('146ee3',0x700)]:
                entradas.append(('05'+k,n,mensajes[n]))
            motivo='Once consejos en orden. Sorteo original al agotarlos.'
            if pc==0xaa00b:
                need(origen[132][1].get(1)==47116 and origen[132][2][-1]==(['==',{'var':'1680000c'},18299],False),
                     'Falta la búsqueda de Meryl')
                entradas.append(('0525fe31',0x710,mensajes[0x710]))
        elif pc==0x104428:
            cambios['000f4a90']=ocelot(t,origen)
            motivo='Ocelot. Cinco consejos y sorteo a partes iguales.'
        elif pc==0x106080:
            nuevo,intervenciones=pausas.parche_bloque(codec,pk,pausas.PROC)
            raw=nuevo[i:j]
            need(len(intervenciones)==3,'Pausas incompletas en la llamada opcional de la celda')
            motivo='Celda. Las consultas opcionales comparten las pausas de las llamadas de historia.'
        else:
            entradas.extend([('056c4aa4',0x5a6a,dialogo.paginas(radios[2],0xa98b8)),
                             ('057496e2',0x5ba9,dialogo.paginas(radios[2],0xa9811))])
            motivo='Base. El aviso de búsqueda de la llave recupera su propia voz.'
            if pc==0xb515d:
                entradas.extend([('054bda9d',0x730,mensajes[0x730]),('05d58bd1',0x720,mensajes[0x720])])
                cambios['main']=principal(t,True)
                cambios['00593b1f']=francotiradora(t,origen)
                b=Body(t['00a313fa'])
                u=uno(b.find(formula(['!',0,'14000044'])))
                need(origen[94][2][-1]==({'var':'1403005c'},True) and origen[105][2][-1]==origen[94][2][-1],
                     'La condición del segundo personaje cambió')
                cambios['00a313fa']=b.change({u:formula('14000044')})
                motivo='Raven, la llave y el diálogo opcional de la torre.'
        raw=corregir_textos(raw,t,cambios,entradas)
        nuevo=compilar(raw,cambios) if cambios else raw
        need(nuevo!=codec[i:j] and len(nuevo)==j-i,'Sin espacio en el códec')
        fila=dict(inicio=i,fin=j,antes=_sha(codec[i:j]),despues=_sha(nuevo),cambio=motivo,psx=[pc],packed=pk)
        codec=codec[:i]+nuevo+codec[j:]
        pal=ramas_gc(codec,pk,14085)
        if pk in objetivos:
            inicio=uno(k for k,x in enumerate(pal) if x[0]==0x6c0 and all(y[0]!=0x6c0 for y in pal[:k]))
            igual(curso,pal[inicio:inicio+60])
            fila['lecciones']=11
            if pc!=0xaa00b:igual(origen,pal)
            if pc==0xaa00b:igual(origen[132:133],[uno(y for y in pal if y[0]==0x710)])
        elif pc==0xb515d:
            for n in (0x720,0x730,0x5a6a,0x5ba9):
                a=[v for v in origen if any(huella(c,s)==sonido(n) for c,s in v[1].items())]
                b=[v for v in pal if v[0]==n]
                need(a and b,'Falta una frase de la base o de la torre')
                igual(a,b)
        else:
            igual(origen,pal)
        fila['voces_psx']=len(origen);fila['voces_pal']=len(pal)
        filas.append(fila)
    filas[0].update(pistas=pistas,camaras=refs)
    return codec,filas
