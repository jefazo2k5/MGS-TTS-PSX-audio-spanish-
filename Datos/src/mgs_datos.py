"""Acceso en modo de lectura a los flujos de audio de los discos."""
from pathlib import Path
from functools import lru_cache

import hashlib
import json
import re
import struct
import subprocess


import numpy as np
from scipy import fft
if __package__:
    from .mgs_pcm import exigir as need
else:
    from mgs_pcm import exigir as need

BASE=Path(__file__).resolve().parent
RATE=44100
ffmpeg='ffmpeg'
CD1='1f4bc26afe3c34aeb1ef1fb1afd7f287a95038bc0c3f5d59bba5b24e22dc657e'
CD2='5aa24291e08f5e8706d922c683a91b8457569cfd28a8ec50f765d415ba808693'
HUELLAS_VOX={
    '5fd9ad0f1beef9fabda1ba755f91cde5a409d003e9241b865ff3c918abc342e8':(1,1098),
    'd50710f440475527f099e733dd2edac99d52eba7d1a83e0b3ea9f6a4e750e55c':(2,734),
}
def decode(audio,ch,hz=33075):
    """Cabecera temporal Sony ADS. FFmpeg interpreta la carga ADPCM de PlayStation."""
    hdr=b'SShd'+struct.pack('<7I',24,16,hz,ch,4096,0,0)+b'SSbd'+struct.pack('<I',len(audio))
    pcm=subprocess.run([ffmpeg,'-nostdin','-v','error','-xerror','-f','ads','-i','pipe:0',
                        '-f','s16le','pipe:1'],input=hdr+audio,check=True,stdout=subprocess.PIPE).stdout
    need(len(pcm)==len(audio)//16*56,'FFmpeg devolvió una longitud PCM distinta a la prevista.')
    return pcm

def convertir(datos,opciones):
    p=subprocess.run([ffmpeg,'-nostdin','-v','error','-xerror',*opciones,
                      '-map','0:a:0','-vn','-ar',str(RATE),'-ac','2','-f','f32le','pipe:1'],
                      input=datos,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode or not p.stdout:
        raise ValueError('Error de audio en FFmpeg. '+p.stderr.decode('utf-8','replace')[-350:])
    x=np.frombuffer(p.stdout,dtype='<f4').reshape(-1,2)
    if not np.isfinite(x).all():raise ValueError('Audio con valores no válidos.')
    return x

def ogg(datos,muestras=0):
    options=['-f','ogg','-i','pipe:0']
    if muestras:options+=['-af',f'atrim=end_sample={muestras}']
    return convertir(datos,options)

def crudo(datos,hz,ch):
    opts=['-f','s16le','-ar',str(hz),'-ac',str(ch),'-i','pipe:0']
    if ch==1:opts+=['-af','pan=stereo|c0=c0|c1=c0']
    return convertir(datos,opts)

def sha(data):
    return hashlib.sha256(data).hexdigest()


def validar_key(k):
    m=re.fullmatch(r'CD([12])_(VOX|DEMO)_([0-9]{5})',k)
    need(m,'Identificador de PSX incorrecto')
    return int(m[1]),m[2],int(m[3])


def requerido(k):
    cd,tipo,n=validar_key(k)
    if tipo=='VOX':return 'vox'+str(cd)
    return 'cd'+str(cd)


def leer_toma(data,sector,tipo):
    """Solo leer bloques de audio del sector identificado. DAT ya cotejado."""
    i=sector*2048
    need(data[i:i+4]==b'\x10\x08\x00\x00','Falta la cabecera de la toma')
    piezas=[]
    while i+4<=len(data) and data[i]!=240:
        n=int.from_bytes(data[i+1:i+4],'little')
        need(n>=4 and i+n<=len(data),'Paquete PSX incompleto')
        if data[i]==1:piezas.append(data[i+4:i+n])
        i+=n
    need(i<len(data) and data[i]==240 and piezas,'Toma de PSX incompleta')
    b=b''.join(piezas)
    if tipo=='VOX':
        # El último bloque es control SPU. ADS necesita múltiplos de 4096.
        b=b[:-16]
        return decode(b+b'\0'*(-len(b)%4096),1,22050)[:len(b)//16*56]
    return b



def fuente(k,archivos,metadatos):
        cd,tipo,n=validar_key(k)
        meta=metadatos[k]
        need(meta['tipo']==tipo and meta['hz']==(22050 if tipo=='VOX' else 33075),
             f'Ficha de formato incorrecta para {k}')
        b=leer_toma(archivos[requerido(k)],meta['sector'],tipo)
        need(sha(b)==meta['sha'],f'La huella de la toma {k} no coincide')
        hz,ch=meta['hz'],meta['ch']
        x=crudo(decode(b,ch,hz) if tipo=='DEMO' else b,hz,ch)
        return x


def separar_fuente(k):
    """Cine estéreo y los diecinueve informes de misión con fondo en mono."""
    cd,tipo,n = validar_key(k)
    return tipo == 'DEMO' or (cd == 1 and 2 <= n <= 20)


@lru_cache(maxsize=2)
def _filtro(up):
    # Interpolación sinc con ventana Kaiser. Los pasos de 1/2 y 3/4 de
    # muestra coinciden exactamente con las fases de la rejilla.
    ancho = 64*up
    t = np.arange(-ancho, ancho+1, dtype=np.float64) / up
    corte = .9475937167399596
    h = corte*np.sinc(corte*t)*np.kaiser(len(t),14.769656459379492)
    return h.astype(np.float32)


def remuestrear_uvr(pcm, hz, ch):
    from scipy.signal import upfirdn
    need((hz,ch) in ((22050,1),(33075,2)), 'Formato de PSX inesperado para UVR.')
    up,down = (2,1) if hz==22050 else (4,3)
    x = np.frombuffer(pcm,dtype='<i2').reshape(-1,ch).astype(np.float32) / 32768.
    n = (len(x)*up + down-1)//down
    previo = (-64*up)%down
    origen = (64*up+previo)//down
    h = np.pad(_filtro(up), (previo,0))
    y = upfirdn(h, x, up=up, down=down, axis=0)[origen:origen+n].copy()
    if len(x)*up % down:
        y[-1] = 0.
    need(y.shape == (n,ch) and np.isfinite(y).all(), 'Error al remuestrear la toma de PSX.')
    return np.repeat(y,2,axis=1) if ch == 1 else y


@lru_cache(maxsize=1)
def _decoder():
    from PSX.extractor import Decoder
    return Decoder(BASE.parent/'psdecode_x64.dll')


def para_uvr(k, archivos, metadatos):
    """Valida las huellas existentes antes de decodificar el ADPCM para UVR."""
    if not separar_fuente(k):
        return fuente(k, archivos, metadatos)
    from PSX.extractor import ps_packets
    cd,tipo,n = validar_key(k)
    meta = metadatos[k]
    hz,ch = meta['hz'],meta['ch']
    need(meta['tipo']==tipo and (hz,ch)==((22050,1) if tipo=='VOX' else (33075,2)),
         'Formato incompatible en '+k)
    data = archivos[requerido(k)]
    b = leer_toma(data,meta['sector'],tipo)
    need(sha(b)==meta['sha'], 'La toma de PSX no coincide con '+k)
    dec = _decoder()
    if tipo=='VOX':
        a,h,_ = ps_packets(data,meta['sector']*2048)
        pcm,rate,canales = dec.pcm(a,h)
        need((rate,canales)==(hz,ch) and len(pcm)==len(b),'Longitud de voz distinta en '+k)
    else:
        pcm = adpcm_estereo(b,dec)
    return remuestrear_uvr(pcm,hz,ch)


def adpcm_estereo(b,dec):
    need(len(b)>0 and len(b)%8192==0,'Intercalado de audio no compatible.')
    planos = np.frombuffer(b,dtype=np.uint8).reshape(-1,2,4096)
    y = np.empty((len(b)//32*28,2),dtype='<i2')
    for ch in range(2):
        mono = dec.decode(planos[:,ch].tobytes())
        y[:,ch] = np.frombuffer(mono,dtype='<i2')
    return y.tobytes()
