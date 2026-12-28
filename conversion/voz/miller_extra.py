"""Respuestas manuales de Miller. Se mantienen los retratos alternativos de PAL."""
from historia.gcl import Body,proc,formula,command,block,option,literal,g,need
from .guion import abrir,intervalo,uno,compilar
from . import VOZ,_sha,_voz,_wav,_mezclador
from .bifurcaciones import ramas_gc,ramas_psx
from .apendice import TIPO,_ff,_firmas
import struct,os,io,wave,tempfile
from pathlib import Path

def _sorteo(raw,limites):
    b=Body(raw)
    caminos=[proc('e9199a'),proc('e8999a'),proc('e8199a'),proc('e7999a')]
    viejo=uno(b.find(proc('e7199a')))
    raiz=b.by[viejo][4][-3]
    hijos=b.kids[raiz]
    need(b.ident(raiz)==g.IF_COMMAND and len(hijos)==7 and
         all(p in b.bytes(raiz) for p in caminos),'Selección final de Miller distinta')
    opciones=[]
    for i,lim in enumerate(limites):
        v=formula(['<','1100000c',lim])
        if i:opciones.append(option('i',v,block(caminos[i])))
    opciones.append(option('e',block(caminos[-1])))
    return b.change({raiz:command(g.IF_COMMAND,[formula(['<','1100000c',limites[0]]),block(caminos[0])],opciones)})

def _celda(t,sec):
    destinos=sec[2:14]
    limites=[]
    for i in range(6):
        need(destinos[i][2][-1]==(['==',{'var':'1200020b'},i],True),
             'Secuencia de los seis consejos distinta')
        antes,despues,total=destinos[i+6][2][-1][0]['sorteo']
        need(antes==(limites[-1] if limites else 0) and total==100 and destinos[i][1]==destinos[i+6][1],
             'Respuestas del sorteo PSX inesperadas')
        limites.append(despues)
    need(limites==[17,34,51,68,84,100],'Miller. Pesos de sorteo desconocidos')
    b=Body(t['main'])
    u=uno(b.find(proc('7d31ce')))
    need(b.bytes(b.kids[b.by[u][4][-3]][0])==formula(['!',0,'140300a6']),
         'No se encontró la marca de reserva en la celda')
    return {'main':b.change({u:proc('e8999a')})}

def _pesos(t,ed,pc,psx):
    # GC sortea con RAND(n), mientras que PSX usa rangos enteros de 0 a 99.
    # Sustituir solo los casos con distinta probabilidad de selección.
    grupos={'00e8199a':[16,30,44,58,72,86,100],'00e8999a':[17,34,51,68,84,100]}
    if pc==0x85eb0:grupos.update({'00b79b28':[34,67,100],'00e797a1':[34,67,100]})
    for k,limites in grupos.items():
        f=Body(t[k])
        rnd=uno(f.find(bytes.fromhex('6ac92b08050624923a')+literal(len(limites))+b'\0'))
        parches={rnd:bytes.fromhex('6bc92b08060624923a026400')}
        for i,lim in enumerate(limites):
            need(((limites[i-1] if i else 0),lim,100) in psx,'No existe el peso esperado en PSX')
            if lim==100:break
            pos=uno(f.find(formula(['<','1100000c',i+1])))
            parches[pos]=formula(['<','1100000c',lim])
        ed[k]=f.change(parches)

