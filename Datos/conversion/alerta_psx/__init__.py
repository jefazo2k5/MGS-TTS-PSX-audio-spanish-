"""Restituye el retorno a patrulla de PSX en los directores homólogos de PAL."""
from pathlib import Path
import struct
from hashlib import sha256

from historia.gcl import Body, formula, g
from Narrativa_S22.darpa_stage_patch import hash24, need
from psx import gcx_psx as p
from reglas.reglas import _table
import sigilo

# 5 unidades en GCX -> (5 * 5 + 1) // 6 en el REL PAL. Se necesitan
# cuatro ciclos para que el denominador del HUD y sus cuartos sean positivos.
H = 5
CICLOS_H = H  # a 60 Hz cada unidad GCX corresponde a un ciclo
NATIVO = 2700
CAMPO = '110000c0'
_SALAS = {s: ('s15c' if ps == 's15a' else ps) for s, (ps, _) in sigilo.SALAS.items()}
_perfiles = None


def objetivos(disc):
    return sigilo.objetivos(disc)


def _estado_psx(overlay, nombre):
    # La tabla de actores del overlay contiene parejas tipo, constructor.
    # Tomar el contador del bloque del propio c6d7 y validar ambos saltos,
    # la resta, el retorno a cero y el mismo cambio de modo del juego.
    filas = []
    for pos in range(0, min(len(overlay)-7, 0x300), 8):
        actor, ctor = struct.unpack_from('<II', overlay, pos)
        if actor == 0xc6d7:
            filas.append(ctor - 0x800c4380)
    need(len(filas) == 1, 'No se localizó el director PSX de ' + nombre)
    pc = filas[0] - 0x127c
    need(0x114 < pc < len(overlay)-0xb4, 'Dirección inválida en ' + nombre)
    def comprobar(offset, firma):
        patron = bytes.fromhex(firma)
        need(overlay[pc+offset:pc+offset+len(patron)] == patron, 'Cambio de estado PSX en ' + nombre)
    comprobar(-0x110, '1800038e010011243300711002006228050040100000000008006010')
    comprobar(-0xe8, '0200022456006210')
    comprobar(-0x10, '28bd000c0200042402000224180002ae')
    comprobar(2, '0224100002ae')
    comprobar(0x80, '1000038e')
    comprobar(0x90, 'ffff6324')
    comprobar(0x9c, '0900601c100003ae28bd000c21200000180000ae100000ae')
    ciclos = struct.unpack_from('<h', overlay, pc)[0]
    need(0 < ciclos <= 450, 'Duración PSX inválida en ' + nombre)
    return dict(escenario=nombre, constructor=filas[0], inicio=pc, ciclos_psx=ciclos,
                estados=[0, 1, 2], retorno=0)


def _cd(path):
    data = Path(path).read_bytes()
    tabla = p.stage_index(data)
    perfil = {}
    for area, ps in _SALAS.items():
        [fila] = [r for r in tabla if r[0] == ps]
        recursos = {(k,t): v for k,t,v in p.iter_stage(data, *fila) if t in (b'g', b'b')}
        script = p.Reader(recursos['ea54',b'g']).script()
        ficha = sigilo._perfil(script, ps)
        [overlay] = [v for (k,t),v in recursos.items() if t == b'b']
        registro = _estado_psx(overlay, ps)
        registro['directores'] = ficha['directores']
        perfil[area] = registro
    return perfil


def preparar(ps1, ps2):
    global _perfiles
    _perfiles = None
    a, b = _cd(ps1), _cd(ps2)
    need(a == b and len({r['ciclos_psx'] for r in a.values()}) == 1,
         'Los directores PSX tienen temporizadores distintos')
    _perfiles = a
    return dict(salas=a, precaucion_pal=CICLOS_H, precaucion_anterior=NATIVO)


def _locales(main):
    # Cinco bloques de dificultad. Mantener el token s16 largo aun para
    # valores pequeños, sin tocar el tamaño ni las direcciones de las ramas.
    alcance = list(sigilo._ramas(main))
    need(len(alcance) == 15, 'Faltan perfiles visuales')
    for nivel, var, pc, _ in alcance:
        if var != sigilo.DESTINO[0]:
            continue
        bloque = main.by[pc][4][-1]
        cand = [k for k in main.kids[bloque] if main.bytes(k)[1:5] == bytes.fromhex(CAMPO)]
        need(len(cand) == 1, 'Perfil de precaución ambiguo')
        x = cand[0]
        original = formula(['=', CAMPO, NATIVO])
        need(main.bytes(x) in (original, original[:6] + struct.pack('<h', H) + original[8:]),
             'Duración de precaución PAL desconocida')
        yield nivel, x+6


