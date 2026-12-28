"""Recorre IF, ELSE IF y ELSE de los dos formatos sin decidir por el jugador."""
from . import VOZ,INICIO,_sha,_unico
from historia.gcl import g,sf,need,Body
from psx import gcx_psx as p

def arbol_psx(datos,pc,frec):
    def n(i):return int.from_bytes(datos[i:i+2],'big')
    def expr(i,fin):
        need(i+2<fin and datos[i]==48,'Condición PSX no explícita')
        j=i+1+datos[i+1]
        need(i<j<=fin,'Expresión fuera del bloque')
        return p.decode_expr(datos[i:j].hex()),j
    def grupo(pos,end,ruta):
        need(len(ruta)<128 and pos+3<=end and datos[pos]==128,'Grupo RADIO inesperado')
        fin=pos+1+n(pos+1)
        need(pos+3<fin<=end and datos[fin-1]==0,'Fin de grupo RADIO inválido')
        i=pos+3
        while i<fin-1:
            j=i+2+n(i+2)
            need(datos[i]==255 and i+4<=j<fin,'Cabecera de evento inválida')
            k=datos[i+1]
            if k==2:
                need(i+11<j and datos[i+8]==128 and i+9+n(i+9)==j and datos[j-1]==0,'Voz inesperada')
                eventos.append((i,int.from_bytes(datos[i+4:i+8],'big'),_sha(datos[i+8:j]),ruta))
            elif k==64:
                # Una asignación puede contener ff 02 entre el fin del nombre
                # de variable y un literal. Leer su estructura antes de decidir.
                _,b=expr(i+4,j)
                need(b==j,'Asignación con datos adicionales')
            elif k==0x30:
                total=n(i+4);b=i+6;acum=0
                need(total>0,'Selector de radio sin opciones')
                while b<j-1:
                    need(b+3<j and datos[b]==0x31,'Alternativa de radio no reconocida')
                    peso=n(b+1)
                    need(0<peso<=total-acum,'Peso de alternativa fuera de rango')
                    b=grupo(b+3,j-1,ruta+[({'sorteo':[acum,acum+peso,total]},True)])
                    acum+=peso
                need(acum==total and b==j-1 and datos[b]==0,'Pesos inconsistentes')
            elif k==16:
                cond,b=expr(i+4,j)
                b=grupo(b,j-1,ruta+[(cond,True)])
                anterior=ruta+[(cond,False)]
                while b<j-1 and datos[b:b+2]==b'\xff\x12':
                    test,b=expr(b+2,j)
                    b=grupo(b,j-1,anterior+[(test,True)])
                    anterior=anterior+[(test,False)]
                if datos[b:b+2]==b'\xff\x11':b=grupo(b+2,j-1,anterior)
                need(b==j-1 and not datos[b],'Rama de PSX no reconocida')
            else:
                need(k in (1,3,4,5,6,7,8,9,64) and b'\xff\x02' not in datos[i+4:j],
                     'Operación de RADIO no admitida')
            i=j
        need(i==fin-1,'RADIO mal delimitado')
        return fin
    need(n(pc)==frec,'Frecuencia distinta en RADIO')
    eventos=[]
    grupo(pc+8,len(datos),[])
    need(eventos,'No se han hallado voces de PSX')
    return eventos

def ramas_psx(radios,pc,frec):
    ambos=[arbol_psx(radios[c],pc,frec) for c in (1,2)]
    out=[]
    for a,b in zip(*ambos,strict=True):
        need((a[0],a[2:])==(b[0],b[2:]),'Ramas diferentes en los dos CD')
        sect={i:x[1] for i,x in enumerate((a,b),1) if x[1]}
        need(sect,'Sin voz en ambos discos')
        out.append((a[0],sect,a[3]))
    return out

