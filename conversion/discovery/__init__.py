"""Verificación local de la llamada del helipuerto y opción de partida VR."""
from pathlib import Path
import os, struct, tempfile, wave, io
from historia.gcl import Body, formula, g, sf, need
from psx import gcx_psx as p
from radio_pal import parsed_stage
from voz import _unico, _sha, _mezclador, _voz, _wav, VOZ, INICIO
from voz.apendice import _ff, _firmas, TIPO

CALL=0x46DDD
PACKED=0x030B0406
BASE=(PACKED&0xffffff)*16
PREFIJO=b'BESLES-01734'
NUEVO='CD1/00023_vr.wav'
VR=0x55F

def _tarjeta(path):
    path=Path(path)
    need(path.is_file() and path.stat().st_size==131072,'Se requiere una tarjeta PSX sin cabecera de 128 KiB')
    data=path.read_bytes()
    need(data[:2]==b'MC','La tarjeta no empieza con la firma MC')
    for i in range(1,16):
        entrada=data[i*128:i*128+128]
        if entrada[:4]!=b'Q\0\0\0':continue  # Primer bloque de archivo asignado, sin borrados.
        if not entrada[10:30].startswith(PREFIJO+b'V'):continue
        suma=0
        for b in entrada:suma^=b
        need(not suma,'Entrada de VR de la tarjeta con suma de control inválida')
        return True
    return False

def seleccion(valor):
    x=valor.strip()
    if x in ('','0'):return False,'sin_datos_vr'
    if x=='1':return True,'seleccion_explicita'
    paths=[s.strip().strip('"') for s in x.split(';') if s.strip()]
    need(1<=len(paths)<=2,'Se admiten hasta dos tarjetas PSX')
    return any(_tarjeta(s) for s in paths),'tarjeta_psx'

def _cd(cd,src):
    if isinstance(cd,tuple):return tuple(Path(x).read_bytes() for x in cd)
    import cd_psx
    lector=cd_psx._lector(src)
    with lector.ps.PSImage(lector.pista(Path(cd))) as im:
        _,lba,n=cd_psx._ubicar(im.files,cd_psx.REFERENCIAS[0][0])
        stage=im.read(lba,n)
        # Comprobar el puntero al prefijo si está presente el ejecutable español.
        exe=next((im.read(a,t) for k,(a,t) in im.files.items() if
                  k.split('/')[-1] in ('MGS1.EXE','SLES_017.34') and t==645120),None)
        return stage,exe

def _titulo(stage,exe):
    filas={x[0]:x for x in p.stage_index(stage)}
    def recurso(nombre,k,e):
        return _unico((b for key,ext,b in p.iter_stage(stage,*filas[nombre])
                       if key==k and ext==e),nombre)
    binary=recurso('title','655b',b'b')
    need(_sha(binary)=='aa4fa665f87b20cbc6d369c7ae1844e06926e21d1e4e6ec00f6dd65ed18d5cea',
         'Overlay del título ajeno a la edición española')
    # 0x800C4380 de base. Dos escaneos de los nombres de tarjeta con prefijo de
    # 12 bytes, comparación V, indicador en +2812, segundo argumento de GCL.
    for off,m in [(0,'79cf0000a0410d80'),(0xb5b4,'0b801e3c90c4de8f'),(0xb6dc,'0c008228'),
              (0xb810,'56000224'),(0xb82c,'01001724'),(0xba70,'01001724'),
              (0xbae4,'fc0a43ae'),(0xc378,'fc0a028e000000001c00a2af'),
              (0xc418,'a40a048e1581000c1000a527'),(0xefbc,'ac83000c68000424'),
              (0x10d54,'56522066696e6421')]:
        need(binary.startswith(bytes.fromhex(m),off),'Marca VR no reconocida')
    if exe:
        base=struct.unpack_from('<I',exe,24)[0]-2048
        pos=struct.unpack_from('<I',exe,0x800AC490-base)[0]-base
        need(0<=pos<len(exe) and exe.startswith(PREFIJO+b'\0',pos),'Prefijo de tarjeta distinto')
    def guion(n):return p.Reader(recurso(n,'ea54',b'g')).script()
    title=guion('title')
    actor=_unico((x for x in title['main']['commands'] if x['cmd']=='chara'
                  and x['args'][0]==0xcf79),'Actor del título')
    need(actor['options']['h']==[{'var':'14010387'}],'Variable VR de entrada distinta')
    for opt in 'ebfoxjarcdpm'.replace('x',''):
        cb=actor['options'][opt][0]['proc']
        need(any(z['cmd']=='eval' and z['args'][0].get('hex')=='300b14010387200231143100'
                 for z in title[cb]['commands']),'El título no conserva la marca de entrenamiento')
    for nombre,k,valor in [('init','2151',0),('ending','584f',['+',{'var':'11800000'},1])]:
        a=guion(nombre)[k]['commands']
        need(any(x['cmd']=='eval' and x['args'][0].get('writes')=='11800000' and
                 p.decode_expr(x['args'][0]['hex'])==['=',{'var':'11800000'},valor] for x in a),
             'Contador de partidas PSX no reconocido')
    arm=guion('d01a')['main']['commands']
    def radios(n):
        for x in n:
            if x['cmd']=='radio':yield x
            for b in x.get('branches',[]):yield from radios(b['commands'])
    need(any(x['options'].get('c',[])[:2]==[14085,0x1046ddd] for x in radios(arm)),
         'Llamada de d01a no reconocida')
    return bool(exe)

