"""Conserva las pausas de la decisión tras el interrogatorio, sin cambiar otros silencios."""
import io,os,struct,tempfile,wave
from pathlib import Path
from . import _sha,_voz,_wav,_mezclador,need,VOZ,sf,Body
from .bifurcaciones import ramas_gc,ramas_psx
from .apendice import TIPO,_ff,_firmas,_reloj
from historia.gcl import formula
from psx import gcx_psx as p

# Los dos temporizadores antiguos se usan en otras conversaciones. Los nuevos
# residen en sectores libres comprobados, fuera de las pistas 195E y 19BE.
NUEVAS={0x194d:(0x1970,0x7e5e,51492,2335),0x19be:(0x1980,0x80cb,139496,6326)}
PROC={'9ae250':0x194d,'9ae251':0x194d,'499e41':0x19be}
PACK=0xf03b630
PC=0x4b222
F=14085

def parche_codec(codec):
    ret,lista=parche_bloque(codec,PACK,PROC)
    ret,extra=parche_bloque(ret,0xa03d2b3,{'499e41':0x19be})
    return ret,lista+extra

def parche_bloque(codec,pack,activos):
    inicio=16*(pack&0xffffff)
    fin=codec.find(sf.STAMP,inicio+4)
    raw=codec[inicio:fin]
    q=sf.parse_gcx_payload(raw)
    pp=sorted({r['offset'] for r in q['procedure_table']}|{q['code_bytes']})
    ends=dict(zip(pp,pp[1:]))
    cambios=[]
    buf=bytearray(codec)
    for r in q['procedure_table']:
        h=r['hash']
        if h[:2]!='05' or h[2:] not in activos:continue
        antes=activos[h[2:]];despues=NUEVAS[antes][0]
        a=r['offset'];s=q['code_offset']
        t=Body(raw[s+a:s+ends[a]])
        [u]=[k for k in t.by if t.ident(k)==VOZ]
        x=t.kids[u][0]
        need(t.bytes(x)==b'\x0a'+antes.to_bytes(4,'little'),'Pausa asignada a otra escena')
        i=inicio+s+a+x+1
        buf[i:i+4]=despues.to_bytes(4,'little')
        cambios.append(dict(proc=h,offset=i,antes=antes,despues=despues))
    need({c['proc'][2:] for c in cambios}==set(activos) and len(cambios)==len(activos),'Referencias incompletas de las pausas')
    return bytes(buf),cambios

def reemplazo(d,antes,ms,firmas):
    i=antes*2048
    need(d[i:i+16]==TIPO.pack(16,16,0,7),'Entrada de pausa no válida')
    nuevo=_ff(['-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t',f'{ms/1000:.3f}',
               '-c:a','libvorbis','-q:a','-1','-threads','1','-f','ogg','pipe:1'])
    _reloj(nuevo,ms)
    need(len(nuevo)<=8192,'Reloj demasiado grande')
    _firmas(firmas,nuevo)
    partes=[];nvoz=0;z=i+3*2048
    while i+16<=z:
        tipo,tam,tick,n=TIPO.unpack_from(d,i)
        need(tam>=16 and not tam%16 and i+tam<=z,'Estructura de pausa no reconocida')
        b=d[i:i+tam]
        if tipo==1 and n>8:
            need(b[16:20]==b'OggS' and n<=tam-16,'Falta la pausa original')
            pad=bytes(-len(nuevo)%16)
            b=TIPO.pack(1,16+len(nuevo)+len(pad),tick,len(nuevo))+nuevo+pad
            nvoz+=1
        partes.append(b);i+=tam
        if tipo==240:break
    need(tipo==240 and nvoz==1 and not any(d[i:z]),'Entrada de pausa sin delimitar')
    return b''.join(partes)

