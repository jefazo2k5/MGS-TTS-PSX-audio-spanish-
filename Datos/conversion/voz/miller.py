"""Recupera el cuarto consejo de Miller y su cuarta opción de sorteo."""
import struct,os,io,wave,tempfile,re
from pathlib import Path
from historia.gcl import Body,proc,formula,command,block,option,literal,g,need
from .guion import abrir,intervalo,uno
from . import VOZ,_sha,_voz,_wav,_mezclador
from .bifurcaciones import ramas_gc,ramas_psx
from .apendice import TIPO,_ff,_firmas

PC=0x099e3a
PK=0x030add1a
PAL=0xb561
FREC=14180
NUEVA='40f0a6'

def _texto(d,p):
    n=lambda i:int.from_bytes(d[i:i+2],'big')
    fin=p+2+n(p+2)
    need(d[p:p+2]==b'\xff\x02' and d[p+8]==128 and p+9+n(p+9)==fin,
         'Miller. Estructura de la voz de origen distinta')
    i=p+11
    salida=[]
    while i<fin-1:
        j=i+2+n(i+2)
        need(d[i:i+2]==b'\xff\x01' and d[i+4:i+10]==b'l"\x9c\xc0\0\0'
             and i+10<j<fin and d[j-1]==0,'Miller. Página de texto inesperada')
        s=d[i+10:j-1].replace(b'\x80#\x80N',b'\n')+b'\n\0'
        need(s.count(b'\n')<=3 and b'\x80' not in s and b'\0' not in s[:-1],'Subtítulos PSX no admitidos')
        salida.append(s)
        i=j
    need(len(salida)==3 and i==fin-1 and d[i]==0,'Miller. Texto incompleto')
    return salida

def _origen(radios):
    p=ramas_psx(radios,PC,FREC)
    need(len(p)==9 and p[4][1]==p[8][1]=={1:90459,2:75626},'El aviso de Miller ha cambiado')
    inicial=['==',{'var':'1100000e'},0]
    prev=[(inicial,False)]
    for i in range(4):
        cond=['==',{'var':'12000210'},i+1]
        need(p[i+1][2]==prev+[(cond,True)],'Orden desconocido de los consejos de PSX')
        prev.append((cond,False))
    for i in range(4):
        need(p[i+5][1]==p[i+1][1] and p[i+5][2]==prev+[({'sorteo':[25*i,25*i+25,100]},True)],
             'Miller. Pesos de sorteo distintos')
    textos=_texto(radios[1],p[4][0])
    for cd in (1,2):
        r=radios[cd]
        need(all(_texto(r,p[k][0])==textos for k in (4,8)) and
             r[PC:p[1][0]].count(bytes.fromhex('300b120002100207310b3100'))==1 and
             r[PC:p[1][0]].count(bytes.fromhex('301112000210120002100201310431143100'))==1,
             'Miller. La marca de repetición o los subtítulos no coinciden')
    return p,textos

def _entrada(main):
    b=Body(main)
    contador='120000a8';sorteo='1100000c'
    need(len(b.find(formula(['<',contador,7])))==1 and
         len(b.find(bytes.fromhex('3c120000a8120000a8c2a4b6a0')))==1,'Miller. Contador inesperado')
    sec=uno(b.find(formula(['==',contador,1])))
    decision=b.by[sec][4][-1]
    sub=b.kids[decision]
    need(len(sub)==6 and b.ident(decision)==g.IF_COMMAND and
         b.bytes(sub[3])==option('i',formula(['==',contador,3]),block(proc('40f0a5'))),
         'Miller. Se desconoce la selección inicial')
    azar=uno(b.find(bytes.fromhex('6ac92b08050624923ac400')))
    opciones=b.kids[b.by[azar][4][-1]]
    need(opciones[0]==azar and b.bytes(opciones[1])==bytes.fromhex('371100000c40b6a0') and
         b.bytes(b.kids[opciones[2]][-2])==option('e',block(proc('40f0a5'))),
         'Miller. Sorteo original inesperado')
    # El último else if nuevo precede a la rama original de azar. Al sortear,
    # el rango aleatorio pasa de 0..2 a 0..3, sin cambiar la fuente PAL.
    ed={sub[3]:b.bytes(sub[3])+option('i',formula(['==',contador,4]),block(proc(NUEVA))),
        azar:b.bytes(azar)[:-2]+literal(4)+b'\0',
        b.kids[opciones[2]][-2]:option('i',formula(['<',sorteo,3]),block(proc('40f0a5')))+option('e',block(proc(NUEVA)))}
    nuevo=b.change(ed)
    need(not Body(nuevo).opaque,'Miller. Selector ilegible')
    return nuevo

