"""Aplica las velocidades de pérdida de alerta al C++ generado para GGSPA4."""
import json
from pathlib import Path
import re
import sys

from perfil_pal import MARCA_GUARDIAS as PERFIL
SALAS = {'area01a':4,'area02a':3,'area04a':4,'area06a':4,'area07a':4,
         'area09a':2,'area10a':4,'area21a':3,'area23a':4,'area24a':4}
LLAMADAS = {'7F1F97DC':'7F1D15B4','7F35A62C':'7F1D15B4','7F216E84':'7F215BDC'}
MARCA = '// PSX pursuit '


def ciclos(paso):
    return round(((255+paso-1)//paso)*60/25)


def _codigo(guardia):
    ruta = ('(c.lr == 0x7F1F97DCu || c.lr == 0x7F35A62Cu)' if guardia
            else '(c.lr == 0x7F216E84u && r3 == 0x805A1FC0u)')
    casos = []
    for sala,paso in SALAS.items():
        clave = int.from_bytes(sala[4:].encode('ascii')+b'\0','big')
        casos.append(f'        case 0x{clave:08X}u: return {ciclos(paso if guardia else 4)}u;')
    return '''
    // Alert only, with the primary patrol director and a known room.
    const u32 psxPursuit = [&]() -> u32 {
        if (!@RUTA@ || ldD32(m, 0x805A0C20ull) != @PERFIL@u) return 0u;
        const u32 slot = ldV32(m, 0x7F47D798ull);
        if (slot != 0x80566590u && slot != 0x805680F8u) return 0u;
        if (ldD16(m, EA(slot, 322)) != 1u || ldD32(m, EA(slot, 48)) != 0x61726561u)
            return 0u;
        switch (ldD32(m, EA(slot, 52))) {
@CASOS@
        default: return 0u;
        }
    }();
    // Recover remaining 60 Hz updates from the 1024-unit PAL meter.
    // Quantization is reversible for all full-scale sequences used here.
    const auto psxDecay = [](u32 value, u32 duration) -> u32 {
        const u32 left = (value * duration + 512u) / 1024u;
        return left > 1u ? ((left - 1u) * 1024u + duration / 2u) / duration : 0u;
    };'''.replace('@RUTA@',ruta).replace('@PERFIL@',str(PERFIL)).replace('@CASOS@','\n'.join(casos))


PUNTOS = {
    '7F1D15B4': {
        '7F1D15B4: 9421FFF0': _codigo(True),
        '7F1D162C: B01F025C': '\n    if (psxPursuit && r3 <= 1024u) r0 = psxDecay(r3, psxPursuit);',
        '7F1D163C: B01F025C': '\n    if (psxPursuit && r3 <= 1024u) r0 = psxDecay(r3, psxPursuit);',
        '7F1D1664: B01F025C': '\n    if (psxPursuit && r3 <= 1024u) r0 = psxDecay(r3, 612u);',
    },
    '7F215BDC': {
        '7F215BDC: 38000000': _codigo(False),
        '7F215CA8: 90030020': '\n    if (psxPursuit && r4 <= 1024u) r0 = psxDecay(r4, psxPursuit);',
    },
}

ANCLAS = {
    '7F1D15B4': {
        '7F1D15D4':'ldA16(m, EA(r31, 390))',
        '7F1D1628':'r0 = r3 + 0xFFFFFFF0u;',
        '7F1D1638':'r0 = r3 + 0xFFFFFFFCu;',
        '7F1D1660':'r0 = r3 + 0xFFFFFFFFu;',
        '7F1D1688':'r0 = r3 + 0x00000001u;',
        '7F1D16A8':'b_ = 1024;',
    },
    '7F215BDC': {
        '7F215C38':'ldA16(m, EA(r7, 604))',
        '7F215CA0':'r4 = ldA32(m, EA(r3, 32));',
        '7F215CA4':'r0 = r4 + 0xFFFFFFF0u;',
        '7F215CCC':'stA32(m, EA(r3, 32), r4);',
        '7F215D2C':'stA32(m, EA(r3, 1264), r0);',
    },
}


def _validar(ok,motivo):
    if not ok:
        raise ValueError('Persecución PAL. '+motivo)


def _procesar(texto, funcion):
    firma = 'void f_'+funcion+'(Ctx& __restrict c) {'
    _validar(texto.count(firma)==1,'Firma no reconocida en '+funcion)
    a = texto.index(firma)
    b = texto.index('\n}',a)
    cuerpo = texto[a:b]
    for pc,codigo in ANCLAS[funcion].items():
        encontrados = re.findall(r'    // '+pc+r': [0-9A-F]{8}\n([^\n]+)',cuerpo)
        _validar(len(encontrados)==1 and codigo in encontrados[0],'Código inesperado en '+pc)
    presente = MARCA in cuerpo
    for pc,codigo in PUNTOS[funcion].items():
        original = '    // '+pc+'\n'
        bloque = '    '+MARCA+pc[:8]+codigo+'\n'+original
        _validar(cuerpo.count(original)==1,'Instrucción alterada en '+pc)
        if presente:
            _validar(cuerpo.count(bloque)==1,'Parche parcial en '+pc)
        else:
            cuerpo = cuerpo.replace(original,bloque)
    _validar(cuerpo.count(MARCA)==len(PUNTOS[funcion]),'Cambio duplicado en '+funcion)
    return texto[:a]+cuerpo+texto[b:]


def _analizar(directorio, editar):
    rutas, destinos, escrituras = {}, {}, {}
    for path in sorted(Path(directorio).glob('code_*.cpp')):
        datos = path.read_bytes()
        if not any(('f_'+k+'(').encode() in datos for k in PUNTOS):
            continue
        texto = datos.decode('utf-8').replace('\r\n','\n')
        nuevo = texto
        for ret,funcion in LLAMADAS.items():
            n = len(re.findall('c\\.lr = 0x'+ret+r'u;[^\n]*?f_'+funcion+r'\(c\);',texto))
            if n:
                _validar(n==1 and ret not in rutas,'Llamada ambigua en '+ret)
                rutas[ret] = path.name
        for funcion in PUNTOS:
            if 'void f_'+funcion+'(' in texto:
                _validar(funcion not in destinos,'Función duplicada '+funcion)
                destinos[funcion] = path.name
                nuevo = _procesar(nuevo,funcion)
                _validar(_procesar(nuevo,funcion)==nuevo,'Cambio inestable')
        if nuevo != texto:
            salto = b'\r\n' if b'\r\n' in datos else b'\n'
            escrituras[path] = nuevo.encode('utf-8').replace(b'\n',salto)
    _validar(rutas.keys()==LLAMADAS.keys() and destinos.keys()==PUNTOS.keys(),
             'No se encontró el recorrido de los dos acumuladores')
    _validar(editar or not escrituras,'Falta aplicar la adaptación')
    for path,datos in escrituras.items():
        temporal = path.with_suffix('.cpp.psx.tmp')
        temporal.write_bytes(datos)
        temporal.replace(path)
    return dict(funciones=destinos,retornos=rutas,ciclos_director=ciclos(4),
                ciclos_guardia={k:ciclos(v) for k,v in SALAS.items()})


def parchear(directorio):
    return _analizar(directorio,True)


def verificar(directorio):
    return _analizar(directorio,False)


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Uso: parchear.py gen/GGSPA4')
    print(json.dumps(parchear(sys.argv[1]),sort_keys=True))