def _llave(d,t,sec,radios):
    # La pista de la llave y otra respuesta comparten el mismo texto PAL.
    # Crear dos nuevos índices para conservar intactos los usos compartidos.
    textos=[]
    for k in (34,42):
        r=radios[2];i=sec[k][0]
        j=i+2+int.from_bytes(r[i+2:i+4],'big')
        need(r[i+11:i+13]==b'\xff\x01' and r[j-2:j]==b'\0\0','Página PSX imprevista de Miller')
        s=r[i+21:j-2].replace(b'\x80#\x80N',b'\n')+b'\n\0'
        need(b'\x80' not in s and b'\0' not in s[:-1] and s.count(b'\n')<=3,'Texto de Miller inesperado')
        textos.append(s)
    q,_=abrir(d);s=q['strings_offset']
    u32=lambda i:struct.unpack_from('<I',d,i)[0]
    b=s-4+u32(s+4);m=s-4+u32(s+8)
    n=(b-s-12)//4
    need(n==956 and u32(s)==16 and d[m-5:m]==b'\0FO\0\0','Tabla de Miller alterada')
    extra=b''.join(textos)
    extra+=bytes(-(8+len(extra))%16)
    salto=8+len(extra)
    indices=struct.pack('<2I',0x80000000+m-4-b,0x80000000+m-4-b+len(textos[0]))
    need(q['trailing_bytes']>=salto,'Sin hueco para los subtítulos de Miller')
    d2=bytearray(d[:b]+indices+d[b:m-4]+extra+d[m-4:-salto])
    for off,inc in [(s-4,salto),(s+4,8),(s+8,salto)]:
        struct.pack_into('<I',d2,off,u32(off)+inc)
    q2,t2=abrir(bytes(d2))
    need(t2==t and d2[b+8:m+4]==d[b:m-4] and d2[m+salto-4:q2['code_offset']]==d[m-4:q['code_offset']],
         'Se ha movido un texto o la fuente de Miller')
    ed={}
    for pos,(clave,origen,destino) in enumerate([('953879',0xb3d3,0xb56a),('4afe26',0xb3c5,0xb56f)]):
        f=t['05'+clave]
        need(len(f)==47 and f[13:18]==b'\x0a'+origen.to_bytes(4,'little') and f[40]==14,'Voz distinta de Miller')
        nv=f[:14]+destino.to_bytes(4,'little')+f[18:41]+(n+pos).to_bytes(2,'little')+f[43:]
        for k,r in t.items():
            if k[2:]==clave and f==r:ed[k]=nv
    b0=Body(t['00a34c69'])
    u,v,_=b0.kids[0]
    need(proc('c91200') in b0.bytes(u) and b0.bytes(v)==proc('c91201'),'Intervención de Raven desconocida')
    ed['00a34c69']=b0.change({u:b''})
    return bytes(d2),ed

