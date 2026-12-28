"""Repara solo los MKV PAL cuyos rótulos tenían códigos impresos por el conversor anterior."""
from pathlib import Path
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile
import videos
from videos import exigir, hash_archivo

VIDEO=Path('Juego/user/psx_video')
CAMPOS=('id','ruta','fotogramas','ancho','alto','fps','muestras','canales','hz','duracion_ms','sectores_xa')
AVISO=' · Caracteres sin descifrar en el texto.'

def cargar(archivo):
    return json.loads(archivo.read_text(encoding='utf-8-sig'))

def escribir(archivo,datos):
    archivo.parent.mkdir(parents=True,exist_ok=True)
    archivo.write_text(json.dumps(datos,ensure_ascii=False,indent=2),encoding='utf-8')

def huella_audio(p):
    orden=['ffmpeg','-nostdin','-v','error','-xerror','-i',p.name,'-map','0:a:0',
           '-c:a','copy','-f','hash','-hash','sha256','-']
    sha=videos.run(orden,p.parent).decode('ascii').strip()
    exigir(re.fullmatch('SHA256=[0-9a-f]{64}',sha),'FFmpeg no devolvió la huella de audio')
    return sha

def candidatos(d):
    return [c for c in d['clips'] if c.get('codigos_sin_resolver') and c.get('revision_subtitulos',0)<2]

def discos(base):
    registro=cargar(base/'INSTALACION_OK.json')
    exigir(registro.get('pal_hz')==50 and registro.get('edicion') in (9,10,11,12),
           'Elige una instalación Rebuild PAL compatible, no la carpeta del instalador.')
    historia=cargar(base/'HISTORIA.json')
    for d in historia['videos']:
        n=d['cd']
        exigir(n in (1,2),'Número de CD incorrecto en HISTORIA.json')
        if candidatos(d):
            indice=base/VIDEO/f'CD{n}'/'index.json'
            exigir(cargar(indice)==d,f'La información del CD {n} difiere de HISTORIA.json. No se toca la instalación.')
    return historia

def intacto(base,rel):
    path=base/rel
    exigir(path.is_file() and path.resolve()==path and not path.is_symlink(),
           'Falta un archivo original o su ruta está redirigida: '+str(rel))
    return hash_archivo(path)

def publicar(base,tmp,verificados):
    # Preparar todos los reemplazos y verificar de nuevo antes de tocar los originales.
    for rel,huella in verificados.items():
        exigir(intacto(base,rel)==huella,'El archivo ha cambiado: '+str(rel))
        exigir((tmp/rel).is_file(),'Falta la salida de '+str(rel))
    sello=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    copia=base/('Copia_subtitulos_'+sello)
    copia.mkdir()
    print('Respaldo de los originales:',copia,flush=True)
    guardados=[]
    try:
        for rel in verificados:
            previo=copia/rel
            previo.parent.mkdir(parents=True,exist_ok=True)
            os.replace(base/rel,previo)
            guardados.append(rel)
            os.replace(tmp/rel,base/rel)
    except BaseException:
        fallos=[]
        for rel in reversed(guardados):
            try:os.replace(copia/rel,base/rel)
            except OSError:fallos.append(str(rel))
        if fallos:
            raise RuntimeError(f'Restaura desde {copia} los archivos: '+', '.join(fallos))
        print('Reparación cancelada. Se han restaurado los originales.')
        raise
    return copia

