"""Conversión de las consultas y las ofertas de 141.52 desde RADIO y VOX de ambos CD."""
import io,os,struct,tempfile,wave
from pathlib import Path
from historia.gcl import Body,formula,proc,block,option,PROG,need,g,gate
from tramo1.camion import CAJAS
from . import _contiene,VOZ,_voz,_wav,_sha,_mezclador
from .guion import abrir,compilar,intervalo,uno
from .apendice import TIPO,_ff,_firmas
from .bifurcaciones import ramas_psx,ramas_gc
from .camaras import vincular

CANAL=14152
MERYL=0x21077d2c
REX=(0x1f0870ad,0x1d08ae79)
ACTOR=bytes.fromhex('0dd335')
EQUIPO='1180012e'
ARMA='1180012c'


def _voz_psx(datos,r):
    n=lambda i:int.from_bytes(datos[i:i+2],'big')
    p=r[0];i=p+11;j=p+2+n(p+2)
    need(datos[i:i+2]==b'\xff\x01' and datos[i+4:i+6]==b'\x33\xaf' and
         i+2+n(i+2)==j-1 and datos[j-2:j]==bytes(2),'Intervención de Nastasha no reconocida')
    t=datos[i+10:j-2].replace(b'\x80#\x80N',b'\n')
    need(b'\x80' not in t and not t.count(0) and t.count(b'\n')<=1,'Paginación imprevista en 141.52')
    return t+b'\n\0'


