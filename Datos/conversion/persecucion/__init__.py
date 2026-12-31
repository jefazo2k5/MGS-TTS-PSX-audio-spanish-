"""Comprueba los ritmos de caída de la alerta al perder al jugador en PSX."""
from pathlib import Path
import struct
from hashlib import sha256
from .parchear import parchear, verificar, PERFIL, SALAS, ciclos

FIRMA = '4cf78e60a68a6039212e1187e70876ac48e632c2870c842f13fcfc23b9348bfb'


def _leer(overlay, script, zona):
    import sigilo
    from Narrativa_S22.darpa_stage_patch import need
    def actor(clase):
        [ctor] = [ctor-0x800c4380 for tipo,ctor in struct.iter_unpack('<II',overlay[:0x300])
                  if tipo==clase]
        return ctor
    w,d = actor(0x6e9a)-0x1ea0,actor(0xc6d7)-0xdc14
    def leer(pc):
        return struct.unpack_from('<I',overlay,pc)[0]
    # Enmascarar solo las direcciones reubicadas. La firma incluye los topes
    # y restas de cada soldado, la combinación por máximo y la lectura de -t.
    datos = bytearray()
    for delta,a,b in ((w,0x6d2c,0x6e2c),(d,0xc7f8,0xc874),(d,0xd988,0xda00)):
        need(0<=a+delta<b+delta<=len(overlay), 'Actor fuera de rango en '+zona)
        for pc in range(a,b,4):
            val=leer(pc+delta)
            if val>>26 in (2,3) and (val&0x3ffffff)>0xc4380//4:
                val &= 0xfc000000
            if pc in (0x6dcc,0xc844,0xd98c,0xd9ac,0xd9b4,0xd9ec,0xd9fc):
                val &= 0xffff0000
            datos += struct.pack('<I',val)
    need(sha256(datos).hexdigest()==FIRMA, 'Lógica de persecución distinta en '+zona)
    need((leer(w+0x6dcc)&65535)==(leer(d+0xd9ec)&65535)==(leer(d+0xd9fc)&65535),
         'La resta de alarma no procede del director en '+zona)
    opciones = {tuple(c['options'].get('t',[0])) for c in sigilo._actores(script,0xc6d7)}
    need(len(opciones)==1 and opciones<={(0,),(1,),(2,)}, 'Comando de patrulla incompatible en '+zona)
    [(t,)] = opciones
    # 0 y ausencia toman el valor por defecto, 1 el literal de la rama
    # alternativa, 2 se almacena directamente en la variable.
    delta = (leer(d+0xd9c8)&65535,leer(d+0xd9e4)&65535,2)[t]
    paso = -struct.unpack_from('<h',overlay,d+0xc82c)[0]
    tope = leer(w+0x6e1c)&65535
    need(paso==4 and tope==255,'Escala de alerta no compatible')
    return dict(zona=zona,t=t,perdida_guardia=delta,perdida_director=paso,maximo=tope,
                ciclos_guardia=ciclos(delta),ciclos_director=ciclos(paso))


def _cd(path):
    from psx import gcx_psx as p
    from alerta_psx import _SALAS
    data = Path(path).read_bytes()
    indice = p.stage_index(data)
    perfil = {}
    for area,zona in _SALAS.items():
        [fila] = [r for r in indice if r[0]==zona]
        recursos = [(k,t,v) for k,t,v in p.iter_stage(data,*fila) if t in (b'g',b'b')]
        [overlay] = [v for k,t,v in recursos if t==b'b']
        [gcx] = [v for k,t,v in recursos if (k,t)==('ea54',b'g')]
        perfil[area] = _leer(overlay,p.Reader(gcx).script(),zona)
    return perfil


def preparar(ps1,ps2):
    from alerta_psx import CICLOS_H
    from Narrativa_S22.darpa_stage_patch import need
    a,b = _cd(ps1),_cd(ps2)
    need(a==b and PERFIL==CICLOS_H and SALAS=={k:v['perdida_guardia'] for k,v in a.items()},
         'Perfiles de persecución incompatibles con la edición PAL')
    return dict(salas=a,hz_psx=25,hz_pal=60)