def _radio(d):
    def n(i):return int.from_bytes(d[i:i+2],'big')
    def grupo(a):
        b=a+1+n(a+1)
        need(d[a]==128 and a+3<b<=len(d) and d[b-1]==0,'RADIO no delimitado')
        items=[];i=a+3
        while i<b-1:
            j=i+2+n(i+2)
            need(d[i]==255 and i+4<=j<b,'Evento PSX inválido')
            items.append((d[i+1],i,j));i=j
        return items,b
    def rama(x,esperado):
        tipo,i,j=x
        start=i+4;end=start+1+d[start+1]
        need(tipo==16 and p.decode_expr(d[start:end].hex())==esperado,'Condición de llamada distinta')
        si,lim=grupo(end)
        no=[]
        if lim<j-1:
            need(d[lim:lim+2]==b'\xff\x11','Falta la rama alternativa')
            no,lim=grupo(lim+2)
        need(lim==j-1 and d[lim]==0,'Fin de rama incorrecto')
        return si,no
    need(n(CALL)==14085,'Frecuencia PSX distinta')
    rows,_=grupo(CALL+8)
    need([k for k,_,_ in rows]==[3,3,2,16,2],'Orden PSX desconocido')
    si,no=rama(rows[3],['&&',['<',{'var':'118000b6'},1],['<',{'var':'118000b8'},600]])
    need(len(si)==2 and len(no)==1,'Número de rutas incorrecto')
    extra,nada=rama(si[1],['&&',{'var':'14010387'},['==',{'var':'11800000'},0]])
    need(len(extra)==1 and not nada,'Forma de la rama VR inesperada')
    salida=[]
    for k,i,j in [rows[2],si[0],extra[0],no[0],rows[4]]:
        need(k==2 and d[i+8]==128 and i+9+n(i+9)==j,'Fragmento de radio no delimitado')
        salida.append((i,int.from_bytes(d[i+4:i+8],'big'),_sha(d[i+8:j])))
    return salida

def _escenario(data):
    def payload(name):
        row=_unico((s for s in sf.stage_index(data) if s['name']==name),name)
        return _unico((raw[r['offset']:r['end']] for grupo,raw in sf._groups(data,row)
                       for r in grupo['resources'] if r['tag']==0x06180720),name)
    for name,val in [('n_title',0),('ending',['+','11800000',1])]:
        raw=payload(name)
        q=sf.parse_gcx_payload(raw)
        prog=raw[q['code_offset']:q['trailing_offset']]
        # Suma GCL de dos enteros, operador A4.
        expr=(formula(['=','11800000',0]) if val==0 else bytes.fromhex('3c1180000011800000c2a4b6a0'))
        need(prog.count(expr)==1,'No se reconoce el contador de partidas en '+name)
    refs=parsed_stage(payload('demo02a'),'demo02a')['references']
    need(any(x['frequency']==14085 and x['kind']=='c' and x['packed']==PACKED for x in refs),
         'Llamada de demo02a no presente')

