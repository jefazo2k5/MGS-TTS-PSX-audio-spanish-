"""Verifica el audio de dos conversaciones con decisiones internas en RADIO y CODEC."""
from pathlib import Path
from . import Body,sf,need,VOZ,INICIO,_entero,_sha,_unico,_voz,_wav,_mezclador
from psx import gcx_psx as p
from historia.gcl import g,formula

ELECCION=0x4F915
REGISTRO=0x5495F


def _radio(datos,call,frec):
    def n(i):return int.from_bytes(datos[i:i+2],'big')
    def grupo(pos):
        need(datos[pos]==128,'Falta bloque RADIO')
        fin=pos+1+n(pos+1)
        need(pos+3<fin<=len(datos) and datos[fin-1]==0,'Fin de bloque RADIO inválido')
        eventos=[]
        i=pos+3
        while i<fin-1:
            j=i+2+n(i+2)
            need(datos[i]==255 and i+4<=j<fin,'Cabecera de evento inválida')
            eventos.append((datos[i+1],i,j))
            i=j
        need(i==fin-1,'RADIO mal delimitado')
        return eventos,fin

    def expr(i):
        need(datos[i]==48,'Condición PSX inesperada')
        j=i+1+datos[i+1]
        return p.decode_expr(datos[i:j].hex()),j

    def voz(evento,rama):
        k,i,j=evento
        need(k==2 and datos[i+8]==128 and i+9+n(i+9)==j and datos[j-1]==0,
             'Cabecera de voz PSX inesperada')
        sector=int.from_bytes(datos[i+4:i+8],'big')
        return rama,i,sector,_sha(datos[i+8:j])

    need(n(call)==frec,'Frecuencia PSX distinta')
    seq,_=grupo(call+8)
    tipos=[k for k,i,j in seq]
    if call==REGISTRO:
        # Antes de hablar se actualizan retratos y un contacto. Ninguna
        # de esas ramas contiene la voz, situada en el bloque exterior.
        need(tipos==[3,3,16,3,16,64,2],'Guion PSX de registro distinto')
        for idx,codigo in [(2,3),(4,4)]:
            _,i,j=seq[idx]
            _,a=expr(i+4)
            hijos,b=grupo(a)
            if idx==2:
                need(datos[b:b+2]==b'\xff\x11','Falta la segunda rama de retrato')
                resto,b=grupo(b+2)
                hijos+=resto
            need(b==j-1 and [k for k,_,_ in hijos]==[codigo]*(2 if idx==2 else 1),
                 'Rama de registro de PSX con contenido adicional')
        _,i,j=seq[5]
        need(expr(i+4)==(['=',{'var':'11000012'},1],j),'Registro PSX no reconocido')
        return [voz(seq[-1],None)]

    need(tipos==[3,3,2,16,2,16,2],'Guion de elección PSX distinto')
    res=[]
    for idx in (2,4,6):
        res.append(voz(seq[idx],None))
        if idx==6:break
        _,i,j=seq[idx+1]
        test,a=expr(i+4)
        need(test=={'var':'1403005c'},'Variable de elección de PSX distinta')
        si,b=grupo(a)
        if idx==2:
            need(datos[b:b+2]==b'\xff\x12','Falta condición complementaria de PSX')
            otro,b=expr(b+2)
            need(otro==['!',0,test],'Ramas de PSX no complementarias')
        else:
            need(datos[b:b+2]==b'\xff\x11','Falta alternativa de PSX')
            b+=2
        no,b=grupo(b)
        need(b==j-1 and [k for k,_,_ in si]==([3,2] if idx==2 else [2])
             and len(no)==1,'Ramas PSX inesperadas')
        res.extend((voz(si[-1],1),voz(no[0],0)))
    return res


