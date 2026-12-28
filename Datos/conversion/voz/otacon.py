"""Restitución de las decisiones de Meryl en la frecuencia 140.15."""
from historia.gcl import Body,proc,formula,PROG,g,need
from .guion import abrir,intervalo,compilar,uno
from . import _contiene,_sha,_voz,_wav,_mezclador
from .bifurcaciones import ramas_gc,ramas_psx

def _meryl(aux):
    # PSX prueba que el nombre de la zona sea distinto de A O distinto de B.
    # A y B son nombres diferentes. Esa parte es siempre verdadera. PAL había
    # añadido una tercera exclusión a las dos de PSX.
    b=Body(aux)
    [entra,_]=b.kids[0]
    cond,inicial,resto,fin=b.kids[entra]
    zona='118015b4'
    flags=['&&',['!',0,'14000095'],['!',0,'14010095']]
    id1,id2,id3=[['!=',zona,n] for n in (14,13,15)]
    pred=['&&',flags,['&&',id1,id2]]
    need(b.ident(entra)==g.IF_COMMAND and b.bytes(cond)==formula(['&&',flags,['&&',['&&',id1,id2],id3]]),
         'No se ha encontrado la rama de Meryl en la zona electrificada')
    primera,memoria,_=b.kids[inicial]
    segunda=uno(b.find(proc('550ef6')))
    anterior=b.kids[b.by[segunda][4][-1]][0]
    need(b.bytes(primera)==proc('97a25c') and b.bytes(memoria)==formula(['=','14010095',1])
         and b.bytes(anterior)==proc('22a876') and resto in b.by[segunda][4],
         'El segundo fragmento de Meryl ya no se encuentra después del desvío de PAL')
    return b.change({cond:formula(pred),primera:b.bytes(primera)+b.bytes(segunda),segunda:b''})

def _meryl_azar(aux):
    b=Body(aux)
    rnd,val,filtrar,_=b.kids[0]
    cond,par,extra,_=b.kids[filtrar]
    par_if,fin=b.kids[par]
    prueba,izq,der,fin=b.kids[par_if]
    need(b.bytes(rnd)==bytes.fromhex('6ac92b08050624923ac300') and
         b.bytes(val)==bytes.fromhex('371100000c40b6a0') and b.bytes(cond)==formula(['==','118015b4',10]) and
         b.bytes(prueba)==formula(['<','1100000c',1]) and
         b.bytes(b.kids[izq][0])==proc('85a337') and b.bytes(b.kids[b.kids[der][0]][0])==proc('85a338') and
         b.bytes(b.kids[b.kids[extra][0]][0])==proc('7b3fab'),'Se desconoce el sorteo de Meryl')
    return b.change({filtrar:b.bytes(par_if)})