def _destinos(raw, nombre):
    _, limites = _table(raw)
    directos = []
    locales = []
    for a,b in limites.values():
        cuerpo = raw[a:b]
        if hash24(0x8f3132) not in cuerpo:
            continue
        body = Body(cuerpo)
        for pc in body.by:
            if body.ident(pc) != b'\xa7\x92\x65':
                continue
            args = body.kids[pc]
            if body.bytes(args[0]) != hash24(0x8f3132):
                continue
            opts = {chr(cuerpo[body.by[k][2]]):k for k in args if body.by[k][1]>>4 == 5}
            # El director ficticio de B1 no tiene patrullas ni callbacks.
            if 'a' not in opts:
                need(nombre == 'area10a' and 'w' not in opts and body.bytes(opts['h']) == bytes.fromhex('5468018c0a'),
                     'Director sin patrulla no reconocido')
                continue
            need(body.bytes(args[1]) == hash24(0x499f1b) and set('arcobzh') <= opts.keys(),
                 'Director PAL desconocido en ' + nombre)
            [x] = body.kids[opts['h']]
            contenido = body.bytes(x)
            if contenido == bytes.fromhex(CAMPO):
                locales.append(a+pc)
            else:
                need(nombre in ('area23a', 'area24a') and contenido in
                     [b'\x01'+struct.pack('<h', n) for n in (NATIVO, H)], 'Duración directa inesperada')
                directos.append((None,a+x+1))
    need(len(directos)+len(locales) == 1+int(nombre=='area06a') and
         raw.count(bytes.fromhex(CAMPO)) == len(locales)+5, 'Lecturas inesperadas del temporizador PAL')
    a,b = limites['main']
    tabla = [(nivel,a+pos) for nivel,pos in _locales(Body(raw[a:b]))]
    return (tabla if locales else directos), len(directos)+len(locales)


def aplicar(disc, name, tag, raw):
    if (name,tag) not in objetivos(disc):
        return raw, []
    need(_perfiles is not None, 'Lee los dos guiones de PSX antes de convertir la alerta')
    perfil = _perfiles[name]
    destinos, n = _destinos(raw, name)
    cambios = []
    salida = bytearray(raw)
    for nivel, pos in destinos:
        v = struct.unpack_from('<h', raw, pos)[0]
        if v == H:
            continue
        need(v == NATIVO, 'Duración PAL incompatible')
        struct.pack_into('<h', salida, pos, H)
        cambios.append(dict(nivel=nivel, offset=pos, antes=v, despues=H))
    if not cambios:
        return raw, []
    nuevo = bytes(salida)
    need(len(cambios) == len(destinos) and _destinos(nuevo, name) == (destinos,n),
         'Configuración PAL parcialmente modificada')
    return nuevo, [dict(tipo='alerta_psx', zona_psx=perfil['escenario'], directores=n,
                        ciclos_psx=perfil['ciclos_psx'], ciclos_precaucion=CICLOS_H, campos=cambios)]


def _cadencia(exe):
    # La edición española elige vídeo PAL. La espera normal de VBlank
    # lee 2 de 8009E634, el reloj de referencia avanza dos retrazos.
    need(exe[:8] == b'PS-X EXE' and len(exe) == 645120, 'Falta el ejecutable español')
    carga = struct.unpack_from('<I',exe,24)[0]
    def leer(addr):
        return struct.unpack_from('<I',exe,0x80000000+addr-carga+2048)[0]
    for pc, instr in {
            0x14a98:0x0c0268f8, 0x14a9c:0x24040001, 0x9a3f0:0xac24c354,
            0x91684:0x0c0268fd, 0x916a0:0x36100008, 0x1f5a0:0x8c84e634,
            0x1f5a4:0x0c022ae7, 0x1f5c0:0x24630002, 0x1f5f4:0x24420002,
            0x8ac20:0x00521021, 0x8ac24:0xae02000c, 0x38110:0x24020002,
            0x38118:0xac22e634, 0x9e634:2}.items():
        need(leer(pc) == instr, f'Reloj PSX distinto en {pc:x}')
    return 50//leer(0x9e634)


