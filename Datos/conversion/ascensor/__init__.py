"""Ascensor, 140.85. Cambios sólo en la variante castellana del bloque PAL."""
from pathlib import Path
import io,os,struct,tempfile,wave
from voz import _contiene,_posiciones,_sha,_voz,_wav,_mezclador,need,VOZ,sf,Body
from voz.bifurcaciones import ramas_gc,ramas_psx,arbol_psx
from voz.apendice import TIPO,_ff,_firmas
from ascensor_cabecera import NOMBRE,FIRMA,insertar

CALL=0x103430
PACK=0x01029C1C
BASE=(PACK&0xffffff)*16
FREC=14085
SECTOR=42010
PAL=0x4090
MUESTRAS=116396
MS=5279
COND=['!=',['&',{'var':'11800004'},7],1]
ORIGINAL='99f430a180b32f7abc598a213f664abbda439b8b5728034d6794640638a7fde1'
SONIDO='8ccc2630aecb374d25241021c5a4fd3614b3e05ddd99e9508329414cd812ab5f'
TEXTOS=[
 'ecc07caaece38c97868898dc53680f08aace50773376b4ae13c9d38fbb6787d9',
 '1b7bd8be8c453e1da61bbb73152b6977c30009c6b523647e07111ee881f2254f',
 '7be8061f4c6191d59ba77a5de862dac5c087e75cde0e67e122af910499acbb16',
 'f7fcb1b87c3a31a38024f41bb9e90739e12d27d1c0eaced2089a117547fad702']
GC=[(0x4038,'2f7147',[]),(0x4064,'2f7148',[]),(0x4084,'ee2986',[])]


def _mensajes(radio,p):
    n=lambda i:int.from_bytes(radio[i:i+2],'big')
    fin=p+2+n(p+2)
    i=p+11
    mensajes=[]
    while i<fin-1:
        j=i+2+n(i+2)
        need(radio[i:i+2]==b'\xff\x01' and radio[i+4:i+10]==b'e\x883 \0\0'
             and i+10<j<fin and radio[j-1]==0,'Locutor del ascensor no reconocido')
        s=radio[i+10:j-1].replace(b'\x80#\x80N',b'\n')+b'\n\0'
        need(b'\x80' not in s and s.count(b'\n')<=3 and not s[:-1].count(0),
             'Control de texto no reconocido')
        mensajes.append(s)
        i=j
    need(i==fin-1,'Aviso de ascensor truncado')
    return mensajes


def _variante_x(texto):
    # La variante alternativa solo cambia el botón en la etiqueta del CD.
    firma=(7, '893812277b323c2494f09075cc2f5ae3b593dcbd42c57d8f6ebb54d1b87b7589')
    salida=bytearray(texto)
    for i in _posiciones(texto,firma):
        salida[i+1]=ord('X')
    return bytes(salida) if salida!=texto else None


def _psx(radios,vox,user,tabla,decoder):
    datos=ramas_psx(radios,CALL,FREC)
    need([s for p,s,g in datos]==[{1:41903},{1:41954},{1:42043},{1:SECTOR}] and
         [g for p,s,g in datos]==[[],[(COND,True)],[(COND,False)],[]] and
         [h for p,s,h,g in arbol_psx(radios[1],CALL,FREC)]==TEXTOS,
         'Las ramas de la lección de ascensor PSX han cambiado')
    # PSX ofrece X si (11800004 & 7) != 1 y O en la otra variante. El sonido
    # de O ya está activo. El perfil por defecto asigna este/círculo a B
    # (cancelar). No inferir el valor real del ajuste de hardware PSX.
    opcion_x=_mensajes(radios[1],datos[1][0])
    opcion_o=_mensajes(radios[1],datos[2][0])
    aviso=_mensajes(radios[1],datos[3][0])
    need(len(opcion_o)==2 and len(aviso)==1 and
         opcion_x==[opcion_o[0],_variante_x(opcion_o[1])] and
         _contiene(aviso[0],(11, 'a2ff532e87bea5b186cfe3017ce6f46e2ed927532971631f59ccb4dcc4c4714a')) and
         _contiene(aviso[0],(10, 'bccef5d51d8057c2422cd676aa067cf2ebfff685c946775bab063e19a05376cc')),
         'No se reconoce la elección de botones o el aviso')
    # El antiguo 4084 corresponde al consejo de mirar alrededor de otra
    # conversación, compartida con la misma frecuencia. Probarlo en el CD2.
    ajeno=ramas_psx(radios,0x0be6f7,FREC)
    [equivocado]=[p for p,s,g in ajeno if s.get(2)==42764]
    need(_contiene(radios[2][equivocado:equivocado+96],(16, '32c74e1c65ec4c50364a0b1ca27f0867de72f37ba5e79734ca80ed1335971685')),
         'Origen del aviso equivocado distinto al previsto')
    muestras={}
    for id_gc,cd,sector in ((0x4038,1,41903),(0x4064,1,42043),(0x4084,2,42764)):
        disco,ms,nombre=tabla[id_gc]
        v=_voz(vox[cd],sector,decoder)
        need(cd==disco and v==_wav(user/'psx_audio'/f'CD{cd}'/nombre,ms),
             f'Grabación inesperada en {id_gc:04X} del ascensor')
        muestras[sector]=_sha(v[0])
    pcm,hz,ch=_voz(vox[1],SECTOR,decoder)
    need((len(pcm),hz,ch)==(MUESTRAS*2,22050,1) and _sha(pcm)==SONIDO,
         'Muestras del aviso de alerta inesperadas')
    muestras[SECTOR]=_sha(pcm)
    return opcion_o+aviso,pcm,muestras


