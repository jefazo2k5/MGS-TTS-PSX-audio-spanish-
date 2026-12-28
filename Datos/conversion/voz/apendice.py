"""Reinserción local de la pausa sonora de la rama del final de PSX."""
from pathlib import Path
from array import array
import io,os,struct,subprocess,sys,tempfile,wave
from . import VOZ,INICIO,_mezclador,_voz,_wav,_sha,_unico,need,Body,sf
from psx import gcx_psx as p
from historia.gcl import g,formula

TIPO=struct.Struct('>4I')
NOMBRE='00128_fin.wav'
CABECERA=b'{0x003815u, 2u, 56826u, L"00128_fin.wav"},'
PSX=0x59A28
PAL=0xBBA540
CLAVE=0x3815


def _psx(radio):
    def n(i):return int.from_bytes(radio[i:i+2],'big')
    def grupo(pos):
        need(radio[pos]==128,'Falta bloque RADIO')
        fin=pos+1+n(pos+1)
        need(fin<=len(radio) and radio[fin-1]==0,'Fin de bloque RADIO incorrecto')
        eventos=[]
        i=pos+3
        while i<fin-1:
            j=i+2+n(i+2)
            need(radio[i]==255 and i+4<=j<fin,'Tamaño de evento inválido')
            eventos.append((radio[i+1],i,j))
            i=j
        need(i==fin-1,'RADIO no delimitado')
        return eventos,fin
    need(n(PSX)==14085,'Frecuencia PSX distinta')
    seq,_=grupo(PSX+8)
    need([k for k,i,j in seq]==[3,3,6,16,2,6],'Secuencia del final PSX distinta')
    _,i,j=seq[3]
    expr=i+4
    pos=expr+1+radio[expr+1]
    need(p.decode_expr(radio[expr:pos].hex())==['!',0,{'var':'1403005c'}],
         'Falta la elección del final de PSX')
    si,a=grupo(pos)
    need(radio[a:a+2]==b'\xff\x11','Falta segunda rama PSX')
    no,b=grupo(a+2)
    need(b==j-1 and radio[b]==0 and len(si)==3 and len(no)==2,'Cantidad de voces del final distinta')
    eventos=si+no+[seq[4]]
    resultado=[]
    for k,i,j in eventos:
        need(k==2 and radio[i+8]==128 and i+9+n(i+9)==j,'Sector del final PSX no reconocido')
        resultado.append((int.from_bytes(radio[i+4:i+8],'big'),_sha(radio[i+8:j])))
    return resultado


def _gc(codec):
    need(codec.count(b'\x0a'+CLAVE.to_bytes(4,'little'))==1,'La voz de cierre no es exclusiva')
    fin=codec.find(sf.STAMP,PAL+4)
    raw=codec[PAL:fin if fin!=-1 else len(codec)]
    q=sf.parse_gcx_payload(raw)
    main=Body(raw[q['main_offset']:q['trailing_offset']])
    mandos=main.kids[0]
    need(len(mandos)==2 and main.ident(mandos[0])==INICIO,'Entrada PAL del final distinta')
    args=main.kids[mandos[0]]
    need(main.bytes(args[2])==b'\1\x05\x37','Frecuencia PAL distinta')
    sub=_unico((k for k in args if main.by[k][1]>>4==8),'Bloque PAL')
    rama=_unico((k for k in main.kids[sub] if main.ident(k)==g.IF_COMMAND),'Decisión PAL')
    test,si,op,_=main.kids[rama]
    need(main.bytes(test)==formula(['!',0,'14000044']) and
         main.src[main.by[op][2]]==ord('e'),'La decisión de PAL no corresponde al final')
    no=_unico(main.kids[op],'Rama alternativa')
    def refs(grupo):
        return [k for k in main.kids[grupo] if main.by[k][1]>>4==7]
    despues=_unico(refs(sub),'Voz común')
    need(despues>rama and len(refs(si))==len(refs(no))==2,'Orden de voces PAL distinto')
    directorio=q['procedure_table']
    offsets=sorted({r['offset'] for r in directorio})+[q['code_bytes']]
    resultado=[]
    for k in refs(si)+refs(no)+[despues]:
        ref=main.bytes(k)
        need(len(ref)==5 and ref[-1]==0,'Referencia con parámetros')
        clave='05'+ref[1:4][::-1].hex()
        a=_unico((r['offset'] for r in directorio if r['hash']==clave),'Voz castellana')
        b=offsets[offsets.index(a)+1]
        trozo=Body(raw[q['code_offset']+a:q['code_offset']+b])
        voz=_unico((u for u in trozo.kids[0] if trozo.ident(u)==VOZ),'Actor de voz')
        v=trozo.bytes(trozo.kids[voz][0])
        need(len(v)==5 and v[0]==10,'Identificador de voz dinámico')
        resultado.append(int.from_bytes(v[1:],'little'))
        if resultado[-1]==CLAVE:
            need(codec.count(ref)==1 and {r['hash'][2:] for r in directorio if r['offset']==a}=={clave[2:]},
                 'La voz o el procedimiento PAL tienen varios usos')
    need(resultado==[CLAVE,0x38F5,0x348D,0x3552,0x36F6],'Orden de voces GAMECUBE inesperado')
    return resultado


