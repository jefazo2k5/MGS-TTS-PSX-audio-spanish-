"""Normaliza únicamente impactos de tres armas sobre los patrulleros convertidos."""
from pathlib import Path
import re
from hashlib import sha256
from perfil_pal import MARCA_GUARDIAS

# El actor ya consumió la colisión y guardó su máscara de 64 bits. Se mantiene
# el puntero al blanco real para los efectos. Reutilizamos la reacción del
# torso del mismo estado, incluidos los cambios de animación, muerte y limpieza.
LECTURA="""    // PSX_GUARD_8
    const auto psxBala = [m](u32 a) -> u32 {
        const u32 lo = ldA32(m, EA(a,3884));
        if ((lo!=8u && lo!=16u && lo!=0x40000u) || ldA32(m, EA(a,3880))) return 0u;
        const u32 hp = ldA16(m, EA(a,3836));
        if ((hp!=2000u && hp!=3000u && hp!=4000u) || ldA16(m, EA(a,3838))!=7u ||
            ldD32(m,0x805A0C20ull)!=@PERFIL@u) return 0u;
        const u32 slot = ldV32(m,0x7F47D798ull), loc = ldV32(m,0x7F47D7A0ull);
        if ((slot!=0x80566590u && slot!=0x805680F8u) ||
            (loc!=0x80569C60u && loc!=0x8056B860u)) return 0u;
        if ((ldD8(m,loc+0xC4u)&2u) || (ldD8(m,loc+0x126u)&16u) ||
            ldD32(m,slot+0x15E4u) || ldD16(m,loc+0xB4u)!=hp || ldD16(m,loc+0xB6u)!=7u) return 0u;
        return lo==16u ? 4000u : 1000u;
    };
    u32 psxPerdida = 0u;
""".replace("@PERFIL@",str(MARCA_GUARDIAS))

# entrada, registro del enemigo, grupos de contacto tras limpiar el blanco,
# inicio de reacción y punto de resta. Las dos últimas usan el blanco general.
RUTAS={
 '7F204C80':(31,[
    (('204D10','205688','2060A0'),'206774','206780',5)]),
 '7F1FED7C':(27,[
    (('1FEE38','1FEFB8','1FF250'),'1FF2FC','1FF318',6),
    (('1FF3E8',),'1FF518','1FF52C',4)]),
 '7F2068D8':(31,[(('206B60',),'206BA4','206BC0',3)]),
 '7F1FDE0C':(31,[(('1FDED0',),'1FDF04','1FDF14',3)])}

def _need(x,msg):
    if not x:raise ValueError('Resistencia PAL. '+msg)

def _insertar(src,fn):
    base='    u8* const m = g_base;\n'
    _need(src.count(base)==1 and 'psxBala' not in src,fn)
    src=src.replace(base,base+LECTURA)
    reg,grupos=RUTAS[fn]
    def marca(pc):
        k='    // 7F'+pc+': '
        _need(src.count(k)==1,'Punto de impacto '+pc)
        return k
    for puntos,dest,resta,desde in grupos:
        label='psxGolpe'+dest
        for pc in puntos:
            txt=marca(pc)
            _need(src.index(txt)<src.index(marca(dest)),'Orden alterado')
            src=src.replace(txt,f'    if ((psxPerdida = psxBala(r{reg})) != 0u) goto {label};\n'+txt)
        txt=marca(dest)
        src=src.replace(txt,label+':\n'+txt)
        expr=f'r0 = r{desde} + 0xFFFFFC18u;'
        i=src.index('\n',src.index(marca(resta)))+1
        _need(src[i:].startswith('    '+expr),resta)
        src=src[:i]+src[i:].replace(expr,f'r0 = r{desde} - (psxPerdida ? psxPerdida : 1000u);',1)
    return src

def _analizar(directorio,escribir):
    res={};modificados={}
    for path in sorted(Path(directorio).glob('code_*.cpp')):
        data=path.read_bytes()
        presentes=[fn for fn in RUTAS if ('void f_'+fn+'(').encode() in data]
        if not presentes:continue
        txt=data.decode().replace('\r\n','\n')
        antes=txt
        for fn in presentes:
            i=txt.index('void f_'+fn+'(')
            j=txt.index('\n}',i)+2
            s=txt[i:j]
            _need(fn not in res and txt.count('void f_'+fn+'(')==1,'Función duplicada '+fn)
            original=s.replace(LECTURA,'')
            for puntos,dest,pc,desde in RUTAS[fn][1]:
                original=original.replace('psxGolpe'+dest+':\n','')
                original=original.replace(f'    if ((psxPerdida = psxBala(r{RUTAS[fn][0]})) != 0u) goto psxGolpe{dest};\n','')
                original=original.replace(f'r0 = r{desde} - (psxPerdida ? psxPerdida : 1000u);',f'r0 = r{desde} + 0xFFFFFC18u;')
            _need(sha256(original.encode()).hexdigest()==FIRMAS[fn],'Función inesperada '+fn)
            nuevo=_insertar(original,fn)
            _need(s==nuevo or (escribir and s==original),'Parche ausente o incompleto '+fn)
            txt=txt[:i]+nuevo+txt[j:]
            res[fn]=dict(archivo=path.name,sha256=sha256(nuevo.encode()).hexdigest())
        if txt!=antes:
            modificados[path]=txt.replace('\n','\r\n').encode() if b'\r\n' in data else txt.encode()
    _need(res.keys()==RUTAS.keys(),'No se encuentran las cuatro rutas')
    for p,b in modificados.items():
        temporal=p.with_suffix('.resistencia.tmp')
        temporal.write_bytes(b)
        temporal.replace(p)
    return dict(funciones=res,contactos=sum(len(p) for r,g in RUTAS.values() for p,*_ in g))

def parchear(directorio):return _analizar(directorio,True)
def verificar(directorio):return _analizar(directorio,False)

FIRMAS={'7F204C80': 'fe0d92f0ba44f9b6c96a36c0b709f6d03b5891a220d18d2dd2158dff3955cb61', '7F1FED7C': 'c163ee12364d0c3b0d3b3e9cf08575e9069d11423e8c6421a8450469b9676409', '7F2068D8': '385b1a81829fd5380a55620e30f6d015ad46c3a24927842b9f2dbf56bee2630e', '7F1FDE0C': '5b14fa4b0ad2e6ceb65c86f796e8d1a801d680813a874be1f9b50585dec9a698'}
