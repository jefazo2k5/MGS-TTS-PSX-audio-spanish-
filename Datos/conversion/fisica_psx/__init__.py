"""Trayectorias de Snake. Requiere los dos discos españoles y el REL de GGSPA4."""
import struct
from hashlib import sha256
from pathlib import Path

from alerta_psx import _cadencia
from jugable.vista import HUELLA
from psx.psx_extract import iter_stage, stage_index

# Índices en las tablas de GameCube y de PSX. En PSX la tabla para las
# manos vacías precede al primer arma, de ahí el +1 al leer ACTPACK.
EQUIPO = {0:-1, 3:0, 6:3, 7:4, 8:5, 9:6, 10:7, 11:8, 17:2, 18:1}
_OAR = '9531275124fea7010babedb7e6371e9f5163ed082d366dd558f9417279bde862'


def _exigir(ok, motivo):
    if not ok:
        raise ValueError('Movimiento de Snake. ' + motivo)


def _origen(path):
    datos = Path(path).read_bytes()
    filas = [fila for fila in stage_index(datos) if fila[0] == 'init']
    _exigir(len(filas) == 1, 'Falta init en el CD')
    cuerpos = [raw for tag, tipo, raw in iter_stage(datos, *filas[0])
               if tag == '992d' and tipo == b'o']
    _exigir(len(cuerpos) == 1, 'Falta la animación 992d.o de Snake')
    return cuerpos[0]


def _pasos(oar, n):
    # El primer segmento de cada acción contiene altura base, anchos de
    # bits y tripletas de enteros con signo. X y Z son incrementos locales.
    # Y, que describe la altura del modelo, no es la velocidad de caída.
    marca, juntas, acciones, palabras = struct.unpack_from('<4sIII', oar)
    base = 16 + 2 * (juntas + 2) * acciones
    _exigir((marca,juntas,acciones)==(b'OARa',16,136) and n < acciones and
            base + 2 * palabras == len(oar), 'Cabecera OAR desconocida')
    ciclos, inicio = struct.unpack_from('<HH', oar, 16 + 2 * (juntas + 2) * n)
    p = base + 2 * inicio
    _exigir(0 < ciclos <= 64 and p+4 <= len(oar), 'Acción truncada')
    anchos = struct.unpack_from('<H', oar, p+2)[0]
    bits = [(anchos >> k) & 15 for k in (0,4,8)]
    fin = p + 4 + (sum(bits)*ciclos + 7)//8
    _exigir(anchos < 4096 and fin <= len(oar), 'Pista de movimiento truncada')
    datos = int.from_bytes(oar[p+4:fin], 'little')
    pasos = []
    for _ in range(ciclos):
        v = []
        for b in bits:
            signo = (1 << b) >> 1
            v.append(((datos & ((1 << b)-1)) ^ signo) - signo)
            datos >>= b
        pasos.append((v[0], v[2]))
    _exigir(all(abs(x)<=32 and 1<=abs(z)<=150 for x,z in pasos), 'Paso fuera de rango')
    return pasos


def _psx(exe):
    _exigir(_cadencia(exe) == 25, 'Cadencia de PSX distinta')
    # La cabecera indica 0x80010000 de carga. El código empieza en 0x800.
    _exigir(struct.unpack_from('<I',exe,24)[0] == 0x80010000, 'Carga de MGS1.EXE distinta')
    def word(pc):
        return struct.unpack_from('<I',exe,pc-0xf800)[0]
    for pc, esperado in {
        0x5c478:0x3406992d, 0x5c490:0x0c00d726,   # Actor y archivo de movimientos.
        0x52f50:0x90450007, 0x52f6c:0x90450000, 0x52f70:0x0c013d94,
        0x52fe0:0x90450004, 0x52ffc:0x90450003, 0x53004:0x0c013d94,
        0x53fe4:0x24424770, 0x5400c:0x90450001, 0x57de4:0x90450001,
        0x5477c:0x24020002, 0x5479c:0x24a52ef4,   # Al tiempo 2 pasa a carrera.
        0x539c0:0x28420419,                       # Cambio de rumbo desde 1049.
        0xa0094:0x80052ef4, 0xa009c:0x80052f8c,
    }.items():
        _exigir(word(pc) == esperado, f'Acción PSX distinta en {pc:X}')
    tablas = {}
    for gc, ps in EQUIPO.items():
        ptr = word(0x9ff50 + 28 * (ps+1)) - 0x80000000
        _exigir(0x9fe40 <= ptr <= 0x9fe88 and (ptr-0x9fe40)%12 == 0, 'Tabla ACTMOVE desconocida')
        accion = exe[ptr-0xf800:ptr-0xf800+10]
        tablas[gc] = [accion[k] for k in (1,0,7,3,4)]
    return tablas, 1 + (word(0x5477c)&0xffff), word(0x539c0)&0xffff


