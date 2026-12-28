"""Vídeo original desde una pista española de PSX. Lee XA completo y MDEC del mismo tramo."""
from __future__ import annotations
from pathlib import Path
import hashlib, json, re, shutil, struct, subprocess, tempfile
from fractions import Fraction

SYNC=b'\0'+b'\xff'*10+b'\0'
# Castellano de PSX. Marcadores técnicos al informe, nunca al SRT.
LETRAS={i:bytes([i+0x7f]).decode('mac_roman') for i in range(3,0x7f) if i not in (0x4b,0x71)}
LETRAS[0x4b]=' '
SERIE=('SLES01734','SLES11734')

def exigir(ok,msg):
    if not ok: raise ValueError(msg)

def hash_archivo(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''): h.update(chunk)
    return h.hexdigest()

def convertir_texto(b):
    """Lee glifos y órdenes de la pista española sin filtrar números del diálogo."""
    frase=[];otros=set()
    # La misma letra ASCII se puede codificar como XX o 80 XX. Los bits
    # altos adicionales indican restricciones de partición de línea.
    def ascii_en(pos):
        if pos>=len(b):return None,pos
        v=b[pos]
        if v<128:return v,pos+1
        if v in (0x80,0xa0,0xc0,0xe0) and pos+1<len(b) and b[pos+1]<128:
            return b[pos+1],pos+2
        return None,min(pos+2,len(b))
    pos=0
    while pos<len(b):
        previo=pos
        v,pos=ascii_en(pos)
        if v==0x1f:
            if pos<len(b):
                tag=b[pos];pos+=1
                if tag in LETRAS:
                    frase.append(LETRAS[tag]);continue
        elif v==0x23:
            orden,fin=ascii_en(pos)
            if orden in (ord('N'),ord('S'),ord('W')):
                pos=fin
                if orden!=ord('W'):frase.append('\n' if orden==ord('N') else ' ')
                continue
            if pos==previo+1:
                frase.append('#');continue
        elif v in (10,13,0x7c) or (v==0x7b and pos>previo+1):
            frase.append('\n');continue
        elif v==9:
            frase.append(' ');continue
        elif v==0x0c:
            # Cambio de color. Si el argumento falta, conservar el texto siguiente.
            color,fin=ascii_en(pos)
            if color is not None and 48<=color<=57:
                pos=fin;continue
        elif v is not None and 32<=v<127:
            frase.append(chr(v));continue
        otros.add(b[previo:pos].hex().upper())
    return re.sub(r'(?:[ \t]*\n[ \t]*)+', '\n', ''.join(frase)).strip(),sorted(otros)

