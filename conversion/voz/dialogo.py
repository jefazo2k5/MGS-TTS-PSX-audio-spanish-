"""Traslada la pista de boca y los tiempos VOX, y toma el texto español del RADIO."""
import os,struct,io,wave
from . import VOZ,_sha,_voz,need,_mezclador
from .guion import abrir
from .apendice import TIPO,_ff,_firmas
from historia.gcl import block,command,proc,Body
from campbell_cabecera import nombre,PISTAS,FIRMA,insertar
LOC={0x6588:0x35d30d,0x9475:0x124a10}
def paginas(r,pos):
    n=lambda j:int.from_bytes(r[j:j+2],'big')
    fin=pos+2+n(pos+2)
    a=pos+11;lista=[]
    while a<fin-1:
        z=a+2+n(a+2)
        need(r[a]==255 and a+10<=z<fin and r[a+1] in (1,3,6),'Orden de texto inesperada')
        if r[a+1]==1:
            actor=LOC[n(a+4)]
            tx=r[a+10:z-1].replace(b'\x80#\x80N',b'\n')
            need(not r[z-1] and tx and b'\x80' not in tx and b'\0' not in tx,'Control de rótulo desconocido')
            lista.append((actor,tx+b'\n\0'))
        a=z
    need(a==fin-1 and lista,'Sin mensajes')
    return lista
def pulso_pal(fotograma):
    # Reloj intermedio para montar las tablas de páginas y la pista base.
    # labios_pal.integrar ajusta los gestos al cursor PAL tras montar VR y el final.
    # Los tiempos de los rótulos conservan su propio reloj.
    return (fotograma*441+256)//512

def traducir_gestos(datos,actores):
    salida=bytearray(datos)
    i=3*actores
    reloj=0
    while i<len(datos):
        cod=datos[i];i+=1
        if cod==0:
            need(not any(datos[i:]),'Relleno de boca no nulo')
            break
        if 65<=cod<65+actores:continue
        if cod==16:
            need(i<len(datos),'Espera larga de boca incompleta')
            n=datos[i];i+=1
        else:
            need(cod>=128,'Orden de boca no identificada')
            n=cod&15
        duracion=pulso_pal(reloj+n)-pulso_pal(reloj)
        salida[i-1]=duracion if cod==16 else (cod&240)|duracion
        reloj+=n
    return bytes(salida),pulso_pal(reloj)

def boca(v,sector,pags,frames,actores_pal=LOC):
    i=sector*2048;lab=[]
    while v[i]!=240:
        n=int.from_bytes(v[i+1:i+4],'little')
        need(n>=4 and i+n<=len(v),'Paquete PSX inválido')
        if v[i]==3:lab.append(v[i+4:i+n])
        i+=n
    [raw]=lab
    a,b,c,d,e=struct.unpack_from('<IIHHI',raw)
    need((a,b,c,e)==(0,0x7fffffff,16,len(raw)) and c<d<e,'Contenedor de labios desconocido')
    actores=list(dict.fromkeys(x for x,_ in pags))
    gesto=bytearray(raw[16:d])
    for j,k in enumerate(actores):
        pos=j*3
        need(gesto[pos]==0x21+j and actores_pal[int.from_bytes(gesto[pos+1:pos+3],'big')]==k,'El locutor de VOX no coincide con RADIO')
        gesto[pos+1:pos+3]=(k&65535).to_bytes(2,'big')
    need(gesto[3*len(actores)]==65,'Sin pista de boca')
    tiempos=[];pos=d
    for j,(actor,_) in enumerate(pags):
        sig,inicio,dur,cero=struct.unpack_from('<4I',raw,pos)
        need((sig==0)==(j==len(pags)-1) and not cero and dur>0 and
             (not tiempos or inicio>=tiempos[-1][0]) and (inicio+dur)*882<=frames+882,
             'Tiempos de página fuera de la voz')
        tiempos.append((inicio,dur,actor))
        pos+=sig
    # Los dos formatos usan un directorio de hablantes seguido del flujo
    # comprimido. GC guarda los enteros del paquete 7 en orden de PowerPC.
    gesto,limite=traducir_gestos(gesto,len(actores))
    marcas_pal=[(pulso_pal(i),pulso_pal(i+n)) for i,n,_ in tiempos]
    need(all(fin>ini for ini,fin in marcas_pal),'Página de voz demasiado breve')
    final=max(limite+1,max(fin for _,fin in marcas_pal))
    cab=struct.pack('>IIHHI',marcas_pal[0][0],final,16,d,d+20*len(pags))
    datos=cab+gesto+b''.join(struct.pack('>5I',20 if j+1<len(pags) else 0,i,fin-i,0,0)
                       for j,(i,fin) in enumerate(marcas_pal))
    marcas=struct.pack('<I',20*len(pags))+b''.join(struct.pack('<5I',i*12,(i+n)*12,k,20,0) for i,n,k in tiempos)
    return struct.pack('<I',len(datos))+datos,marcas,tiempos