def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    matriz=_mezclador(src)
    fuente={(r['frecuencia'],r['call']) for r in psx}
    destino={(r['frecuencia'],r['packed']) for r in gc}
    cambios=[]
    def voz(a,b):
        cd,s=next(iter(a[1].items()))
        dvd,ms,archivo=matriz[b[0]]
        need(_voz(vox[cd],s,decoder)==_wav(user/'psx_audio'/f'CD{dvd}'/archivo,ms),
             'El diálogo de salida no coincide con los sectores de PSX')
    def emitir(pk,pc,motivo,correcciones):
        nonlocal codec
        i,j=intervalo(codec,pk)
        raw=codec[i:j];d=compilar(raw,correcciones)
        need(raw!=d and len(raw)==len(d),'Edición inesperada de una llamada')
        codec=codec[:i]+d+codec[j:]
        cambios.append(dict(packed=pk,psx=[pc],cambio=motivo,inicio=i,fin=j,antes=_sha(raw),despues=_sha(d)))
    for pc,pk,n,base in [(0x299,0x0409a585,12,0),(0x2e95,0x1209ddf2,39,25)]:
        need((14015,pc) in fuente and (14015,pk) in destino,'Falta la referencia a Meryl')
        origen=ramas_psx(radios,pc,14015)
        local=ramas_gc(codec,pk,14015)
        t=abrir(codec[slice(*intervalo(codec,pk))])[1]
        marcas=['&&',['!',0,{'var':'14000101'}],['!',0,{'var':'140201e9'}]]
        def zona(x):return ['!=',{'var':'1680000c'},x]
        condicion=['&&',marcas,['&&',['&&',zona(18331),zona(18299)],['||',zona(18333),zona(62490)]]]
        need(len(origen)==n and len(local)==n+int(bool(base)) and origen[base][2]==origen[base+1][2]
             and origen[base][2][-1]==(condicion,True),'Secuencia de Meryl distinta en PSX')
        for d in radios.values():
            i,j=origen[base+1][0],origen[base+2][0]
            need(d[i:j].count(bytes.fromhex('ff40000e300b140201e9020131143100'))==1,
                 'Falta la memoria del segundo fragmento de Meryl en PSX')
        ed={'00c8d14d':_meryl(t['00c8d14d'])}
        if base:
            fase=['&&',['<=',66,{'var':'1100000a'}],['<',{'var':'1100000a'},67]]
            for k in range(2):
                need(origen[23+k][2][-2:]==[(fase,True),({'sorteo':[50*k,50*(k+1),100]},True)],
                     'Rama de sorteo distinta en el CD')
            ed['0025dd69']=_meryl_azar(t['0025dd69'])
        emitir(pk,pc,'Meryl. Recuperar las dos intervenciones seguidas antes de registrar la pista del suelo eléctrico.'+
               (' Recuperar las dos respuestas equiprobables en la fase 66.' if base else ''),ed)
        nuevo=ramas_gc(codec,pk,14015)
        need(len(nuevo)==n and nuevo[base][2]==nuevo[base+1][2] and
             [x[0] for x in nuevo[base:base+2]]==[0x97cf,0x9841],
             'El aviso eléctrico no reproduce las dos intervenciones consecutivas')
        if base:
            need(nuevo[23][2][:-1]==nuevo[24][2][:-1] and
                 all(nuevo[i][2][-1]==(formula(['<','1100000c',1]).hex(),i==23) for i in [23,24]) and
                 not any(x[0]==0x978c for x in nuevo),'No se recuperó la pareja del sorteo')
        for a,b in zip(origen,nuevo,strict=True):voz(a,b)
    need(0xA155 not in matriz and b'\x0a\x55\xa1\0\0' not in codec,'Sector A155 referenciado previamente')
    texto=None
    for pc,pk,n,idx in [(0x6aaaf,0x040931fd,18,15),(0x6b76e,0x0409385c,19,16)]:
        need((14112,pc) in fuente and (14112,pk) in destino,'Falta la referencia de torre a Otacon')
        origen=ramas_psx(radios,pc,14112)
        i,j=intervalo(codec,pk)
        raw=codec[i:j]
        for k in (idx,idx+2):
            pos,sectores,_=origen[k]
            need(sectores=={1:85722},'El programa de torre usa un sector distinto')
            frase=_texto(radios[1],pos)
            need(texto in (None,frase),'Otacon cambia de texto en la torre')
            texto=frase
        d=_corto(raw,texto)
        codec=codec[:i]+d+codec[j:]
        nuevo=ramas_gc(codec,pk,14112)
        need(len(nuevo)==n and [k for k,x in enumerate(nuevo) if x[0]==0xA155]==[idx,idx+2],
             'Guion de Otacon desviado en la torre')
        for x,y in zip(origen[:n],nuevo,strict=True):
            if y[0]!=0xA155:voz(x,y)
        cambios.append(dict(packed=pk,psx=[pc],cambio='Otacon. Recuperar la indicación corta del campo de nieve en la torre.',
                             inicio=i,fin=j,antes=_sha(raw),despues=_sha(d)))
        if pc==0x6b76e:
            from .torre_otacon import verificar as comprobar_torre
            cambios[-1]['torre']=comprobar_torre(radios,origen,nuevo,d,voz)
    pc=0x5d0b7;pk=0x28094ce1
    need((14112,pc) in fuente and (14112,pk) in destino and
         all(k not in matriz and b'\x0a'+k.to_bytes(4,'little') not in codec for k in (0xA025,0xA02B)),
         'Sin referencia de radio manual o sector de torre previamente utilizado')
    sec=ramas_psx(radios,pc,14112)
    need(len(sec)==161 and sec[29][1]=={1:84125} and
         all(sec[k][1]=={1:85722} for k in (60,62,67,69)) and
         all(sec[k][1]=={1:86091,2:65200} for k in (73,74)),
         'Origen manual de la torre no identificado')
    need(_voz(vox[1],86091,decoder)==_voz(vox[2],65200,decoder),
         'La pista de espera de Otacon es diferente en el segundo disco')
    i,j=intervalo(codec,pk)
    raw=codec[i:j];d=_manual(raw,radios[1],sec)
    codec=codec[:i]+d+codec[j:]
    final=ramas_gc(codec,pk,14112)
    # Dos selecciones de retrato son ramas excluyentes de igual señal.
    plegado=[]
    for ident,grupo,guard in final:
        if plegado and guard and not guard[-1][1] and plegado[-1][0]==ident and plegado[-1][2]==guard[:-1]+[(guard[-1][0],True)]:
            plegado.pop();guard=guard[:-1]
        plegado.append((ident,grupo,guard))
    need(len(plegado)==161 and [k for k,x in enumerate(plegado) if x[0]==0xa155]==[60,62,67,69] and
         [k for k,x in enumerate(plegado) if x[0]==0xa025]==[73,74] and plegado[29][0]==0xa02b,
         'El programa de Otacon no recuperó el orden de PSX')
    nuevas={0xa155:85722,0xa025:86091,0xa02b:84125}
    vistos=set()
    for x,y in zip(sec,plegado,strict=True):
        if y[0] in nuevas:
            need(x[1].get(1)==nuevas[y[0]],'Otacon. Voz diferente a la de PSX')
        else:
            k=(tuple(sorted(x[1].items())),y[0])
            if k not in vistos:voz(x,y);vistos.add(k)
    pistas=_audio(vox,user,src,decoder)
    for r in cambios[-2:]:r['pistas']=[pistas[0]]
    cambios.append(dict(packed=pk,psx=[pc],cambio='Otacon. Recuperar las gafas de visión nocturna, las dos indicaciones del campo de nieve y las esperas originales.',
                         inicio=i,fin=j,antes=_sha(raw),despues=_sha(d),pistas=pistas))
    return codec,cambios