def reloj(t):
    # Primer VBlank PAL cuyo floor(63 * VBlank / 128) alcanza t.
    return ((t*128+62)//63)*20

def subtitulos(buf):
    if not buf:return []
    exigir(len(buf)>=16,'Bloque de texto incompleto')
    pos=struct.unpack_from('<h',buf,10)[0]
    limite=struct.unpack_from('<I',buf,12)[0]
    exigir(0<=pos<=limite<=len(buf),'Directorio de subtítulos incorrecto')
    if pos==limite or buf[pos:pos+12]==bytes(12):return []
    exigir(pos>=16,'Offset de diálogos inesperado')
    filas=[]
    while pos<limite:
        if buf[pos:pos+12]==bytes(12):break
        exigir(pos+16<=limite,'Entrada de subtítulo incompleta')
        salto,inicio,duracion,estado=struct.unpack_from('<4I',buf,pos)
        stop=pos+salto if salto else limite
        exigir(pos+16<stop<=limite and not salto%4,'Longitud de texto incorrecta')
        fin=buf.find(b'\0',pos+16,stop)
        exigir(fin>=0,'Texto sin terminador')
        frase,desconocidos=convertir_texto(buf[pos+16:fin])
        exigir(inicio<=3600*50 and duracion<=3600*50,'Tiempo de texto fuera de rango')
        if frase and duracion:
            filas.append(dict(inicio_ms=reloj(inicio),fin_ms=reloj(inicio+duracion),
                              texto=frase,codigos=desconocidos))
        if not salto:break
        pos=stop
    exigir(all(a['inicio_ms']<=b['inicio_ms'] for a,b in zip(filas,filas[1:])),'Subtítulos desordenados')
    return filas

def indice(buf,sectors):
    exigir(len(buf)==2048,'Directorio de películas incompleto')
    n=struct.unpack_from('<I',buf,0)[0]
    exigir(0<n<=255,'Directorio de películas no reconocido')
    filas=[struct.unpack_from('<HHI',buf,4+i*8) for i in range(n)]
    exigir(len({item[0] for item in filas})==n,'ID de película repetido')
    salida=[]
    for i,(ident,cantidad,inicio) in enumerate(filas):
        fin=filas[i+1][2] if i+1<n else sectors
        exigir(0<inicio<fin<=sectors,'Límites de película fuera del CD')
        salida.append((f'{ident:04X}',cantidad,inicio,fin))
    return salida

def pistas(im,lba,entrada,raw):
    ident,declarados,primero,fin=entrada
    im.f.seek((lba+primero)*2352)
    sub=[];subs=None;partes=[];ultima=None;frames=0;vcodec=None;xa=None;xa_n=0;size=(0,0)
    with raw.open('xb') as f:
        for k in range(primero,fin):
            sec=im.f.read(2352)
            exigir(len(sec)==2352 and sec[:12]==SYNC and sec[15]==2,'Sector XA truncado o ajeno a Modo 2')
            exigir(sec[16:20]==sec[20:24],'Subcabecera XA incoherente')
            numero,canal,flags,modo=sec[16:20]
            if flags&4:
                exigir(flags&0x20 and not flags&0x0a and not modo&0xba and canal<32,'Modo de audio XA no compatible')
                perfil=(numero,canal,modo)
                if xa is None:xa=perfil
                exigir(perfil==xa,'Hay más de una pista XA o un formato variable')
                xa_n+=1;f.write(sec)
                continue
            magic,tipo,parte,total,idx,cuantos,w,h=struct.unpack_from('<4H2I2H',sec,24)
            if magic!=0x0160:continue
            if tipo==1:
                exigir(1<=total<=128 and parte==len(sub) and parte<total,'Secuencia de subtítulos incorrecta')
                if subs is None:subs=total
                exigir(total==subs,'Cambio de tabla de subtítulos')
                sub.append(sec[56:2072])
                continue
            if tipo!=0x8001:continue
            exigir(canal<32 and 0<w<=640 and 0<h<=512 and not (w|h)&1,'Dimensiones MDEC no válidas')
            exigir(1<=total<=64 and 0<cuantos<=total*2016 and parte<total,'Tamaño MDEC no válido')
            if vcodec is None:
                vcodec=(numero,canal)
                size=(w,h)
            exigir((numero,canal)==vcodec and (w,h)==size,'Hay más de una pista de vídeo o dimensiones variables')
            if not partes:
                exigir(ultima is None or idx==ultima+1,'Salto en numeración MDEC')
                actual=idx,total,cuantos
            exigir((idx,total,cuantos)==actual and parte==len(partes),'Fotograma MDEC incompleto')
            partes.append(sec)
            if len(partes)==total:
                f.writelines(partes)
                ultima=idx;frames+=1;partes=[]
    exigir(not partes and frames>0,'Falta vídeo MDEC íntegro')
    exigir(xa_n>0,'Faltan sectores de audio XA completos')
    exigir(not sub or len(sub)==subs,'Faltan sectores de subtítulos')
    if declarados:exigir(abs(frames-declarados)<=2,'Cantidad de fotogramas distinta del directorio')
    filas=subtitulos(b''.join(sub))
    frecuencia=18900 if xa[2]&4 else 37800
    canales=2 if xa[2]&1 else 1
    muestras=xa_n*4032//canales
    ms=round(1000*muestras/frecuencia)
    exigir(0<ms<=3600000,'Duración de vídeo fuera de rango')
    # La base temporal de psxstr en FFmpeg se fija a 15 fps. En PAL se
    # sincroniza la secuencia completa al número de muestras real del XA.
    fps=Fraction(frames*frecuencia,muestras)
    exigir(Fraction(5)<=fps<=Fraction(31),'Relación MDEC/XA anómala')
    for linea in filas:
        exigir(0<=linea['inicio_ms']<ms and linea['fin_ms']<=ms+1000,'Subtítulo fuera de la duración del vídeo')
        linea['fin_ms']=min(ms,linea['fin_ms'])
    return dict(id=ident,fotogramas=frames,declarados=declarados,ancho=size[0],alto=size[1],
        fps=str(fps),muestras=muestras,canales=canales,hz=frecuencia,duracion_ms=ms,
        sectores_xa=xa_n,subtitulos=len(filas),codigos_sin_resolver=sorted({x for fila in filas for x in fila['codigos']})),filas

def sub_srt(rows):
    def hora(ms):
        s,resto=divmod(ms,1000);m,s=divmod(s,60);h,m=divmod(m,60)
        return f'{h:02d}:{m:02d}:{s:02d},{resto:03d}'
    out=[]
    for i,row in enumerate(rows,1):
        texto=row['texto'].translate(str.maketrans({'{':'(','}':')','<':'‹','>':'›','\\':'/'}))
        out.append(f"{i}\n{hora(row['inicio_ms'])} --> {hora(row['fin_ms'])}\n{texto}\n\n")
    return ''.join(out)

def run(args,cwd):
    r=subprocess.run(args,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1800)
    if r.returncode:
        last=r.stderr.decode('utf-8','replace').strip().splitlines()
        raise ValueError(Path(args[0]).name+' · '+(last[-1][:250] if last else str(r.returncode)))
    return r.stdout

def codificar(tmp,info,filas):
    # Sin extracción de bandas sonoras. La salida siempre contiene vídeo y sonido.
    w=info['ancho'];h=info['alto']
    vf="scale=iw:ih:in_range=pc:out_range=pc:flags=neighbor,format=yuv420p,setsar=1"
    if filas:
        (tmp/'texto.srt').write_text(sub_srt(filas),encoding='utf-8')
        alto=max(2*h,(3*w//2+1)//2*2)
        vf=f"scale=iw*2:ih*2:in_range=pc:out_range=pc:flags=neighbor,format=yuv420p,setsar=1,pad=iw:{alto}:0:(oh-ih)/2"
        vf+=",subtitles=texto.srt:force_style='FontSize=17,Outline=1,Shadow=0,MarginV=10,Alignment=2'"
    opts=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-r',info['fps'],'-f','psxstr','-i','entrada.str',
          '-map','0:v:0','-map','0:a:0','-vf',vf,'-c:v','ffv1','-level','3','-color_range','pc',
          '-threads:v','2','-c:a','pcm_s16le','-metadata:s:a:0','language=spa','salida.mkv']
    run(opts,tmp)
    # Releer los paquetes de la película terminada. PCM de 16 bits, sin remuestreo.
    out=json.loads(run(['ffprobe','-v','error','-show_entries',
        'stream=index,codec_name,codec_type,width,height,channels,sample_rate:format=duration:packet=stream_index,size',
        '-of','json','salida.mkv'],tmp))
    streams=out['streams']
    exigir(len(streams)==2 and streams[0]['codec_name']=='ffv1' and streams[1]['codec_name']=='pcm_s16le','Formato de salida inesperado')
    exigir(int(streams[1]['sample_rate'])==info['hz'] and streams[1]['channels']==info['canales'],'Se alteró el formato XA')
    frames=sum(x['stream_index']==0 for x in out['packets'])
    pcm=sum(int(x['size']) for x in out['packets'] if x['stream_index']==1)
    exigir(frames==info['fotogramas'] and pcm==2*info['canales']*info['muestras'],'La salida perdió fotogramas o muestras')
    exigir(abs(float(out['format']['duration'])*1000-info['duracion_ms'])<=2,'Duración final incoherente')
    run(['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-i','salida.mkv','-map','0:v:0','-map','0:a:0','-f','null','-'],tmp)
    info.update(sha256=hash_archivo(tmp/'salida.mkv'),texto_integrado=bool(filas),revision_subtitulos=2)

def preparar(cd,numero,destino,src=None,*,solo=None):
    """Genera destino/CDn/ID.mkv e index.json en un directorio nuevo. Error de cine → GC."""
    from cd_psx import _lector,RC3
    exigir(numero in (1,2),'Número de CD incorrecto')
    destino=Path(destino);final=destino/f'CD{numero}'
    exigir(not final.exists() and not final.is_symlink(),'El directorio de vídeo ya existe')
    destino.mkdir(exist_ok=True,parents=True)
    res=dict(cd=numero,estado='ORIGINAL_GC',avisos=[],clips=[])
    with tempfile.TemporaryDirectory(dir=destino) as td:
        target=Path(td)/final.name;target.mkdir()
        try:
            lector=_lector(src or RC3)
            with lector.ps.PSImage(lector.pista(Path(cd))) as im:
                exigir(im.serial()==SERIE[numero-1],'Se requiere el CD español de PSX en orden')
                exigir((im.stride,im.head)==(2352,24),'Se necesita BIN/CUE de Modo 2 con 2352 bytes por sector para conservar XA. Una ISO 2048 pierde datos.')
                _,(lba,n)=im.find('ZMOVIE.STR')
                sectores=(n+2047)//2048
                exigir(2<=sectores and (lba+sectores)*2352<=im.length,'ZMOVIE.STR fuera del CD')
                exigir(all(shutil.which(x) for x in ('ffmpeg','ffprobe')),'No se localizan FFmpeg y FFprobe.')
                # El índice puede estar en Form 2 y el lector de DAT sólo admite Form 1.
                im.f.seek(lba*2352)
                sector=im.f.read(2352)
                exigir(len(sector)==2352 and sector[:12]==SYNC and sector[15]==2
                       and sector[16:20]==sector[20:24] and not sector[18]&4,
                       'Directorio de ZMOVIE.STR sin cabecera de datos compatible')
                entradas=indice(sector[24:2072],sectores)
                res['entradas']=len(entradas)
                for ent in entradas:
                    key=ent[0]
                    if solo is not None and key not in solo:continue
                    try:
                        with tempfile.TemporaryDirectory(dir=td) as carpeta:
                            tmp=Path(carpeta).resolve()
                            info,filas=pistas(im,lba,ent,tmp/'entrada.str')
                            codificar(tmp,info,filas)
                            info['ruta']=f'CD{numero}/{key}.mkv'
                            (tmp/'salida.mkv').rename(target/(key+'.mkv'))
                            res['clips'].append(info)
                            if info['codigos_sin_resolver']:res['avisos'].append(key+' · Códigos omitidos en pantalla. Consulta index.json.')
                            print(f"CD {numero} · {key} · {info['fotogramas']} imágenes · {info['subtitulos']} subtítulos",flush=True)
                    except (ValueError,OSError,struct.error,subprocess.SubprocessError,KeyError,IndexError) as error:
                        res['avisos'].append(key+' · '+str(error))
        except (ValueError,OSError,struct.error,subprocess.SubprocessError,KeyError,IndexError) as error:
            res['avisos'].append(str(error))
        if res['clips']:res['estado']='PARCIAL' if res['avisos'] else 'VERIFICADO_FUERA_DEL_MOTOR'
        (target/'index.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
        exigir(not final.exists(),'Destino de vídeo ocupado durante la conversión')
        target.rename(final)
    for aviso in res['avisos']:print(f'Vídeos CD {numero} · {aviso}',flush=True)
    return res