def paquete(t,ti,l,d=b''):
    d+=bytes(-len(d)%16)
    return TIPO.pack(t,len(d)+16,ti,l)+d
def reloj(vox,sec,ms,pags,frames,firmas):
    lab,subs,tiempos=boca(vox,sec,pags,frames)
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{ms/1000:.3f}',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    z=ogg.rfind(b'OggS');total=struct.unpack_from('<Q',ogg,z+6)[0]
    need(0<z and ogg[z+5]&4 and abs(total-ms*44.1)<=1,'Duración de voz incorrecta')
    audio=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(not any(audio) and abs(len(audio)-2*total)<=2048,'El reloj no es silencio')
    partes=[ogg[i:i+8192] for i in range(0,len(ogg),8192)]
    firmas_ok=_firmas(firmas,partes[0])
    clases=[(k<<16)|6 for k in (1,3,2,4,5,7)]
    data=b''.join(paquete(16,0,k) for k in [7,1]+clases)
    data+=paquete(1,0,8,struct.pack('>II',7,8192))
    data+=paquete(1,0,len(partes[0]),partes[0])
    data+=b''.join(paquete(k,0,0,subs) for k in clases)+paquete(7,1,0,lab)
    data+=b''.join(paquete(1,j,len(p),p) for j,p in enumerate(partes[1:],1))
    fin=frames*300//22050
    data+=paquete(1,max(len(partes),fin-600),0)+paquete(240,fin,0)
    # Segunda lectura independiente del flujo emitido.
    i=0;leido=[];idiomas=[];lip=[]
    while i<len(data):
        t,n,ti,l=TIPO.unpack_from(data,i)
        need(n>=16 and not n%16 and i+n<=len(data),'Paquete PAL fuera de sector')
        if t==1 and l>8:leido.append(data[i+16:i+16+l])
        if t&65535==6:
            need(data[i+16:i+16+len(subs)]==subs,'Tiempos de lectura incorrectos')
            idiomas.append(t)
        if t==7:lip.append(data[i+16:i+16+len(lab)])
        i+=n
    need(t==240 and ti==fin and idiomas==clases and lip==[lab] and leido==partes and i<=16*2048,'Pista PAL incompleta')
    return data,tiempos,firmas_ok
def instalar(codec,radios,vox,user,src,decoder):
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    marca=src/'source/campbell.generated'
    need(not marca.exists() and not ruta.is_symlink(),'Se necesita una carpeta de instalación nueva')
    tabla=_mezclador(src)
    insertar((src/'source/psx_codec_es.h').read_bytes())
    datos=bytearray(ruta.read_bytes());pistas=[];mensajes={}
    for (n,(cd,sec,frames,ms)),pc in zip(PISTAS.items(),(0xabeb4,0xabf22,0xac2ac,0xacac7,0xaddfb,0xb39eb,0xbb0f1,0xbcd37),strict=True):
        i=n*2048
        need(n not in tabla and b'\x0a'+n.to_bytes(4,'little') not in codec and not any(datos[i:i+32768]),'Sector de voz ocupado')
        r=radios[cd];pags=paginas(r,pc)
        need(r[pc:pc+2]==b'\xff\x02' and int.from_bytes(r[pc+4:pc+8],'big')==sec and
             paginas(radios[3-cd],pc)==pags,'Otro origen de radio')
        mensajes[n]=pags
        pcm,hz,ch=_voz(vox[cd],sec,decoder)
        need((len(pcm),hz,ch)==(2*frames,22050,1) and abs(frames/22.05-ms)<=1,'Voz de PSX distinta')
        extra,tiempos,firmas=reloj(vox[cd],sec,ms,pags,frames,user/'demo_audio')
        datos[i:i+len(extra)]=extra
        destino=user/'psx_audio'/f'CD{cd}'/nombre(n)
        with io.BytesIO() as salida:
            with wave.open(salida,'wb') as f:
                f.setparams((1,2,hz,frames,'NONE',''))
                f.writeframes(pcm)
            wav=salida.getvalue()
        with destino.open('xb') as f:f.write(wav)
        pistas.append(dict(sector_psx=sec,sector_gc=n,ms=ms,muestras=frames,wav=f'CD{cd}/'+nombre(n),
            sha256_wav=_sha(wav),inicio=i,longitud=len(extra),sha256_tramo=_sha(extra),paginas=len(pags),
            tiempos_psx=tiempos,firmas=firmas))
    tmp=ruta.with_suffix('.campbell')
    tmp.write_bytes(datos)
    os.replace(tmp,ruta);marca.write_bytes(FIRMA)
    return mensajes,pistas

