#!/usr/bin/env python3
"""PAL original: signatures, host PCM preparation, exact source anchors."""
import argparse, csv, hashlib, json, mmap, os, re, shutil, struct, subprocess, sys, tempfile, wave
from pathlib import Path
from collections import defaultdict
P=Path(__file__).resolve().parent
BASE_HEADER='75525766536c3c4b20083879a8055c652202666a0971b77d4fe0d4cbd8360e87'
CAT=json.loads((P/'CATALOGO_DEMO.json').read_text(encoding='utf-8'))
H=struct.Struct('>4I')
def sha(b):return hashlib.sha256(b).hexdigest()
def readj(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def fst(mm,idx=0):
 if len(mm)<0x440 or mm[:8]!=b'GGSPA4'+bytes([idx,0]) or struct.unpack_from('>I',mm,0x1c)[0]!=0xc2339f3d:raise ValueError(f'Se requiere ISO/GCM PAL GGSPA4 DVD{idx+1} rev0 SIN comprimir.')
 base,size=struct.unpack_from('>2I',mm,0x424)
 if size<12 or base+size>len(mm):raise ValueError('FST fuera de limites')
 t,_,count=struct.unpack_from('>3I',mm,base)
 if t>>24!=1 or not 1<=count<=size//12:raise ValueError('FST invalida')
 strings=base+12*count;stack=[(count,[])];files={}
 for i in range(1,count):
  while stack and i>=stack[-1][0]:stack.pop()
  if not stack:raise ValueError('FST jerarquia')
  t,off,n=struct.unpack_from('>3I',mm,base+12*i);q=strings+(t&0xffffff)
  if q>=base+size:raise ValueError('FST nombre')
  e=mm.find(b'\0',q,base+size)
  if e<0:raise ValueError('FST nombre truncado')
  path=stack[-1][1]+[mm[q:e].decode('utf-8','replace')]
  if t>>24:
   if not i<n<=stack[-1][0]:raise ValueError('FST directorio')
   stack.append((n,path))
  else:
   if off+n>len(mm):raise ValueError('FST archivo')
   files['/'.join(path).lower()]=(off,n)
 return files

def first_packet(mm,start,end):
 p=start
 while p+16<=end:
  k,s,_,n=H.unpack_from(mm,p)
  if s<16 or s%16 or p+s>end:break
  if k==1:
   if n>s-16:break
   if n>=64 and mm[p+16:p+20]==b'OggS':return mm[p+16:p+16+n]
  p+=s
 return None

def verify_demo(mm,base,r,edited=None):
 start=base+r['container_offset'];end=start+r['entry_size'];pos=base+r['first_payload'];p=pos-16
 if not 0<=start<=p or p+16>end or end>len(mm):raise ValueError('Offset DEMO fuera de entrada '+r['id'])
 k,s,_,n=H.unpack_from(mm,p)
 if k!=1 or s<16 or s%16 or n>s-16 or n>8192 or n<64 or mm[pos:pos+4]!=b'OggS':raise ValueError('Primer paquete inesperado '+r['id'])
 sig=mm[pos:pos+n];data=bytearray();need=r['bytes']
 while p+16<=end and len(data)<need:
  k,s,_,n=H.unpack_from(mm,p)
  if s<16 or s%16 or p+s>end:break
  if k==1:
   if n>s-16 or not n:break
   data.extend(mm[p+16:p+16+n])
  p+=s
 actual=sha(data[:need])
 if len(data)<need or actual!=r['sha256']:
  # Un DVD1 con una mezcla ya inyectada puede tener el mismo directorio
  # PAL y otro OGG. La rama original sigue exigiendo su huella exacta.
  if edited is None:raise ValueError('Audio distinto en la DEMO '+r['id'])
  from demo_dvd2 import contenido
  if int(r['id'],16)*2048!=r['container_offset']:
   raise ValueError('Sector de DEMO inesperado '+r['id'])
  firma,toma,motivo=contenido(mm,start,end)
  if not toma or firma!=sig or (toma.hz,toma.canales)!=(r['rate'],r['channels']):
   raise ValueError('DEMO '+r['id']+' alterada o incompleta. '+(motivo or 'No coincide el primer paquete de audio.'))
  edited[r['id']]=dict(sha256=sha(toma.ogg),frames=round(toma.segundos*32000),
                       frames_original=round(r['duration']*32000))
 return sig

def make_signatures(iso,vox_mod=None):
 sigs=[];excluded=[];groups=defaultdict(list);edited={}
 with iso.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
  files=fst(mm);base,n=files['demo.dat'];vb,vn=files['shared/vox.dat']
  if n!=CAT['demo_size']:raise ValueError('Tamaño DEMO.DAT diferente al original')
  for i,r in enumerate(CAT['rows']):
   if r['container_offset']<0 or r['entry_size']<=0 or r['container_offset']+r['entry_size']>n:raise ValueError('Entrada fuera de DEMO.DAT: '+r['id'])
   sig=verify_demo(mm,base,r,edited);sigs.append((r['id'],sig));groups[sig].append(r['id'])
  # Exclude exact first-packet collisions with original VOX.
  for off,size in CAT['vox_entries']:
   if 0<=off and 0<size and off+size<=vn:
    sig=first_packet(mm,vb+off,vb+off+size)
    if sig in groups:excluded.extend(groups[sig])
 if vox_mod:
  if not vox_mod.is_file():raise ValueError('No se encuentra VOX modificado para comprobar colisiones: '+str(vox_mod))
  with vox_mod.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
   for off,size in CAT['vox_entries']:
    if 0<=off and 0<size and off+size<=len(mm):
     sig=first_packet(mm,off,off+size)
     if sig in groups:excluded.extend(groups[sig])
 # Keep ambiguous DEMO signatures in catalog: runtime explicitly declines them.
 collisions=[ids for ids in groups.values() if len(ids)>1];excluded=set(excluded)
 sigs=[(id,b) for id,b in sigs if id not in excluded]
 out=bytearray(b'MGSDEM01'+struct.pack('<I',len(sigs)))
 for id,b in sigs:out+=struct.pack('<II',int(id,16),len(b))+b
 if edited:print('DVD1 · DEMO con audio distinto y flujo Vorbis completo',len(edited))
 return bytes(out),{'signatures':len(sigs),'modified_demo':edited,'ambiguous_demo':collisions,'vox_collision_excluded':sorted(excluded)}


RATE=32000

