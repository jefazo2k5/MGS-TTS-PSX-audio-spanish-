"""Verifica en lectura los sonidos del códec final contra RADIO.DAT y VOX.DAT.

El guion activado se entrega como entrada. Las referencias salen de los archivos
de esta instalación, incluidos los procedimientos del CODEC y el mezclador RC3.
"""
from pathlib import Path
import hashlib, re, wave
from historia.gcl import Body, sf, need

VOZ=bytes.fromhex('58e601')
INICIO=bytes.fromhex('d1c857')


def _entero(v):
    return int(v,0) if isinstance(v,str) else int(v)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _posiciones(datos,firma):
    """Comprueba una marca breve en el subtítulo local sin distribuir la frase."""
    largo,huella=firma
    vista=memoryview(datos)
    for i in range(len(vista)-largo+1):
        if _sha(vista[i:i+largo])==huella:
            yield i


def _contiene(datos,firma):
    return next(_posiciones(datos,firma),None) is not None


def _unico(xs,nombre):
    datos=list(xs)
    need(len(datos)==1,f'{nombre} aparece {len(datos)} veces')
    return datos[0]


def _eventos(radio,offset,frecuencia):
    need(0<=offset<=len(radio)-11 and radio[offset+8]==128,'Cabecera RADIO no reconocida')
    need(int.from_bytes(radio[offset:offset+2],'big')==frecuencia,'Frecuencia distinta en RADIO')
    limite=offset+9+int.from_bytes(radio[offset+9:offset+11],'big')
    need(offset+11<limite<=len(radio) and radio[limite-1]==0,'Fin de conversación RADIO inválido')
    p=offset+11
    eventos=[]
    while p<limite-1:
        need(p+4<=limite and radio[p]==255,'Rama de RADIO no lineal')
        tipo=radio[p+1]
        fin=p+2+int.from_bytes(radio[p+2:p+4],'big')
        need(p+4<=fin<=limite-1,'Evento RADIO truncado')
        if tipo==2:
            need(p+11<fin and radio[p+8]==128 and radio[fin-1]==0 and
                 p+9+int.from_bytes(radio[p+9:p+11],'big')==fin,
                 'Evento de voz PSX no reconocido')
            sector=int.from_bytes(radio[p+4:p+8],'big')
            eventos.append((p,sector,_sha(radio[p+8:fin])))
        else:
            # También existen condiciones sobre efectos de radio, sin diálogo.
            need(tipo in (1,3,4,5,6,7,8,9,16,64) and b'\xff\x02' not in radio[p+4:fin],
                 'La llamada RADIO contiene saltos o eventos de voz anidados')
        p=fin
    need(p==limite-1 and eventos,'La llamada RADIO no contiene voces lineales')
    return eventos


def _radio(radios,offset,frecuencia):
    eventos={cd:_eventos(radios[cd],offset,frecuencia) for cd in (1,2)}
    need([(p,h) for p,s,h in eventos[1]]==[(p,h) for p,s,h in eventos[2]],
         'RADIO presenta una estructura o un texto diferente entre discos')
    resultado=[]
    for i,(p,_,_) in enumerate(eventos[1]):
        destinos={cd:eventos[cd][i][1] for cd in eventos if eventos[cd][i][1]}
        need(destinos,'RADIO no declara sector VOX en ninguno de los dos discos')
        resultado.append((p,destinos))
    return resultado


