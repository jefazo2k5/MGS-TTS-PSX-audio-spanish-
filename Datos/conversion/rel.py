from Narrativa_S22.darpa_stage_patch import sha,need as check
import struct
REL_HASH = '1fef55de3a3a522b258055a54a20abca4dd214f4a46bb57fe30d3c813ccc9b1f'
def verificar_rel(d):
    """Resuelve el actor, las opciones -p y -f, el índice 3 y su ruta de disco."""
    check(sha(d)==REL_HASH, 'REL PAL de otra revisión')
    w = lambda p: struct.unpack_from('>I', d, p)[0]
    section = lambda n: w(w(0x10)+n*8) & ~1
    pos = w(w(0x28)+4)
    links = {}
    while pos+8 <= len(d):
        step, typ, sec, add = struct.unpack_from('>HBBI',d,pos)
        pos += 8
        if typ == 203:
            break
        if typ == 202:
            p = section(sec)
        else:
            p += step
            links[p] = section(sec)+add
    for p,target in {0x468e24:0x14a5b4,0x14a612:0x149e70,0x8852:0x4762f0,0x885a:0x4762f0,0x4762f0+3*12:0x4762c0}.items():
        check(links[p] == target, f'Reubicación de vídeo inesperada en {p:x}')
    check(d[0x4762c0:].startswith(b'shared/movie.dat\0'),'Ruta de película incorrecta')
    for p,v in {
        # La petición usa el ID del actor. El enlace lee el canal solo tras asignarlo.
        0x241570:0x807f0040,0x241580:0x907f017c,0x859c:0x7fc6f378,
        0x83dc:0x2c030000,0x83e0:0x7c7e1b78,0x83e4:0x40800014,
        0x2406e4:0x9421ffe0,0x0f397c:0x9421fff0,
        0x468e20:0xed6ea1,0x14a32c:0x38600070,0x14a340:0x907f0110,
        0x14a350:0x38600066,0x14a364:0x907f0124,0x14a19c:0x801f0124,
        0x14a1a0:0x2c000000,0x14a1a4:0x40800020,0x14a1b0:0x807f0110,
        0x149f5c:0x807f0124,0x14a070:0x38600003,0x14a074:0x7fc4f378,
        0x884c:0x1c03000c,0x8860:0x80a50004,0x886c:0x5480023e,0x8870:0x7c650214
    }.items():
        check(w(p)==v, f'Instrucción de vídeo inesperada en {p:x}')
    for p,t in {0x24157c:0x855c,0x85a8:0x82d0,0x8438:0x8838,
                0x242c70:0x2406e4,0x2458d4:0xf397c,0x241504:0x8628,
                0x241cd8:0x8628,0x241d98:0x8628,0x14a630:0x14a2c8,0x14a638:0x14a168,0x14a33c:0xf27c4,
                0x14a354:0xf23bc,0x14a360:0xf27c4,0x14a1ac:0xf3f80,
                0x14a1c0:0xf3498,0x149f60:0x14a058,0x14a078:0x884c}.items():
        u=w(p)
        check(u>>26==18 and u&3==1 and p+((u&0x3fffffc)^0x2000000)-0x2000000==t,'Salto REL incorrecto')
    return dict(sha256=sha(d),actor='ED6EA1',constructor='14A5B4',opcion_f='14A350',
                offset_f=292,opcion_p='14A32C',offset_p=272,resolver='884C',
                indice=3,archivo='shared/movie.dat',mascara='00FFFFFF')


