"""Balística, daño a Snake, raciones e invulnerabilidad de campaña GGSPA4."""
from hashlib import sha256
from perfil_pal import MARCA_GUARDIAS
from pathlib import Path
import re
import struct

_SALAS = 's00a s01a s02a s02b s02c s02d s02e s04a s06a s07a s11e s13a s15c s16c s16d'.split()
_GOLPES = [0x54a2c, 0x54b18, 0x54ca8, 0x55030, 0x55140, 0x5b44c]


def need(ok, msg):
    if not ok:
        raise ValueError('Daño PSX: ' + msg)


def _balas(cd):
    from psx import gcx_psx as p
    datos = Path(cd).read_bytes()
    salas = {}
    firma = bytes.fromhex('ee0202241000a0af1800a8afcdde010c2000a2af')
    golpe = bytes.fromhex('0200062420000724010002241000a2af1800a227b9b9000c')
    for row in p.stage_index(datos):
        sala = row[0]
        if sala not in _SALAS:
            continue
        for key, tag, v in p.iter_stage(datos, *row):
            if tag != b'b' or firma not in v:
                continue
            i = v.find(firma) - 108
            need(sala not in salas and v.count(firma) == 1 and i >= 0 and not i%4,
                 'creación de bala ambigua en ' + sala)
            # La ubicación de la función en cada actor .b cambia el salto absoluto.
            huella = sha256(v[i:i+20]+v[i+24:i+128]).hexdigest()
            need(huella == '488d71feebed555b4b95f918a09ef23be51777dfdd7e5e133e5d65b2bc8692ff',
                 'selección de dificultad distinta en ' + sala)
            w = struct.unpack_from('<32I', v, i)
            need(w[5] == (0x08000000 | ((0xc4380+i+52)//4)), 'salto de daño en ' + sala)
            d = [w[n]&65535 for n in (8, 6, 12, 12)]
            need((d, w[25]&65535, w[27]&65535) == ([64,96,128,128], 10000, 750),
                 'parámetros distintos en ' + sala)
            # El contacto de corto alcance usa a_mode 2, daño 32 y fatiga 1.
            copias = [r.start() for r in re.finditer(re.escape(golpe),v)]
            need(len(copias)==(2 if sala in ('s07a','s11e') else 1) and
                 all(j>=60 and not j%4 and sha256(v[j-60:j+76]).hexdigest()==
                     '754d706b093c72a24aed25510852bf881a46a8b8d67b6f8e10629b7333294de8'
                     for j in copias),
                 'contacto de guardia distinto en '+sala)
            salas[sala] = dict(actor=key, offset=i, golpes=[j+4 for j in copias])
    need(sorted(salas) == _SALAS, 'faltan actores de guardia en ' + str(Path(cd).name))
    return salas


def preparar(cds, rel, exe):
    from alerta_psx import _cadencia
    from equipo import preparar as equipo
    from jugable.vista import HUELLA
    need(sha256(rel).hexdigest() == HUELLA, 'revisión del REL')
    need(_cadencia(exe) == 25, 'reloj de PSX')
    def word(addr):
        return struct.unpack_from('<I', exe, 0x80000000+addr-struct.unpack_from('<I',exe,24)[0]+2048)[0]
    for pc, val in {0x3d22c:0x24040100, 0x3d234:0x24040180, 0x50c18:0x24030180,
                    0x50c1c:0x24030100, 0x50af8:0x24020008, 0x50b00:0x24020001,
                    0x50b34:0x00031843, 0x50b54:0xa4620026, 0x50680:0xa2110a20,
                    0x77bd0:0xae150154, 0x77bd4:0xae160158, 0x77bdc:0xae17015c,
                    0x667e8:0x0c01de6a, 0x667ec:0x24070001, 0x66f1c:0x2a220004,
                    0x66f20:0x10400005, 0x66f34:0x00003821, 0x66f40:0x24070001,
                    0x66f44:0x0c01de6a, 0x66f48:0x2631ffff, 0x68f40:0x0c01de6a,
                    0x68f44:0x24070002, 0x77a68:0x24020002, 0x77a6c:0x16420005,
                    0x77a70:0x3c020001, 0x77a74:0x344286a0, 0x77a80:0x24021388,
                    0x77a84:0x24020001, 0x77a88:0x16420004, 0x77a8c:0x24022710,
                    0x77a98:0x24021388, 0x77aa0:0x240202ee, 0x77aa4:0xae02015c}.items():
        need(word(pc)==val, f'EXE distinto en {pc:05X}')
    for pc in _GOLPES+[0x54f4c]:
        need(word(pc)==0x0c014197 and word(pc+4)==(0x24050018 if pc==0x54f4c else 0x24050020),
             f'invulnerabilidad distinta en {pc:05X}')
    need(sha256(exe).hexdigest()=='28b530bd53de7e2b69af5f1bfef6098374530c322bf41c59b4d272d130927c6c',
         'revisión del ejecutable español')
    salas = [_balas(cd) for cd in cds]
    need(len(salas)==2 and salas[0]==salas[1], 'actores distintos entre CD')
    # La variante del almacén que carga el actor de patrulla es s15c.
    # Usar el mismo overlay que en visión y persecución, no el de la escena.
    from alerta_psx import _SALAS as patrullas
    zonas = sorted(k for k,s in patrullas.items() if s in salas[0])
    need(zonas==['area'+k+'a' for k in ('01','02','04','06','07','09','10','21','23','24')],
         'salas del golpe de guardia')
    for a,b,h in [(0x1cf3bc,0x1cf57c,'a2cea7008edd72b8a844f4efa850c6194e0bae9e791cda10064aac33fda178b6'),
                  (0x1d747c,0x1d7568,'129ae7409b576cd3793da64f7abbfe25ce18981231a0b7b5661c445430c3d1be')]:
        need(sha256(rel[a-0x8000:b-0x8000]).hexdigest()==h, 'golpe de guardia PAL')
    escala = sorted([x['vida_psx'],x['vida_gc']] for x in equipo(*cds).values() if 'vida_gc' in x)
    need(escala == [[64*k,25*k] for k in range(4,13)], 'escala de vida distinta')
    return dict(salas_por_cd=salas, escala=escala, dificultad_gc=[10,20,30,40,50],
                dano_psx=[64,96,128,128], dano_gc=[25,25,38,50,50],
                chaleco_gc=[13,13,19,25,25], racion_psx=[384,256,256,256],
                racion_gc=[150,150,100,100,100], invulnerabilidad_psx=[32,24],
                invulnerabilidad_gc=[77,58], alcance=10000, velocidad_psx=750,
                velocidad_gc=313*6//5,
                cuerpo_a_cuerpo=dict(psx=32,pal=13,zonas=zonas,origen=dict(patrullas)),
                jugador=dict(armas=['SOCOM','FA-MAS','FA-MAS final','PSG1'],
                             alcance=[10000,10000,10000,100000],
                             velocidad_psx=[5000,5000,750,5000],
                             velocidad_gc=[2084,2084,313,2084]))


_CABECERA = '''#pragma once
#include "gen.h"
namespace rt::danospsx {
inline bool puntero(u32 p) {
    return !(p&3u) && ((p>=0x7E000000u && p<=0x81FFF000u) ||
                       (p>=0xC0000000u && p<=0xC1FFF000u));
}
// Mismas exclusiones GCL que equipo.PARTIDA. Permitir el menú de objetos.
inline u32 dificultad(const u8* m, u32 actor=0) {
    const u32 g=ldV32(m,0x7F47D798u), l=ldV32(m,0x7F47D7A0u);
    if ((g!=0x80566590u && g!=0x805680F8u) || (l!=0x80569C60u && l!=0x8056B860u) ||
        (ldD8(m,l+0xc4)&2u) || (ldD8(m,l+0x126)&16u) || ldD32(m,g+0x15e4)) return 0;
    const u32 s=ldD32(m,0x805B0B24u);
    if (!puntero(s) || (actor && actor!=s) || ldD32(m,0x805B0B20u)!=s+64 ||
        ldD32(m,0x805577DCu)!=s+464) return 0;
    const u32 maximo=ldD16(m,g+0x124), d=ldD16(m,g+24);
    return maximo>=100 && maximo<=300 && maximo%25==0 && d>=10 && d<=50 && d%10==0 ? d : 0;
}
inline u32 racion(const u8* m, u32 pal, u32 actor) {
    const u32 d=dificultad(m,actor);
    if (!d) return pal;
    const u32 maximo=ldD16(m,ldV32(m,0x7F47D798u)+0x124);
    if (pal!=(d==10 ? maximo : maximo/2)) return pal;
    const u32 puntos=d<=20 ? 150 : 100;
    return puntos<maximo ? puntos : maximo;
}
inline void disparo(const u8* m, u32 flags, u32 dano, u32& alcance, u32& velocidad) {
    if ((flags&0xA200u)!=0x200u || (dano!=5 && dano!=10) || alcance!=20000 ||
        velocidad!=1000 || !dificultad(m)) return;
    alcance=10000;
    velocidad=313; // GGSPA4 7F3A8038..804C aplica 5/5 a 60 Hz.
}
inline void jugador(const u8* m, u32 retorno, u32 flags, u32 lado, u32 arma,
                    u32& alcance, u32& velocidad) {
    // Tabla de armas 7F493094. SOCOM con y sin silenciador usa el mismo código 3.
    // 7F38AFA8 también emite tipo 3, pero es un efecto de lado 3 sin potencia.
    if (lado!=2) return;
    if (retorno==0x7F3838DCu) {
        if (arma!=4 || flags!=0x4122u || alcance!=200000 || velocidad!=5500) return;
    } else {
        const bool largo=retorno==0x7F37B88Cu;
        if ((!largo && retorno!=0x7F37B8DCu) || (arma!=3 && arma!=18) || velocidad!=1000 ||
            alcance!=(largo ? 40000u : 20000u) ||
            (flags&~1u)!=(largo ? 0x2122u : 0x2022u) || (arma==3 && (flags&1u))) return;
    }
    if (ldD32(m,0x805A0C20u)!=@PERFIL@u || !dificultad(m)) return;
    const u32 g=ldV32(m,0x7F47D798u), l=ldV32(m,0x7F47D7A0u);
    const u32 hp=ldD16(m,l+0xb4);
    if (ldD16(m,g+0x12c)!=arma || ldD16(m,l+0xb6)!=7 ||
        (hp!=2000 && hp!=3000 && hp!=4000)) return;
    alcance=arma==4 ? 100000 : 10000;
    velocidad=(arma==18 && (flags&1u)) ? 313 : 2084;
}
// 7F1CF3BC y 7F1D747C crean el blanco de contacto en guardia+4512 y su
// potencia en +4704. Excluir golpes especiales, eventos, actores y salas sin par PSX.
inline bool golpe(const u8* m, u32 a) {
    if (ldD32(m,0x805A0C20u)!=@PERFIL@u || !puntero(a-4512) ||
        ldA32(m,a+4)!=0x01000001u || ldA32(m,a+144)!=0x10000001u ||
        ldA32(m,a+148) || ldA32(m,a+180) || ldA16(m,a+208) ||
        ldA16(m,a+210)!=255 || ldA16(m,a+212)!=5 || ldA16(m,a+214)) return false;
    const u32 g=ldV32(m,0x7F47D798u), l=ldV32(m,0x7F47D7A0u);
    if (ldD32(m,g+48)!=0x61726561u) return false;
    switch(ldD32(m,g+52)){
        case 0x30316100u: case 0x30326100u: case 0x30346100u:
        case 0x30366100u: case 0x30376100u: case 0x30396100u:
        case 0x31306100u: case 0x32316100u: case 0x32336100u: case 0x32346100u: break;
        default: return false;
    }
    // Verificar el perfil de resistencia y los cinco enlaces de 7F1D602C..6060.
    const u32 actor=a-4512, hp=ldD16(m,l+0xb4);
    if ((hp!=2000 && hp!=3000 && hp!=4000) || ldD16(m,l+0xb6)!=7 ||
        ldA16(m,actor+3836)!=hp || ldA16(m,actor+3838)!=7) return false;
    const u32 base=ldA32(m,actor+3896)-128;
    return puntero(base) && ldA32(m,actor+3900)==base+164 &&
           ldA32(m,actor+3984)==base+812 && ldA32(m,actor+3988)==base+816 &&
           ldA32(m,actor+3992)==base+800;
}
inline void impacto(u8* m, u32 a, u32 blanco, u32 s, u32 pal) {
    if ((pal!=5 && pal!=10) || !puntero(a-432) || !puntero(s) || blanco!=s+1712) return;
    const u32 d=dificultad(m,s);
    if (!d || ldA32(m,blanco+164)!=s+1904 || (ldA16(m,s+1920)&7u)!=1 ||
        ldA32(m,a+12)!=1 || ldA32(m,a+164)!=a+192) return;
    if (pal==5 && ldA32(m,a+148)==0 && golpe(m,a)) {
        stA16(m,a+212,(32u*100+128)/256); // PSX no aplica chaleco al modo 2
        return;
    }
    // El tipo 15 también aparece en jefes. Se comprueban lado, propietario, callback,
    // máscara y flags, incluida la exclusión de las variantes 0x2603 y 0x8000.
    if (ldA32(m,a+144)!=0x10000000u || ldA32(m,a+148)!=0x8000u ||
        ldA32(m,a+180)!=0x7F3A6DF0u ||
        ldA32(m,a+184)!=a-432 || ldA32(m,a+188)!=15 ||
        (ldA16(m,a-432+756)&0xA200u)!=0x200u) return;
    const bool chaleco=ldA32(m,s+2504)==7;
    // Un modificador especial de PAL conserva su propio daño. La función original
    // restituye el valor de ataque en 7F3CCD80 tras restar vida y sumar estadísticas.
    if (ldA16(m,a+212)!=(chaleco ? pal/2 : pal)) return;
    const u32 psx=d<=20 ? 64 : d==30 ? 96 : 128;
    const u32 puntos=chaleco ? psx/2 : psx;
    stA16(m,a+212,(puntos*100+128)/256);
}
} // namespace rt::danospsx
'''.replace('@PERFIL@',str(MARCA_GUARDIAS)).encode('utf-8')

# Función, dirección PowerPC, instrucción reubicada, línea de la recompilación,
# adición, antes o después de la línea original.
_PUNTOS = [
    ('7F3A7FD8','7F3A8004','7D5E5378','r30 = r10;',
     'danospsx::jugador(m,c.lr,r24,r25,r30,r28,r29);',False),
    ('7F1D0320','7F1D0564','3940000F','r10 = 0x0000000Fu;',
     'danospsx::disparo(m,r4,r7,r8,r9);',False),
    ('7F3CC924','7F3CCD04','3C607F48','r3 = 0x7F480000u;',
     'danospsx::impacto(m,r24,r25,r29,r28);',False),
    ('7F279F6C','7F27A048','7C001A14','r0 = r0 + r3;',
     'r3 = danospsx::racion(m,r3,0u);',True),
    ('7F3E854C','7F3E86F4','B07E0782','stA16(m, EA(r30, 1922), r3);',
     'r3 = danospsx::racion(m,r3,r30);',True)
]
for fn,pc,t in [('7F3E3A44','7F3E3C54',64), ('7F3E3C98','7F3E3D64',64),
                ('7F3E3DBC','7F3E3EB0',64), ('7F3E3ED8','7F3E4500',64),
                ('7F3E460C','7F3E4788',48), ('7F3E47B8','7F3E492C',48),
                ('7F3CD290','7F3CDD70',64)]:
    v='78' if pc=='7F3CDD70' else '3C'
    t=round(t*60/50)
    guard='(r27 & 0x8000u) && ' if pc=='7F3CDD70' else ''
    _PUNTOS.append((fn,pc,'388000'+v,'r4 = 0x000000'+v+'u;',
                    f'if ({guard}danospsx::dificultad(m,r3)) r4 = {t}u;',False))

_HEADER = 'danos_psx.generated.h'
_INCLUDE = '#include "' + _HEADER + '"\n'
_FIRMAS = {
    '7F1D0320': 'c5127e21054e2b5fd453c505e8a6c1bda6250e7a38dd40f6a647dffa114bcc3c',
    '7F3E3A44': '3626ef02bc54dafb5a7563f2ef8050254798e328a1dcfb0e9576066a58ba89ab',
    '7F3E3C98': 'd44526981977bc9664c33579a9235606e03233ad693ffd001f31b743c77fc327',
    '7F3E3DBC': '56ef10d33b019b8b03450d0805d125d5ee4c5f8703f819ea708e0b053793090d',
    '7F3E3ED8': '0e7a0e9fe4ced4449b6963c83ecd7bd3c65008505b895e22476613a8110bfa48',
    '7F3A7FD8': '836f674981e38a02ca9c0cbce5680257121e5ea931fd637b2cddbc063ff518b7',
    '7F3E854C': 'f332c58bda082dc494bb5df08f7fc3461c6f13a7944ca735900f3de8dfe19e40',
    '7F3E47B8': '13b8a514d3b306e20a865907c02bdd797f544298da7ebb2eb015b9063b876251',
    '7F3E460C': '1fb70074736e70d6d84ea3b33ae9a089ce7ad78b18608b9d4339e61de7044ac4',
    '7F3CC924': '78c9567196003a3e72aeb02607058d95ff363b22c14e362b5ea285d69c149839',
    '7F3CD290': 'dc60a40f1ecdd5ac79f52e26681bc3715b3b3a21274fee6c46c6b1ebe2e3a4f7',
    '7F279F6C': '2b8f43bdb2fe8ebf5a5b32538e57ace5af6452a6111d0595f61d586b67194add',
}


def _procesar(gen, escribir):
    gen=Path(gen)
    cabecera=gen/_HEADER
    cambios={}
    vistos=set()
    cab='#include "funcs.h"\n'
    patron=re.compile(rb'\nvoid f_(' + '|'.join(x[0] for x in _PUNTOS).encode() + rb')\(')
    for path in sorted(gen.glob('code_*.cpp')):
        datos=path.read_bytes()
        funciones=[k.decode() for k in patron.findall(datos)]
        if not funciones:
            need(b'danospsx::' not in datos and _HEADER.encode() not in datos, 'inserción fuera de lugar')
            continue
        texto=datos.decode('utf-8').replace('\r\n','\n')
        need(texto.count(cab)==1 and texto.count(_INCLUDE)<=1, 'cabecera en '+path.name)
        if _INCLUDE not in texto:
            texto=texto.replace(cab,cab+_INCLUDE)
        for fn,pc,op,base,extra,antes in _PUNTOS:
            if fn not in funciones:
                continue
            need(funciones.count(fn)==1 and pc not in vistos, 'función duplicada '+fn)
            vistos.add(pc)
            ini=texto.index('\nvoid f_'+fn+'(')+1
            fin=texto.index('\n}',ini)+2
            linea=f'    // {pc}: {op}\n    {base}\n'
            nuevo=('    '+extra+'\n'+linea if antes else linea+'    '+extra+'\n')
            original=texto[ini:fin].replace(nuevo,linea)
            need(sha256(original.encode()).hexdigest()==_FIRMAS[fn], 'función PAL alterada '+fn)
            need(texto[ini:fin].count(linea)==1, 'instrucción PAL '+pc)
            if nuevo not in texto[ini:fin]:
                texto=texto[:ini]+texto[ini:fin].replace(linea,nuevo)+texto[fin:]
        need(texto.count('danospsx::')==len(funciones), 'inserción duplicada en '+path.name)
        mod=texto.encode('utf-8')
        if b'\r\n' in datos:
            mod=mod.replace(b'\n',b'\r\n')
        if datos!=mod:
            cambios[path]=mod
    need(len(vistos)==len(_PUNTOS), 'faltan funciones de GGSPA4')
    if not cabecera.exists() or cabecera.read_bytes()!=_CABECERA:
        cambios[cabecera]=_CABECERA
    need(escribir or not cambios, 'faltan cambios en '+', '.join(k.name for k in cambios))
    for k,data in cambios.items():
        tmp=k.with_suffix('.danos.tmp')
        tmp.write_bytes(data)
        tmp.replace(k)
    return dict(puntos=sorted(vistos),cabecera=_HEADER,sha256=sha256(_CABECERA).hexdigest())


def parchear(carpeta_GGSPA4):
    return _procesar(carpeta_GGSPA4,True)


def verificar(carpeta_GGSPA4):
    return _procesar(carpeta_GGSPA4,False)
