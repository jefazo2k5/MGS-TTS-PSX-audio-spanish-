"""Prueba las reglas de juego sobre C++ local en Linux. Requiere g++ C++20."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent
KIT = BASE.parent


def banco(gen, runtime, cd1, cd2, rel, exe):
    sys.path.insert(0,str(KIT/'src'))
    import alerta_psx
    import jugabilidad
    import motor_pal
    import resistencia
    import danos_psx

    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str,(BASE,KIT/'src'))),
               PYTHONDONTWRITEBYTECODE='1',PYTHONOPTIMIZE='0')
    def lanzar(nombre,*args):
        print('Probando',nombre,flush=True)
        subprocess.run([sys.executable,'-B',BASE/nombre,*args],check=True,env=env)

    cds = (cd1,cd2)
    if not __debug__:
        raise RuntimeError('Ejecuta el banco sin la opción -O')
    motor_pal.comprobar(gen)
    if any(b'psxBala' in p.read_bytes() for p in gen.glob('code_*.cpp')):
        raise ValueError('Se necesita el C++ recién generado antes de aplicar la conversión')
    resistencia.preparar(*cds)
    alerta_psx.preparar(*cds)
    alerta_psx.verificar_rel(rel.read_bytes())
    datos = danos_psx.preparar(cds,rel.read_bytes(),exe.read_bytes())
    assert len(datos['cuerpo_a_cuerpo']['zonas'])==10
    lanzar('percepcion/pruebas/motor.py',gen,runtime,*cds)
    lanzar('resistencia/pruebas/motor.py',gen,runtime)
    lanzar('pruebas_danos/probar.py',gen,runtime,BASE)
    for modulo in ('fisica_psx','caida_psx'):
        lanzar(modulo+'/pruebas/probar.py',gen,runtime,KIT,*cds,rel,exe)

    # La prueba de contacto necesita la combinación de todos los parches.
    # No modificar la salida original del recompilador.
    with tempfile.TemporaryDirectory(prefix='PAL - comprobacion ') as d:
        destino=Path(d)/'GGSPA4'
        shutil.copytree(gen,destino)
        informe=jugabilidad.preparar(destino)
        assert informe==jugabilidad.preparar(destino)
        motor=motor_pal.comprobar(destino)
        lanzar('pruebas_danos/auditar.py',destino,runtime,BASE)
        lanzar('persecucion/pruebas/medir.py',destino,runtime,*cds)
        plantilla=(BASE/'alerta_psx/alerta.h.in').read_text('ascii')
        alerta=destino/'alerta_psx.generated.h'
        alerta.write_text(plantilla.replace('@ESPERA@','594').replace('@PRECAUCION@','4'),'ascii')
        lanzar('jugable/pruebas_mando/probar.py',destino,runtime,KIT,alerta)
        print('Pruebas de funciones superadas.',len(motor['entradas']),'entradas y',
              len(motor['retornos']),'retornos verificados. Queda la prueba en partida.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('gen','runtime','cd1','cd2','rel','exe'):
        parser.add_argument(arg,type=lambda ruta:Path(ruta).resolve(strict=True))
    banco(**vars(parser.parse_args()))
