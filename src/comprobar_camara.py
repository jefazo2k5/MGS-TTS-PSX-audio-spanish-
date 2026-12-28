"""Comprueba la copia instalada y reproduce el DSP de la escalera sin abrir el juego."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import sys
import wave

BASE=Path(__file__).resolve().parents[1]
def leer(p):
    return json.loads(p.read_bytes())

def revisar(raiz,sonar):
    edicion=leer(raiz/'INSTALACION_OK.json').get('edicion')
    if edicion not in (9,10,11,12):
        raise ValueError('Usa la instalación PAL 9 actualizada, 10, 11 o 12.')
    spec=importlib.util.spec_from_file_location('dsp',raiz/'herramientas/dsp.py')
    dsp=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dsp)
    if edicion==9:
        firma=leer(raiz/'voces10/manifest.json')['0354']['new']
    else:
        firma=next(row[3] for row in leer(raiz/'STREAM.json') if row[0]=='0354')
    usuario=raiz/'Juego/user'
    for linea in (usuario/'settings.ini').read_text('utf-8-sig').splitlines():
        clave,sep,valor=linea.lower().partition('=')
        if clave.strip()=='mods_off' and 'speech_psx_es' in valor:
            print('Aviso · Speech_PSX_ES figura desactivado. Actívalo en el menú de mods y reinicia el juego.')
    exito=False
    for dvd in (1,2):
        p=usuario/f'mods/Speech_PSX_ES/disc{dvd}/shared/audio/stream/0354'
        if not p.is_file():
            print(f'DVD {dvd} · No hay copia de la cámara en Speech_PSX_ES. Comprueba si se conservó otra versión.')
            continue
        b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=firma:
            print(f'DVD {dvd} · La pista de la cámara difiere de la instalada. Se conserva.')
            continue
        n,hz,loop=dsp.dsp_header(b,len(b))
        print(f'DVD {dvd} · 0354 verificada, {n/hz:.3f} segundos a {hz} Hz.')
        if dvd==1:
            sonido=io.BytesIO()
            with wave.open(sonido,'wb') as wav:
                wav.setparams((1,2,hz,n,'NONE','not compressed'))
                wav.writeframes(dsp.dsp_pcm16le(b,n))
            print('Escalera del helipuerto · Reproduciendo la copia del DVD 1.')
            sonar(sonido.getvalue())
            exito=True
    return exito

def main():
    import winsound
    return 0 if revisar(BASE,lambda b:winsound.PlaySound(b,winsound.SND_MEMORY|winsound.SND_NODEFAULT)) else 1

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'No se pudo comprobar el audio. {error}')
        sys.exit(1)