def ampliar(raw,paginas):
    """Añadir rótulos al final del banco sin cambiar índices, fuentes ni cuerpos."""
    q,t=abrir(raw)
    s=q['strings_offset']
    u=lambda i:struct.unpack_from('<I',raw,i)[0]
    tabla=s+12;base=s-4+u(s+4);letras=s-4+u(s+8);c=q['code_offset']-4
    cuenta=(base-tabla)//4
    need(u(s)==16 and tabla+4*cuenta==base and base<=letras<=c and
         all(u(tabla+4*k)>>31==1 and (u(tabla+4*k)&0x7fffffff)<letras-base for k in range(cuenta)),
         'Directorio de texto no reconocido')
    nuevos=bytearray();refs=bytearray()
    for msg in paginas:
        need(msg.endswith(b'\0') and msg.count(b'\0')==1,'Página sin terminador')
        refs+=struct.pack('<I',0x80000000+letras-base+len(nuevos))
        nuevos+=msg
    nuevos+=bytes(-(len(nuevos)+len(refs))%16)
    n=len(nuevos)+len(refs)
    need(n<=q['trailing_bytes'],'Bloque de texto sin espacio')
    d=bytearray(raw[:base]+refs+raw[base:letras]+nuevos+raw[letras:len(raw)-n])
    for off,inc in [(s-4,n),(s+4,len(refs)),(s+8,n)]:
        struct.pack_into('<I',d,off,u(off)+inc)
    q2,rec=abrir(bytes(d))
    need(t==rec and q2['code_offset']==c+4+n and d[letras+n:c+n]==raw[letras:c],'Directorio desviado')
    for j,txt in enumerate(paginas):
        off=base+len(refs)+(struct.unpack_from('<I',d,base+j*4)[0]&0x7fffffff)
        need(d[off:off+len(txt)]==txt,'No se recuperó la página añadida')
    return bytes(d),cuenta

def parlamento(v,sector,mensajes,indice,ref=None):
    """Conservar el índice de conversación y los controles anteriores a la voz."""
    b=Body(v)
    [n]=[k for k in b.by if b.ident(k)==VOZ]
    x,y,sub,fin=b.kids[n]
    need(b.bytes(x)[0]==10 and b.bytes(y)[0]==1 and b.bytes(fin)==b'\0','Entrada de voz distinta')
    grupo=[]
    for j,(loc,txt) in enumerate(mensajes):
        actor=b'\x06'+loc.to_bytes(3,'little')
        cara=bytes.fromhex('0674efee')
        gesto={0x35d30d:b'\xc1',0x124a10:b'\xcb'}[loc]
        if j and loc!=mensajes[j-1][0]:grupo.append(proc('e29385'))
        grupo.append(command(bytes.fromhex('eb913b'),[actor,cara,gesto],[b'\x54m\x0e'+struct.pack('<H',indice+j)]))
    entrada=command(VOZ,[b'\x0a'+struct.pack('<I',sector),b.bytes(y),block(*grupo)])
    nuevo=b.change({n:entrada})
    check=Body(nuevo)
    need(not check.opaque and [int.from_bytes(check.bytes(k)[1:],'little')for k in check.by if check.by[k][1]==14]
          ==list(range(indice,indice+len(mensajes))),'No se pudo reconstruir el orden de los rótulos')
    return nuevo