def ramas_gc(codec,packed,frec):
    pos=(packed&0xffffff)*16
    need(codec[pos:pos+4]==sf.STAMP,'Falta CODEC')
    fin=codec.find(sf.STAMP,pos+4)
    while fin!=-1 and fin%16:fin=codec.find(sf.STAMP,fin+4)
    raw=codec[pos:fin if fin!=-1 else len(codec)]
    q=sf.parse_gcx_payload(raw)
    p=sorted(set(r['offset'] for r in q['procedure_table'])|{q['code_bytes']})
    ends=dict(zip(p,p[1:]))
    dirs={}
    for r in q['procedure_table']:
        h=r['hash']
        if h[:2] in ('00','05'):
            need(h[2:] not in dirs,'Procedimiento de CODEC ambiguo')
            dirs[h[2:]]=r['offset']
    main=Body(raw[q['main_offset']:q['trailing_offset']])
    act=_unico((k for k in main.kids[0] if main.ident(k)==INICIO),'Entrada de CODEC')
    args=main.kids[act]
    need(main.bytes(args[2])==b'\1'+frec.to_bytes(2,'little'),'Frecuencia de CODEC distinta')
    raiz=_unico((u for u in args if main.by[u][1]>>4==8),'Guion de CODEC')
    visitas=0
    out=[]
    def grupo(b,pc,ruta,pila):
        nonlocal visitas
        visitas+=1
        need(not b.opaque and len(pila)<24 and len(ruta)<128 and visitas<=8192,'Estructura de CODEC no soportada')
        need(b.by[pc][1]>>4==8,'Rama GC sin bloque')
        for u in b.kids[pc]:
            t=b.by[u][1]>>4
            if t==7:
                dato=b.bytes(u)
                need(len(dato)>=5 and dato[-1]==0 and 0x70<=dato[0]<=0x7c,'Salto de CODEC no reconocido')
                k=dato[1:4][::-1].hex()
                need(k in dirs and k not in pila,'Procedimiento ausente o recursivo')
                a=dirs[k];s=q['code_offset']
                antes=len(out)
                grupo(Body(raw[s+a:s+ends[a]]),0,ruta,pila+[k])
                need(len(dato)==5 or len(out)==antes,'Parámetros externos en una rama con voz')
            elif b.ident(u)==VOZ:
                v=b.bytes(b.kids[u][0])
                need(len(v)==5 and v[0]==10,'Identificador dinámico')
                out.append((int.from_bytes(v[1:],'little'),pila[-1] if pila else 'main',ruta))
            elif b.ident(u)==g.IF_COMMAND:
                test,yes,*rest=b.kids[u]
                need(rest and b.bytes(rest.pop())==b'\0','IF sin terminador')
                cond=b.bytes(test).hex()
                grupo(b,yes,ruta+[(cond,True)],pila)
                anterior=ruta+[(cond,False)]
                for opt in rest:
                    need(b.by[opt][1]>>4==5,'Opción inesperada')
                    letra=b.src[b.by[opt][2]]
                    if letra==ord('i'):
                        test,yes=b.kids[opt];cond=b.bytes(test).hex()
                        grupo(b,yes,anterior+[(cond,True)],pila)
                        anterior=anterior+[(cond,False)]
                    else:
                        need(letra==ord('e') and opt==rest[-1],'Opción no condicional')
                        [no]=b.kids[opt];grupo(b,no,anterior,pila)
            elif b.bytes(u)!=b'\0':
                need(t in (3,6) and not any(u in b.by[v][4] and
                    (b.by[v][1]>>4==7 or b.ident(v)==VOZ) for v in b.by),'Flujo de CODEC no traducido')
    grupo(main,raiz,[],[])
    need(out,'Ninguna voz en este CODEC')
    return out

