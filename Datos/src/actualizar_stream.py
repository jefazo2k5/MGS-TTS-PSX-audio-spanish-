"""Actualización local de una RC3, incluida la instalada a partir de RC2."""
from pathlib import Path
import os, sys, tempfile
import discs, stream_psx
from material import speech_rows, ps
from discs import check, digest
from stream_psx import leer


def actualizar(dest,cache,cd1,cd2):
    meta=leer(dest/'INSTALACION_OK.json')
    check((meta['edicion'],meta['pal_hz'],meta['recomp'])==(13,60,'v1.2.0')
          and meta['build'] in (7,8),'Se requiere Rebuild PAL 13.6 RC2 o RC3.')
    cds=discs.read_psx([cd1,cd2])
    mixto=meta['build']==7
    if mixto:
        # El motor RC3 puede estar en la carpeta de la RC2, con un lanzador independiente.
        motor=dest/'Juego/mgs_snakes_rc3.exe'
        if not motor.exists():
            from actualizar_cine import actualizar as actualizar_cine
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                actualizar_cine(dest,Path(tmp))
                for nombre in ('JUGAR_MIXTO.cmd','INSTALACION_OK.json'):
                    os.replace(Path(tmp)/nombre,cache/nombre)
        else:
            anterior=cache.parent/'PAL-13.6-rc3'
            if (anterior/'rc2.txt').is_file() and Path((anterior/'rc2.txt').read_text('utf-8-sig').strip()).resolve()==dest:
                for nombre in ('JUGAR_MIXTO.cmd','INSTALACION_OK.json'):
                    (cache/nombre).write_bytes((anterior/nombre).read_bytes())
        motor_meta=leer(cache/'INSTALACION_OK.json')
        check(motor_meta['build']==8 and motor_meta['origen_rc2']==meta['exe'],
              'El motor actualizado no corresponde a esta instalación.')
        lanzador=cache/'JUGAR_MIXTO.cmd'
    else:
        motor=dest/'Juego/mgs_snakes.exe'
        motor_meta=meta
        lanzador=dest/'JUGAR_MIXTO.cmd'
    check(lanzador.is_file() and digest(motor)==motor_meta['exe'],'Revisa el motor o el lanzador de la RC3.')
    informe=stream_psx.instalar(dest,cds,speech_rows(),actualizacion=True)
    stream_psx.verificar(dest,informe)
    ps.jwrite(cache/'STREAM_PSX.json',informe)
    # Inicio.ps1 solo reconoce una actualización una vez verificada.
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        marca=Path(tmp)/'actualizacion.json'
        ps.jwrite(marca,dict(destino=str(dest),mixto=mixto,build=9))
        os.replace(marca,cache/marca.name)
    print('RC4 preparada. Se conserva el motor a 60 Hz y la tarjeta de memoria.',flush=True)


if __name__=='__main__':
    actualizar(*(Path(p).resolve() for p in sys.argv[1:]))
