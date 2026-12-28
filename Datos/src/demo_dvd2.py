"""Catálogo PAL por disco y mezcla externa. El contenido se genera solo en el PC del jugador."""
from pathlib import Path
import struct,hashlib,shutil,tempfile,csv,json,mmap,wave,os,re
from collections import defaultdict
from binascii import crc32
from dataclasses import dataclass
import demo

# Lector de páginas procedente de gc_audio del Taller DEMO.
_REV = bytes(int(f'{n:08b}'[::-1], 2) for n in range(256))
_NOGP = 0xffffffffffffffff


def _crc(data):
    """CRC de Ogg con bits reflejados para emplear la rutina nativa de Python."""
    n = crc32(data.translate(_REV), 0xffffffff) ^ 0xffffffff
    return int.from_bytes(n.to_bytes(4, 'little').translate(_REV), 'big')


@dataclass
class Toma:
    ogg: bytes
    extras: tuple
    subs: list
    estado: str
    aviso: str
    hz: int = 0
    canales: int = 0
    muestras: int = 0
    eos: bool = False
    paginas: int = 0

    @property
    def segundos(self):
        return self.muestras / self.hz if self.hz else 0.0


def _pagina(data, pos):
    if pos + 27 > len(data):
        raise ValueError('cabecera de página incompleta')
    if data[pos:pos+5] != b'OggS\x00':
        raise ValueError('cabecera de página no válida')
    flag = data[pos+5]
    gp, serial, seq, expected, nl = struct.unpack_from('<QIIIB', data, pos+6)
    body = pos + 27 + nl
    if body > len(data):
        raise ValueError('tabla de segmentos incompleta')
    end = body + sum(data[pos+27:body])
    if end > len(data):
        raise ValueError('página OGG truncada')
    if _crc(data[pos:pos+22] + bytes(4) + data[pos+26:end]) != expected:
        raise ValueError('CRC de página incorrecto')
    return flag, gp, serial, seq, body, end, bool(nl and data[body-1] == 255)


def _cadena(data, start):
    """Valida un flujo Vorbis y devuelve solo su prefijo continuo."""
    pos, seq, samples, rate, channels = start, 0, 0, 0, 0
    serial, continued, eos, error = None, False, False, ''
    while pos < len(data):
        if seq and not any(data[pos:pos+16]) and not any(data[pos:]):
            break  # relleno de un OGG inyectado sin marca EOS
        try:
            flags, gp, stream, number, body, end, tail = _pagina(data, pos)
            if flags & ~7 or bool(flags & 2) != (seq == 0) or number != seq:
                raise ValueError('secuencia de páginas rota')
            if bool(flags & 1) != continued or (flags & 4 and tail):
                raise ValueError('paquete Vorbis interrumpido')
            if seq == 0:
                serial = stream
                if end - body < 30 or data[body:body+11] != b'\x01vorbis\0\0\0\0':
                    raise ValueError('el audio OGG no es Vorbis')
                channels, rate = struct.unpack_from('<BI', data, body+11)
                if channels == 0 or rate == 0:
                    raise ValueError('canales o frecuencia no válidos')
            if stream != serial:
                raise ValueError('cambio de flujo inesperado')
            if gp != _NOGP:
                if gp < samples:
                    raise ValueError('retroceso en la posición de muestras')
                samples = gp
            continued = tail
            pos, seq = end, seq+1
            if flags & 4:
                eos = True
                break
        except ValueError as exc:
            error = f'{exc} en 0x{pos:X}'
            break
    if continued and not error:
        error = 'el último paquete OGG está incompleto'
    if not samples or seq < 3:
        return None, pos, error or 'faltan páginas de audio Vorbis'
    status = 'OK' if eos else 'PARCIAL' if error else 'SIN_EOS'
    if not eos and not error:
        error = 'Páginas válidas sin marca EOS. Comprobar la duración.'
    return Toma(data[start:pos], (), [], status, error, rate, channels, samples, eos, seq), pos, ''


