"""Rebuild PAL 13.6 RC4. Subtítulos de los STREAM del montaje castellano."""
from pathlib import Path
import hashlib, json, os, struct, tempfile

from PSX import extractor as ps
from leer_guiones import _rotulos_psx, _rotulos_gc, _GLIFOS_GC

LIMITE = 0x4d6 * 2048
FIRMA = "4352cc718408114403a3d1ebacc52010bfe220be0eab98dfadc3356647599df9"
MODS = Path("Juego/user/mods")
VOX = MODS / "SpanishCodec_ES/shared/vox.dat"
COPIAS = Path("Respaldo_subtitulos_STREAM")
LIQUID = ('5111','5112','5113','5360l','5114','5115','5116')
NUEVOS = ('5121','5122','5143')
ES = 0x50004
H = struct.Struct('>4I')
FILA = struct.Struct('<4I')
GLIFOS = {c: n for n, c in _GLIFOS_GC.items()}

# Flujo de voz instalado -> sector de subtítulos en el VOX PAL.
# Los pares estéreo tienen una sola pista de texto.
SECTORES = {
    '0300': 0x011, '0301': 0x012, '0302': 0x12a, '0303': 0x12b, '0304': 0x12c,
    '0305': 0x12d, '0306': 0x12e, '0307': 0x12f, '0308': 0x130, '0309': 0x131,
    '0310': 0x132, '0311': 0x133, '0312': 0x134, '0320': 0x14f, '0321': 0x150,
    '0322': 0x151, '0323': 0x152, '0324': 0x153, '0325': 0x154, '0326': 0x155,
    '0327': 0x156, '0328': 0x157, '0329': 0x158, '0330': 0x159, '0331': 0x15b,
    '0332': 0x15c, '0333': 0x15d, '0334': 0x15e, '0350': 0x18b, '0351': 0x18c,
    '0352': 0x18d, '0353': 0x18e, '0354': 0x18f, '0355': 0x190, '5007': 0x001,
    '5012': 0x008, '5013': 0x009, '5015': 0x00b, '5016': 0x00c, '5017': 0x00d,
    '5018': 0x00f, '5019': 0x014, '5021': 0x017, '5023': 0x019, '5025': 0x01b,
    '5031': 0x022, '5032': 0x023, '5033': 0x024, '5034': 0x025, '5035': 0x026,
    '5054': 0x03a, '5079': 0x04a, '5083': 0x062, '5084': 0x063, '5085': 0x064,
    '5086': 0x065, '5087': 0x066, '5088': 0x067, '5089': 0x068, '5090': 0x069,
    '5099': 0x06f, '5100': 0x09c, '5102': 0x0a6, '5103': 0x0a7, '5104': 0x0a9,
    '5111': 0x0ae, '5112': 0x0b0, '5113': 0x0b1, '5114': 0x0b2, '5115': 0x0b5,
    '5116': 0x0b8, '5121': 0x0c7, '5122': 0x0c9, '5123': 0x0cb, '5124': 0x0cc,
    '5125': 0x0cd, '5126': 0x0ce, '5127': 0x0cf, '5128': 0x0d0, '5129': 0x0d1,
    '5130': 0x0d2, '5131': 0x0d3, '5132': 0x0d4, '5133': 0x0d5, '5135': 0x0d7,
    '5136': 0x0d8, '5143': 0x0e9, '5144': 0x0eb, '5165': 0x0f0, '5166': 0x0f1,
    '5167': 0x0f2, '5168': 0x0f3, '5169': 0x0f5, '5170': 0x0f6, '5172': 0x0f8,
    '5174': 0x0f9, '5175': 0x0fa, '5176': 0x0fb, '5177': 0x0fd, '5178': 0x0fe,
    '5179': 0x0ff, '5180': 0x100, '5181': 0x101, '5197': 0x103, '5248': 0x10b,
    '5249': 0x10c, '5250': 0x10d, '5251': 0x10e, '5253': 0x10f, '5254': 0x110,
    '5261': 0x111, '5267': 0x112, '5268': 0x113, '5273': 0x114, '5274': 0x115,
    '5276': 0x116, '5278': 0x117, '5279': 0x118, '5293': 0x119, '5294': 0x11a,
    '5295': 0x11b, '5296': 0x11c, '5301': 0x11e, '5302': 0x123, '5303': 0x128,
    '5312': 0x135, '5313': 0x136, '5314': 0x137, '5315': 0x138, '5316': 0x139,
    '5317': 0x13a, '5318': 0x13b, '5319': 0x13c, '5320': 0x13d, '5321': 0x13e,
    '5322': 0x13f, '5323': 0x140, '5324': 0x141, '5325': 0x142, '5326': 0x143,
    '5327': 0x144, '5328': 0x145, '5329': 0x146, '5330': 0x147, '5332': 0x15f,
    '5333': 0x160, '5334': 0x161, '5335': 0x162, '5336': 0x163, '5337': 0x164,
    '5338': 0x165, '5339': 0x166, '5340': 0x167, '5341': 0x168, '5342': 0x169,
    '5343': 0x16a, '5344': 0x16b, '5345': 0x16c, '5346': 0x16d, '5347': 0x16e,
    '5348': 0x16f, '5349': 0x170, '5360l': 0x0ab, '5390': 0x06a, '5392': 0x070,
    '5393': 0x071, '5394': 0x072, '5395': 0x073, '5396': 0x074, '5397': 0x075,
    '5398': 0x076, '5399': 0x077, '5400': 0x078, '5401': 0x07a, '5402': 0x07b,
    '5403': 0x07c, '5404': 0x07d, '5405': 0x07f, '5406': 0x080, '5407': 0x082,
    '5408': 0x083, '5414': 0x089, '5416': 0x08c, '5419': 0x0a3, '5420': 0x090,
    '5421': 0x091, '5422': 0x092, '5423': 0x093, '5424': 0x094, '5425': 0x096,
    '5426': 0x097, '5427': 0x098, '5429': 0x09a, '5430': 0x09d, '5431': 0x09e,
    '5445': 0x04b, '5446': 0x04c, '5447': 0x04d, '5450': 0x050, '5451': 0x052,
    '5454': 0x053, '5455': 0x054, '5456': 0x055, '5457': 0x056, '5458': 0x057,
    '5459': 0x058, '5467': 0x059, '5468': 0x05a, '5472': 0x05d, '5473': 0x05e,
    '5475': 0x05f, '5479': 0x106, '5484l': 0x10a,
}

