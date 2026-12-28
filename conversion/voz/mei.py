"""Revisión de Mei Ling, 140.96. La interfaz de guardado y sus errores se dejan a PAL."""
import io,os,struct,tempfile,wave
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from . import _voz,_wav,_sha,_mezclador,VOZ
from .apendice import TIPO,_ff,_firmas
from .guion import abrir,intervalo,uno
from .bifurcaciones import ramas_gc,ramas_psx
from historia.gcl import g,Body,need,formula,proc,container,literal
from mei_cabecera import DATOS,FIRMA,nombre,insertar,verificar

FREC=14096
NUEVOS={viejo:nuevo for viejo,nuevo,_,_ in DATOS}
SECTORES={0x67bd:(54923,43044),0x672b:(54687,42808),0x67c6:(54936,43057),0x6993:(55972,43207)}
def _preparar_voz(viejo,radios,vox,decoder,p):
    a,b=SECTORES[viejo]
    toma=_voz(vox[1],a,decoder)
    need(_voz(vox[2],b,decoder)==toma,'Grabación de Mei Ling distinta en ambos CD')
    m=uno(m for h,_,m,_ in DATOS if h==viejo)
    pcm,hz,ch=toma
    need((len(pcm),hz,ch)==(m*2,22050,1),'Duración de Mei Ling inesperada')
    d=radios[1]
    j=p+2+int.from_bytes(d[p+2:p+4],'big')
    need(d[p+11:p+13]==b'\xff\x01' and p+13+int.from_bytes(d[p+13:p+15],'big')==j-1 and
         d[p+15:p+17]==b'\xd7\x8a' and d[j-2:j]==b'\0\0','Subtítulo PSX inesperado')
    mensaje=d[p+21:j-2]
    need(mensaje and len(mensaje)<48 and not b'\x80' in mensaje and not b'\0' in mensaje,
         'Codificación de subtítulo inesperada')
    with io.BytesIO() as salida:
        with wave.open(salida,'wb') as f:
            f.setparams((1,2,hz,m,'NONE',''))
            f.writeframes(pcm)
        return salida.getvalue(),mensaje+b'\n\0'

def _reloj(datos,viejo,ms,m,firmas):
    # La pista audible queda en el WAV intacto. VOX marca el avance de los actores.
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{ms/1000:.3f}',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    i=ogg.rfind(b'OggS')
    need(ogg[:4]==b'OggS' and 0<i<len(ogg)-14 and ogg[i+5]&4 and len(ogg)<=8192 and
         ogg[28:35]==b'\1vorbis' and ogg[39]==1 and struct.unpack_from('<I',ogg,40)[0]==44100,
         'Formato de reloj de Mei Ling incorrecto')
    final=struct.unpack_from('<Q',ogg,i+6)[0]
    silencio=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(abs(final-ms*44.1)<=1 and abs(len(silencio)-final*2)<=2048 and not any(silencio),
         'Duración de reloj de Mei Ling incorrecta')
    vistos=_firmas(firmas,ogg)
    # Replicar los movimientos y cabeceras nativos. Los tiempos se indican a 300 Hz.
    p=viejo*2048
    need(datos[p:p+16]==TIPO.pack(16,16,0,7),'Cabecera incorrecta en VOX de Mei Ling')
    bloques=[]; idiomas=[]; relojes=0
    ticks=m*300//22050
    while p+16<=len(datos):
        tipo,n,t,l=TIPO.unpack_from(datos,p)
        need(n>=16 and not n%16 and p+n<=len(datos) and len(bloques)<19,'Bloque de voz fuera de límites')
        trozo=datos[p:p+n]
        if tipo==1 and l>8:
            need(t==0 and trozo[16:20]==b'OggS','Reloj original no reconocido')
            relleno=bytes(-len(ogg)%16)
            trozo=TIPO.pack(1,16+len(ogg)+len(relleno),0,len(ogg))+ogg+relleno
            relojes+=1
        elif tipo&0xffff==6:
            idiomas.append(tipo>>16)
            need(n==48 and l==0 and struct.unpack_from('<I',trozo,16)[0]==20 and t<ticks,
                 'Marcas de texto no previstas')
            fin=struct.unpack_from('<I',trozo,24)[0]
            need(fin>0,'Subtítulo vacío en VOX')
            trozo=trozo[:24]+struct.pack('<I',ticks)+trozo[28:]
        elif tipo==240:
            need(n==16 and l==0 and t>fin,'Fin de pista anterior al texto')
            trozo=TIPO.pack(tipo,n,ticks+t-fin,l)
        bloques.append(trozo)
        p+=n
        if tipo==240:break
    need(len(bloques)==19 and tipo==240 and relojes==1 and sorted(idiomas)==[1,2,3,4,5,7],
         'Flujo de Mei Ling desconocido')
    return b''.join(bloques),vistos

