from pathlib import Path
import argparse, csv, hashlib, json, os, re, shutil, stat, struct, subprocess, sys, tempfile
def need(ok,msg):
 if not ok: raise ValueError(msg)

def digest(b):return hashlib.sha256(b).hexdigest()
def nibs(n):return n//14*16+(n%14+2 if n%14 else 0)
def dsp_header(b,size):
 need(len(b)>=96,'DSP header truncated')
 n,k,hz,loop,fmt=struct.unpack_from('>IIIHH',b,0)
 need(n>0 and k==nibs(n) and 96+(k+1)//2==size and fmt==0 and 8000<=hz<=48000 and loop in [0,1],'DSP header not expected')
 return n,hz,loop

def dsp_pcm16le(b,n):
 """Decode the exact mono DSP sample range, not a possibly inconsistent nibble counter.
 The original PCM hash is taken from the user's previously extracted GC WAV.
 """
 need(n>0 and len(b)==96+(nibs(n)+1)//2,'DSP PCM: longitud fisica incorrecta')
 co=struct.unpack_from('>16h',b,28)
 h1,h2=struct.unpack_from('>hh',b,64)
 out=bytearray(n*2);j=0;pos=96
 while j<n:
  h=b[pos];coef=h>>4;shift=h&15
  need(coef<8,'DSP PCM: predictor invalido')
  c,d=co[coef*2:coef*2+2];left=min(14,n-j)
  for i in range(left):
   q=(b[pos+1+i//2]>>(0 if i%2 else 4))&15
   if q>=8:q-=16
   v=max(-32768,min(32767,((q*(1<<shift)<<11)+1024+c*h1+d*h2)>>11))
   struct.pack_into('<h',out,j*2,v);j+=1;h2,h1=h1,v
  pos+=1+(left+1)//2
 need(pos==len(b),'DSP PCM: final de datos incorrecto')
 return bytes(out)

def inspect_native(b):
 need(len(b)>=96,'cabecera truncada')
 n,k,hz,loop,fmt=struct.unpack_from('>IIIHH',b)
 need(n>0 and fmt==loop==0 and 8000<=hz<=48000,'formato, frecuencia o bucle no admitido')
 c=nibs(n)
 need(k==c or (n%14==0 and abs(k-c)<=2),'contador no reconocido')
 need(len(b)==96+(c+1)//2,'longitud distinta')
 need(all(v>>4<8 and v&15<=12 for v in b[96::8]),'predictor o escala no admitidos')
 return f'{n} muestras, {hz} Hz, {k} nibbles'