# Para cada corte de speech.json, índices de los rótulos del VOX de PSX.
CORTES = {
    '5007': [[0],[1,2],[3,4,5,6,7],[8,9],[10,11,12],[13,14]],
    '5360l': [[0],[1],[2],[3],[4],[5]],
    '5479': [[0],[1],[2,3,4],[5],[6,7],[8]],
    '5301': [[0,1],[2],[6],[2],[3],[4],[5,6,7],[8],[8],[9],[10,11]],
    '5302': [[0],[1],[2],[3],[4],[5],[6],[7],[8],[9,10],[11]],
    '5303': [[0],[1],[2],[3,4]],
}
# Correspondencia de locutores cuando el cambio de página difiere del DVD.
LOCUTOR = {'5104': [0,1,2,3,4,5,7], '5007': [0,1,2,3,4,5,5,6,7,7,8,9,10,11,12]}

def exigir(ok, texto):
    if not ok:
        raise ValueError(texto)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def leer(p):
    return json.loads(p.read_text('utf-8-sig'))

def disponible(root, sid, indices, plan, ultimo):
    canales = (sid,sid[:-1]+'r') if sid.endswith('l') else (sid,)
    usados = []
    for canal in canales:
        cuenta, muestras, firma = indices.get(canal, (0,0,''))
        discos = [d for d in (1,2) if plan.get((d,canal)) in ('INSTALL','REPLACE')]
        if not discos or len(discos) != cuenta or ultimo > round(muestras*300/32000):
            return False
        for d in discos:
            path = root / MODS / 'Speech_PSX_ES' / f'disc{d}/shared/audio/stream' / canal
            if not path.is_file():
                return False
            data = path.read_bytes()
            if len(data)<96 or sha(data)!=firma or struct.unpack_from('>I4xI',data)!=(muestras,32000):
                return False
        usados.append(discos)
    return usados[0] == usados[-1]

def codificar(txt):
    if len(txt)>35:
        cortes = [i for i,c in enumerate(txt) if c==' ' and max(i,len(txt)-i-1)<=36]
        exigir(cortes,'No cabe el texto en dos lineas.')
        j = min(cortes,key=lambda i: abs(2*i+1-len(txt))-(4 if txt[i-1] in '.,!?' else 0))
        txt = txt[:j]+'\n'+txt[j+1:]
    raw = b''.join(bytes([31,GLIFOS[c]]) if c in GLIFOS else c.encode('ascii') for c in txt)
    return raw + bytes(4-len(raw)%4)

def cuerpo(lineas):
    salida = bytearray()
    previo = 0
    for a,b,voz,txt in lineas:
        exigir(previo<=a<b and txt,'Marca PSX o texto incorrecto.')
        raw = codificar(txt)
        salida += FILA.pack(a,b,voz,16+len(raw)) + raw
        previo = b
    bloque = struct.pack('<I',len(salida)) + salida
    return bloque + bytes(16-len(bloque)%16)