def _codec(codec,packed,frecuencia):
    inicio=16*(packed&0xffffff)
    need(codec[inicio:inicio+4]==sf.STAMP,'Bloque de CODEC no reconocido')
    limite=codec.find(sf.STAMP,inicio+4)
    while limite!=-1 and limite%16:limite=codec.find(sf.STAMP,limite+4)
    raw=codec[inicio:len(codec) if limite==-1 else limite]
    q=sf.parse_gcx_payload(raw)
    principal=Body(raw[q['main_offset']:q['trailing_offset']])
    directorio={}
    for r in q['procedure_table']:
        h=r['hash']
        if h[:2] in ('00','05'):
            ident=h[2:]
            need(ident not in directorio,'Procedimiento de CODEC ambiguo en castellano')
            directorio[ident]=r['offset']
    posiciones=sorted({r['offset'] for r in q['procedure_table']})
    fin=dict(zip(posiciones,posiciones[1:]+[q['code_bytes']]))
    entrada=_unico((k for k in principal.kids[0] if principal.ident(k)==INICIO),'Entrada de CODEC')
    args=principal.kids[entrada]
    need(len(args)>=5 and principal.bytes(args[2])==b'\1'+frecuencia.to_bytes(2,'little'),
         'Frecuencia distinta en el CODEC de GameCube')
    raiz=_unico((u for u in args if principal.by[u][1]>>4==8),'Guion de CODEC')
    voces=[]
    def recorrer(b,grupo,pila):
        need(not b.opaque and len(pila)<24 and len(voces)<256,'Procedimiento opaco o recursivo')
        for u in b.kids[grupo]:
            tipo=b.by[u][1]>>4
            if tipo==7:
                dato=b.bytes(u)
                need(len(dato)==5 and dato[-1]==0,'Procedimiento parametrizado en CODEC')
                ident=dato[1:4][::-1].hex()
                need(ident in directorio and ident not in pila,'Referencia española ausente o recursiva')
                p=directorio[ident];base=q['code_offset']
                t=Body(raw[base+p:base+fin[p]])
                recorrer(t,0,pila+(ident,))
            elif b.ident(u)==VOZ:
                k=b.kids[u][0]
                need(b.by[k][1]==10 and len(b.bytes(k))==5,'ID dinámico de voz')
                voces.append((int.from_bytes(b.bytes(k)[1:],'little'),pila[-1] if pila else 'main'))
            elif b.bytes(u)!=b'\0':
                # Los condicionales que sólo controlan efectos y banderas
                # no alteran la lista de voces. No elegir una rama con voz.
                need(tipo in (3,6) and not any(u in b.by[v][4] and
                     (b.by[v][1]>>4==7 or b.ident(v)==VOZ) for v in b.by),
                     'El guion de CODEC contiene una rama dinámica')
    recorrer(principal,raiz,())
    need(voces,'No se han encontrado voces en el CODEC activo')
    return voces


def _mezclador(src):
    # Esta es la tabla consultada en tiempo de ejecución por el mezclador.
    # No se emplean recetas de extracción ni relaciones PSX/GC preexistentes.
    h=(Path(src)/'source'/'psx_codec_es.h').read_text(encoding='utf-8-sig')
    if (Path(src)/'source/pausas.generated').exists():
        from vr_hangar import pausas
        h=pausas(h.encode('utf8'),Path(src)).decode('utf8')
    from ascensor_cabecera import aplicar as ascensor
    h=ascensor(h.encode('utf8'),Path(src)).decode('utf8')
    from campbell_cabecera import aplicar as campbell
    h=campbell(h.encode('utf8'),Path(src)).decode('utf8')
    from otacon_cabecera import aplicar as otacon
    h=otacon(h.encode('utf8'),Path(src)).decode('utf8')
    from mei_cabecera import aplicar as mei
    h=mei(h.encode('utf8'),Path(src)).decode('utf8')
    from nastasha_cabecera import aplicar as nastasha
    h=nastasha(h.encode('utf8'),Path(src)).decode('utf8')
    from miller_cabecera import aplicar as miller
    h=miller(h.encode('utf8'),Path(src)).decode('utf8')
    from miller_extra_cabecera import aplicar as miller_extra
    h=miller_extra(h.encode('utf8'),Path(src)).decode('utf8')
    tabla=_unico(re.findall(r'constexpr\s+Entry\s+entries\[\]\s*=\s*\{(.*?)\};',h,re.S),'Tabla del mezclador')
    patron=r'\{\s*0x([\dA-Fa-f]{6})u,\s*([12])u,\s*(\d+)u,\s*L"([a-zA-Z0-9_-]+\.wav)"\s*\}'
    entradas={}
    for clave,cd,ms,wav in re.findall(patron,tabla):
        num=int(clave,16)
        need(num not in entradas,'ID de voz repetido en el mezclador')
        entradas[num]=(int(cd),int(ms),wav)
    need(entradas and len(entradas)==tabla.count('{') and list(entradas)==sorted(entradas),
         'La tabla de búsqueda binaria del mezclador no es válida')
    return entradas