def validar(entrada,radios,vox,codec,wav,src,decoder):
    """Prueba dos selectores de contacto, el aviso de conductos y la salida de una DEMO."""
    from . import _mezclador,_voz,_wav
    from historia.gcl import formula
    from pathlib import Path
    call,f,pack=entrada['call'],entrada['frecuencia'],entrada['packed']
    a=ramas_psx(radios,call,f)
    b=ramas_gc(codec,pack,f)
    datos=_mezclador(src)
    if call==0x2e95:
        # El callback de la puerta solo adelanta fases 52..57. El mismo
        # número también atiende muchas llamadas opcionales más adelante.
        P={'var':'1100000a'}
        m1=['<',P,52];m2=['&&',['<=',52,P],['<',P,53]];m3=['&&',['<=',56,P],['<',P,64]]
        for x in a[11:]:
            need(x[2][:3]==[(m1,False),(m2,False),(m3,False)],'Otras ramas PSX en la puerta')
        inicial=[(formula(x).hex(),False) for x in (['<','118015de',61],
            ['&&',['<=',61,'118015de'],['<','118015de',62]],['&&',['<=',65,'118015de'],['<','118015de',73]])]
        need(all(z[2][:3]==inicial for z in b[11:]),'Ramas de puerta GC solapadas')
        a=a[:11];b=b[:11]
        need(len(a)==len(b)==11 and all(x[2][:2]==[(m1,False),(m2,True)] for x in a[:9]) and
             all(x[2][:3]==[(m1,False),(m2,False),(m3,True)] for x in a[9:]),'Intervalos de llamada distintos')
    if call==0xa39dc:
        # El saludo se desdobla según el progreso en GC. Ambas ramas reproducen
        # la misma voz y el resto separa primera visita y repetición.
        need(len(b)==7 and len(a)==6 and b[0][0]==b[1][0] and b[0][2][0]==b[1][2][0]
             and b[0][2][1][0]==b[1][2][1][0] and b[0][2][1][1] and not b[1][2][1][1]
             and len(b[0][2])==len(b[1][2])==2,'Saludo PAL no equivalente')
        b=[(b[0][0],b[0][1],b[0][2][:1])]+b[2:]
    need(len(a)==len(b),'Distinto número de voces')
    def traducir(exp):
        if type(exp)==int:return exp
        if exp==['<',{'var':'1100000a'},219] and call==0xa8ee1:return ['<','118015de',268]
        if exp==['==',{'var':'160001ba'},63012] and call==0x5beda:return ['==','16000064','06f1709c']
        if call==0x2e95 and exp in (m1,m2,m3):
            from secuencias import adaptar
            return adaptar(exp,9)
        if type(exp)==dict:
            return {'14000381':'14050095','140601e8':'14060095','140001ff':'1406008f','1100000e':'1100009a','14050081':'14050096','11000010':'11000008',
                    '1405023d':'140700a6'}[exp['var']]
        return [exp[0],traducir(exp[1]),traducir(exp[2])]
    fragmentos=[]
    for (pc,sectores,rps),(ident,proc,rgc) in zip(a,b,strict=True):
        esperado=[]
        for exp,sign in rps:
            if type(exp)==dict and 'sorteo' in exp:
                need(call==0xa39dc and sign and exp['sorteo'] in ([0,50,100],[50,100,100]),
                     'Sorteo diferente en el conducto')
                esperado.append((formula(['<','1100000c',1]).hex(),exp['sorteo'][0]==0))
            else:esperado.append((formula(traducir(exp)).hex(),sign))
        need(esperado==rgc,'El selector PAL utiliza otra condición')
        cd,ms,file=datos[ident]
        ruta=f'CD{cd}/{file}'
        real=cd if cd in sectores else next(iter(sectores))
        pcm,hz,ch=_voz(vox[real],sectores[real],decoder)
        need((pcm,hz,ch)==_wav(Path(wav)/ruta,ms),'Voz diferente en una rama de códec')
        fragmentos.append(dict(evento=pc,id_gc=f'{ident:06X}',procedimiento=proc,ok=True,
              cd=real,sector=sectores[real],wav=ruta,ms=ms,hz=hz,canales=ch,pcm_psx=_sha(pcm),
              pcm_gc=_sha(pcm),condiciones_psx=rps,condiciones_gc=rgc))
    return dict(entrada,ok=True,estado='PCM_POR_RAMA',fragmentos=fragmentos,
        detalle=('Once fragmentos del contacto y reintento de la puerta. Las ramas posteriores de esta frecuencia quedan fuera de esta prueba.' if call==0x2e95 else 'Coinciden las voces de cada alternativa. El sorteo de repetición lo ejecuta GC.'
                 if call==0xa39dc else 'Coinciden condiciones comprobadas y voces de cada alternativa.'))

def ampliar(checks,*args):
    out=[]
    for r in checks:
        if not r['ok'] and r['call'] in (0xa39dc,0x105966,0x1ac225,0x506d2,0x2e95,0xa8ee1,0x5beda):
            try:r=validar(r,*args)
            except (ValueError,KeyError,IndexError) as error:r=dict(r,detalle=str(error))
        out.append(r)
    return out