def _codec(codec,textos):
    need(ramas_gc(codec,PACK,FREC)==GC,'Orden de la llamada de ascensor PAL distinto')
    fin=codec.find(sf.STAMP,BASE+4)
    raw=codec[BASE:fin]
    q=sf.parse_gcx_payload(raw)
    need(len(raw)==7696 and _sha(raw)==ORIGINAL and fin%16==0,'Bloque de ascensor PAL modificado')
    inicios=sorted(set(r['offset'] for r in q['procedure_table'])|{q['code_bytes']})
    ends=dict(zip(inicios,inicios[1:]))
    indices={}
    for r in q['procedure_table']:
        h,u=r['hash'],r['offset']
        i=q['code_offset']+u
        t=Body(raw[i:q['code_offset']+ends[u]])
        leidos=[int.from_bytes(t.bytes(k)[1:],'little') for k in t.by if t.by[k][1]==14]
        if set(leidos)&{23,24,25}:indices[h]=leidos
        if h=='05ee2986':
            need(sum(v['offset']==u for v in q['procedure_table'])==1,
                 'El aviso está compartido con otro idioma')
            [voz]=[k for k in t.by if t.ident(k)==VOZ]
            x=t.kids[voz][0]
            need(t.bytes(x)==b'\x0a\x84\x40\0\0','Voz original no identificada')
            pos=i+x+1
    need(indices=={'052f7148':[23,24],'05ee2986':[25]} and pos==0x29de25-BASE,
         'Referencias de subtítulos PAL inesperadas')
    # Los punteros son LE relativos al comienzo de los textos en el mismo
    # grupo. La frase de cancelación supera su hueco por 14 bytes. Sólo
    # se cambia su inicio, aprovechando el hueco de la frase anterior.
    s=q['strings_offset']
    u32=lambda off:struct.unpack_from('<I',raw,off)[0]
    tabla=s+12
    base=s-4+u32(s+4)
    need(u32(s)==16 and base==tabla+33*4,'Directorio de cadenas del ascensor inesperado')
    refs=[u32(tabla+k*4)&0x7fffffff for k in range(33)]
    a,b,c,z=refs[23:27]
    need(refs==sorted(set(refs)) and (a,b,c,z)==(0x751,0x7cc,0x80a,0x883) and
         _contiene(raw[base+c:base+z],(7, '695333a84101d0e2f3196cfcd315ab2108c2598653f0e7ac1091f534a29a496e')) and u32(tabla+24*4)==0x80000000+b,
         'Espacio de las instrucciones PAL distinto')
    uno,dos,tres=textos
    need(len(uno)+len(dos)<=c-a and len(tres)<=z-c,'No caben los mensajes originales')
    buf=bytearray(raw)
    struct.pack_into('<I',buf,tabla+24*4,0x80000000+a+len(uno))
    buf[base+a:base+c]=(uno+dos).ljust(c-a,b'\0')
    buf[base+c:base+z]=tres.ljust(z-c,b'\0')
    struct.pack_into('<I',buf,pos,PAL)
    for k,salida in zip((23,24,25),textos,strict=True):
        offset=struct.unpack_from('<I',buf,tabla+k*4)[0]
        inicio=base+offset-0x80000000
        need(buf[inicio:inicio+len(salida)]==salida,'No se recupera el subtítulo PSX')
    ret=codec[:BASE]+bytes(buf)+codec[fin:]
    need(len(ret)==len(codec) and ramas_gc(ret,PACK,FREC)==GC[:2]+[(PAL,'ee2986',[])],
         'Se alteró el flujo de la llamada')
    return ret,[dict(offset=BASE+p,longitud=n) for p,n in
                [(tabla+24*4,4),(base+a,c-a),(base+c,z-c),(pos,4)]]


def _reloj(ogg,ms):
    p=ogg.rfind(b'OggS')
    need(ogg[:4]==b'OggS' and p>0 and ogg[p+5]&4 and
         ogg[28:35]==b'\1vorbis' and ogg[39]==1 and
         struct.unpack_from('<I',ogg,40)[0]==44100,'El reloj del ascensor no es Vorbis mono')
    final=struct.unpack_from('<Q',ogg,p+6)[0]
    need(abs(final-ms*44.1)<=1,'Duración del ascensor incorrecta')
    pcm=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(abs(len(pcm)-final*2)<=2048 and not any(pcm),'El reloj del ascensor no es silencio')


