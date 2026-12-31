"""Ajusta el sensor visual de los guardias al generar el C++ local de GGSPA4."""
import json
from pathlib import Path
import re
import sys

# El actor principal de ambas patrullas apunta a la posición del jugador.
# La IA de otros objetivos usa la misma función con otros argumentos.
LLAMADAS = ('7F1F97CC', '7F35A5E8')
FUNCION = '7F1D093C'
MARCA = '// PSX patrol vision '
REGLAS = dict(semicono=512, cercania=500, altura=2000, margen=2000)
from perfil_pal import MARCA_GUARDIAS as PERFIL

# Cuerpo insertado ANTES de cada instrucción. No se suprimen ni se duplican
# las llamadas originales al motor, el bloqueo por colisión ni los eventos.
PUNTOS = {
    '7F1D093C: 9421FFC0': '''
    const bool psxPrimary = (c.lr == 0x7F1F97CCu || c.lr == 0x7F35A5E8u)
        && r4 == r3 + 364u && ldD32(m, 0x805A0C20ull) == @PERFIL@u;
    bool psxSight = false;'''.replace('@PERFIL@',str(PERFIL)),
    '7F1D0BFC: 40820040': '''
    psxSight = psxPrimary && eq0 && r6 == 0x805B0A50u && r28 == 512u
        && r29 >= 4000u && r29 <= 9600u;''',
    '7F1D0CE8: 93BB0020': '''
    // Leave special sight modes and any PAL range reductions alone.
    if (psxSight) {
        psxSight = r29 == ldA32(m, EA(r26, 560)) && r30 == r29 + r29 / 2u;
        if (psxSight) r30 = r29 + 2000u;
    }''',
    '7F1D0CF4: 7C00F000': '''
    if (psxSight) {
        // Y component of the displacement already computed at 7F1D09BC.
        const float dy = bflt(ldD32(m, EA(r1, 28)));
        if (!(dy >= -2000.0f && dy <= 2000.0f)) r0 = r30 + 1u;
    }''',
    '7F1D0D20: 2C030000': '''
    if (psxSight) r3 = ldA32(m, EA(r27, 20)) < 500u;''',
    '7F1D0E04: 7C03E000': '''
    if (psxSight) r28 = 511u;''',
    '7F1D0E2C: 2C030200': '''
    // PSX uses absolute vertical separation instead of head pitch.
    if (psxSight) r3 = 0u;''',
}
# Verificar el código que calcula distancia, ángulos, objetivos y oclusión.
_ANCLAS = {
    '7F1D0950': 'r27 = r4;',
    '7F1D09B0': 'r5 = r1 + 0x00000018u;',
    '7F1D09C8': 'stA32(m, EA(r27, 20), r3);',
    '7F1D0B14': 'r6 = ldA32(m, EA(r27, 0));',
    '7F1D0BE0': 'r29 = ldA32(m, EA(r26, 560));',
    '7F1D0BE8': 'ldA16(m, EA(r26, 556))',
    '7F1D0BF4': 'const u32 a_ = r6, b_ = r0;',
    '7F1D0BF8': 'r30 = r29 + r3;',
    '7F1D0CE8': 'stA32(m, EA(r27, 32), r29);',
    '7F1D0CEC': 'stA32(m, EA(r27, 36), r30);',
    '7F1D0CF0': 'r0 = ldA32(m, EA(r27, 20));',
    '7F1D0CF4': 'const s32 a_ = s32(r0), b_ = s32(r30);',
    '7F1D0D1C': 'f_7F1D1C44(c);',
    '7F1D0D20': 'const s32 a_ = s32(r3), b_ = 0;',
    '7F1D0D38': 'f_7F1CE34C(c);',
    '7F1D0E04': 'const s32 a_ = s32(r3), b_ = s32(r28);',
    '7F1D0E2C': 'const s32 a_ = s32(r3), b_ = 512;',
    '7F1D0E58': 'f_7F1CE34C(c);',
}


def _exigir(ok, mensaje):
    if not ok:
        raise ValueError('Percepción de guardias. ' + mensaje)


def _procesar(texto):
    firma = 'void f_' + FUNCION + '(Ctx& __restrict c) {'
    _exigir(texto.count(firma) == 1, 'Firma de la función PAL desconocida')
    inicio = texto.index(firma)
    fin = texto.index('\n}', inicio)
    previo = original = texto[inicio:fin]
    preparado = MARCA in previo
    for punto, codigo in PUNTOS.items():
        ancla = '    // ' + punto + '\n'
        bloque = '    ' + MARCA + punto[:8] + codigo + '\n' + ancla
        _exigir(previo.count(ancla) == 1, 'Instrucción alterada en ' + punto)
        if preparado:
            _exigir(previo.count(bloque) == 1, 'Cambio parcial en ' + punto)
        else:
            previo = previo.replace(ancla, bloque)
    _exigir(previo.count(MARCA) == len(PUNTOS), 'Número de cambios incorrecto')
    for addr, operacion in _ANCLAS.items():
        lineas = re.findall(r'    // ' + addr + r': [0-9A-F]{8}\n([^\n]+)', original)
        _exigir(len(lineas) == 1 and operacion in lineas[0], 'Operación diferente en ' + addr)
    return texto[:inicio] + previo + texto[fin:]


def _analizar(directorio, editar):
    rutas = {}
    objetivo = []
    for path in sorted(Path(directorio).glob('code_*.cpp')):
        datos = path.read_bytes()
        if b'f_7F1D093C(' not in datos:
            continue
        if b'void f_7F1D093C(' in datos:
            objetivo.append((path, datos))
        for ret in LLAMADAS:
            patron = rb'r4 = r31 \+ 0x0000016Cu;\r?\n    // [^\r\n]+\r?\n    c\.lr = 0x' + ret.encode() + rb'u;[^\r\n]*?f_7F1D093C\(c\);'
            n = len(re.findall(patron, datos))
            if n:
                _exigir(n == 1 and ret not in rutas, 'Llamada ambigua en ' + ret)
                rutas[ret] = path.name
    _exigir(len(objetivo) == 1 and set(rutas) == set(LLAMADAS),
            'Falta el sensor PAL o alguna de las llamadas de los dos tipos de guardia')
    [(path, anterior)] = objetivo
    salto = b'\r\n' if b'\r\n' in anterior else b'\n'
    texto = anterior.decode('utf-8').replace('\r\n', '\n')
    nuevo = _procesar(texto)
    if nuevo != texto:
        _exigir(editar, 'La recompilación no contiene la adaptación de visión')
        _exigir(_procesar(nuevo) == nuevo, 'El segundo pase no es estable')
        temporal = path.with_suffix('.cpp.psx.tmp')
        temporal.write_bytes(nuevo.encode('utf-8').replace(b'\n', salto))
        temporal.replace(path)
    return dict(funcion=FUNCION, archivo=path.name, retornos=rutas,
                puntos=len(PUNTOS), limites=REGLAS, perfil=PERFIL)


def parchear(directorio):
    return _analizar(directorio, True)


def verificar(directorio):
    return _analizar(directorio, False)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Uso: parchear.py gen/GGSPA4')
    print(json.dumps(parchear(sys.argv[1]), sort_keys=True))