def _pal(rel):
    _exigir(sha256(rel).hexdigest()==HUELLA, 'Revisión PAL distinta')
    def word(k):
        return struct.unpack_from('>I',rel,k)[0]
    def seccion(n):
        return word(word(16) + n*8) & ~1
    pos = word(word(0x28) + 4)
    links = {}
    while pos+8 <= len(rel):
        paso, tipo, sec, add = struct.unpack_from('>HBBI',rel,pos)
        pos += 8
        if tipo == 203:
            break
        if tipo == 202:
            pc = seccion(sec)
        else:
            pc += paso
            links[0x7f008000+pc] = (0x8054a180 if sec==6 else 0x7f008000+seccion(sec)) + add
    # Registro de animaciones, eje de mando, reloj del actor, transformación,
    # suma de la animación al movimiento, filtros de Snake y colisiones.
    for pc, esperado in {
        0x3eac64:0x389c0050, 0x03b404:0x90830008,
        0x3c2eb0:0x91060408, 0x3ce488:0x90bc09b0, 0x3c4900:0x90030400,
        0x3c4918:0x90640404, 0x3c2ad4:0xa8030012, 0x3c2ae0:0x88830016,
        0x3c2ae4:0x88630017, 0x3c2f50:0x388000b4, 0x3e8fa4:0x901f0acc,
        0x3c17d4:0x901e0a50, 0x3c17e0:0x93fe0a44, 0x3c14c0:0x93fe0528,
        0x3e9008:0x38040006, 0x3e901c:0x38050001, 0x3e9020:0x901f0a50,
        0x3e9024:0x819f0a44, 0x3d1f38:0xa884001c, 0x3d24d4:0xa884001e,
        0x3d1f64:0x2c0000fc, 0x3d0070:0xa8840008, 0x3d0048:0xa8840006,
        0x111a70:0x80790044, 0x111aa8:0x7f24cb78, 0x111b10:0x38b80074,
        0x111b2c:0x4800467d, 0x03b1ec:0x809f0008, 0x03b1f8:0x801f0024,
        0x03b20c:0xc0030074, 0x03b214:0xd0040000, 0x03b224:0xc003007c,
        0x03b22c:0xd0040008, 0x3e9a08:0x4bc517ad, 0x3e9bc4:0x7fe3fb78,
        0x3e9bc8:0x4bfdaa6d, 0x3e9e68:0x4bc31ab1, 0x3c4670:0xd01f0050,
        0x3c4720:0xd01f0050, 0x3c4734:0xd01f0058, 0x01bad0:0xc0130010,
        0x01bae0:0xc0130018
    }.items():
        _exigir(word(pc-0x8000)==esperado, f'Instrucción de movimiento PAL distinta en {pc:X}')
    _exigir(links.get(0x7f3c2e86)==0x7f495e70 and links.get(0x7f3e8f96)==0x7f47d860,
            'No se localizan las acciones o la entrada de Snake')
    filas = {}
    for arma in EQUIPO:
        tabla = links[0x7f495e70+4*arma]
        pasos = struct.unpack_from('>17H', rel, tabla-0x7f008000)
        filas[arma] = [tabla]+[pasos[k] for k in (3,4,14,15,16)]
    return filas


def preparar(cds, rel, exe):
    _exigir(len(cds) == 2, 'Se necesitan ambos STAGE.DIR')
    a, b = map(_origen,cds)
    _exigir(a==b and sha256(a).hexdigest()==_OAR, 'Los CD no contienen la pista 992d.o verificada')
    psx, salida, giro = _psx(exe)
    pal = _pal(rel)
    acciones = {}
    for filas in psx.values():
        for i,k in enumerate(filas):
            pasos = _pasos(a,k)
            _exigir(len(pasos) == (6,17,17,27,27)[i] and
                    all((z<0) == (i==4) for x,z in pasos), 'Ciclo PSX no reconocido')
            acciones[str(k)] = dict(ciclos=len(pasos), x=sum(x for x,z in pasos),
                                    z=sum(z for x,z in pasos), pasos=pasos)
    return dict(entrada='7F3C4634', regreso='7F3E9BCC', hz_psx=25,hz_pal=50,
                oar_sha256=_OAR, arranque=salida, giro=giro,
                equipo=[dict(arma=k, pal=pal[k], psx=psx[k]) for k in EQUIPO],
                acciones=acciones)


def cabecera(informe):
    filas = []
    for k,d in informe['acciones'].items():
        pasos = ','.join('{%d,%d}'%(x,z) for x,z in d['pasos'])
        filas.append('inline constexpr Paso a%d[] = {%s};'%(int(k),pasos))
    filas.append('inline constexpr Equipo equipos[] = {')
    for f in informe['equipo']:
        pal = ','.join(str(int(x))+'u' for x in f['pal'][1:])
        psx = ','.join('a%d'%k for k in f['psx'])
        filas.append('    {%du,0x%08xu,%s,%s},'%(f['arma'],f['pal'][0],pal,psx))
    filas.append('};')
    texto = Path(__file__).with_name('fisica.h.in').read_text('ascii')
    return (texto.replace('@DATOS@','\n'.join(filas)).replace('@SALIDA@',str(informe['arranque']))
            .replace('@GIRO@',str(informe['giro'])))