def _actriz(raw,k,antes,texto,muestra):
    """Cambia solo el ID de voz y el texto español de la misma interlocutora."""
    q,fs=abrir(raw)
    b=Body(fs[k]);u=uno(i for i in b.by if b.ident(i)==VOZ)
    voz=b.kids[u][0]
    idx=uno(i for i in b.by if b.by[i][1]==14)
    n=int.from_bytes(b.bytes(idx)[1:],'little')
    need(b.bytes(voz)==b'\x0a'+antes.to_bytes(4,'little') and b'\x06'+ACTOR in b.src
         and k.startswith('05'),'Locutor o voz distinta en 141.52')
    # La expresión in situ tiene un token 0A y cuatro bytes LE.
    fs[k]=b.change({voz:b'\x0a'+(antes+4).to_bytes(4,'little')})
    s=q['strings_offset']
    u32=lambda off:struct.unpack_from('<I',raw,off)[0]
    tabla=s+12;base=s-4+u32(s+4)
    start=base+(u32(tabla+4*n)&0x7fffffff)
    end=base+(u32(tabla+4*n+4)&0x7fffffff)
    need(tabla+4*(n+2)<=base<=start<end<=q['code_offset'] and
         _contiene(raw[start:end],muestra) and len(texto)<=end-start and raw[end-1]==0,
         'Sin espacio seguro para el aviso de Nastasha')
    for num in range((base-tabla)//4):
        if num!=n:need(not start<=base+(u32(tabla+4*num)&0x7fffffff)<end,
                       'Otro índice comparte el subtítulo de 141.52')
    nuevo=raw[:start]+texto.ljust(end-start,b'\0')+raw[end:]
    # Estos procedimientos comparten cuerpo con los demás idiomas. Publicar
    # otro cuerpo al final de la sección de código solo en el índice español.
    indice=uno(i for i,row in enumerate(q['procedure_table']) if row['hash']==k)
    pos=q['main_length_offset'];nueva=fs[k]
    need(q['trailing_bytes']>=len(nueva),'Espacio de CODEC insuficiente')
    buf=bytearray(nuevo[:pos]+nueva+nuevo[pos:-len(nueva)])
    struct.pack_into('>I',buf,8+8*indice,q['code_bytes'])
    struct.pack_into('<I',buf,q['code_offset']-4,q['code_bytes']+len(nueva))
    need(abrir(bytes(buf))[1]==fs,'Cambió otra función al separar el diálogo en castellano')
    return bytes(buf)


def _ogg(ogg,ms):
    p=ogg.rfind(b'OggS')
    need(ogg[:4]==b'OggS' and p>0 and ogg[p+5]&4 and ogg[28:35]==b'\1vorbis'
         and ogg[39]==1 and struct.unpack_from('<I',ogg,40)[0]==44100,'El reloj de 141.52 no es Vorbis mono')
    n=struct.unpack_from('<Q',ogg,p+6)[0]
    need(abs(n-ms*44.1)<=1,'Duración de 141.52 distinta')
    pcm=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(abs(len(pcm)-n*2)<=2048 and not any(pcm),'Reloj con sonido en 141.52')


def _sector(data,old,final,ant,ms,nm,firmas):
    a=old*2048;b=(old+4)*2048;c=final*2048
    cab=TIPO.pack(16,16,0,7)
    need(len(data)==97445888 and data[a:a+16]==data[c:c+16]==cab,'Límites de VOX distintos en 141.52')
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{ms/1000:.3f}',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    _ogg(ogg,ms)
    need(len(ogg)<=8192,'Reloj de 141.52 demasiado largo')
    vistos=_firmas(firmas,ogg)
    ticks=nm*300//22050
    recibidos=0;partes=[];idiomas=[]
    i=a
    while i+16<=b:
        tipo,n,tick,l=TIPO.unpack_from(data,i)
        need(n>=16 and not n%16 and i+n<=b,'Paquete de 141.52 fuera de límites')
        trozo=data[i:i+n]
        if tipo==1 and l>8:
            need(l<=n-16 and tick==0,'Reloj PAL imprevisto')
            _ogg(trozo[16:16+l],ant)
            pad=bytes(-len(ogg)%16)
            trozo=TIPO.pack(1,16+len(ogg)+len(pad),tick,len(ogg))+ogg+pad
            recibidos+=1
        elif tipo&0xffff==6:
            marca=struct.pack('<6I',20,12,936 if old==0x8f50 else 600,0x35d30d,20,0)+bytes(8)
            need(tick==l==0 and trozo[16:]==marca,'Sin marca única de Nastasha')
            idiomas.append(tipo>>16)
            trozo=trozo[:24]+struct.pack('<I',ticks)+trozo[28:]
        partes.append(trozo)
        i+=n
        if tipo==240:break
    extra=b''.join(partes)
    need(len(partes)==19 and tipo==240 and recibidos==1 and idiomas==[1,3,2,4,5,7]
         and not any(data[i:c]) and len(extra)<=c-b,'No hay hueco libre para 141.52')
    return b,extra,vistos,ticks


def _publicar(user,src,codec,tabla,meryl,liquid):
    from nastasha_cabecera import NOMBRE,FIRMA,insertar
    user,src=Path(user),Path(src)
    shared=user/'mods/SpanishCodec_ES/shared'
    ruta=shared/'vox.dat'
    wav=user/'psx_audio/CD1'/NOMBRE
    marca=src/'source/nastasha.generated'
    need(not marca.exists() and not wav.exists() and not ruta.is_symlink(),
         'Los avisos de 141.52 necesitan una instalación nueva')
    insertar((src/'source/psx_codec_es.h').read_bytes())
    destino=io.BytesIO()
    with wave.open(destino,'wb') as f:
        f.setparams((1,2,22050,len(meryl)//2,'NONE',''))
        f.writeframes(meryl)
    nuevo=destino.getvalue()
    otra='CD2/00428.wav'
    need(tabla[0x8f21]==(2,3064,'00428.wav') and _wav(user/'psx_audio'/otra,3064)==(liquid,22050,1),
         'La voz de Liquid no coincide con el sector del CD2')
    data=ruta.read_bytes();pistas=[];cambios=[]
    for old,final,ant,ms,sector,pcm,archivo,huella in (
        (0x8f50,0x8f5c,3326,2066,76586,meryl,'CD1/'+NOMBRE,_sha(nuevo)),
        (0x95ac,0x95b7,2309,3064,64336,liquid,otra,_sha((user/'psx_audio'/otra).read_bytes()))):
        need(old+4 not in tabla and b'\x0a'+(old+4).to_bytes(4,'little') not in codec,
             'El sector de 141.52 está ocupado')
        i,extra,firmas,ticks=_sector(data,old,final,ant,ms,len(pcm)//2,user/'demo_audio')
        cambios.append((i,extra))
        pistas.append(dict(sector_psx=sector,sector_gc=old+4,ms=ms,muestras=len(pcm)//2,
                           wav=archivo,sha256_wav=huella,inicio=i,longitud=len(extra),
                           sha256_tramo=_sha(extra),fin_300hz=ticks,firmas_demo_revisadas=firmas))
    with tempfile.TemporaryDirectory(dir=shared) as td:
        tmp=Path(td)/'vox.dat'
        with tmp.open('xb') as f:
            start=0
            for i,extra in cambios:
                f.write(memoryview(data)[start:i]);f.write(extra);start=i+len(extra)
            f.write(memoryview(data)[start:])
        need(tmp.stat().st_size==len(data),'Ha cambiado el tamaño de VOX')
        with tmp.open('rb') as f:
            for i,extra in cambios:
                f.seek(i)
                need(f.read(len(extra))==extra,'Error al escribir el reloj de 141.52')
        creados=[]
        try:
            for file,buf in [(wav,nuevo),(marca,FIRMA)]:
                with file.open('xb') as f:
                    creados.append(file)
                    f.write(buf)
            need(_wav(wav,2066)==(meryl,22050,1),'Difiere el audio de Meryl')
            os.replace(tmp,ruta)
        except Exception:
            for file in creados:file.unlink(missing_ok=True)
            raise
    return pistas

# Funciones de familia y bloques especiales de esta revisión. Se valida cada
# relación por los sectores de voz, por las pruebas de estado y por el tipo de uso.
PARES=((0x10ffc3,0x1606e394),(0x1150d8,0x1b070f5b),(0x11ec5d,0x1d07440d),
       (0x129699,MERYL),(0x1333f9,0x1c07be96),(0x13d27b,0x2207f4e5),
       (0x148ec7,0x1d083727),(0x1543c4,REX[0]),(0x160287,REX[1]),
       (0x199468,0x15068d9d),(0x19fc19,0x0306b773),(0x1983da,0x040913e4))


def _equipo(tabla,ps,pk):
    k='main' if pk==0x15068d9d else '00628ec6'
    b=Body(tabla[k])
    c=Body(tabla['003e7526'])
    # El selector PAL repite el índice de la caja 2 y pierde el de la caja 3.
    def caja(e,a,b,c,marca):
        return ['&&',['||',['||',['==',e,a],['==',e,b]],['==',e,c]],['!',0,marca]]
    def primera(e,a,marca):return ['&&',['==',e,a],['!',0,marca]]
    guardas=[q for _,_,r in ps for q,v in r if v]
    test=caja({'var':'1180001e'},2,3,4,{'var':'1407023b'})
    need(test in guardas and CAJAS=={2:16,3:22,4:23},'No se han identificado las tres cajas de PSX')
    def serie(a,b,c):return formula(caja(EQUIPO,a,b,c,'1404007a'))
    mal=uno(b.find(serie(16,22,22)))
    bien=serie(*(CAJAS[x] for x in (2,3,4)))
    jobs={mal:bien}
    # En PSX se consulta FA-MAS si se lleva equipada y falta la explicación.
    # En PAL otra condición por modo anulaba la respuesta.
    need(primera({'var':'1180001c'},1,{'var':'1407023a'}) in guardas,'FA-MAS ausente en RADIO')
    famas=primera(ARMA,18,'14040079')
    anterior=uno(b.find(formula(['&&',famas,['!=','11800018',10]])))
    jobs[anterior]=formula(famas)
    if pk==0x15068d9d:
        # El almacén usa dos veces PSG1. Mantener el PSG1-T de GameCube como
        # en las otras 17 copias, aprovechando el segundo término repetido.
        def psg(i):return formula(['&&',['||',['==',ARMA,4],['==',ARMA,i]],['!',0,'14070079']])
        jobs[uno(b.find(psg(4)))]=psg(19)
    need(primera({'var':'1180001e'},15,{'var':'1401023c'}) in guardas
         and c.src==block(proc('6290bc'),proc('6290bd')),'Tranquilizante PSX distinto')
    salvado=b.change(jobs)
    need(Body(salvado).find(bien) and Body(salvado).find(formula(famas)),
         'Cambió la consulta de equipo al escribir')
    return {k:salvado,'003e7526':block(proc('6290bc'))}


def _fases(tabla,pk,ps):
    jobs={}
    if pk==0x040913e4:
        # El registro de Stinger es el del actor de las torres en ambos juegos.
        from tramo2 import V
        b=Body(tabla['main'])
        primera=uno(b.find(proc('2df053')))
        consejo=uno(b.find(proc('4b5830')))
        need(b.kids[b.by[consejo][4][-1]][:2]==[primera,consejo] and
             ps[2][2]==ps[1][2]+[(['>',{'var':'1180002a'},0],True)] and
             V['1180002a']=='218002d8e5c8','Cambió el aviso de cámaras pistola')
        jobs['main']=b.change({consejo:gate(['>',V['1180002a'],0],proc('4b5830'))})
    if pk==0x0306b773:
        b=Body(tabla['main'])
        p=uno(b.find(proc('0743a4')))
        need(b.kids[b.by[p][4][-1]][:2]==[p,uno(b.find(proc('0743a5')))] and
             len(ps)==3 and ps[1][2]==[({'var':'14050242'},False)],'Aviso del lavabo distinto')
        jobs['main']=b.change({p:b''})
    if pk==0x1d07440d:
        b=Body(tabla['main'])
        j=uno(b.find(formula(['==','118015b4',10])))
        padre=b.by[j][4][-1]
        q,caso,extra,fin=b.kids[padre]
        rango=['&&',['<=',66,{'var':'1100000a'}],['<',{'var':'1100000a'},67]]
        need(all((rango,True) in x[2] for x in ps[1:7]) and (rango,False) in ps[7][2]
             and b.bytes(caso)==block(proc('ba16c5')) and b.bytes(extra)==option('e',block(proc('c31a9d')))
             and len(b.find(formula(['&&',['<=',75,PROG],['<',PROG,76]])))==1,
             'El selector del tanque no corresponde a PSX')
        jobs['main']=b.change({padre:proc('ba16c5')})
    if pk==MERYL:
        # Una vez agotados los dos primeros grupos de conversaciones de PSX
        # se entra en el tercero, sin sorteo ni repetición del primero.
        k='00aa3921';b=Body(tabla[k])
        a=uno(b.find(formula(['<=','12000081',5])))
        c=uno(b.find(formula(['<=','1200007c',3])))
        ult=b.kids[b.by[a][4][-1]][-2]
        need(b.bytes(ult)[2:3]==b'e' and
             ps[49][2][-3:]==[(['<=',{'var':'12000234'},5],False),(['<=',{'var':'12000230'},3],False),
                              (['==',{'var':'12000232'},0],True)] and
             len(b.find(proc('2368ce')))==2 and len(b.find(proc('50f75e')))==1 and
             b.by[c][4][-2]==b.by[a][4][-1],'Orden de temas de Meryl distinto')
        jobs[k]=b.change({ult:option('e',block(proc('50f75e')))})
    if pk==REX[0]:
        k='00aa3925';b=Body(tabla[k])
        # En las consultas repetidas, el tercer tema ya no se sortea cuando
        # se han agotado los tres contadores de conversación.
        a=uno(b.find(bytes.fromhex('6ac92b08050624923ac400')))
        t=uno(b.find(formula(['<','1100000c',2])))
        condicion=b.by[t][4][-1]
        otro=b.kids[b.by[t][4][-2]][-2]
        need(b.bytes(otro)==option('e',block(proc('c5211d'))) and
             b.bytes(b.kids[condicion][1])==block(proc('6da6b3')) and
             ({'sorteo':[0,50,100]},True) in ps[73][2] and
             ({'sorteo':[50,100,100]},True) in ps[81][2],
             'Alternativas de REX distintas')
        jobs[k]=b.change({a:b.bytes(a)[:-2]+b'\xc3\0',condicion:b'',otro:option('e',block(proc('6da6b3')))})
    return jobs


def _plegar(filas):
    # La presentación dispone de dos retratos según la fase y una única
    # grabación en ramas opuestas. No se suprime ningún retrato al convertir.
    salida=[]
    for ident,_,cond in filas:
        if ident==0x87f5 and cond and not cond[-1][1]:
            need(salida and salida[-1]==(ident,cond[:-1]+[(cond[-1][0],True)]),
                 'Las presentaciones de 141.52 ya no son complementarias')
            salida.pop();cond=cond[:-1]
        salida.append((ident,cond))
    return salida


def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    user,src=Path(user),Path(src)
    fuente={(x['call'],x['modo']) for x in psx if x['frecuencia']==CANAL}
    destino={(x['packed'],x['modo']) for x in gc if x['frecuencia']==CANAL}
    cam=[x for x in vincular(psx,gc,user) if x['frecuencia']==CANAL]
    pares=list(PARES)+[(x['call'],x['packed']) for x in cam]
    need(len(pares)==20 and len({pk for pc,pk in pares})==20,'Número de guiones 141.52 distinto')
    tabla=_mezclador(src)
    pcm={};pal={}
    def original(ps):
        cd,s=next(iter(ps[1].items()))
        if (cd,s) not in pcm:pcm[cd,s]=_voz(vox[cd],s,decoder)
        return pcm[cd,s]
    def reproducido(id):
        if id not in pal:
            cd,ms,f=tabla[id]
            pal[id]=_wav(user/'psx_audio'/f'CD{cd}'/f,ms)
        return pal[id]
    entrada=codec;registros=[]
    for pos,(pc,pk) in enumerate(pares):
        modo='b' if pos<9 else 'o'
        need((pc,modo) in fuente and (pk,modo) in destino,'Falta registro de 141.52 en los escenarios')
        ps=ramas_psx(radios,pc,CANAL)
        ant=ramas_gc(codec,pk,CANAL)
        i,j=intervalo(codec,pk);raw=codec[i:j];q,fs=abrir(raw)
        jobs=_fases(fs,pk,ps)
        if pk not in (0x0306b773,0x040913e4):
            need([x[0] for x in ant if x[0] in (0x90ba,0x90ae)]==[0x90ba,0x90ae],
                 'Cambia la llamada del tranquilizante')
            for k,v in _equipo(fs,ps,pk).items():
                need(k not in jobs,'Se solapan cambios de 141.52');jobs[k]=v
        nuevo=compilar(raw,jobs)
        if pk in (MERYL,*REX):
            indice=1 if pk==MERYL else 7
            t=_voz_psx(radios[1],ps[indice])
            need(t==_voz_psx(radios[2],ps[indice]),'Texto distinto entre CD')
            datos=original(ps[indice])
            if pk==MERYL:
                need(ps[1][1]=={1:76586} and len(datos[0])==91112 and
                     _sha(datos[0])=='3b353dde836e5a7381d6b51abbabb6743c95f8e63644440e9cec3a345236edc9' and
                     _contiene(t,(5, 'b92e5accec61adf7bf9c466ac3879c81150da097803037a57bfc647e4b3acfac')),'No se reconoce la confirmación de Meryl')
                pal[0x8f54]=datos
                nuevo=_actriz(nuevo,'050ce200',0x8f50,t,(24, '089558bd86edbf644765126dcceb214696cb027f36de32d2dd5c5a08cec767d5'))
            else:
                need(ps[7][1]=={2:64336} and datos==reproducido(0x8f21) and _contiene(t,(14, '0d56210df7325e4e7181bf1ffd814c705e86b55377309bbc179cc905dd4cd86f')),
                     'Aviso de Liquid distinto')
                pal[0x95b0]=datos
                nuevo=_actriz(nuevo,'052333c8',0x95ac,t,(16, '8ee009481555571eb498434d8ea06362d6c576d63c5a1fe048d38fc0c73e7697'))
        need(raw!=nuevo and len(nuevo)==j-i,'Bloque de 141.52 alterado')
        codec=codec[:i]+nuevo+codec[j:]
        salida=_plegar(ramas_gc(codec,pk,CANAL))
        need(len(salida)==len(ps),f'Orden de consejos PSX distinto en {pc:06X} ({len(salida)} de {len(ps)})')
        if pk==0x040913e4:
            need(salida[2][0]==0x8c0f and salida[2][1]==salida[1][1]+[(formula(['>','218002d8e5c8',0]).hex(),True)],
                 'El aviso de cámaras ya no comprueba los misiles')
        for n,(r,(id,ruta)) in enumerate(zip(ps,salida,strict=True)):
            v=original(r)
            if id==0x9573:
                # La primera vez GC concatena las dos frases. En las siguientes
                # la segunda sigue teniendo una entrada propia.
                need(pk in REX and n==4 and salida[n+1][0]==0x959d and
                     ruta[-1]==(formula(['!',0,'14040086']).hex(),True) and
                     salida[n+1][1]==ruta[:-1]+[(ruta[-1][0],False)] and
                     r[2][-1]==(['!',0,{'var':'14070267'}],True) and ps[n+1][2]==r[2][:-1],
                     'REX no conserva la secuencia de primera consulta')
                v=(v[0]+original(ps[n+1])[0],v[1],v[2])
            need(v==reproducido(id),f'Voz de Nastasha distinta en {pc:06X}/{n}')
        registros.append(dict(packed=pk,psx=[pc],cambio='Consulta de Nastasha en 141.52',
                         inicio=i,fin=j,antes=_sha(raw),despues=_sha(nuevo),
                         voces_contrastadas=len(ps),modo=modo,
                         sensores=[x for x in cam if x['packed']==pk]))
    # Las demás órdenes de esta frecuencia no necesitan alterar el programa.
    # Exigir para cada una un único destino del mismo uso y con idéntico PCM
    # en todas las intervenciones. Compartir vocalización no demuestra el estado.
    sin_editar=[]
    ps_otros=sorted({c for c,m in fuente}-{c for c,k in pares})
    gc_otros=sorted({k for k,m in destino}-{k for c,k in pares})
    def firma(voz):
        pcm,f,c=voz
        return _sha(pcm),f,c
    huellas={k:[firma(reproducido(id)) for id,r in _plegar(ramas_gc(codec,k,CANAL))] for k in gc_otros}
    for c in ps_otros:
        # El escenario registra 141.52, pero en Mantis y el alto horno
        # el encabezado interno del propio CD conserva otro número.
        cab={0x1a042e:14085,0x1a1ff0:14252}.get(c,CANAL)
        voces=ramas_psx(radios,c,cab)
        usos=sorted(m for x,m in fuente if x==c)
        registros_pcm=[firma(original(x)) for x in voces]
        [k]=[k for k,v in huellas.items() if v==registros_pcm and all((k,m) in destino for m in usos)]
        sin_editar.append(dict(call=c,packed=k,frecuencia=CANAL,cabecera_psx=cab,modos=usos,voces_contrastadas=len(voces)))
    need(len(sin_editar)==12 and {x['packed'] for x in sin_editar}==set(gc_otros),
         'Audio de 141.52 sin referencia')
    registros[0]['sin_editar']=sin_editar
    pistas=_publicar(user,src,entrada,tabla,pal[0x8f54][0],pal[0x95b0][0])
    for pk,pista in zip((MERYL,REX[0]),pistas,strict=True):
        uno(x for x in registros if x['packed']==pk)['pistas']=[pista]
    return codec,registros