def _texto(d,p):
    n=lambda i:int.from_bytes(d[i:i+2],'big')
    fin=p+2+n(p+2)
    need(d[p:p+2]==b'\xff\x02' and int.from_bytes(d[p+4:p+8],'big')==85722 and
         d[p+11:p+13]==b'\xff\x01' and p+13+n(p+13)==fin-1 and d[p+15:p+21]==bytes.fromhex('3d2cad5d0000')
         and d[fin-2:fin]==b'\0\0','Otacon. La frase de la torre ha cambiado')
    s=d[p+21:fin-2].replace(b'\x80#\x80N',b'\n')+b'\n\0'
    need(s.count(b'\n')==2 and b'\x80' not in s and b'\0' not in s[:-1],'Subtítulo PSX de la torre inesperado')
    return s

def _corto(d,texto):
    import struct
    # Los seis idiomas de esta instalación ya comparten un único procedimiento
    # de voz con subtítulos españoles. Sólo cambia en los dos bloques de la torre.
    q,t=abrir(d)
    f=t['0549b515']
    ids={r['hash'][:2] for r in q['procedure_table'] if r['hash'][2:]=='49b515'}
    need(ids=={'01','02','03','04','05','07'} and len(f)==47 and f[13:18]==bytes.fromhex('0a4fa10000')
         and f[40]==14 and all(t[k+'49b515']==f for k in ids),'Control de voz de torre inesperado')
    n=int.from_bytes(f[41:43],'little')
    s=q['strings_offset']
    u32=lambda i:struct.unpack_from('<I',d,i)[0]
    base=s-4+u32(s+4)
    tab=s+12+n*4
    a,b=[base+(u32(i)&0x7fffffff) for i in [tab,tab+4]]
    need(s<tab<base<=a<b<q['code_offset'] and d.count(f[40:43])==1 and
         len(texto)<=b-a and _contiene(d[a:b],(16, 'e0ad3d80fdca279067df1f50dc8f22222efb80e6634958492c27a720f59d1471')) and d[b-1]==0,
         'Espacio de subtítulos de Otacon distinto')
    nueva=f[:14]+(0xA155).to_bytes(4,'little')+f[18:]
    editado=compilar(d,{k+'49b515':nueva for k in ids})
    nuevo=editado[:a]+texto.ljust(b-a,b'\0')+editado[b:]
    need(abrir(nuevo)[1]==abrir(editado)[1] and nuevo[a:a+len(texto)]==texto,'La voz de Otacon se ha desviado')
    return nuevo