def _codec(codec):
    fin=codec.find(sf.STAMP,BASE+4)
    d=codec[BASE:fin];q=sf.parse_gcx_payload(d)
    procedimientos={}
    offsets=sorted({r['offset'] for r in q['procedure_table']})+[q['code_bytes']]
    for r in q['procedure_table']:
        if r['hash'][:2] not in ('00','05'):continue
        k=r['hash'][2:];a=r['offset'];b=offsets[offsets.index(a)+1]
        need(k not in procedimientos,'Identificador de guion ambiguo')
        procedimientos[k]=Body(d[q['code_offset']+a:q['code_offset']+b])
    def ref(b,u):
        t=b.bytes(u)
        need(len(t)==5 and t[0]==0x74 and t[4]==0,'Llamada de guion PAL no directa')
        return t[1:4][::-1].hex()
    main=Body(d[q['main_offset']:q['trailing_offset']])
    entrada=_unico((k for k in main.kids[0] if main.ident(k)==INICIO),'Directorio de voz')
    args=main.kids[entrada]
    need(main.bytes(args[2])==b'\x01\x05\x37','Frecuencia PAL distinta')
    grupo=_unico((k for k in args if main.by[k][1]>>4==8),'Bloque de llamada')
    ss=[ref(main,u) for u in main.kids[grupo] if main.by[u][1]>>4==7]
    need(ss==['c7eb40','7afff7'],'Preparación y reproducción no reconocidas')
    llamada=procedimientos[ss[1]]
    primero,cond,ultimo,_=llamada.kids[0]
    test,si,op,_=llamada.kids[cond]
    need(llamada.ident(cond)==g.IF_COMMAND and llamada.bytes(test)==bytes.fromhex('3b1980016409a08c0000ada0'),
         'La rama rápida PAL ya no usa el umbral de 36000')
    need(llamada.src[llamada.by[op][2]]==ord('e'),'Falta rama lenta')
    no=_unico(llamada.kids[op],'Alternativa PAL')
    def voz(u):
        k=ref(llamada,u);script=procedimientos[k]
        actor=_unico((i for i in script.by if script.ident(i)==VOZ),'Voz del procedimiento')
        need(script.by[actor][4]==(0,),'Voz anidada inesperada')
        a=script.bytes(script.kids[actor][0])
        need(len(a)==5 and a[0]==10,'Identificador de voz dinámico')
        return int.from_bytes(a[1:],'little')
    a,_=llamada.kids[si];b,_=llamada.kids[no]
    voces=[voz(u) for u in (primero,a,b,ultimo)]
    need(voces==[0x54d,0x558,0x566,0x57c],'Orden de voces diferente')
    need(sum(t.ident(i)==VOZ for t in procedimientos.values() for i in t.by)==4,
         'Aparecen voces adicionales en el códec')
    need(codec.count(b'\x0a\x58\x05\0\0')==1 and codec.count(b'\x0a\x5f\x05\0\0')==0,
         'Sector no exclusivo en el códec')
    return voces