def recorrer(datos, inicio):
    p=inicio
    while p+16<=len(datos):
        tipo,n,t,aux = H.unpack_from(datos,p)
        exigir(n>=16 and n%16==0 and p+n<=len(datos),'Bloque PAL incorrecto.')
        yield tipo,t,aux,bytes(datos[p:p+n])
        if tipo==240:
            return
        p+=n
    raise ValueError('Falta el cierre del STREAM.')

def insertar(datos,sid,sector,lineas):
    inicio=sector*2048
    originales=list(recorrer(datos,inicio))
    fin=inicio+sum(len(b) for _,_,_,b in originales)
    tope=(fin+2047)//2048*2048
    exigir(tope<=len(datos) and not any(datos[fin:tope]),'Hay datos en el espacio de reserva.')
    altas=[]; flujo=[]; reloj=0; pista=0; declara=0
    for tipo,t,aux,b in originales:
        if tipo==16:
            if aux==ES:
                declara+=1
            altas.append(b)
        elif tipo==ES:
            reloj=min(t,lineas[0][0])
            pista+=1
        elif tipo!=240:
            flujo.append((t,tipo,b))
    nueva=sid in NUEVOS
    exigir(declara==pista==int(not nueva),'Idioma inesperado en STREAM '+sid)
    if nueva:
        idx=next(i for i,d in enumerate(altas) if H.unpack(d)[3]==0x70004)
        altas.insert(idx,H.pack(16,16,0,ES))
    contenido=cuerpo(lineas)
    bloque=H.pack(ES,16+len(contenido),reloj,0)+contenido
    # Mantener el orden de los otros idiomas y los paquetes 7 de animacion.
    idx=next((i for i,(t,tp,_) in enumerate(flujo)
              if t>reloj or (t==reloj and tp==0x70004)),len(flujo))
    flujo.insert(idx,(reloj,ES,bloque))
    resultado=b''.join(altas+[b for _,_,b in flujo]+[originales[-1][3]])
    exigir(len(resultado)<=tope-inicio,'Falta espacio en STREAM '+sid)
    datos[inicio:tope]=resultado.ljust(tope-inicio,b'\0')
    def conservar(paquetes):
        return [b for tp,t,aux,b in paquetes if tp!=ES and not (tp==16 and aux==ES)]
    control=list(recorrer(datos,inicio))
    exigir(conservar(control)==conservar(originales) and [b for tp,t,x,b in control if tp==ES]==[bloque],
           'No se ha podido validar el STREAM '+sid)
    leido=list(_rotulos_gc(bloque,0,len(bloque)))
    exigir([(a,b,' '.join(txt.split())) for a,b,txt in leido]==[(a,b,txt) for a,b,_,txt in lineas],
           'No se ha podido releer el texto PSX de '+sid)
    return len(lineas)

def reemplazar(path, anterior, nuevo):
    # Preparar en el mismo volumen. El mod sigue intacto hasta el reemplazo.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp)/'nuevo.bin'
        with stage.open('xb') as f:
            f.write(nuevo)
            f.flush()
            os.fsync(f.fileno())
        exigir(stage.read_bytes()==nuevo,'Error al verificar el archivo temporal.')
        exigir(path.read_bytes()==anterior,'VOX cambio durante el ajuste. Vuelve a intentarlo.')
        os.replace(stage,path)

def montar(ficha, titulos, hz, muestras):
    """Convierte fotogramas de PSX PAL a ticks PAL usando el montaje de la voz."""
    sid=ficha['stream']
    salida=[]
    if 'montaje_ms' in ficha:
        for j,((lo,hi,dest),indices) in enumerate(zip(ficha['montaje_ms'],CORTES[sid],strict=True)):
            for idx in indices:
                a,b,texto=titulos[idx]
                # Dos cortes del epílogo reutilizan solo el inicio de una respuesta.
                if sid=='5301' and j==1:
                    texto=texto.partition(',')[0]
                if sid=='5301' and j==8:
                    texto=texto.lstrip('.').partition('.')[0]+'.'
                inicio=max(lo,a*40)
                fin=min(hi,b*40)
                exigir(inicio<fin,'Rótulo fuera del montaje de '+sid)
                salida.append((round((dest+inicio-lo)*.3),round((dest+fin-lo)*.3),texto))
    else:
        inicio,fin=ficha.get('tramo_pcm',(0,muestras))
        exigir(0<=inicio<fin<=muestras,'Corte fuera de la toma de '+sid)
        for a,b,texto in titulos:
            x=max(0,round(a*12-inicio*300/hz))
            y=min(round((fin-inicio)*300/hz),round(b*12-inicio*300/hz))
            if x<y:
                salida.append((x,y,texto))
    exigir(salida,'Sin subtítulos PSX para '+sid)
    return salida