def _adaptar(pcm):
    # Misma interpolación lineal y truncado hacia cero que el mezclador RC3.
    a=array('h');a.frombytes(pcm)
    if sys.byteorder!='little':a.byteswap()
    b=array('h')
    for i in range((len(a)*32000+11025)//22050):
        j,r=divmod(i*22050,32000)
        total=a[j]*(32000-r)+a[min(j+1,len(a)-1)]*r
        x=total//32000 if total>=0 else -((-total)//32000)
        b.append(x);b.append(x)
    if sys.byteorder!='little':b.byteswap()
    return b.tobytes()


def _unir(radios,vox,codec,wav,src,decoder):
    uno=_psx(radios[1]);dos=_psx(radios[2])
    need([h for _,h in uno]==[h for _,h in dos],'Texto de PSX distinto entre CD')
    need([s for s,_ in dos]==[0x83D2,0xFEB0,0x8790,0x7213,0x7549,0x7DB4],'Sectores de PSX distintos')
    sectores=[s for s,_ in dos]
    pausa,rate,ch=_voz(vox[2],sectores.pop(1),decoder)
    need((rate,ch,len(pausa))==(22050,1,145096) and
         _voz(vox[1],uno[1][0],decoder)==(pausa,rate,ch),'Pausa distinta entre CD')
    runtime=_mezclador(src)
    need(runtime[CLAVE]==(2,53536,'00128.wav'),'La voz de partida cambió')
    voces=_gc(codec)
    for sector,key in zip(sectores,voces):
        cd,ms,nombre=runtime[key]
        pcm,hz,n=_wav(wav/f'CD{cd}'/nombre,ms)
        need(_voz(vox[2],sector,decoder)==(pcm,hz,n),f'No coincide la voz {key:06X}')
        if key==CLAVE:
            need((hz,n)==(32000,2),'Formato de la primera voz distinto')
            anterior=pcm
    unido=anterior+_adaptar(pausa)
    need(len(unido)==1818437*4,'Duración final inesperada')
    with io.BytesIO() as salida:
        with wave.open(salida,'wb') as f:
            f.setparams((2,2,32000,0,'NONE',''))
            f.writeframes(unido)
        return salida.getvalue(),_sha(pausa),_sha(unido)


def _firmas(carpeta,primero):
    counts=[]
    for dvd in (1,2):
        data=(carpeta/f'DVD{dvd}'/'signatures.bin').read_bytes()
        need(data[:8]==b'MGSDEM01','Firma de DEMO no reconocida')
        n=struct.unpack_from('<I',data,8)[0];pos=12
        for _ in range(n):
            key,largo=struct.unpack_from('<II',data,pos);pos+=8
            need(64<=largo<=8192 and pos+largo<=len(data),'Firma fuera de rango')
            need(data[pos:pos+largo]!=primero,f'Colisión con DEMO DVD{dvd} {key:06X}')
            pos+=largo
        need(pos==len(data),'Tamaño de firmas incorrecto')
        counts.append(n)
    return counts


def _ff(args,src=None):
    cmd=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror',*args]
    p=subprocess.run(cmd,input=src,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    need(p.returncode==0,'Error de FFmpeg al preparar el reloj de VOX')
    return p.stdout


def _reloj(ogg,ms):
    p=ogg.rfind(b'OggS')
    need(ogg[:4]==b'OggS' and p>0 and ogg[p+5]&4,'Ogg de reloj incompleto')
    final=struct.unpack_from('<Q',ogg,p+6)[0]
    need(abs(final-ms*44.1)<=1,'Granulado Ogg no coincide con la duración')
    pcm=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(abs(len(pcm)-final*4)<=4096 and not any(pcm),'El reloj de VOX no es silencio estéreo')


def _cambiar_ogg(data,firmas):
    # Sólo se cambia el reloj Vorbis de la entrada activa. Los paquetes de
    # labios, rótulos, índices y ticks de RC3 se copian sin reinterpretarlos.
    inicio=CLAVE*2048
    fin=0x38F5*2048
    cab=TIPO.pack(16,16,0,7)
    need(len(data)==97445888 and data[inicio:inicio+16]==data[fin:fin+16]==cab and
         not any(data[i:i+16]==cab for i in range(inicio+2048,fin,2048)),
         'Límites de VOX GC incorrectos')
    p=inicio;partes=[];indices=[];orig=[]
    while p+16<=fin:
        tipo,tam,tick,n=TIPO.unpack_from(data,p)
        need(tam>=16 and not tam%16 and p+tam<=fin,'Paquete GC fuera de rango')
        if tipo==1 and n>8:
            need(n<=tam-16 and n<=8192,'Paquete de sonido fuera de rango')
            orig.append(data[p+16:p+16+n]);indices.append((len(partes),tick))
        partes.append(data[p:p+tam]);p+=tam
        if tipo==240:break
    need(tipo==240 and not any(data[p:fin]) and len(indices)>=2,'Entrada GC no delimitada')
    _reloj(b''.join(orig),53536)
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t','56.826',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    _reloj(ogg,56826)
    need(len(indices)==(len(ogg)+8191)//8192,'El reloj requiere otro esquema de paquetes')
    counts=_firmas(firmas,ogg[:8192])
    for idx,tick in indices:
        b,ogg=ogg[:8192],ogg[8192:]
        relleno=bytes(-len(b)%16)
        partes[idx]=TIPO.pack(1,16+len(b)+len(relleno),tick,len(b))+b+relleno
    payload=b''.join(partes)
    need(len(payload)<=fin-inicio,'No cabe el nuevo temporizador de VOX')
    return inicio,fin,payload.ljust(fin-inicio,b'\0'),counts


def integrar(radios,vox,codec,wav,src,decoder,ruta_vox_gc):
    """Publicación sobre el directorio de instalación nuevo. Los originales son de sólo lectura."""
    try:
        wav,src,ruta=map(Path,(wav,src,ruta_vox_gc))
        cab=src/'source/final_voz.generated.h'
        dest=wav/'CD2'/NOMBRE
        need(ruta.resolve()==(wav.parent/'mods/SpanishCodec_ES/shared/vox.dat').resolve()
             and not ruta.is_symlink() and not cab.exists() and not dest.exists(),
             'Se requiere una instalación nueva para ampliar la voz')
        nuevo,pausa,sha_pcm=_unir(radios,vox,codec,wav,src,decoder)
        data=ruta.read_bytes()
        i,j,b,counts=_cambiar_ogg(data,wav.parent/'demo_audio')
        with tempfile.TemporaryDirectory(dir=ruta.parent) as tmp:
            out=Path(tmp)/'vox.dat'
            with out.open('xb') as f:
                f.write(memoryview(data)[:i]);f.write(b);f.write(memoryview(data)[j:])
            need(out.stat().st_size==len(data),'Cambió el tamaño del VOX GC')
            informe=dict(ok=True,detalle='Pausa sonora original de PSX en la rama del final.',
                 sector=0xFEB0,anterior=0x83D2,siguiente=0x8790,voz_gc=CLAVE,
                 condicion_psx='!1403005C',condicion_gc='!14000044',call=PSX,bloque=PAL,
                 ms=56826,muestras=1818437,sha256_pausa=pausa,sha256_pcm=sha_pcm,
                 wav='CD2/'+NOMBRE,sha256_wav=_sha(nuevo),sha256_vox=_sha(out.read_bytes()),
                 firmas_demo_revisadas=counts)
            creados=[]
            try:
                for file,buf in [(dest,nuevo),(cab,CABECERA+b'\n')]:
                    with file.open('xb') as f:
                        creados.append(file);f.write(buf)
                need(_sha(_wav(dest,56826)[0])==sha_pcm,'WAV combinado no verificable')
                os.replace(out,ruta)
            except Exception:
                for file in creados:file.unlink(missing_ok=True)
                raise
        return informe
    except Exception as exc:
        return dict(ok=False,detalle=str(exc) or type(exc).__name__)