INICIO=bytes.fromhex('000000100000001000000000')
RUTA=Path(__file__).resolve().with_name('mapa_dvd2.csv')

def check(ok,msg):
    if not ok: raise ValueError(msg)

def contenido(mm,start,end):
    pos=start
    parts=[]
    physical=[]
    while pos+16<=end:
        k,size,_,n=demo.H.unpack_from(mm,pos)
        if size<16 or size%16 or pos+size>end or k==240:break
        if k==1:
            if n>size-16:break
            if parts or mm[pos+16:pos+20]==b'OggS':
                if not n:break
                parts.append(mm[pos+16:pos+16+n])
                physical.append(mm[pos+16:pos+size])
        pos+=size
    if not parts:return None,None,'Sin cabecera de audio'
    sig=bytes(parts[0])
    if not 64<=len(sig)<=8192:return sig,None,'Longitud de firma fuera de rango'
    reason='Flujo incompleto'
    for blocks in (parts,physical):
        blob=b''.join(blocks)
        audio,p,err=_cadena(blob,0)
        if audio and audio.eos and audio.canales==2 and audio.hz==44100:
            if blob.find(b'OggS\x00\x02',p)!=-1:return sig,None,'Varios flujos'
            if not 0<round(audio.segundos*32000)<=(256*1024*1024-44)//4:
                return sig,None,'Duración fuera de rango'
            return sig,audio,''
        if err:reason=err
    return sig,None,reason

def catalogo(mm,base,n,entradas_vox):
    top=base+n
    check(n>=32 and 0<=base<top<=len(mm),'DEMO.DAT de DVD2 fuera de la imagen')
    begins=[p for p in range(base,top-31,2048)
            if mm[p:p+12]==INICIO and mm[p+16:p+28]==INICIO]
    check(1<=len(begins)<=384,'Directorio de DEMO de DVD2 no reconocido')
    with RUTA.open(encoding='utf-8-sig',newline='') as f:
        escenas={r['DEMO_GC_DVD2']:r for r in csv.DictReader(f,delimiter=';')}
    refs=defaultdict(list)
    for row in demo.CAT['rows']:refs[row['sha256']].append(row['id'])
    index={};groups=defaultdict(list);sigs={}
    for start,end in zip(begins,begins[1:]+[top]):
        key=f'{(start-base)//2048:06X}'
        row=escenas.get(key,{})
        sig,track,msg=contenido(mm,start,end)
        ident=index[key]=dict(id=key,escena=row.get('escena_GC',''),estado=msg,
                              cd_psx=row.get('CD_PSX',''),pista_psx=row.get('pista_TXT',''),
                              evidencia=row.get('evidencia',''))
        if sig:groups[sig].append(key)
        if not track:continue
        if int(key,16)==0:
            ident['estado']='Identificador reservado'
            continue
        digest=demo.sha(track.ogg)
        origen=refs.get(digest,[])
        ident.update(sha256=digest,estado='OK',frames=round(track.segundos*32000),
                     dvd1=origen[0] if len(origen)==1 else '')
        sigs[key]=sig
    excluded=set()
    for v,start,size in entradas_vox:
        for off,span in demo.CAT['vox_entries']:
            if 0<=off and 0<span and off+span<=size:
                sig=demo.first_packet(v,start+off,start+off+span)
                if sig in groups:excluded.update(groups[sig])
    collisions=[lst for lst in groups.values() if len(lst)>1]
    for lst in collisions:
        for key in lst:index[key]['estado']='Firma compartida'
    for key in excluded:index[key]['estado']='Coincide con VOX'
    final={k:s for k,s in sigs.items() if index[k]['estado']=='OK'}
    b=bytearray(b'MGSDEM01'+struct.pack('<I',len(final)))
    for key,sig in final.items():b+=struct.pack('<II',int(key,16),len(sig))+sig
    info=dict(dvd=2,signatures=len(final),ambiguous_demo=collisions,vox_collision_excluded=sorted(excluded),
              rows=list(index.values()),sin_sector=sorted(set(escenas)-set(index)),firma_sha256=demo.sha(b))
    return bytes(b),info