def extraer(cds,ficha):
    sid=ficha['stream']
    cd=cds[ficha['cd_psx']]
    audio,h,paquetes=ps.ps_packets(cd,2048*ficha['sector_psx'])
    exigir(ps.H(audio)==ficha['adpcm_sha256'] and h[8]==1 and ficha['hz']==32000,
           'La voz PSX no coincide con '+sid)
    titulos=[]
    for p in paquetes:
        if p['type']==3:
            off=p['offset']
            titulos.extend(_rotulos_psx(cd[off+4:off+p['bytes']],True))
    return montar(ficha,titulos,{8:22050,12:32000,240:44100}[h[6]],(len(audio)-16)*28//16)

def locutores(original,sector,sid,n):
    if sid in NUEVOS:
        return [0]*n
    bloque,=[b for tp,t,x,b in recorrer(original,sector*2048) if tp==ES]
    p=20
    fin=p+struct.unpack_from('<I',bloque,16)[0]
    ids=[]
    while p+16<=fin:
        _,_,voz,paso=FILA.unpack_from(bloque,p)
        exigir(16<=paso<=fin-p and paso%4==0,'Fila PAL incorrecta en '+sid)
        ids.append(voz)
        p+=paso
    if len(set(ids))==1:
        return [ids[0]]*n
    return [ids[i] for i in LOCUTOR.get(sid,range(len(ids)))]

def convertir(root,original,cds,filas):
    exigir(sha(original)==FIRMA,'El bloque de subtítulos STREAM no corresponde al DVD PAL.')
    indices={s:(c,n,h) for s,c,n,h in leer(root/'STREAM.json')}
    plan={(e['dvd'],e['stream']):e['action'] for e in leer(root/'REVISION_STREAM.json')}
    fichas={r['stream']:r for r in filas}
    datos=bytearray(original)
    hechos={}
    for sid,sector in SECTORES.items():
        textos=extraer(cds,fichas[sid])
        if not disponible(root,sid,indices,plan,textos[-1][1]):
            continue
        ids=locutores(original,sector,sid,len(textos))
        lineas=[(a,b,voz,txt) for (a,b,txt),voz in zip(textos,ids,strict=True)]
        hechos[sid]=insertar(datos,sid,sector,lineas)
    exigir(len(datos)==LIMITE,'Ha cambiado el espacio reservado para STREAM.')
    informe=dict(streams=len(hechos),rotulos=sum(hechos.values()),sha256=sha(datos),
                 omitidos=sorted(set(SECTORES)-hechos.keys()))
    return bytes(datos),informe

def instalar(root,cds,filas,actualizacion=False):
    ruta=root/VOX
    exigir(ruta.is_file() and not ruta.is_symlink() and ruta.stat().st_size==97445888,
           'VOX ausente o incompatible.')
    antes=ruta.read_bytes()
    base=antes[:LIMITE]
    carpeta=root/COPIAS
    if actualizacion and sha(base)!=FIRMA:
        # Reconocer las pruebas privadas 01 y 02, y las actualizaciones interrumpidas.
        firma=sha(antes)
        respaldo=carpeta/('PSX_'+firma+'.bin')
        if not respaldo.is_file():
            respaldo=carpeta/'RC3.bin'
        exigir(respaldo.is_file(),'Se detectó otra modificación de los subtítulos. Se conserva.')
        b=respaldo.read_bytes()
        exigir(len(b)==LIMITE+32 and sha(b[32:])==FIRMA and b[:32].hex()==firma,
               'El respaldo de subtítulos no corresponde a esta instalación.')
        base=b[32:]
    nuevo,informe=convertir(root,base,cds,filas)
    if actualizacion:
        exigir(informe['streams'],'No hay voces PSX verificadas para actualizar.')
    if antes[:LIMITE]!=nuevo:
        despues=nuevo+antes[LIMITE:]
        if actualizacion:
            carpeta.mkdir(exist_ok=True)
            firma=hashlib.sha256(despues)
            copia=carpeta/('PSX_'+firma.hexdigest()+'.bin')
            backup=firma.digest()+base
            if not copia.exists():
                with tempfile.TemporaryDirectory(dir=carpeta) as tmp:
                    temporal=Path(tmp)/'original.bin'
                    temporal.write_bytes(backup)
                    os.replace(temporal,copia)
            exigir(copia.read_bytes()==backup,'Respaldo de VOX no válido.')
        reemplazar(ruta,antes,despues)
    print(f"STREAM PSX · {informe['rotulos']} subtítulos en {informe['streams']} voces. "
          f"Se conservan {len(informe['omitidos'])} sin voz verificada.",flush=True)
    return informe

def verificar(root,informe):
    with (root/VOX).open('rb') as f:
        exigir(sha(f.read(LIMITE))==informe['sha256'],'Los subtítulos STREAM han cambiado.')
    exigir(informe['streams']+len(informe['omitidos'])==len(SECTORES)
           and informe['streams']<=informe['rotulos']<=390,'Informe STREAM incorrecto.')