def _errores(seq):
    # En ambos CD los últimos cuatro avisos usan los códigos de error de la tarjeta.
    prev=[]
    for (_,s,guard),estado in zip(seq[-4:],range(2,6),strict=True):
        cond=['==',{'var':'1180000a'},estado]
        need(guard==prev+[(cond,True)],'Final de guardado de PSX distinto')
        prev.append((cond,False))
    return seq[:-4]

def _pares(psx,gc,radios,vox,decoder,codec,tabla,user):
    @lru_cache(None)
    def huella(cd,s):
        datos,hz,ch=_voz(vox[cd],s,decoder)
        return _sha(datos),hz,ch
    @lru_cache(None)
    def local(ident):
        if ident in SECTORES:return huella(1,SECTORES[ident][0])
        cd,ms,f=tabla[ident]
        datos,hz,ch=_wav(user/'psx_audio'/f'CD{cd}'/f,ms)
        return _sha(datos),hz,ch
    def grupos(rows,key):
        grupos=defaultdict(set)
        for r in rows:
            if r['frecuencia']==FREC:grupos[r[key]].add(r['modo'])
        return grupos
    origen=grupos(psx,'call')
    destino=grupos(gc,'packed')
    need(len(origen)==len(destino)==14,'Se esperaba el conjunto completo de la frecuencia de guardado')
    candidatos=defaultdict(list)
    for pk,modo in destino.items():
        pal=ramas_gc(codec,pk,FREC)
        claves=tuple(local(i) for i,k,r in pal)
        candidatos[tuple(sorted(modo)),claves].append((pk,pal))
    pares=[]
    for pc,modo in sorted(origen.items()):
        voces=ramas_psx(radios,pc,FREC)
        if len(voces)>1:voces=_errores(voces)
        claves=tuple(huella(*next(iter(s.items()))) for _,s,g in voces)
        pk,pal=uno(candidatos[tuple(sorted(modo)),claves])
        if len(voces)==1:
            need(pc==0x109b9 and pk==0x104087d,'Llamada de una sola voz imprevista')
            continue
        pares.append((pc,pk,voces,pal))
    need(len({p for _,p,_,_ in pares})==len(pares)==13,'Asociaciones de guardado ambiguas')
    return pares

def _filtro(test,accion):
    # La dificultad de PSX (0..3) corresponde a 20..50 en PAL. 10 usa Fácil.
    # El valor 1180001a, a su vez, selecciona los cuatro resultados de tarjeta
    # de la rutina PAL 0030e553. Ambas expresiones deben quedar separadas.
    opciones=bytes.fromhex('c11180000cc5b2a2')
    extra=bytes.fromhex('1180000ce1b2b5')
    need(test.count(opciones)==1,'Condición de equipo PAL imprevista')
    return container(3,test[1 if test[0]<61 else 2:-1].replace(opciones+extra,opciones)
                     .replace(opciones,formula(accion)[1:-1])+b'\xa0')

