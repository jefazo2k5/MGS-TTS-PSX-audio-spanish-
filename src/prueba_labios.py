"""Prueba sin discos de los 987 gestos base. Con carpeta, relee además la instalación."""
import json
from pathlib import Path
import sys
import labios_pal as pal


def probar():
    tabla = {s:(antes,despues,bytes.fromhex(m)) for s,antes,despues,m in pal.catalogo()}
    base = json.loads(Path(__file__).with_name('timing.json').read_bytes())
    assert len(base) == 987
    ampliadas = set()
    for k,fila in base.items():
        s = int(k)
        a,b,dif = tabla[s]
        original = bytes.fromhex(fila[5])
        assert pal.sha(original) == a
        if len(dif) > len(original):
            ampliadas.add(s)
        p = bytes(x^y for x,y in zip(original.ljust(len(dif),b'\0'),dif,strict=True))
        assert pal.sha(p) == b and len(p) <= 4096 and len(p)%16 == 0
        assert pal.paginas(p) == pal.paginas(original)
        cierre,actores = pal.comprobar_gestos(p,s)
        if s == 0x4D6:
            assert pal.ms_pal(cierre) == 41480 and actores == 2
        if s == 0x3552:
            assert pal.ms_pal(cierre) == 119720
    assert ampliadas == pal.LARGAS
    assert [pal.ms_pal(x) for x in (451,452,1279,1280)] == [20300,20720,58640,59100]
    print('Códec PAL OK · 987 pistas base, 9 continuaciones y los dos cambios del reloj.')


def instalada(destino):
    info = json.loads((destino/'HISTORIA.json').read_bytes())
    usuario = destino/'Juego/user'
    informe = pal.verificar(usuario,info)
    from comprobar_pausas import comprobar_tiempos
    pistas = [grupo[0] for s,grupo in pal.pistas(info).items() if s!=pal.VR]
    comprobar_tiempos(usuario/pal.VOX,pistas,sincronizado=True)
    for p in pistas + ([info['discovery']] if informe['discovery'] else []):
        assert pal.sha((usuario/'psx_audio'/p['wav']).read_bytes()) == p['sha256_wav']
    if info['voz_final']['ok']:
        assert info['voz_final']['sha256_vox'] == informe['sha256_vox']
    print('Instalación PAL verificada ·',informe['pistas'],'pistas sincronizadas y 42 páginas añadidas.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Ejecuta la prueba con las aserciones de Python activas.')
    probar()
    if len(sys.argv)>1:
        instalada(Path(sys.argv[1]))
