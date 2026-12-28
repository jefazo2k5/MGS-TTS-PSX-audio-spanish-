"""Ensayo de codificación con silencio antes de compilar el motor."""
import shutil,subprocess
from material import silence_batch,ff

def probar():
    try:
        # Mismo filtro, códec y lote que usa VOX. Las pistas temporales
        # se eliminan al volver de silence_batch, también en caso de error.
        datos=silence_batch([(44100,1,100),(44100,1,240)])
        for p in datos.values():
            if not ff(['-f','ogg','-i','pipe:0','-ar','32000','-ac','2','-f','s16le','pipe:1'],p):
                raise ValueError('Sin muestras de salida')
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        raise SystemExit('FFmpeg no pudo preparar el audio. Se necesita una versión con lavfi, anullsrc y libvorbis en el PATH de Windows.') from e
    print('FFmpeg verificado con dos pistas de prueba.')
    for programa in ('ffprobe','ffplay'):
        ruta=shutil.which(programa)
        if not ruta:continue
        try:
            subprocess.run([ruta,'-version'],check=True,capture_output=True,timeout=10)
        except (OSError,subprocess.SubprocessError):
            print('Aviso. No se puede iniciar '+programa+'. Puede que se conserve el vídeo de GameCube.')

if __name__=='__main__':probar()