def _manual(d,radio,sec):
    # Dos llamadas ya comparten un índice de texto y 0xA14F en PAL. Son
    # variantes distintas en PSX. Añadir dos índices sin mover ninguno de los
    # anteriores ni cambiar el procedimiento que todavía usa la frase larga.
    import struct
    q,t=abrir(d)
    s=q['strings_offset']
    u32=lambda i:struct.unpack_from('<I',d,i)[0]
    b=s-4+u32(s+4)
    m=s-4+u32(s+8)
    n=(b-s-12)//4
    need(n==2751 and u32(s)==16 and d[m-8:m]==b'\0FON\0\0\0\0' and
         m<q['code_offset'] and b==s+12+4*n,'Tabla de subtítulos de Otacon distinta')
    punteros=struct.unpack_from('<%dI'%n,d,s+12)
    need(all((v>>31)==1 and (v&0x7fffffff)<m-7-b for v in punteros),'Puntero de texto ajeno')
    pos=sec[29][0]
    fin=pos+2+int.from_bytes(radio[pos+2:pos+4],'big')
    need(radio[pos+11:pos+21]==bytes.fromhex('ff01006d3d2cad5d0000') and radio[fin-2:fin]==b'\0\0',
         'Otacon. Locutor de la pista de las gafas distinto')
    a=radio[pos+21:fin-2].replace(b'\x80#\x80N',b'\n')+b'\n\0'
    corto=_texto(radio,sec[60][0])
    need(a.count(b'\n')==3 and b'\x80' not in a and b'\0' not in a[:-1],'Subtítulos de gafas desconocidos')
    extra=a+corto
    extra+=bytes(-(8+len(extra))%16)
    salto=8+len(extra)
    indices=struct.pack('<2I',0x80000000+m-7-b,0x80000000+m-7-b+len(a))
    need(q['trailing_bytes']>=salto,'Sin hueco para los subtítulos de Otacon')
    d2=bytearray(d[:b]+indices+d[b:m-7]+extra+d[m-7:-salto])
    for off,inc in [(s-4,salto),(s+4,8),(s+8,salto)]:
        struct.pack_into('<I',d2,off,u32(off)+inc)
    q2,t2=abrir(bytes(d2))
    need(t2==t and d2[b+8:m+1]==d[b:m-7] and d2[m+salto-7:q2['code_offset']]==d[m-7:q['code_offset']],
         'La inserción altera el texto anterior o las fuentes')
    for j,cadena in [(n,a),(n+1,corto)]:
        offset=b+8+(struct.unpack_from('<I',d2,s+12+j*4)[0]&0x7fffffff)
        need(d2[offset:offset+len(cadena)]==cadena,'Destino de texto inesperado')
    ed={}
    for nombre,anterior,nuevo,indice in [('bc75e2',0x9dd6,0xa02b,n),('49b515',0xa14f,0xa155,n+1),('ec9795',0xa14c,0xa025,None)]:
        cuerpo=t['05'+nombre]
        need(len(cuerpo)==47 and cuerpo[13:18]==b'\x0a'+anterior.to_bytes(4,'little') and cuerpo[40]==14,
             'Se desconoce el procedimiento de Otacon')
        ref=cuerpo[41:43] if indice is None else indice.to_bytes(2,'little')
        remplazo=cuerpo[:14]+nuevo.to_bytes(4,'little')+cuerpo[18:41]+ref+cuerpo[43:]
        for k,r in t.items():
            if k[2:]==nombre and r==cuerpo:ed[k]=remplazo
    # Dos intervenciones PAL adicionales no están en las ramas PSX. Las
    # demás frases y las dos escrituras de primera vez permanecen intactas.
    for clave,ident,otro in [('00fd1fc9','67516b','675169'),('0004d7fc','fd3fc1','27c292')]:
        arbol=Body(t[clave])
        x=uno(arbol.find(proc(ident)));y=uno(arbol.find(proc(otro)))
        need(arbol.by[x][4]==arbol.by[y][4],'Frase de Otacon fuera del grupo de intervención')
        ed[clave]=arbol.change({x:b''})
    nuevo=compilar(bytes(d2),ed)
    need(abrir(nuevo)[1]['058aaddb']==t['058aaddb'],'Se cambió el uso posterior de la pista larga')
    return nuevo