def preparar(checks,radios,vox,codec,user,src,decoder):
    seleccion=[x for x in checks if x['call']==PC]
    need({x['escena'] for x in seleccion}=={'demo16b','demo16c','demo16d'} and
         all(x['packed']==PACK and x['frecuencia']==F for x in seleccion),'Cambió el enlace de interrogatorio')
    shared=user/'mods/SpanishCodec_ES/shared'
    destino=shared/'codec.dat';ruta=shared/'vox.dat'
    original=ruta.read_bytes()
    need(destino.read_bytes()==codec and len(original)==97445888,'Material de otra versión')
    destinos=_mezclador(src)
    archivos={};pistas=[];fragmentos=[]
    pal,cambios=parche_codec(codec)
    a=ramas_psx(radios,PC,F);b=ramas_gc(codec,PACK,F);c=ramas_gc(pal,PACK,F)
    need(len(a)==len(b)==len(c)==13,'Número de intervenciones inesperado')
    need(not any(original[0x1963*2048:0x19be*2048]),'El espacio de las pausas ya se usa')
    nuevo=bytearray(original)
    for (pc,sectores,ps),(ident,proc,tests),(otro,ret,guard) in zip(a,b,c,strict=True):
        trad=[]
        for exp,sign in ps:
            need(exp in ({'var':'1403005c'},['!',0,{'var':'1403005c'}]),'Variante PSX desconocida')
            trad.append((formula('14000044' if isinstance(exp,dict) else ['!',0,'14000044']).hex(),sign))
        need(tests==guard==trad and proc==ret,'La selección de final no corresponde')
        sector=sectores[1]
        pcm,hz,ch=_voz(vox[1],sector,decoder)
        if ident in NUEVAS:
            clave,referencia,muestras,ms=NUEVAS[ident]
            need(clave==otro and proc in PROC and sector==referencia and
                 (len(pcm),hz,ch)==(muestras*2,22050,1),'Otra duración o referencia de PSX')
            need(b'..........' in radios[1][pc+8:pc+8+int.from_bytes(radios[1][pc+2:pc+4],'big')-6]
                 and max(abs(i[0]) for i in struct.iter_unpack('<h',pcm))<=64,'La pausa presenta diálogo')
            nombre=f'pausa_{clave:04x}.wav';cd=1
            wav=user/'psx_audio/CD1'/nombre
            if wav not in archivos:
                need(clave not in destinos and b'\x0a'+clave.to_bytes(4,'little') not in codec,
                     'El nuevo sector ya está referenciado')
                buf=io.BytesIO()
                with wave.open(buf,'wb') as w:
                    w.setparams((1,2,hz,muestras,'NONE','not compressed'));w.writeframes(pcm)
                archivos[wav]=buf.getvalue()
                trozo=reemplazo(original,ident,ms,user/'demo_audio')
                i=clave*2048
                need(len(trozo)<=8*2048 and not any(nuevo[i:i+len(trozo)]),'Sector ocupado')
                nuevo[i:i+len(trozo)]=trozo
                pistas.append(dict(sector_psx=sector,sector_gc=clave,ms=ms,sha256_wav=_sha(archivos[wav]),
                        wav='CD1/'+nombre,inicio=i,longitud=len(trozo),sha256_tramo=_sha(trozo)))
        else:
            need(ident==otro,'Voz cambiada fuera de la pausa')
            cd,ms,nombre=destinos[ident]
            need((pcm,hz,ch)==_wav(user/'psx_audio'/f'CD{cd}'/nombre,ms),'No coincide una voz del interrogatorio')
        fragmentos.append(dict(ok=True,evento=pc,sector=sector,cd=1,id_gc=f'{otro:06X}',procedimiento=proc,
                    wav=f'CD{cd}/{nombre}',ms=ms,hz=hz,canales=ch,pcm_psx=_sha(pcm),pcm_gc=_sha(pcm),condiciones_psx=ps,condiciones_gc=tests))
    need(len(pistas)==2,'No hay dos pausas independientes')
    marca=src/'source/pausas.generated'
    archivos[marca]=b'1970_2335_1980_6326\n'
    need(not any(x.exists() for x in archivos),'Usa una instalación nueva para las pausas')
    with tempfile.TemporaryDirectory(dir=shared) as td:
        td=Path(td)
        (td/'codec').write_bytes(pal);(td/'vox').write_bytes(nuevo)
        for path,buf in archivos.items():
            with path.open('xb') as f:f.write(buf)
        for pista in pistas:
            pcm,hz,ch=_wav(user/'psx_audio'/pista['wav'],pista['ms'])
            need((pcm,hz,ch)==_voz(vox[1],pista['sector_psx'],decoder),'Se perdió audio de la pausa')
        os.replace(td/'vox',ruta);os.replace(td/'codec',destino)
    for row in seleccion:
        row.update(ok=True,estado='PAUSAS_PSX',fragmentos=fragmentos,detalle='Trece intervenciones contrastadas en las dos ramas, con tres usos de dos pausas de PSX.')
    [segunda]=[x for x in checks if x['call']==0x4db6e]
    need(segunda['escena']=='area16a' and segunda['packed']==0xa03d2b3 and segunda['frecuencia']==14085,
         'Cambió la segunda llamada del interrogatorio')
    a=ramas_psx(radios,segunda['call'],F);b=ramas_gc(codec,segunda['packed'],F)
    c=ramas_gc(pal,segunda['packed'],F)
    need(len(a)==len(b)==len(c)==10,'Guion de conversación inesperado')
    fs=[]
    for (pc,sectores,ps),(ident,proc,tests),(otro,ret,guard) in zip(a,b,c,strict=True):
        trad=[]
        for exp,sign in ps:
            if exp==['!',0,['&',{'var':'11800004'},9216]]:
                # Este control de hardware tiene un equivalente nativo de GC.
                # Sólo se verifica su posición en la conversación y su audio.
                trad.append(('3d0e8c6ac92b080506682e48c10000a0',sign))
            else:
                need(exp in ({'var':'1403005c'},['!',0,{'var':'1403005c'}]),'Decisión PSX inesperada')
                trad.append((formula('14000044' if isinstance(exp,dict) else ['!',0,'14000044']).hex(),sign))
        need(tests==guard==trad and proc==ret,'Bifurcación de la visita a la celda')
        if proc=='499e41':
            need((ident,otro,sectores[1])==(0x19be,0x1980,0x80cb),'Sector de la segunda pausa distinto')
            cd,ms,nombre=1,6326,'pausa_1980.wav'
        else:
            need(ident==otro,'Cambio adicional de sector')
            cd,ms,nombre=destinos[ident]
        pcm,hz,ch=_voz(vox[1],sectores[1],decoder)
        need((pcm,hz,ch)==_wav(user/'psx_audio'/f'CD{cd}'/nombre,ms),'No coincide una voz de la visita')
        fs.append(dict(ok=True,evento=pc,sector=sectores[1],cd=1,id_gc=f'{otro:06X}',procedimiento=proc,
                    wav=f'CD{cd}/{nombre}',ms=ms,hz=hz,canales=ch,pcm_psx=_sha(pcm),pcm_gc=_sha(pcm),condiciones_psx=ps,condiciones_gc=tests))
    segunda.update(ok=True,estado='PAUSA_VISITA_PSX',fragmentos=fs,detalle='Diez intervenciones contrastadas, incluida la pausa. El control de hardware se mantiene en GC.')
    return pal,dict(ok=True,pistas=pistas,cambios=cambios,sha256_antes=_sha(codec),sha256_despues=_sha(pal))