def _pista(datos,firmas):
    a=0x4084*2048
    b=PAL*2048
    c=0x40a8*2048
    cab=TIPO.pack(16,16,0,7)
    need(len(datos)==97445888 and datos[a:a+16]==cab and datos[c:c+16]==cab,
         'Límites PAL de la voz del ascensor incorrectos')
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t','5.279',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    _reloj(ogg,MS)
    need(len(ogg)<=8192,'Reloj del ascensor demasiado largo')
    vistos=_firmas(firmas,ogg)
    # Pista nueva sólo para el aviso. Conservar los tiempos de transporte y
    # la pista de labios PAL. La única marca del parlamento ocupa el audio
    # completo en unidades de 1/300 s, como en la integración de Discovery.
    marca=struct.pack('<6I',20,0,1092,0x35d30d,20,0)+bytes(8)
    ticks=MUESTRAS*300//22050
    recibidos=0
    partes=[]
    idiomas=[]
    i=a
    while i+16<=b:
        tipo,n,tick,l=TIPO.unpack_from(datos,i)
        need(n>=16 and not n%16 and i+n<=b,'Paquete GC de ascensor fuera de límites')
        trozo=datos[i:i+n]
        if tipo==1 and l>8:
            need(l<=n-16 and tick==0,'Temporizador PAL inesperado')
            _reloj(trozo[16:16+l],4006)
            pad=bytes(-len(ogg)%16)
            trozo=TIPO.pack(1,16+len(ogg)+len(pad),tick,len(ogg))+ogg+pad
            recibidos+=1
        elif tipo&0xffff==6:
            need(tick==l==0 and trozo[16:]==marca,'Sin marca única de Campbell')
            idiomas.append(tipo>>16)
            trozo=trozo[:24]+struct.pack('<I',ticks)+trozo[28:]
        partes.append(trozo)
        i+=n
        if tipo==240:break
    extra=b''.join(partes)
    need(len(partes)==19 and tipo==240 and recibidos==1 and idiomas==[1,3,2,4,5,7]
         and not any(datos[i:c]) and len(extra)<=c-b,
         'Sector reservado al ascensor ocupado o no delimitado')
    return b,extra,vistos,ticks


def preparar(radios,vox,codec,user,src,decoder):
    """Genera WAV y reloj en la instalación nueva. El llamante publica el CODEC."""
    user,src=Path(user),Path(src)
    shared=user/'mods/SpanishCodec_ES/shared'
    ruta=shared/'vox.dat'
    wav=user/'psx_audio/CD1'/NOMBRE
    marca=src/'source/ascensor.generated'
    need(not marca.exists() and not wav.exists() and not ruta.is_symlink(),
         'El aviso del ascensor necesita una instalación nueva')
    tabla=_mezclador(src)
    need(PAL not in tabla and b'\x0a'+PAL.to_bytes(4,'little') not in codec,
         'El sector reservado al ascensor está referenciado')
    insertar((src/'source/psx_codec_es.h').read_bytes())
    textos,pcm,muestras=_psx(radios,vox,user,tabla,decoder)
    pal,tramos=_codec(codec,textos)
    data=ruta.read_bytes()
    i,extra,firmas,ticks=_pista(data,user/'demo_audio')
    with io.BytesIO() as salida:
        with wave.open(salida,'wb') as f:
            f.setparams((1,2,22050,MUESTRAS,'NONE',''))
            f.writeframes(pcm)
        nuevo=salida.getvalue()
    pista=dict(sector_psx=SECTOR,sector_gc=PAL,ms=MS,muestras=MUESTRAS,
               wav='CD1/'+NOMBRE,sha256_wav=_sha(nuevo),inicio=i,longitud=len(extra),
               sha256_tramo=_sha(extra),fin_300hz=ticks,firmas_demo_revisadas=firmas)
    info=dict(ok=True,call=CALL,frecuencia=FREC,packed=PACK,procedimiento='05ee2986',
              detalle='Aviso de alerta y evasión del CD1. Se conserva la variante de cancelar con círculo.',
              sector_anterior=0x4084,cd_anterior=2,sector_psx_anterior=42764,
              condicion_x=COND,cancelar='O',sector_boton=42043,ajuste_psx_dinamico=False,
              subtitulos_psx=3,pcm_psx=muestras,pistas=[pista],cambios=tramos,
              sha256_antes=_sha(codec),sha256_despues=_sha(pal))
    with tempfile.TemporaryDirectory(dir=shared) as td:
        tmp=Path(td)/'vox.dat'
        with tmp.open('xb') as f:
            f.write(memoryview(data)[:i])
            f.write(extra)
            f.write(memoryview(data)[i+len(extra):])
        need(tmp.stat().st_size==len(data),'Ha cambiado el tamaño de VOX')
        with tmp.open('rb') as f:
            f.seek(i)
            need(f.read(len(extra))==extra,'Error al escribir el temporizador')
        creados=[]
        try:
            for file,buf in [(wav,nuevo),(marca,FIRMA)]:
                with file.open('xb') as f:
                    creados.append(file)
                    f.write(buf)
            need(_wav(wav,MS)==(pcm,22050,1),'Difiere el audio del aviso')
            os.replace(tmp,ruta)
        except Exception:
            for path in creados:path.unlink(missing_ok=True)
            raise
    return pal,info