def _guardar(fs,pal,ps):
    # Recorrer las ramas de voz y traducir solo donde se ve la misma comparación
    # en los CD. Los comandos de acceso a memoria y de retorno quedan intactos.
    cambios={};n_dif=n_reg=0
    azar=0
    viejo=bytes.fromhex('39c11180000cc5b2a2a0')
    dificultad=['<','11800018',40]
    resultado=['<','1180001a',2]
    reemplazos={}
    for (_,_,ga),(id,k,gb) in zip(ps,pal,strict=True):
        for (x,a),(y,b) in zip(ga,gb):
            antes=bytes.fromhex(y)
            if bytes.fromhex('1180000c') not in antes:continue
            need(a==b,'Condición de guardado invertida')
            if '11800002' in str(x):
                need("['<', {'var': '11800002'}, 2]" in str(x),'La dificultad no usa el corte de PSX')
                reemplazos[antes,'d']=_filtro(antes,dificultad)
            else:
                need(id==0x67b6 and x==['<',{'var':'1180000a'},2] and antes==viejo and
                     '0030e553' in fs,'Resultado de tarjeta no identificado')
                comprobador=Body(fs['0030e553'])
                for n in range(2,6):uno(comprobador.find(formula(['==','1180001a',n])))
                reemplazos[antes,'r']=_filtro(antes,resultado)
    for k,v in fs.items():
        if k not in ('main','005ea723','00f91637') or b'\x11\x80\x00\x0c' not in v:continue
        b=Body(v)
        ed={}
        for p in b.by:
            if b.by[p][1]>>4!=3:continue
            x=b.bytes(p)
            if b'\x11\x80\x00\x0c' not in x:continue
            i=b.by[p][4][-1]
            need((b.ident(i)==g.IF_COMMAND or b.by[i][1]>>4==5) and b.kids[i][0]==p,
                 'Guardia de voz no prevista')
            if k=='00f91637':
                need(b.bytes(b.kids[b.kids[i][1]][0])==proc('4907cc'),'Cambió el consejo tras el guardado')
                ed[p]=reemplazos[x,'r'];n_reg+=1
            else:
                ed[p]=reemplazos[x,'d'];n_dif+=1
        need(ed,'Condición PAL inaccesible')
        cambios[k]=b.change(ed)
    # La última terna de proverbios de PSX reparte el resto a la primera voz.
    pesos=[x['sorteo'] for _,_,gs in ps for x,si in gs if isinstance(x,dict)
           and 'sorteo' in x and x['sorteo'][1] in (34,67) and x['sorteo'][0] in (0,34)]
    if '0028ad89' in fs:
        need(pesos and pesos==[[0,34,100],[34,67,100]]*(len(pesos)//2),'Pesos de la terna desconocidos')
        b=Body(fs['0028ad89'])
        sorteo,registro,selector,_=b.kids[0]
        need(b.bytes(sorteo)==bytes.fromhex('6ac92b08050624923ac400') and
             b.bytes(registro)==bytes.fromhex('371100000c40b6a0') and b.ident(selector)==g.IF_COMMAND,
             'Selector aleatorio de PAL diferente')
        cambio={sorteo:b.change({b.kids[sorteo][1]:literal(pesos[0][2])})}
        sorteo2=Body(cambio[sorteo])
        ed={sorteo:sorteo2.bytes(sorteo2.kids[0][0])}
        for n,(_,hasta,_) in enumerate(pesos[:2],1):
            t=uno(b.find(formula(['<','1100000c',n])))
            ed[t]=formula(['<','1100000c',hasta])
        cambios['0028ad89']=b.change(ed)
        azar=len(pesos)//2
    else:need(not pesos,'Falta el selector de proverbios')
    return cambios,n_dif,n_reg,azar

def _textos(raw,q):
    # Los índices de todos los idiomas se mantienen. El tercer offset de la
    # cabecera apunta a la fuente que acompaña a la tabla de textos.
    s=q['strings_offset']-4
    total,ini,rel,fuente=struct.unpack_from('<4I',raw,s)
    need(ini==16 and ini<rel<fuente<total and not rel%4 and total+s==q['code_offset']-4,
         'Cabecera de texto de Mei Ling distinta')
    punteros=struct.unpack_from('<'+'I'*((rel-ini)//4),raw,s+ini)
    need(all(r>>31 and (r&0x7fffffff)<fuente-rel for r in punteros),'Índices de texto PAL no previstos')
    return s,total,rel,fuente,punteros

def _compilar(raw,pal,ps,subtitulos):
    q,fs=abrir(raw)
    cambios,dif,reg,azar=_guardar(fs,pal,ps)
    s,total,rel,fuente,ptr=_textos(raw,q)
    textos=bytearray();nuevas={}
    for ident,f,_ in pal:
        if ident not in NUEVOS or '05'+f in cambios:continue
        key='05'+f
        t=Body(fs[key])
        voz=uno(i for i in t.by if t.ident(i)==VOZ)
        v=t.kids[voz][0]
        need(t.bytes(v)==b'\x0a'+struct.pack('<I',ident),'Pista de Mei Ling distinta')
        k=uno(i for i in t.by if t.by[i][1]==14)
        # Una voz y un texto que en PAL podían pertenecer a varios idiomas
        # pasan a ser privados de la función en castellano.
        if ident not in nuevas:
            nuevas[ident]=(len(ptr)+len(nuevas),0x80000000+fuente-rel+len(textos))
            textos.extend(subtitulos[ident])
        cambios[key]=t.change({v:b'\x0a'+struct.pack('<I',NUEVOS[ident]),k:b'\x0e'+struct.pack('<H',nuevas[ident][0])})
    textos.extend(bytes(-len(textos)%4))
    extra=b''.join(struct.pack('<I',p) for ix,p in nuevas.values())
    salto=len(extra)+len(textos)
    cab=struct.pack('<4I',total+salto,16,rel+len(extra),fuente+salto)
    nuevo=bytearray(raw[:s]+cab+raw[s+16:s+rel]+extra+raw[s+rel:s+fuente]+textos+raw[s+fuente:s+total])
    c=len(nuevo)+4
    nuevo.extend(bytes(4))
    posiciones={}
    for i,r in enumerate(q['procedure_table']):
        k=r['hash']
        fn=cambios.get(k,fs[k])
        # Compartir solo los cuerpos que ya se compartían, y separar el idioma
        # que haya cambiado, sin tocar las referencias de los demás idiomas.
        clave=(r['offset'],fn)
        if clave not in posiciones:
            posiciones[clave]=len(nuevo)-c
            nuevo.extend(fn)
        struct.pack_into('>I',nuevo,8+8*i,posiciones[clave])
    struct.pack_into('<I',nuevo,c-4,len(nuevo)-c)
    main=cambios.get('main',fs['main'])
    nuevo.extend(struct.pack('<I',len(main))+main)
    need(len(nuevo)<=len(raw),'El programa de Mei Ling excede su zona')
    dst=bytes(nuevo)+bytes(len(raw)-len(nuevo))
    q2,rec=abrir(dst)
    s2,tt,rr,ff,ptr2=_textos(dst,q2)
    need(rec=={**fs,**cambios} and ptr==ptr2[:len(ptr)] and
         raw[s+rel:s+fuente]==dst[s2+rr:s2+rr+fuente-rel] and raw[s+fuente:s+total]==dst[s2+ff:s2+tt],
         'Se alteró una voz, salto o cadena ajena de Mei Ling')
    for ident,(index,_) in nuevas.items():
        i=s2+rr+(ptr2[index]&0x7fffffff)
        need(dst[i:i+len(subtitulos[ident])]==subtitulos[ident],'No se recupera el subtítulo PSX')
    return dst,dict(dificultad=dif,guardado=reg,ternas=azar,subtitulos=len(nuevas))

def _comparar(ori,antes,despues):
    # Recorrer las guardas ya recompiladas. Un sorteo se traduce a una cascada
    # de comparaciones de umbral. Comprobar los extremos acumulados de PSX.
    cortes={}
    for (p,s,ga),(id,k,gb),(nuevo,r,gc) in zip(ori,antes,despues,strict=True):
        need(nuevo==NUEVOS.get(id,id) and k==r and len(gb)==len(gc),'Cambió el orden de voz en 140.96')
        if ga and isinstance(ga[-1][0],dict) and 'sorteo' in ga[-1][0]:
            a,b,n=ga[-1][0]['sorteo']
            ga=ga[:-1]
            aleatorias=gc[len(ga):]
            need(aleatorias and len(aleatorias)<=12,'Falta la rama de sorteo de PAL')
            v=aleatorias[0][0][2:10]
            need(v in ('1100000a','1100000c'),'Registro de sorteo PAL distinto')
            umbrales=[]
            for cond,si in aleatorias:
                h=bytes.fromhex(cond)
                need(h==formula(['<',v,x:=h[-3] if h[0]==56 else h[-3]-193]),'Comparación de azar inesperada')
                umbrales.append((x,si))
            need(all(not si for x,si in umbrales[:-1]),'Rama de azar distinta')
            inferior=max((x for x,si in umbrales if not si),default=0)
            superior=umbrales[-1][0] if umbrales[-1][1] else None
            if (a,b) in ((0,34),(34,67),(67,100)):
                need(inferior==a and (superior or n)==b,'Sorteo desigual de proverbios')
            else:
                if superior is None:need(b==n,'Fin de sorteo inesperado')
                else:need(inferior*b==superior*a,'Peso de sorteo distinto')
            cortes[p]=(a,b,n)
            gc=gc[:len(ga)];gb=gb[:len(ga)]
        for (x,a),(y,b),(z,c) in zip(ga,gb,gc,strict=True):
            need(a==b==c,'Decisión invertida en una rama de guardado')
            if '1180000c' in y:
                if '11800002' in str(x):
                    need(z==_filtro(bytes.fromhex(y),['<','11800018',40]).hex(),'Corte de dificultad no traducido')
                else:need(z==formula(['<','1180001a',2]).hex() and id==0x67b6,'Código de tarjeta incorrecto')
            else:need(y==z,'Se alteró una condición de guardado ajena')
    return len(cortes)

def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    user,src=Path(user),Path(src)
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    marca=src/'source/mei.generated'
    need(not ruta.is_symlink() and not marca.exists(),'Mei Ling requiere una instalación nueva')
    tabla=_mezclador(src)
    insertar((src/'source/psx_codec_es.h').read_bytes())
    pares=_pares(psx,gc,radios,vox,decoder,codec,tabla,user)
    wavs={};textos={};pistas=[]
    for antes,nuevo,m,ms in DATOS:
        need(nuevo not in tabla and b'\x0a'+struct.pack('<I',nuevo) not in codec,
             'El sector adicional de Mei Ling está ocupado')
        ejemplos=[(p,s) for _,_,ori,dst in pares for (p,s,ga),(id,k,gb) in zip(ori,dst,strict=True) if id==antes]
        a,b=SECTORES[antes]
        need(ejemplos and all(s=={1:a,2:b} for _,s in ejemplos),'Asignación de diálogo no exclusiva')
        wavs[nuevo],textos[antes]=_preparar_voz(antes,radios,vox,decoder,ejemplos[0][0])
        for p,_ in ejemplos:
            j=p+2+int.from_bytes(radios[1][p+2:p+4],'big')
            need(radios[1][p+21:j-2]+b'\n\0'==textos[antes],'Alternativa de texto para un mismo sector')
    salida=[]
    for pc,pk,ori,dst in pares:
        i,j=intervalo(codec,pk)
        raw=codec[i:j]
        d,est=_compilar(raw,dst,ori,textos)
        need(len(raw)==len(d) and raw!=d,'Bloque de Mei Ling sin cambios o desbordado')
        codec=codec[:i]+d+codec[j:]
        nuevos=ramas_gc(codec,pk,FREC)
        est['ramas_sorteo']=_comparar(ori,dst,nuevos)
        salida.append(dict(packed=pk,psx=[pc],cambio='Mei Ling. Texto, voz y decisiones de los CD con sistema de guardado PAL.',
            inicio=i,fin=j,antes=_sha(raw),despues=_sha(d),mei_ling=True,errores_omitidos=4,
            voces=len(ori),reemplazos=sum(id in NUEVOS for id,k,g in dst),**est))
    need([sum(x[k] for x in salida) for k in ('dificultad','guardado','ternas')]==[13,2,7],
         'Recuento de correcciones de Mei Ling distinto')
    datos=ruta.read_bytes()
    cab=TIPO.pack(16,16,0,7)
    need(len(datos)==97445888 and all(datos[i*2048:i*2048+16]==cab for i in [0x68c7,0x695c]) and
         not any(datos[0x68d0*2048:0x695c*2048]),'La reserva dentro de VOX está ocupada')
    with tempfile.TemporaryDirectory(dir=ruta.parent) as td:
        tmp=Path(td)/'vox.dat'
        with tmp.open('xb') as f:
            i=0
            for antes,nuevo,m,ms in DATOS:
                trama,vistos=_reloj(datos,antes,ms,m,user/'demo_audio')
                p=nuevo*2048
                need(len(trama)<=8*2048 and p>=i,'Colisión de relojes de Mei Ling')
                f.write(memoryview(datos)[i:p]);f.write(trama)
                i=p+len(trama)
                pistas.append(dict(anterior=antes,sector_gc=nuevo,sector_psx=SECTORES[antes][0],
                    sector_psx_cd2=SECTORES[antes][1],muestras=m,ms=ms,wav='CD1/'+nombre(nuevo),
                    inicio=p,longitud=len(trama),sha256_tramo=_sha(trama),sha256_wav=_sha(wavs[nuevo]),
                    firmas_demo_revisadas=vistos))
            f.write(memoryview(datos)[i:])
        salida[0]['pistas']=pistas
        need(tmp.stat().st_size==len(datos),'VOX de Mei Ling truncado')
        with tmp.open('rb') as f:
            for pista in pistas:
                f.seek(pista['inicio'])
                need(_sha(f.read(pista['longitud']))==pista['sha256_tramo'],'Escritura de reloj incompleta')
        creados=[]
        try:
            for path,data in [(user/'psx_audio/CD1'/nombre(i),v) for i,v in wavs.items()]+[(marca,FIRMA)]:
                with path.open('xb') as f:
                    creados.append(path)
                    f.write(data)
            for p in pistas:
                need(_wav(user/'psx_audio'/p['wav'],p['ms'])==_voz(vox[1],p['sector_psx'],decoder),
                    'El WAV de Mei Ling no coincide con su CD de origen')
            os.replace(tmp,ruta)
        except Exception:
            for path in creados:path.unlink(missing_ok=True)
            raise
    verificar(user,salida)
    return codec,salida