def preparar(iso,vox,carpeta):
    with iso.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm, \
         vox.open('rb') as v,mmap.mmap(v.fileno(),0,access=mmap.ACCESS_READ) as vm:
        files=demo.fst(mm,1)
        base,n=files['demo.dat'];vb,vn=files['shared/vox.dat']
        sig,info=catalogo(mm,base,n,[(mm,vb,vn),(vm,0,len(vm))])
    carpeta.mkdir(parents=True,exist_ok=True)
    (carpeta/'signatures.bin').write_bytes(sig)
    (carpeta/'firmas.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    with (carpeta/'plantilla_DVD2.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(('archivo','escena','muestras_32000','segundos','original_identico_DVD1','estado','CD_PSX','pista_candidata','criterio'))
        for r in info['rows']:
            w.writerow(('demo_'+r['id']+'.ogg',r['escena'],r.get('frames',''),
                        round(r['frames']/32000,6) if 'frames' in r else '',r.get('dvd1',''),r['estado'],r['cd_psx'],r['pista_psx'],r['evidencia']))
    print('DEMO DVD2 ·',info['signatures'],'firmas aceptadas de',len(info['rows']),'entradas')
    if not info['signatures']:print('Aviso. Se mantienen los audios originales del DVD2.')

def verificar(root):
    base=root/'DVD2';data=demo.readj(base/'firmas.json');sig=(base/'signatures.bin').read_bytes()
    check(sig[:8]==b'MGSDEM01' and demo.sha(sig)==data['firma_sha256'],'Firmas de DVD2 alteradas')
    count,=struct.unpack_from('<I',sig,8)
    rows={r['id']:r for r in data['rows'] if r['estado']=='OK'}
    check(len(rows)==count==data['signatures']<=384,'Catálogo DVD2 incompleto')
    pos=12;seen=set()
    for i in range(count):
        ident,n=struct.unpack_from('<2I',sig,pos);pos+=8
        k=f'{ident:06X}'
        check(k in rows and k not in seen and 64<=n<=8192 and sig[pos:pos+4]==b'OggS','Firma DVD2 incorrecta')
        seen.add(k);pos+=n
    check(pos==len(sig),'Tamaño incorrecto de firmas DVD2')
    return rows

def archivar(folder):
    result={1:{},2:{}}
    # rglob puede ocultar un error de acceso y hacernos creer que el usuario
    # ha retirado sus mezclas. Si no se puede leer todo, conservar lo activo.
    check(folder.is_dir(),'No se encuentra la carpeta DEMOS. No se modifican las mezclas.')
    def fallo(exc):raise exc
    for path in (Path(d)/n for d,_,files in os.walk(folder,onerror=fallo) for n in files):
        if path.suffix.lower() not in ('.wav','.ogg'):continue
        check(path.is_file(),'No se puede leer la mezcla '+path.name)
        name=path.stem.upper().removeprefix('DEMO_')
        check(re.fullmatch('[A-F0-9]{6}',name),'Nombre de DEMO no reconocido '+path.name)
        parts={p.upper() for p in path.relative_to(folder).parts[:-1]}
        check(not {'DVD1','DVD2'}<=parts,'Ruta de DEMO ambigua '+path.name)
        dvd=2 if 'DVD2' in parts else 1
        check(name not in result[dvd],f'DEMO duplicada en DVD{dvd} · {name}')
        result[dvd][name]=path
    return result

def actualizar(folder,dest,custom):
    raiz=dest/'Juego/user/demo_audio'
    d1=raiz/'DVD1';d2=raiz/'DVD2'
    if (dest/'INSTALACION_OK.json').is_file():
        for name in ('DVD1','DVD2'):
            check((folder/name).is_dir(),'Falta DEMOS/'+name+'. No se modifican las mezclas. Para quitarlas deja la carpeta vacía.')
    firmas1=demo.readj(d1/'firmas.json')
    archivos=archivar(folder)
    datos=verificar(raiz) if d2.is_dir() else {}
    check(not archivos[2].keys()-datos.keys(),'DEMO de DVD2 ausente o ambigua · '+', '.join(sorted(archivos[2].keys()-datos.keys())))
    # Preparar las dos carpetas completas antes de cambiar cualquiera de ellas.
    with tempfile.TemporaryDirectory(dir=raiz) as tmp:
        tmp=Path(tmp)
        ajustadas=firmas1.get('modified_demo',{})
        duracion={r['id']:round(r['duration']*32000) for r in demo.CAT['rows']}
        for key,d in ajustadas.items():
            check(key in duracion and d['frames_original']==duracion[key] and
                  isinstance(d['frames'],int) and 0<d['frames']<=(256*1024*1024-44)//4,
                  'Duración de la pista de DVD1 incorrecta')
            duracion[key]=d['frames']
        rows=custom(folder,tmp/'DVD1',firmas1,mapping=archivos[1],durations=duracion)
        cambios=[(tmp/'DVD1',d1/'WAV')]
        if d2.is_dir():
            info2=dict(vox_collision_excluded=[],ambiguous_demo=[])
            rows2=custom(folder,tmp/'DVD2',info2,mapping=archivos[2],durations={k:r['frames'] for k,r in datos.items()})
            # La edición 13 ha resuelto explícitamente cada escena de los dos discos.
            # No propagar una mezcla personal a una pista que el plan dejó nativa.
            plan_completo=(dest/'DEMO_AUTOMATICAS.json').exists()
            for k,r in datos.items():
                if plan_completo:continue
                ref=r['dvd1']
                if k in archivos[2] or not ref or ref not in archivos[1]:continue
                if ref in ajustadas:
                    # La referencia inglesa del DVD1 ya no demuestra la identidad
                    # de las dos tomas. Solo reutilizar si coinciden íntegramente.
                    if ajustadas[ref]['sha256']!=r.get('sha256'):
                        print('Se conserva el audio de DVD2',k,'porque DVD1 contiene otra mezcla.')
                        continue
                src=tmp/'DVD1'/('demo_'+ref+'.wav')
                with wave.open(str(src)) as f:check(f.getnframes()==r['frames'],'Duración distinta al reutilizar '+ref)
                shutil.copyfile(src,tmp/'DVD2'/('demo_'+k+'.wav'))
                rows2.append([k,r['frames'],r['frames'],'DVD1/'+ref])
            cambios.append((tmp/'DVD2',d2/'WAV'))
            for file in (tmp/'DVD2').glob('*.wav'):
                row=datos[file.stem[5:]]
                with wave.open(str(file)) as f:
                    check(f.getparams()[:4]==(2,2,32000,row['frames']),'WAV no válido en DVD2')
            (tmp/'DEMO_LOCAL_DVD2.json').write_text(json.dumps(rows2,indent=2),encoding='utf8')
            cambios.append((tmp/'DEMO_LOCAL_DVD2.json',dest/'DEMO_LOCAL_DVD2.json'))
        (tmp/'DEMO_LOCAL.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
        cambios.append((tmp/'DEMO_LOCAL.json',dest/'DEMO_LOCAL.json'))
        # Las copias anteriores permanecen fuera del temporal hasta completar el intercambio.
        respaldo=Path(tempfile.mkdtemp(dir=raiz,prefix='anterior_'))
        prev=[];active=[]
        try:
            for i,(new,current) in enumerate(cambios):
                if current.exists():
                    bak=respaldo/str(i);current.rename(bak);prev.append((bak,current))
                new.rename(current);active.append((current,new))
        except BaseException:
            for current,new in reversed(active):current.rename(new)
            for bak,current in reversed(prev):bak.rename(current)
            respaldo.rmdir()
            raise
        shutil.rmtree(respaldo)
    print('DEMO personalizadas activas en DVD1',len(rows))
    if d2.is_dir():print('DEMO personalizadas activas en DVD2',len(rows2))