def _anexo(entrada,firmas):
    # La pista alternativa ocupa únicamente relleno comprobado de la entrada
    # 0558. Se conservan sin cambios la pista original y todos los demás sectores.
    a=0x558*2048;b=VR*2048;c=0x566*2048
    marca=TIPO.pack(16,16,0,7)
    need(len(entrada)==97445888 and entrada[a:a+16]==entrada[c:c+16]==marca,
         'Tamaño o límites de VOX PAL distintos')
    ogg=_ff(['-f','lavfi','-i','anullsrc=r=32000:cl=mono','-t','7.530',
             '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    pos=ogg.rfind(b'OggS')
    need(ogg[:4]==b'OggS' and pos>0 and ogg[pos+5]&4 and len(ogg)<=8192 and
         struct.unpack_from('<Q',ogg,pos+6)[0]==240960,'Reloj alternativo no reconocido')
    silencio=_ff(['-f','ogg','-i','pipe:0','-f','s16le','pipe:1'],ogg)
    need(abs(len(silencio)-481920)<=2048 and not any(silencio),'VOX de reloj no silencioso')
    cuenta=_firmas(firmas,ogg)
    pista=[];i=a;recibidos=0
    while i+16<=b:
        tipo,tam,tick,n=TIPO.unpack_from(entrada,i)
        need(tam>=16 and not tam%16 and i+tam<=b,'La pista normal ocupa el espacio reservado')
        bloque=entrada[i:i+tam]
        if tipo==1 and n>8:
            need(n<=tam-16 and bloque[16:20]==b'OggS','Contenedor PAL inesperado')
            recibidos+=1
            pad=bytes(-len(ogg)%16)
            bloque=TIPO.pack(1,16+len(ogg)+len(pad),tick,len(ogg))+ogg+pad
        pista.append(bloque);i+=tam
        if tipo==240:break
    extra=b''.join(pista)
    need(tipo==240 and recibidos==1 and not any(entrada[i:c]) and len(extra)<=c-b,
         'El hueco de VOX no está vacío o es insuficiente')
    return b,extra,cuenta

def _publicar(user,src,sonido,programa):
    ruta=user/'mods/SpanishCodec_ES/shared/vox.dat'
    wav=user/'psx_audio'/NUEVO
    marca=src/'source/discovery.generated'
    need(not marca.exists() and not wav.exists() and not ruta.is_symlink(),
         'Se requiere una instalación nueva para añadir la rama VR')
    original=ruta.read_bytes()
    pos,extra,cuenta=_anexo(original,user/'demo_audio')
    from vr_texto import marcar
    extra=marcar(extra)
    need(pos+len(extra)<=0x566*2048 and not any(original[pos:pos+len(extra)]),
         'La marca extra del subtítulo no cabe en el hueco')
    with io.BytesIO() as salida:
        with wave.open(salida,'wb') as f:
            f.setparams((1,2,22050,0,'NONE',''))
            f.writeframes(sonido)
        fichero=salida.getvalue()
    with tempfile.TemporaryDirectory(dir=ruta.parent) as tmp:
        nuevo=Path(tmp)/'vox.dat'
        with nuevo.open('xb') as f:
            f.write(memoryview(original)[:pos]);f.write(extra)
            f.write(memoryview(original)[pos+len(extra):])
        need(nuevo.stat().st_size==len(original),'Cambió el tamaño del VOX GC')
        estado=dict(wav=NUEVO,sha256_wav=_sha(fichero),inicio=pos,longitud=len(extra),
                    sha256_tramo=_sha(extra),firmas_demo_revisadas=cuenta,sector_gc=VR,
                    ms=7530,muestras=166040,instalada=True,subtitulo_vr=True,inicio_300hz=1122,fin_300hz=2259)
        creados=[]
        try:
            for destino,data in ((wav,fichero),(marca,b'VR_055F_7530\n'+programa)):
                with destino.open('xb') as f:
                    creados.append(destino);f.write(data)
            need(_wav(wav,7530)==(sonido,22050,1),'WAV alternativo distinto')
            os.replace(nuevo,ruta)
        except Exception:
            for y in creados:y.unlink(missing_ok=True)
            raise
    return estado

def preparar(checks,radios,vox,codec,user,src,decoder,c1,opcion=None):
    """Verifica las ramas del helipuerto. Instala la variante solamente con marca VR."""
    user,src=Path(user),Path(src)
    res=dict(ok=False,instalada=False,call=CALL,bloque_codec=BASE,fragmentos=[])
    try:
        objetivo=[c for c in checks if int(c['call'])&0xffffff==CALL]
        need(objetivo and all(x['packed']==PACKED and x['frecuencia']==14085 for x in objetivo),
             'El disparador de radio de demo02a no coincide')
        res['ejecutable_comprobado']=_titulo(*_cd(c1,src))
        _escenario((user/'mods/RebuildNarrativa/disc1/stage.dat').read_bytes())
        ramas=_radio(radios[1])
        need([(i,h) for i,s,h in ramas]==[(i,h) for i,s,h in _radio(radios[2])],
             'Los dos guiones de RADIO no coinciden')
        ids=_codec(codec);ids.insert(2,None)
        need([s for i,s,h in ramas]==[0x2158,0x216c,0x228d,0x2184,0x21ae],
             'VOX del helipuerto de otra edición')
        runtime=_mezclador(src)
        need(VR not in runtime,'Identificador de VOX ya utilizado')
        trozos=[]
        for (i,s,h),k,tipo in zip(ramas,ids,['inicio','rapida','vr','lenta','cierre']):
            pcm,hz,ch=_voz(vox[1],s,decoder)
            need((hz,ch)==(22050,1),'Formato de voz distinto')
            frag=dict(cd=1,sector=s,evento=i,pcm_psx=_sha(pcm),rama=tipo)
            if tipo in ('rapida','vr'):trozos.append(pcm)
            if k is not None:
                cd,ms,name=runtime[k];ruta=f'CD{cd}/{name}'
                need(_wav(user/'psx_audio'/ruta,ms)==(pcm,hz,ch),f'WAV distinto para {k:06X}')
                frag.update(wav=ruta,id_gc=f'{k:06X}',pcm_gc=_sha(pcm),ms=ms)
            res['fragmentos'].append(frag)
        need([len(x) for x in trozos]==[164920,167160],'Voz de Discovery incompleta')
        activo,res['origen_vr']=seleccion(os.getenv('MGS_PSX_VR','') if opcion is None else opcion)
        res.update(vr=activo,condicion_psx='118000b6 < 1 && 118000b8 < 600 && 14010387 && 11800000 == 0',
                   condicion_gc='19800164 < 36000 && VR && 11800000 == 0')
        if activo:
            from vr_texto import generar
            programa=generar(codec,radios[1],ramas[2][0])
            res.update(_publicar(user,src,b''.join(trozos),programa))
            res['fragmentos'][2].update(wav=NUEVO,id_gc=f'{VR:06X}',desde_muestra=82460)
        res.update(ok=True,estado='RAMAS_VR' if activo else 'RAMAS_SIN_VR',
                   detalle=('Discovery disponible con entrenamiento VR, respuesta rápida y cero partidas terminadas.'
                            if activo else 'Sin marca VR. Verificadas las dos respuestas y sus voces comunes.'))
    except Exception as exc:
        res.update(detalle=str(exc) or type(exc).__name__,estado='SIN_VERIFICAR')
    for row in checks:
        if int(row['call'])&0xffffff==CALL:
            row.update({k:res[k] for k in ('ok','estado','detalle','fragmentos')})
    return res
