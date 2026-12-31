"""Lee exclusivamente la edición española local. La cabecera resultante es privada."""
import hashlib,struct
from pathlib import Path
from psx.psx_extract import iter_stage, stage_index

def exigir(ok):
    if not ok: raise ValueError('Recurso de fin de partida distinto al del CD 1 español')

def intensidad(datos):
    # PCX planar de cuatro bits. Las cuatro filas de cada scanline contienen los planos.
    exigir(datos[:4]==bytes((10,5,1,1)) and datos[65]==4)
    exigir(struct.unpack_from('<5H',datos,4)[:4]==(0,0,63,9) and datos[66:68]==b'\x08\x00')
    raw=bytearray()
    pos=128
    while len(raw)<320:
        exigir(pos<len(datos))
        v=datos[pos]; pos+=1
        n=1
        if v>=192:
            n=v&63
            exigir(pos<len(datos) and n>0)
            v=datos[pos];pos+=1
        raw.extend([v]*n)
    exigir(len(raw)==320)
    return [datos[16+3*sum(((raw[y*32+8*i+x//8]>>(7-x%8))&1)<<i for i in range(4))]
            for y in range(10) for x in range(64)]

def generar(exe,cd,archivo):
    exigir(hashlib.sha256(exe).hexdigest()=='28b530bd53de7e2b69af5f1bfef6098374530c322bf41c59b4d272d130927c6c')
    tabla=exe[0x8f894:0x8f894+962]
    exigir(hashlib.sha256(tabla).hexdigest()=='0a3e7c43c6e9bcb77666fe51157a4edeb8a045f83830d6d33e8367448bbd5abd')
    d=Path(cd).read_bytes()
    init=next(row for row in stage_index(d) if row[0]=='init')
    nombres={'669d':'209827f56cc0e17d112d6b9c562fba9e67b0f1cbcd598de54957ec78717897cd',
             '4d9a':'5b4c4ff7105800bf241179bb07334e1ca61e110285fe027fa7a7138f19a8265b'}
    botones={}
    for k,t,b in iter_stage(d,*init):
        if k not in nombres:continue
        exigir(hashlib.sha256(b).hexdigest()==nombres[k])
        botones[k]=intensidad(b)
    exigir(set(botones)==set(nombres))
    def bloque(valores):return '{'+','.join(map(str,valores))+'}'
    filas=list(struct.iter_unpack('<4h',tabla[2:]))
    exigir(len(filas)==120 and all(a!=c or b!=d for a,b,c,d in filas))
    s='#pragma once\nnamespace rt::fin::pal {\ninline constexpr short segmentos[120][4]={\n'
    s+=',\n'.join(map(bloque,filas))+'};\ninline constexpr unsigned char botones[2][640]={\n'
    s+=',\n'.join(bloque(botones[k]) for k in nombres)+'};\n}\n'
    Path(archivo).write_bytes(s.encode('ascii'))
    return {'segmentos':len(filas),'opciones':len(botones),'sha256':hashlib.sha256(s.encode('ascii')).hexdigest()}