def _grupo(d,textos):
    q,t=abrir(d)
    s=q['strings_offset']
    u32=lambda p:struct.unpack_from('<I',d,p)[0]
    tabla=s+12
    b=s-4+u32(s+4);m=s-4+u32(s+8)
    need(b==tabla+4*110 and m<q['code_offset'] and d[m-8:m]==b'\0FON\0\0\0\0',
         'Miller. Tabla de textos distinta')
    lecturas=set()
    for f in t.values():
        it=Body(f)
        need(not it.opaque,'Miller. Procedimiento desconocido')
        lecturas.update(int.from_bytes(it.bytes(j)[1:],'little') for j in it.by if it.by[j][1]==14)
    # Las rutinas castellanas activas leen 96..109 y 73. Los índices 74..79
    # de la tabla anterior no tienen lector en ningún idioma de este bloque.
    need(not lecturas.intersection(range(74,80)) and set(range(96,110))<=lecturas,
         'Miller. Alguien usa las cadenas de reserva')
    antiguos=[v&0x7fffffff for v in struct.unpack_from('<110I',d,tabla)]
    need(antiguos==sorted(set(antiguos)) and not antiguos[0],'Índices anteriores repetidos')
    antiguos.append(m-7-b)
    cadenas=[d[b+i:b+j] for i,j in zip(antiguos,antiguos[1:])]
    need(all(x.endswith(b'\0') for x in cadenas),'Tabla de texto no terminada')
    cadenas[74:80]=textos+[b'\0']*3
    directorio=bytearray();contenido=bytearray()
    for x in cadenas:
        directorio+=struct.pack('<I',0x80000000+len(contenido))
        contenido+=x
    ahorro=m-7-b-len(contenido)
    need(ahorro>0,'Miller. Faltan bytes para los rótulos')
    contenido+=bytes(ahorro%16);ahorro-=ahorro%16
    # Conservamos todas las funciones existentes, incluidas las versiones de
    # rostro de la primera llamada. Los subtítulos nuevos apuntan a 74,75,76.
    modelo=Body(t['0540f0a3'])
    v=uno(i for i in modelo.by if modelo.ident(i)==VOZ)
    ide,id2,subt,_=modelo.kids[v]
    pagina=modelo.bytes(modelo.kids[subt][0])
    need(pagina.endswith(bytes.fromhex('0e600000')) and modelo.bytes(ide)==b'\x0a\x4f\xb5\0\0' and
         modelo.bytes(id2)==b'\x01\x97\x07','Plantilla de Miller distinta')
    paginas=block(*(pagina[:-3]+bytes((i,0,0)) for i in (74,75,76)))
    llamada=modelo.change({ide:b'\x0a'+PAL.to_bytes(4,'little'),subt:paginas})
    need(not Body(llamada).opaque and len(llamada)==89,'Miller. Rutina de texto ilegible')
    cod=d[q['code_offset']:q['main_length_offset']]+llamada
    main=_entrada(t['main'])
    tabla_proc={x['hash']:x['offset'] for x in q['procedure_table']}
    need(not any(k[2:]==NUEVA for k in tabla_proc),'Procedimiento de Miller ya ocupado')
    for lang in ('01','02','03','04','05','07'):
        tabla_proc[lang+NUEVA]=q['code_bytes']
    out=bytearray(d[:4])
    for clave,pos in sorted(tabla_proc.items()):out+=struct.pack('>II',int(clave,16),pos)
    out+=bytes(8)+struct.pack('<4I',u32(s-4)-ahorro,u32(s),u32(s+4),u32(s+8)-ahorro)
    out+=directorio+contenido+d[m-7:q['code_offset']-4]
    out+=struct.pack('<I',len(cod))+cod+struct.pack('<I',len(main))+main
    need(len(out)<=len(d),'Miller. No cabe la cuarta respuesta en el programa PAL')
    salida=bytes(out).ljust(len(d),b'\0')
    nuevo,funciones=abrir(salida)
    s2=nuevo['strings_offset'];b2=s2-4+struct.unpack_from('<I',salida,s2+4)[0]
    for i in lecturas|{74,75,76}:
        off=b2+(struct.unpack_from('<I',salida,s2+12+4*i)[0]&0x7fffffff)
        need(salida[off:off+len(cadenas[i])]==cadenas[i],'Miller. Texto desplazado')
    need(all(funciones[k]==v for k,v in t.items() if k!='main') and funciones['05'+NUEVA]==llamada and
         funciones['main']==main,'Miller. Código desplazado')
    return salida

