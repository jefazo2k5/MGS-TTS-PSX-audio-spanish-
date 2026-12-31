"""Conserva la cadencia del flujo PAL en las escenas que se actualizan a 60 Hz."""
import re
from pathlib import Path

ENTRADA=b'    pal60::demoTickNext(r27);'
# El reproductor ya ha leído el reloj de sonido o el contador de la escena.
# En 7F251E08 r30 indica que el bucle terminó. El temporizador de los
# actores suma uno a 805A3230 incluso en las llamadas que no leen un paquete.
BLOQUE=b"""
    // Rebuild GGSPA4: 300 ticks/s, one PAL packet per six ticks.
    {
        struct Pace { u32 player, node, clock, repeats; };
        static Pace prev{};
        if (pal60::isMem1(r27) && pal60::isMem1(r27 + pal60::kPlayerSize)
            && rd32(0x805A3000u) == r27 && rd32(0x805995E4u) <= 1u
            && !rd32(r27 + 0x34u)) {
            const u32 node = rd32(r27 + pal60::kPlayerNode);
            const u32 head = rd32(r27 + pal60::kPlayerHead);
            const u32 clock = rd32(r27 + 0x25D8u);
            const bool same = prev.player == r27 && prev.node == node;
            const bool rewind = same && clock < prev.clock;
            const u32 repeats = same && clock == prev.clock ? std::min(4u, prev.repeats + 1u) : 0u;
            prev = {r27, node, clock, repeats};
            if (node && s32(clock) > 0 && !rewind && repeats < 4u && pal60::isMem1(head - 8u)) {
                const u32 pts = rd32(head - 8u);
                if (s32(pts) >= 0 && (long long)clock < (long long)pts + pal60::kTicksPerPacket) {
                    r29 = pts;
                    r30 = 1u;
                    wr32(0x805A3230u, 0xFFFFFFFFu);
                }
            }
        } else prev = {};
    }"""
def localizar(raiz):
    for p in sorted(Path(raiz).glob('code_*.cpp')):
        data=p.read_bytes()
        if b'void f_7F251BA4(' in data:
            return p,data
    raise ValueError('Falta el reproductor de las DEMO PAL')

def control(d):
    f=re.findall(rb'(?ms)^void f_7F251BA4\(.*?^\}',d)
    if len(f)!=1 or f[0].count(ENTRADA)!=1:raise ValueError('Entrada incompatible del reproductor PAL')
    for s in (b'// 7F251D28: 90033230',b'// 7F251D2C: 480000DC',
              b'// 7F251E08: 2C1E0000',b'// 7F251E0C: 40820010',b'// 7F251DB8: 38040006'):
        if f[0].count(s)!=1:raise ValueError('Generador incompatible con el reloj de DEMO PAL')
    return f[0]

def verificar(raiz):
    p,d=localizar(raiz)
    if control(d.replace(b'\r\n',b'\n')).count(ENTRADA+BLOQUE)!=1:
        raise ValueError('Falta la espera del reproductor PAL')
    return dict(archivo=p.name,paquetes_segundo=50,reloj=300)

def parchear(raiz):
    p,d=localizar(raiz)
    f=control(d.replace(b'\r\n',b'\n'))
    if b'// Rebuild GGSPA4:' not in f:
        cuerpo=BLOQUE.replace(b'\n',b'\r\n') if b'\r\n' in d else BLOQUE
        if d.count(ENTRADA)!=1:raise ValueError('Evento de DEMO duplicado')
        p.write_bytes(d.replace(ENTRADA,ENTRADA+cuerpo))
    return verificar(raiz)