def reparar(base,imagenes):
    base=Path(base).resolve(strict=True)
    hist=Path('HISTORIA.json')
    sha_hist=intacto(base,hist)
    historia=discos(base)
    tareas=[d for d in historia['videos'] if candidatos(d) and d['cd'] in imagenes]
    if not tareas:
        print('Sin vídeos con códigos pendientes para los CD elegidos.')
        return 0
    exigir(shutil.which('ffmpeg') and shutil.which('ffprobe'),'No se encuentran FFmpeg y FFprobe.')
    exigir(len({d['cd'] for d in tareas})==len(tareas),'Hay CD duplicados en el índice.')
    verificados={};espacio=0
    for d in tareas:
        n=d['cd']
        for c in candidatos(d):
            clave=c['id']
            exigir(re.fullmatch(r'[0-9A-F]{4}',clave) and c['ruta']==f'CD{n}/{clave}.mkv',
                   'Ruta de vídeo no válida.')
            rel=VIDEO/c['ruta']
            exigir(rel not in verificados and intacto(base,rel)==c['sha256'],
                   'Vídeo personalizado, duplicado o dañado. Se conserva sin cambios: '+str(rel))
            verificados[rel]=c['sha256']
            espacio+=(base/rel).stat().st_size
            print(f"CD {n} · {clave} · códigos detectados: "+', '.join(c['codigos_sin_resolver']))
        indice=VIDEO/f'CD{n}'/'index.json'
        verificados[indice]=intacto(base,indice)
    exigir(shutil.disk_usage(base).free>espacio+64*1024**2,
           'Falta espacio para preparar los vídeos manteniendo los originales.')
    cantidad=0
    with tempfile.TemporaryDirectory(dir=base,prefix='subtitulos-') as directorio:
        tmp=Path(directorio)
        for d in tareas:
            n=d['cd']
            ids={c['id'] for c in candidatos(d)}
            print(f'Procesando {len(ids)} vídeo(s) del CD {n}...',flush=True)
            res=videos.preparar(imagenes[n],n,tmp/VIDEO,src=base/'herramientas',solo=ids)
            nuevos={c['id']:c for c in res['clips']}
            exigir(set(nuevos)==ids,'No se han podido generar todos los vídeos afectados del CD '+str(n)+'. '+ ' '.join(res['avisos']))
            for anterior in candidatos(d):
                actual=nuevos[anterior['id']]
                ruta=VIDEO/anterior['ruta']
                exigir(all(anterior[k]==actual[k] for k in CAMPOS),'Los tiempos o el formato difieren en '+str(ruta))
                exigir(actual['texto_integrado'] or not anterior.get('texto_integrado'),
                       'La conversión ha perdido todos los subtítulos en '+str(ruta))
                exigir(hash_archivo(tmp/ruta)==actual['sha256'] and
                       huella_audio(tmp/ruta)==huella_audio(base/ruta),
                       'La verificación del audio o del archivo ha fallado en '+str(ruta))
                anterior.update(actual)
                cantidad+=1
                print(f"{actual['id']} · {actual['subtitulos']} subtítulos · audio y duración comprobados")
            d['avisos']=[a for a in d['avisos'] if a not in {k+AVISO for k in ids}]+res['avisos']
            if not d['avisos'] and len(d['clips'])==d.get('entradas'):
                d['estado']='VERIFICADO_FUERA_DEL_MOTOR'
            escribir(tmp/VIDEO/f'CD{n}'/'index.json',d)
        verificados[hist]=sha_hist
        escribir(tmp/hist,historia)
        publicar(base,tmp,verificados)
    print(f'Vídeos reparados: {cantidad}. Ya puedes abrir el juego con tu lanzador habitual.')
    return cantidad

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('instalacion',type=Path)
    parser.add_argument('--cd1',type=Path)
    parser.add_argument('--cd2',type=Path)
    parser.add_argument('--listar',action='store_true')
    args=parser.parse_args()
    if args.listar:
        for d in discos(args.instalacion)['videos']:
            if candidatos(d):print(d['cd'])
        return
    imagenes={n:cd.resolve(strict=True) for n,cd in enumerate((args.cd1,args.cd2),1) if cd}
    exigir(imagenes,'Indica al menos una imagen BIN o CUE del disco afectado.')
    reparar(args.instalacion,imagenes)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,TypeError,ImportError,RuntimeError,KeyError,subprocess.SubprocessError) as error:
        print('No se pudo completar la reparación:',error,file=sys.stderr)
        raise SystemExit(1)
