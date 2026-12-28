"""Entradas adicionales del mezclador para las llamadas de Mei Ling."""
from pathlib import Path
import hashlib

# ID de VOX PAL, sector nuevo, muestras de CD1, milisegundos.
DATOS=((0x67bd,0x68d0,23856,1082),(0x672b,0x68d8,31276,1418),
       (0x67c6,0x68e0,25424,1153),(0x6993,0x68e8,78540,3562))
FIRMA=b'MEI_LING_14096_68D0_68D8_68E0_68E8\n'
def nombre(ident):
    return f'mei_{ident:04x}.wav'

def insertar(b):
    antes=b'{0x0068C7u, 1u, 44067u, L"00569.wav"},'
    despues=b'{0x00695Cu, 1u, 19175u, L"00571.wav"},'
    if b.count(antes)!=1 or b.count(despues)!=1 or b.index(antes)>b.index(despues):
        raise ValueError('Mezclador de Mei Ling distinto')
    a=b.index(antes)+len(antes)
    if b[a:b.index(despues)].strip():raise ValueError('Sectores de Mei Ling ya utilizados')
    lineas=''.join(f'\n    {{0x{i:06X}u, 1u, {ms}u, L"{nombre(i)}"}},' for _,i,_,ms in DATOS)
    return b[:a]+lineas.encode('ascii')+b[a:]

def aplicar(b,src):
    marca=Path(src)/'source/mei.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de Mei Ling incorrecta')
    return insertar(b)

def verificar(user,cambios):
    def need(ok):
        if not ok:raise ValueError('No se pudo verificar el audio y el guion de Mei Ling')
    def sha(v):return hashlib.sha256(v).hexdigest()
    bloques=[x for x in cambios if x.get('mei_ling')]
    need(len(bloques)==13 and len({x['packed'] for x in bloques})==13 and
         len({x['psx'][0] for x in bloques})==13 and all(x['errores_omitidos']==4 for x in bloques))
    pistas=[p for x in bloques for p in x.get('pistas',[])]
    need(len(pistas)==len(DATOS))
    with (user/'mods/SpanishCodec_ES/shared/vox.dat').open('rb') as f:
        for p,(orig,i,m,ms) in zip(pistas,DATOS,strict=True):
            need((p['anterior'],p['sector_gc'],p['muestras'],p['ms'])==(orig,i,m,ms))
            need(p['inicio']==i*2048 and p['wav']=='CD1/'+nombre(i) and 0<p['longitud']<=16384)
            need(sha((user/'psx_audio'/p['wav']).read_bytes())==p['sha256_wav'])
            f.seek(p['inicio'])
            need(sha(f.read(p['longitud']))==p['sha256_tramo'])