def verificar_rel(data):
    from jugable.vista import HUELLA
    need(sha256(data).hexdigest() == HUELLA, 'REL de otra revisión')
    def word(k):
        return struct.unpack_from('>I',data,k)[0]
    def seccion(n):
        return word(word(16) + n*8) & ~1
    # Secciones del REL más BSS en la dirección del layout GGSPA4.
    pos = word(word(0x28) + 4)
    links = {}
    while pos+8 <= len(data):
        paso, tipo, sec, add = struct.unpack_from('>HBBI',data,pos)
        pos += 8
        if tipo == 203:
            break
        if tipo == 202:
            pc = seccion(sec)
        else:
            pc += paso
            links[pc] = (0x8054a180 if sec==6 else 0x7f008000+seccion(sec)) + add
    for pc, destino in {
            0x475798:0x80566590, 0x47579c:0x805680f8, 0x20e016:0x7f47d798, 0x20e022:0x7f47d798,
            0x20e066:0x805a1fc0, 0x20e06a:0x805a1fc0, 0x20f0ce:0x805a1fc0,
            0x20f0da:0x805a1fc0, 0x20e2ba:0x805a0c20, 0x20e2ca:0x805a0c20,
            0x20f282:0x805a0c20, 0x20f28a:0x805a0c20, 0x3fbe6a:0x805a0c20}.items():
        need(links.get(pc) == destino, f'Enlace de alerta inesperado en {pc:x}')
    for pc,instr in {
            0x20f0e8:0x90030020, 0x20ee94:0x807f0020, 0x20ee98:0x4bfff175,
            0x20e00c:0x9421fff0, 0x20e038:0xa8040142, 0x20e190:0x380003e8,
            0x20e198:0x901f003c, 0x20e1a0:0x38000002, 0x20e1a8:0xb0030142,
            0x20e274:0x801f003c, 0x20e27c:0x41810098, 0x20e288:0x801f0024,
            0x20e29c:0x540007ff, 0x20e2c0:0x38000003, 0x20e2dc:0xb0070142,
            0x20e2e4:0x901f0028, 0x20e3a4:0x3803ffff, 0x20e3a8:0x901f003c,
            0x20e3b0:0x801f0028, 0x20e3e0:0x38000000, 0x20e3ec:0xb0050142,
            0x20e49c:0x3803ffff, 0x20f254:0x38600068, 0x20f268:0x1c630005,
            0x20f26c:0x38000006, 0x20f270:0x38630001, 0x20f274:0x7c0303d6,
            0x20f290:0x90050000, 0x3fbeb4:0xec010024, 0x1c5bb8:0x7c001670,
            0x20f994:0x380003e8, 0x20f99c:0x901f003c, 0x20f9bc:0xb0060142}.items():
        need(word(pc)==instr, f'Instrucción de alerta PAL inesperada en {pc:x}')


def crear_cabecera(cd1, runtime, src):
    import cd_psx
    need(_perfiles is not None, 'No se ha verificado el director PSX')
    verificar_rel(runtime)
    lector = cd_psx._lector(src)
    with lector.ps.PSImage(lector.pista(Path(cd1))) as im:
        candidatos = [(a,t) for k,(a,t) in im.files.items() if
                      k.split('/')[-1] in ('MGS1.EXE','SLES_017.34') and t == 645120]
        need(len(candidatos) == 1, 'No se encontró el ejecutable español de PSX')
        hz = _cadencia(im.read(*candidatos[0]))
    psx = _perfiles['area01a']['ciclos_psx']
    total = round(psx * 60 / hz)
    # En ambos estados de PAL el test de cero precede al decremento. Hay
    # una actualización extra al pasar a precaución y otra al salir de ella.
    espera = total - CICLOS_H - 2
    need(hz == 25 and 0 < espera < 1000 and CICLOS_H >= 4, 'Cadencia de alerta incompatible')
    texto = Path(__file__).with_name('alerta.h.in').read_text('ascii')
    header = texto.replace('@ESPERA@', str(espera)).replace('@PRECAUCION@', str(CICLOS_H))
    (Path(src)/'source/alerta_psx.generated.h').write_bytes(header.encode('ascii'))
    return dict(entrada='7F21600C', regreso='7F216E9C', ciclos_psx=psx, hz_psx=hz, hz_pal=60,
                contador_evasion=espera, contador_precaucion=CICLOS_H, ciclos_totales_libres=total)