def _voz(vox,sector,decoder):
    pos=sector*2048
    need(vox[pos:pos+4]==b'\x10\x08\0\0','El sector no inicia una voz VOX')
    cabecera=None
    partes=[]
    while True:
        need(pos+4<=len(vox),'VOX sin terminador')
        t=vox[pos]
        if t==240:break
        n=int.from_bytes(vox[pos+1:pos+4],'little')
        need(4<=n<=len(vox)-pos,'Paquete VOX truncado')
        if t==1:partes.append(vox[pos+4:pos+n])
        if t==2:
            need(cabecera is None,'Más de una cabecera VOX')
            cabecera=vox[pos+4:pos+n]
        pos+=n
    data=b''.join(partes)
    need(data and cabecera and len(cabecera)>=12 and int.from_bytes(cabecera[:4],'big')==len(data),
         'Tamaño de voz ADPCM incorrecto')
    return decoder.pcm(data,cabecera)


def _wav(path,ms):
    with wave.open(str(path),'rb') as f:
        n,hz,ch=f.getnframes(),f.getframerate(),f.getnchannels()
        need(f.getsampwidth()==2 and f.getcomptype()=='NONE' and (hz,ch) in ((22050,1),(32000,2)),
             'Formato WAV no compatible con el mezclador')
        data=f.readframes(n)
    need(n and len(data)==2*n*ch,'WAV incompleto')
    mezcladas=(n*32000+hz//2)//hz
    need(abs((mezcladas*1000+16000)//32000-ms)<=1,'Duración WAV rechazada por el mezclador')
    return data,hz,ch


def _comparar(row,radios,vox,codec,wav,mezclador,decoder):
    offset=_entero(row['call'])&0xffffff
    packed=_entero(row['packed'])
    frecuencia=_entero(row['frecuencia'])
    row['bloque_codec']=16*(packed&0xffffff)
    ps=_radio(radios,offset,frecuencia)
    gc=_codec(codec,packed,frecuencia)
    need(len(ps)==len(gc),f'Hay {len(ps)} voces PSX y {len(gc)} voces activas en GC')
    for (pos,sectores),(ident,proc) in zip(ps,gc):
        frag=dict(evento=pos,id_gc=f'{ident:06X}',procedimiento=proc,ok=False)
        row['fragmentos'].append(frag)
        need(ident in mezclador,f'La voz {ident:06X} no pasa por el mezclador de PSX')
        cd,ms,nombre=mezclador[ident]
        ruta=f'CD{cd}/{nombre}'
        frag.update(wav=ruta,ms=ms)
        destino=cd if cd in sectores else next(iter(sectores))
        sector=sectores[destino]
        frag.update(cd=destino,sector=sector)
        original,hz,ch=_voz(vox[destino],sector,decoder)
        actual,hz2,ch2=_wav(Path(wav)/ruta,ms)
        frag.update(hz=hz,canales=ch,pcm_psx=_sha(original),pcm_gc=_sha(actual))
        need((hz,ch)==(hz2,ch2) and len(original)%(2*ch)==0,'Formato de la voz PSX distinto al activo')
        need(original.startswith(actual),f'El sonido activo de {ident:06X} difiere del sector PSX {sector:#x}')
        resto=original[len(actual):]
        need(not any(resto),f'Falta audio al final de {ident:06X}')
        frag.update(ok=True,silencio_final_omitido_muestras=len(resto)//(2*ch),
                    silencio_final_omitido_ms=round(1000*len(resto)/(2*ch*hz),3))
    corto=any(x['silencio_final_omitido_muestras'] for x in row['fragmentos'])
    row.update(ok=True,estado='SOLO_SILENCIO_FINAL_OMITIDO' if corto else 'PCM_IDENTICO',
               detalle='Sólo se omiten ceros finales.' if corto else 'Coinciden todas las muestras y el orden.')


def comprobar(llamadas, radios, vox, codec, wav, src, decoder):
    """Devuelve un diagnóstico por llamada. Un fallo no cambia ni bloquea las demás."""
    tabla=None
    informe=[]
    for llamada in llamadas:
        row=dict(llamada)
        row.update(ok=False,estado='SIN_VERIFICAR',detalle='',fragmentos=[])
        try:
            if tabla is None:tabla=_mezclador(src)
            _comparar(row,radios,vox,codec,wav,tabla,decoder)
        except Exception as exc:
            row['detalle']=str(exc) or type(exc).__name__
        informe.append(row)
    return informe
