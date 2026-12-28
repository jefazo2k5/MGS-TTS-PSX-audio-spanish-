"""Verifica los datos de las dos ediciones de audio, sin imágenes ni conexión."""
from pathlib import Path
import sys, hashlib, re
import demo
from discs import check,digest
from auditoria_demo import verificar_importacion

def probar_audio():
    import mgs_datos as datos
    import numpy as np
    # Verifica ADS, PSX ADPCM, pan, conversión y FFT con audio de prueba.
    for hz,ch,n in ((22050,1,14336),(33075,1,9558),(33075,2,9558)):
        pcm=datos.decode(bytes(4096*ch),ch,hz)
        x=datos.crudo(pcm,hz,ch)
        check(x.shape==(n,2) and not x.any(),'FFmpeg no ha decodificado correctamente la prueba de PSX.')
    # Impulsos a tiempos conocidos. Un retardo aquí movería todos los cortes.
    for hz, ch, p0, p1 in ((22050,1,600,1200),(33075,2,900,1200)):
        x = np.zeros((4096,ch), dtype='<i2')
        x[p0,0] = 16384
        if ch==2:
            x[p0+150,1] = -16384
        y = datos.remuestrear_uvr(x.tobytes(),hz,ch)
        check(len(y)==(len(x)*44100+hz-1)//hz, 'Duración de PSX incorrecta.')
        check(list(np.argmax(np.abs(y),axis=0))==[p1,p1 if ch==1 else p1+200],
              'Cambió la posición de las muestras o el orden de los canales de PSX.')
    check(all(datos.separar_fuente(f'CD1_VOX_{i:05d}') for i in range(2,21)),
          'Falta un informe de misión.')
    check(not any(datos.separar_fuente(k) for k in ('CD1_VOX_00021','CD2_VOX_00002')),
          'Se ha incluido una voz ajena al informe de misión.')
    t=np.zeros(4096,dtype='f')
    t[9]=1.
    check(np.max(np.abs(datos.fft.irfft(datos.fft.rfft(t))-t))<1e-5,'Error en la prueba de la FFT.')
    import dialogos
    if len(sys.argv)>2:
        for clave, ficha in dialogos.MODELOS.items():
            modelo = dialogos.Modelo(Path(sys.argv[2])/'Modelo', clave)
            # Un impulso en cada canal fuerza una inferencia real.
            prueba = np.zeros((8192,2), dtype=np.float32)
            prueba[2010,0], prueba[3908,1] = .25, -.25
            y = modelo.primaria(prueba, denoise=False)
            check(y.shape == prueba.shape and np.isfinite(y).all(), 'No se pudo ejecutar UVR.')
            print(ficha['nombre'], modelo.dispositivo, flush=True)
            del modelo
    print('Prueba de audio superada. ADPCM, canales, tiempos de PSX y FFT.')

# El catálogo se identifica independientemente de los archivos del instalador.
FIRMA_RECETAS = '86b0b55a3acc1fa5dc915a75779054e054f8ba818b82d25cab18bfba1e3659a7'


def probar_recetas(raiz):
    from recetas_locales import leer, cargar_par
    huella = hashlib.sha256()
    archivos = {p.relative_to(raiz).as_posix():p for p in raiz.rglob('*') if p.is_file()}
    for n, p in sorted(archivos.items()):
        check(not p.is_symlink(), 'Enlace no admitido en recetas.')
        huella.update((n + ' ' + digest(p) + '\n').encode())
    check(huella.hexdigest() == FIRMA_RECETAS, 'Las recetas han cambiado o están incompletas. Extrae de nuevo el paquete.')
    refs, meta = leer(raiz/'originales.json'), leer(raiz/'psx.json')
    check(len(refs) == 179 and len({r['original'] for r in refs.values()}) == 151, 'Falta una escena')
    check({k[5:] for k in refs if k.startswith('DVD1_')} == {e['id'] for e in demo.CAT['rows']}, 'DVD1 incompleto')
    check(len(meta) == 170 and sum(m['rotulos'] for m in meta.values()) == 3271, 'Fuentes de PSX incompletas')
    marcas = leer(raiz/'marcas.json.gz')
    check(len(marcas) == 308 and sum(map(len, marcas.values())) == 35862, 'Marcas incompletas')
    for filas in marcas.values():
        for fila in filas:
            check(len(fila) == 10 and all(type(v) in (float, int, type(None)) for v in fila),
                  'Se ha incluido texto o un formato incorrecto en una marca.')
    lista = []
    for clave,r in refs.items():
        check(re.fullmatch('DVD[12]_[A-F0-9]{6}', clave), 'Identificador de escena incorrecto')
        f,x = cargar_par(raiz,clave)
        check(f['n']==r['muestras']==x['n'] and f['sha256_ogg_gc']==r['sha'] and f['gc_key']==r['original'],clave)
        check(len(f['bloques']) == len(x['bloques']), 'Falta un bloque a 1×')
        for b,u in zip(f['bloques'],x['bloques']):
            check('texto' not in b and 'es' not in b and 'texto' not in u, 'Diálogo incrustado en ' + clave)
            det = b.get('receta', {}).get('detalle', {})
            for origen, campo in ((b.get('fuente'),'palabras_es'), (f['gc_key'],'palabras_en')):
                for p in det.get(campo, []):
                    check('texto' not in p and 0 <= p['_marca'] < len(marcas[origen]), 'Referencia incorrecta en ' + clave)
            check(all('en' not in w and 'texto' not in w for w in u.get('palabras',[])), 'Palabras a 1× incrustadas')
        lineas = {j for b in x['bloques'] if b['estado']=='INSERTADA' for j in range(b['de'],b['a']+1)}
        lista.append((int(f['modo']!='original'),f['lineas'],f.get('sustituidas',0),len(lineas)))
    total = list(map(sum, zip(*lista)))
    check(total==[161,3391,3347,3273], 'Cambio de cobertura ' + str(total))
    print('179 pistas verificadas. Montajes, rótulos, líneas con ajuste y líneas a 1×',total)


if __name__=='__main__':
    if len(sys.argv)==1:probar_recetas(Path(__file__).resolve().parents[1]/'Recetas')
    elif sys.argv[1]=='--recetas':probar_recetas(Path(sys.argv[2]))
    elif sys.argv[1]=='--audio':probar_audio()
    else:print(verificar_importacion(Path(sys.argv[1]).resolve(strict=True)))
