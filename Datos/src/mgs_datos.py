"""Acceso en modo de lectura a los flujos de audio de los discos."""
from pathlib import Path
from functools import lru_cache

import hashlib
import json
import re
import struct
import subprocess

import zlib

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

N,H,F,T=4096,1024,1024,512
W=np.hanning(N+1)[:-1].astype('f')
def cantidad(n):return (n+H-1)//H+3
def ventanas(x):
    p=np.pad(x.T,((0,0),(N-H,N)),mode='constant')
    return np.lib.stride_tricks.sliding_window_view(p,N,axis=-1)[:,::H][:,:cantidad(len(x))]
def analisis(v):
    return fft.rfft(v*W,axis=-1,workers=1,overwrite_x=True)
def abrir_mask(p,n):
    b=Path(p).read_bytes()
    sig,largo,tipo=struct.unpack_from('<4sIB',b,0)
    if sig!=b'MGS1' or n!=largo or tipo not in (0,1,2):raise ValueError('Máscara de otra pista')
    return np.frombuffer(zlib.decompress(b[9:]),dtype='u1').reshape(cantidad(n),F) if tipo==2 else None,tipo
def voz(x,p,gc):
    """El fichero solo contiene coeficientes de separación, sin forma de onda."""
    q,tipo=abrir_mask(p,len(x))
    if tipo==0:return np.zeros_like(x)
    if tipo==1:return x.copy()
    v=ventanas(x)
    salida=np.zeros((2,len(q)*H+N),np.float32)
    altos=np.linspace(1.,0.,176,dtype='f')**2
    for a in range(0,len(q),T):
        b=min(a+T,len(q))
        if not np.any(q[a:b]):continue
        X=analisis(v[:,a:b])
        mask=q[a:b].astype('f')*(1/63.)
        X[:,:,:F]*=mask
        X[:,:,F:F+len(altos)]*=mask[:,-80:].mean(axis=1)[:,None]*altos
        X[:,:,F+len(altos):]=0.
        y=fft.irfft(X,n=N,axis=-1,workers=1,overwrite_x=True)
        y*=W*(2./3.)
        for k in range(4):salida[:,(a+k)*H:(b+k)*H]+=y[:,:,k*H:(k+1)*H].reshape(2,-1)
    result=salida[:,N-H:N-H+len(x)].T.copy()
    if not gc:
        # Preservar el centro y reducir reverberación lateral de la mezcla donante.
        mid=(result[:,0]+result[:,1])*.5
        result*=.36
        result+=mid[:,None]*.64
    return result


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

def donante(k,archivos,metadatos,mascaras):
    return voz(fuente(k,archivos,metadatos),mascaras/(k+'.msk'),False)
