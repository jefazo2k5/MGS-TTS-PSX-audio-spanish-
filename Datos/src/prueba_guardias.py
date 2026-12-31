"""Verifica los perfiles de patrulla antes de procesar el audio."""
from pathlib import Path
import re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'conversion'))
import alerta_psx,percepcion,persecucion,danos_psx
from percepcion.parchear import PUNTOS as sensor
from persecucion.parchear import PUNTOS as rutas
from resistencia.parchear import LECTURA

def verificar():
    perfil=alerta_psx.CICLOS_H
    if not (perfil==alerta_psx.H==percepcion.PERFIL==persecucion.PERFIL==5):
        raise ValueError('Perfil de precaución incompatible con GGSPA4 a 60 Hz')
    trozos=[''.join(sensor.values()), ''.join(v for grupo in rutas.values() for v in grupo.values()),
            LECTURA,danos_psx._CABECERA.decode('utf8')]
    for texto,n in zip(trozos,(1,2,1,2),strict=True):
        marcas=re.findall(r'0x805A0C20u(?:ll)?\)\s*[!=]=\s*(\d+)u?',texto)
        if marcas!=[str(perfil)]*n:raise ValueError('Incoherencia en las comprobaciones C++ de las patrullas')
    print('Guardias PAL · perfiles y seis comprobaciones del motor coherentes')
if __name__=='__main__':verificar()