def _gc(codec,offset,frec,call):
    end=codec.find(sf.STAMP,offset+4)
    raw=codec[offset:end if end!=-1 else len(codec)]
    q=sf.parse_gcx_payload(raw)
    posiciones=sorted({r['offset'] for r in q['procedure_table']})+[q['code_bytes']]
    tabla={}
    for r in q['procedure_table']:
        h=r['hash']
        if h[:2] not in ('00','05'):continue
        need(h[2:] not in tabla,'Procedimiento español ambiguo')
        a=r['offset'];b=posiciones[posiciones.index(a)+1]
        tabla[h[2:]]=Body(raw[q['code_offset']+a:q['code_offset']+b])
    main=Body(raw[q['main_offset']:q['trailing_offset']])
    act=_unico((k for k in main.kids[0] if main.ident(k)==INICIO),'Entrada de CODEC')
    args=main.kids[act]
    need(main.bytes(args[2])==b'\1'+frec.to_bytes(2,'little'),'Frecuencia de CODEC distinta')
    raiz=_unico((u for u in args if main.by[u][1]>>4==8),'Guion de CODEC')
    def ref(b,k):
        dato=b.bytes(k)
        need(len(dato)==5 and dato[0]==0x74 and dato[-1]==0,'Referencia de CODEC no directa')
        return dato[1:4][::-1].hex()
    def sin_voz(nombre,pila=()):
        need(nombre not in pila and len(pila)<12,'Procedimiento recursivo')
        t=tabla[nombre]
        need(not t.opaque and not any(t.ident(k)==VOZ for k in t.by),
             'Hay voz adicional en la preparación o los efectos de CODEC')
        for k in t.by:
            if t.by[k][1]>>4==7:sin_voz(ref(t,k),pila+(nombre,))
    def actor(u,rama):
        nombre=ref(main,u)
        t=tabla[nombre]
        k=_unico((x for x in t.by if t.ident(x)==VOZ),'Instrucción de voz')
        need(not t.opaque and t.by[k][4]==(0,),'Voz de CODEC no incondicional en su procedimiento')
        for y in t.by:
            if t.by[y][1]>>4==7:sin_voz(ref(t,y))
        v=t.bytes(t.kids[k][0])
        need(len(v)==5 and v[0]==10,'Identificador de voz dinámico')
        return rama,nombre,int.from_bytes(v[1:],'little')

    fila=main.kids[raiz]
    need(not main.opaque and all(main.ident(k)==bytes.fromhex('c59034') for k in fila[:2]),
         'Preparación de CODEC inesperada')
    if call==REGISTRO:
        need(len(fila)==5,'Guion de registro PAL distinto')
        sin_voz(ref(main,fila[2]))
        return [actor(fila[3],None)]

    need(len(fila)==8,'Guion de elección PAL distinto')
    result=[]
    for idx in (2,4,6):
        result.append(actor(fila[idx],None))
        if idx==6:break
        rama=fila[idx+1]
        need(main.ident(rama)==g.IF_COMMAND,'Falta decisión PAL')
        test,si,op,_=main.kids[rama]
        need(main.bytes(test)==formula('14000044'),'Variable de elección de PAL distinta')
        letra=main.src[main.by[op][2]]
        if idx==2:
            test2,no=main.kids[op]
            need(letra==ord('i') and main.bytes(test2)==formula(['!',0,'14000044']),
                 'PAL no contiene la rama complementaria')
        else:
            need(letra==ord('e'),'Falta alternativa PAL')
            no=_unico(main.kids[op],'Rama falsa de CODEC')
        for bloque,bit in ((si,1),(no,0)):
            k,_=main.kids[bloque]
            result.append(actor(k,bit))
    return result


def _validar(row,radios,vox,codec,wav,src,decoder):
    call=_entero(row['call'])&0xffffff
    frec=_entero(row['frecuencia'])
    pos=16*(_entero(row['packed'])&0xffffff)
    r1,r2=(_radio(radios[n],call,frec) for n in (1,2))
    need([(r,i,h) for r,i,s,h in r1]==[(r,i,h) for r,i,s,h in r2],
         'El texto o los eventos de los dos RADIO difieren')
    cd=1 if call==ELECCION else 2
    ps=r1 if cd==1 else r2
    gc=_gc(codec,pos,frec,call)
    need([v[0] for v in ps]==[v[0] for v in gc],'Activación de las voces distinta entre juegos')
    runtime=_mezclador(src)
    frag=[]
    for (rama,evento,sector,_),(_,proc,ident) in zip(ps,gc):
        need(sector and ident in runtime,'Falta sector de voz o entrada del mezclador')
        num,ms,nombre=runtime[ident]
        ruta=f'CD{num}/{nombre}'
        original,hz,ch=_voz(vox[cd],sector,decoder)
        actual,hz2,ch2=_wav(Path(wav)/ruta,ms)
        need(hz==hz2 and ch==ch2 and original==actual,
             f'Contenido distinto en el sector PSX {sector:#x} y la voz PAL {ident:06X}')
        huella=_sha(original)
        frag.append(dict(ok=True,evento=evento,sector=sector,cd=cd,procedimiento=proc,
                    id_gc=f'{ident:06X}',wav=ruta,ms=ms,hz=hz,canales=ch,
                    pcm_psx=huella,pcm_gc=huella,eleccion=rama,
                    silencio_final_omitido_ms=0,silencio_final_omitido_muestras=0))
    nota=('Coinciden los siete fragmentos. Cada ruta de Meryl reproduce tres comunes y dos específicos.'
          if call==ELECCION else 'Las ramas de retrato y registro preceden a una única voz idéntica.')
    return dict(row,ok=True,estado='PCM_IDENTICO',detalle=nota,bloque_codec=pos,fragmentos=frag)


def ampliar(checks,radios,vox,codec,wav,src,decoder):
    """Sustituye sólo los dos diagnósticos comprobados. No escribe audio ni modifica guiones."""
    result=[]
    for row in checks:
        try:
            if _entero(row['call'])&0xffffff in (ELECCION,REGISTRO):
                row=_validar(row,radios,vox,codec,wav,src,decoder)
        except Exception as exc:
            row=dict(row,ok=False,estado='SIN_VERIFICAR',detalle=str(exc),fragmentos=[])
        result.append(row)
    return result
