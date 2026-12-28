"""Revisión de los cambios en los dos stage.dat previos a esta edición."""
from pathlib import Path
import sys
import json
base = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(base),str(base.parent/'src')]
import percepcion as mod
from historia.gcl import sf
from radio_pal import parsed_stage
from stage import assets, signature
import sigilo


def ejecutar(cd1,cd2,dvd1,dvd2):
    perfiles = mod.preparar(cd1,cd2)['salas']
    assert perfiles['s02a']['oido']==[6000,6000,8000,10000]
    assert perfiles['s13a']['oido']==[5000,6000,7000,8000]
    resumen=[]
    for disc,path in enumerate((dvd1,dvd2),1):
        vistos=set()
        c, n = 0,0
        data = Path(path).read_bytes()
        objetivos = mod.objetivos(disc)
        for row in sf.stage_index(data):
            name = row['name']
            if (name,sigilo.TAG) not in objetivos:
                continue
            for grupo,blob in sf._groups(data,row):
                for tag,raw in assets(blob,grupo):
                    if (name,tag) not in objetivos:
                        continue
                    assert name not in vistos
                    vistos.add(name)
                    after,[cambio] = mod.aplicar(disc,name,tag,raw)
                    n += sum(cambio['actores'].values())
                    c += len(cambio['distancias'])
                    assert len(after)==len(raw)
                    assert mod.aplicar(disc,name,tag,after)==(after,[])
                    assert mod.aplicar(disc,name,tag+1,raw)==(raw,[])
                    antes,nuevo = [parsed_stage(x,name) for x in (raw,after)]
                    assert signature(antes)==signature(nuevo) and antes['opaque']==nuevo['opaque']
                    rec = bytearray(after)
                    for x in cambio['distancias']:
                        k = x['offset']
                        v = perfiles[cambio['zona_psx']]['oido'][x['dificultad_psx']]
                        assert after[k:k+2]==v.to_bytes(2,'little')
                        rec[k:k+2]=x['antes'].to_bytes(2,'little')
                    assert rec==raw
                    k=cambio['distancias'][0]['offset']
                    for roto in (raw[:k]+b'\0\0'+raw[k+2:],
                                 raw.replace(bytes.fromhex('5568110000b2'),bytes.fromhex('5568110000b4'),1)):
                        try:
                            mod.aplicar(disc,name,tag,roto)
                        except ValueError:
                            pass
                        else:
                            raise AssertionError('Se admitió un guion incompatible')
        assert len(vistos)==len(objetivos)
        resumen.append(dict(dvd=disc,salas=len(vistos),actores=n,literales=c))
    print(json.dumps(resumen))


if __name__=='__main__':
    ejecutar(*sys.argv[1:])