def _pista(vox,user,src,decoder,textos):
    from ascensor import _reloj
    from miller_cabecera import NOMBRE,FIRMA,insertar
    pcm,hz,ch=_voz(vox[1],90459,decoder)
    need((pcm,hz,ch)==_voz(vox[2],75626,decoder) and hz==22050 and ch==1 and len(pcm)==593600 and
         _sha(pcm)=='d807eb978c314153124c2fa950838761f2684fc2a9884c04b65662ccedd07058',
         'Miller. La grabación de los dos discos es distinta')
    wav=user/'psx_audio/CD1'/NOMBRE
    firma=src/'source/miller.generated'
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    need(not wav.exists() and not firma.exists() and not ruta.is_symlink(),'Miller necesita una instalación nueva')
    insertar((src/'source/psx_codec_es.h').read_bytes())
    with io.BytesIO() as salida:
        with wave.open(salida,'wb') as f:
            f.setparams((1,2,hz,len(pcm)//2,'NONE',''))
            f.writeframes(pcm)
        nuevo=salida.getvalue()
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t','13.460',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    _reloj(ogg,13460)
    firmas=_firmas(user/'demo_audio',ogg)
    datos=bytearray(ruta.read_bytes())
    a=0xb54f*2048;b=PAL*2048;c=0xb578*2048
    need(len(datos)==97445888 and datos[a:a+16]==datos[c:c+16]==TIPO.pack(16,16,0,7) and not any(datos[b:c]),
         'Miller. No se puede usar el hueco de VOX')
    # PSX sólo indica los saltos de página. Repartir su tiempo de lectura por
    # longitud visible y mantener el actor, el idioma y el transporte de PAL.
    pesos=[len(re.sub(rb'\x1f.',b'x',s)) for s in textos]
    fin=len(pcm)*150//hz
    limites=[sum(pesos[:j])*fin//sum(pesos) for j in range(4)]
    marcas=struct.pack('<I',60)+b''.join(struct.pack('<5I',x,y,0xb7680d,20,0) for x,y in zip(limites,limites[1:]))
    piezas=[];idiomas=[];relojes=0
    i=a
    while i+16<=b:
        tipo,n,tick,l=TIPO.unpack_from(datos,i)
        need(n>=16 and not n%16 and i+n<=b,'Miller. Paquete inesperado')
        dato=bytes(datos[i:i+n])
        if tipo==1 and l>8:
            need(l<=n-16 and tick==0 and dato[16:20]==b'OggS','Miller. Falta reloj PAL')
            relleno=bytes(-len(ogg)%16)
            dato=TIPO.pack(1,16+len(ogg)+len(relleno),tick,len(ogg))+ogg+relleno
            relojes+=1
        elif tipo&0xffff==6:
            need(tick==l==0 and n==64 and dato[28:32]==bytes.fromhex('0d68b700'),'Miller. Retrato inesperado')
            dato=TIPO.pack(tipo,16+len(marcas),tick,l)+marcas
            idiomas.append(tipo>>16)
        piezas.append(dato);i+=n
        if tipo==240:break
    extra=b''.join(piezas)
    need(len(piezas)==19 and tipo==240 and relojes==1 and idiomas==[1,3,2,4,5,7] and b+len(extra)<c,
         'Miller. Pista incompleta')
    datos[b:b+len(extra)]=extra
    with tempfile.TemporaryDirectory(dir=ruta.parent) as temp:
        tmp=Path(temp)/'vox.dat'
        tmp.write_bytes(datos)
        need(tmp.stat().st_size==len(datos),'Miller. VOX incompleto')
        with tmp.open('rb') as f:
            f.seek(b);need(f.read(len(extra))==extra,'Miller. Lectura de verificación incorrecta')
        creados=[]
        try:
            for path,buf in [(wav,nuevo),(firma,FIRMA)]:
                with path.open('xb') as f:
                    creados.append(path);f.write(buf)
            need(_wav(wav,13460)==(pcm,hz,ch),'Miller. WAV diferente de PSX')
            os.replace(tmp,ruta)
        except Exception:
            for path in creados:path.unlink(missing_ok=True)
            raise
    return dict(sector_psx=90459,sector_gc=PAL,ms=13460,muestras=len(pcm)//2,
                wav='CD1/'+NOMBRE,sha256_wav=_sha(nuevo),inicio=b,longitud=len(extra),
                sha256_tramo=_sha(extra),marcas_300hz=limites,firmas_demo_revisadas=firmas)

def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    matriz=_mezclador(src)
    need(PAL not in matriz and b'\x0a'+PAL.to_bytes(4,'little') not in codec and
         (FREC,PC) in {(r['frecuencia'],r['call']) for r in psx} and
         (FREC,PK) in {(r['frecuencia'],r['packed']) for r in gc},
         'Miller. La orden de radio falta o el sector está ocupado')
    p,textos=_origen(radios)
    i,j=intervalo(codec,PK)
    d=codec[i:j];nuevo=_grupo(d,textos)
    codec=codec[:i]+nuevo+codec[j:]
    voces=ramas_gc(codec,PK,FREC)
    need(len(voces)==10 and [v[0] for v in voces]==[0x8c6,0x8c6]+2*[0xb54f,0xb578,0xb5a2,PAL],
         'Miller. Orden de voz distinto')
    for a,v in zip(p,voces[1:],strict=True):
        if v[0]==PAL:continue
        cd,s=next(iter(a[1].items()))
        dvd,ms,archivo=matriz[v[0]]
        need(_voz(vox[cd],s,decoder)==_wav(user/'psx_audio'/f'CD{dvd}'/archivo,ms),
             'Miller. Origen de la voz inesperado')
    pista=_pista(vox,user,src,decoder,textos)
    return codec,[dict(packed=PK,psx=[PC],cambio='Miller. Cuarto consejo sobre visión nocturna y sorteo entre cuatro respuestas.',
                       inicio=i,fin=j,antes=_sha(d),despues=_sha(nuevo),pistas=[pista])]