def _audio(vox,user,src,decoder):
    from ascensor import _reloj
    from miller_extra_cabecera import FIRMA
    marca=src/'source/miller_extra.generated'
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    need(not marca.exists() and not ruta.is_symlink(),'Miller necesita una instalación nueva')
    datos=bytearray(ruta.read_bytes())
    need(len(datos)==97445888,'VOX PAL de longitud distinta')
    pistas=[];archivos=[]
    for sector,destino,ms,hash_pcm in [
        (74707,0xB56A,3937,'64e76790efaec7f4c94506368f926ae62c6a94c3d1581d770228ff29cc25eed4'),
        (43207,0xB56F,3562,'ab809a36cda553b673f756462df783e7e79e48d90419be39f910c68335e669b8')]:
        pcm,hz,ch=_voz(vox[2],sector,decoder)
        nom=f'miller_{destino:04x}.wav'
        wav=user/'psx_audio/CD2'/nom
        need(hz==22050 and ch==1 and round(len(pcm)*500/hz)==ms and _sha(pcm)==hash_pcm and not wav.exists(),
             'Audio de la llave distinto en el CD2')
        with io.BytesIO() as salida:
            with wave.open(salida,'wb') as f:
                f.setparams((1,2,hz,len(pcm)//2,'NONE',''))
                f.writeframes(pcm)
            nuevo=salida.getvalue()
        ogg=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t',f'{ms//1000}.{ms%1000:03d}',
                 '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
        _reloj(ogg,ms)
        firmas=_firmas(user/'demo_audio',ogg)
        a=0xb54f*2048;b=destino*2048
        need(datos[a:a+16]==TIPO.pack(16,16,0,7) and datos[b:b+10240]==bytes(10240),
             'No hay espacio libre para Miller')
        piezas=[];idiomas=[];relojes=0
        i=a;ticks=(len(pcm)//2)*300//22050
        while i+16<=a+8192:
            tipo,n,tick,l=TIPO.unpack_from(datos,i)
            need(n>=16 and not n%16 and i+n<=a+8192,'Paquete alterado de Miller')
            t=bytes(datos[i:i+n])
            if tipo==1 and l>8:
                need(l<=n-16 and tick==0 and t[16:20]==b'OggS','Reloj imprevisto de Miller')
                relleno=bytes(-len(ogg)%16)
                t=TIPO.pack(1,16+len(ogg)+len(relleno),tick,len(ogg))+ogg+relleno
                relojes+=1
            elif tipo&0xffff==6:
                need(tick==l==0 and n==64 and t[28:32]==bytes.fromhex('0d68b700'),'Marca de Miller imprevista')
                t=TIPO.pack(tipo,48,0,0)+struct.pack('<6I',20,0,ticks,0xb7680d,20,0)+bytes(8)
                idiomas.append(tipo>>16)
            piezas.append(t);i+=n
            if tipo==240:break
        extra=b''.join(piezas)
        need(len(piezas)==19 and tipo==240 and relojes==1 and idiomas==[1,3,2,4,5,7]
             and len(extra)<=10240,'Espacio insuficiente para las voces de Miller')
        datos[b:b+len(extra)]=extra
        archivos.append((wav,nuevo,ms,pcm))
        pistas.append(dict(sector_psx=sector,sector_gc=destino,ms=ms,muestras=len(pcm)//2,
                     wav='CD2/'+nom,sha256_wav=_sha(nuevo),inicio=b,longitud=len(extra),
                     sha256_tramo=_sha(extra),fin_300hz=ticks,firmas_demo_revisadas=firmas))
    with tempfile.TemporaryDirectory(dir=ruta.parent) as temp:
        tmp=Path(temp)/'vox.dat'
        tmp.write_bytes(datos)
        need(tmp.stat().st_size==len(datos),'VOX incompleto')
        with tmp.open('rb') as f:
            for pista in pistas:
                f.seek(pista['inicio'])
                need(_sha(f.read(pista['longitud']))==pista['sha256_tramo'],'Escritura incorrecta')
        creados=[]
        try:
            for path,buf,duracion,pcm in archivos+[(marca,FIRMA,0,None)]:
                with path.open('xb') as f:
                    creados.append(path);f.write(buf)
                if duracion:need(_wav(path,duracion)==(pcm,hz,ch),'Audio de Miller diferente al CD')
            os.replace(tmp,ruta)
        except Exception:
            for path in creados:path.unlink(missing_ok=True)
            raise
    return pistas

def aplicar(codec,psx,gc,radios,vox,user,src,decoder):
    matriz=_mezclador(src)
    need(all(k not in matriz and b'\x0a'+k.to_bytes(4,'little') not in codec for k in (0xB56A,0xB56F)),
         'Sectores de Miller ocupados')
    cambios=[]
    for pc,pk,n in [(0x85eb0,0x140a90f8,185),(0x9aae0,0x0e0ae2d0,161)]:
        need((14180,pc) in {(r['frecuencia'],r['call'])for r in psx} and (14180,pk) in {(r['frecuencia'],r['packed'])for r in gc},
             'Falta la referencia manual a Miller')
        sec=ramas_psx(radios,pc,14180)
        i,j=intervalo(codec,pk)
        raw=codec[i:j];d=raw;_,t=abrir(raw)
        pesos={tuple(v['sorteo']) for r in sec for v,ok in r[2] if isinstance(v,dict) and 'sorteo' in v}
        need(len(sec)==n and {(0,25,100),(25,50,100),(50,75,100),(75,100,100)}<=pesos,
             'Sorteo final de PSX distinto')
        if pc==0x85eb0:
            need(sec[34][1]=={2:74707} and sec[42][1]=={1:55972,2:43207} and
                 _voz(vox[1],55972,decoder)==_voz(vox[2],43207,decoder),'Voz de la llave inesperada')
            d,ed=_llave(d,t,sec,radios)
        else:ed=_celda(t,sec)
        ed['007d31cf']=_sorteo(t['007d31cf'],[25,50,75])
        _pesos(t,ed,pc,pesos)
        nuevo=compilar(d,ed)
        codec=codec[:i]+nuevo+codec[j:]
        gcx=ramas_gc(codec,pk,14180)
        need(len(gcx)==n+1 and gcx[0][0]==gcx[1][0]==0x8c6 and gcx[0][2][:-1]==gcx[1][2][:-1] and
             gcx[0][2][-1]==(gcx[1][2][-1][0],True) and not gcx[1][2][-1][1],'Ramas de Miller imprevistas')
        vistos=set()
        for a,b in zip(sec,gcx[1:],strict=True):
            if b[0] in (0xb56a,0xb56f):
                need(a[1].get(2)=={0xb56a:74707,0xb56f:43207}[b[0]],'Nueva voz fuera de su lugar')
                continue
            k=tuple(sorted(a[1].items())),b[0]
            if k in vistos:continue
            cd,s=next(iter(a[1].items()))
            disc,ms,f=matriz[b[0]]
            need(_voz(vox[cd],s,decoder)==_wav(user/'psx_audio'/f'CD{disc}'/f,ms),
                 'Voz de Miller no coincidente')
            vistos.add(k)
        cambios.append(dict(packed=pk,psx=[pc],cambio='Miller. Recuperar las consultas de la celda y de la llave y los pesos de las respuestas.',
                             inicio=i,fin=j,antes=_sha(raw),despues=_sha(nuevo)))
    cambios[0]['pistas']=_audio(vox,user,src,decoder)
    return codec,cambios