def _audio(vox,user,src,decoder):
    import io,wave,struct,tempfile,os
    from pathlib import Path
    from otacon_cabecera import NOMBRE,FIRMA,insertar
    from .apendice import TIPO,_ff,_firmas
    from ascensor import _reloj
    marca=src/'source/otacon.generated'
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    need(not marca.exists() and not ruta.is_symlink(),'Otacon necesita una instalación nueva')
    insertar((src/'source/psx_codec_es.h').read_bytes())
    datos=bytearray(ruta.read_bytes())
    need(len(datos)==97445888,'VOX PAL de longitud distinta')
    pistas=[];archivos=[]
    for sector,original,destino,ms,hash_pcm,actor in [
        (85722,0xA14F,0xA155,3208,'eb0ba5810e5e0e9a91f839846c62de1e5386d05d242b34cde0565cb47c0ec3c5',0x721b33),
        (86091,0xA14C,0xA025,3290,'640f2091bf85b502e1956f0ddd35b2cb2cc27e3673a3fdae978f17d1feb47275',0x721b33),
        (84125,0x9DD6,0xA02B,4936,'a0c6dd2b6173239bee170edb37adc6abec1a9b4918cfdbbf1a9901e401340bff',0x75e28e)]:
        pcm,hz,ch=_voz(vox[1],sector,decoder)
        nom=f'otacon_{destino:04x}.wav'
        wav=user/'psx_audio/CD1'/nom
        need(hz==22050 and ch==1 and round(len(pcm)*500/hz)==ms and _sha(pcm)==hash_pcm and not wav.exists(),
             'Audio de torre ya creado o grabación distinta en el CD1')
        with io.BytesIO() as salida:
            with wave.open(salida,'wb') as f:
                f.setparams((1,2,hz,len(pcm)//2,'NONE',''))
                f.writeframes(pcm)
            nuevo=salida.getvalue()
        ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{ms//1000}.{ms%1000:03d}',
                 '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
        _reloj(ogg,ms)
        firmas=_firmas(user/'demo_audio',ogg)
        a=original*2048;b=destino*2048
        need(datos[a:a+16]==TIPO.pack(16,16,0,7) and datos[b:b+12288]==bytes(12288),
             'Límites de VOX distintos para Otacon')
        piezas=[];idiomas=[];relojes=0
        i=a
        ticks=(len(pcm)//2)*300//22050
        while i+16<=a+8192:
            tipo,n,tick,l=TIPO.unpack_from(datos,i)
            need(n>=16 and not n%16 and i+n<=a+8192,'Paquete alterado de Otacon')
            t=bytes(datos[i:i+n])
            if tipo==1 and l>8:
                need(l<=n-16 and tick==0 and t[16:20]==b'OggS','Reloj imprevisto de Otacon')
                relleno=bytes(-len(ogg)%16)
                t=TIPO.pack(1,16+len(ogg)+len(relleno),tick,len(ogg))+ogg+relleno
                relojes+=1
            elif tipo&0xffff==6:
                need(tick==l==0 and len(t)==48 and t[28:]==struct.pack('<3I',actor,20,0)+bytes(8),
                     'Marca de subtítulo inesperada en la torre')
                t=t[:20]+struct.pack('<2I',0,ticks)+t[28:]
                idiomas.append(tipo>>16)
            piezas.append(t);i+=n
            if tipo==240:break
        extra=b''.join(piezas)
        need(len(piezas)==19 and tipo==240 and relojes==1 and idiomas==[1,3,2,4,5,7]
             and len(extra)<=12288,'No hay hueco libre para una voz de Otacon')
        datos[b:b+len(extra)]=extra
        archivos.append((wav,nuevo,ms,pcm))
        pistas.append(dict(sector_psx=sector,sector_gc=destino,ms=ms,muestras=len(pcm)//2,
                     wav='CD1/'+nom,sha256_wav=_sha(nuevo),inicio=b,longitud=len(extra),
                     sha256_tramo=_sha(extra),fin_300hz=ticks,firmas_demo_revisadas=firmas))
    with tempfile.TemporaryDirectory(dir=ruta.parent) as temp:
        tmp=Path(temp)/'vox.dat'
        tmp.write_bytes(datos)
        need(tmp.stat().st_size==len(datos),'VOX incompleto')
        with tmp.open('rb') as f:
            for pista in pistas:
                f.seek(pista['inicio'])
                need(_sha(f.read(pista['longitud']))==pista['sha256_tramo'],'Escritura de torre incorrecta')
        creados=[]
        try:
            for path,buf,duracion,pcm in archivos+[(marca,FIRMA,0,None)]:
                with path.open('xb') as f:
                    creados.append(path);f.write(buf)
                if duracion:need(_wav(path,duracion)==(pcm,22050,1),'Audio de torre diferente al PSX')
            os.replace(tmp,ruta)
        except Exception:
            for path in creados:path.unlink(missing_ok=True)
            raise
    return pistas
