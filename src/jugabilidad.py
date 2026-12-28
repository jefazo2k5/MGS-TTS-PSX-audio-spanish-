"""Segundo comando de generación. Ninja espera a que se compruebe el código antes de compilar."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'conversion'))
import resistencia,percepcion,danos_psx,persecucion,caida_psx

MODULOS=(percepcion,resistencia,danos_psx,persecucion,caida_psx)

def verificar(directorio):
    return {m.__name__:m.verificar(Path(directorio)) for m in MODULOS}

def preparar(directorio):
    for m in MODULOS:
        m.parchear(Path(directorio))
    info=verificar(directorio)
    print('PAL. Comprobados el sensor de guardia y los cálculos de combate.',flush=True)
    return info

if __name__=='__main__':preparar(Path(sys.argv[1]))
