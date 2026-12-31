"""Compila dos versiones del sensor recompilado y compara su comportamiento.

Linux x86-64, Python 3, g++ con C++20. Uso desde la raíz de la entrega:
python -B conversion/percepcion/pruebas/motor.py build/gen/GGSPA4 src/runtime CD1/STAGE.DIR CD2/STAGE.DIR

El primer directorio puede ser original o contener el parche de percepción.
El segundo contiene gen.h, ctx.h y cpu.cpp de la compilación local v1.2.0.
Los dos últimos argumentos son opcionales y activan la prueba MIPS.
"""
from pathlib import Path
import tempfile
import re
import sys
import subprocess
import shutil
import importlib.util
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
spec = importlib.util.spec_from_file_location('sensor',BASE.parent/'parchear.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fn(text, name):
    match = re.search(r'^(?:void|bool|u64) '+name+r'\([^\n]*\) \{.*?^\}', text, re.M|re.S)
    if not match:
        raise ValueError('Falta la función '+name)
    return match.group()


def rechazo(callback, *args):
    try:
        callback(*args)
    except ValueError:
        return
    raise AssertionError('Se esperaba el rechazo del cambio incompleto')


def incluir(gen, rt, temp):
    wanted = '7F1D093C 7F1D1C44 7F218A20 7F218A6C 7F218ABC 7F2189EC 7F01F920 7F215258 7F213B60 7F218BDC 7F2181FC'.split()
    procs = {}
    for path in sorted(gen.glob('code_*.cpp')):
        data = path.read_bytes()
        if b'f_7F1D093C(' in data:
            shutil.copyfile(path, temp/path.name)
        for key in wanted:
            name = 'f_'+key
            if ('void '+name+'(').encode() in data:
                assert name not in procs
                procs[name] = fn(data.decode().replace('\r\n', '\n'),name)
    assert len(procs) == len(wanted)
    info = mod.parchear(temp)
    assert mod.verificar(temp) == info
    path = temp/info['archivo']
    data = path.read_bytes()
    assert mod.parchear(temp) == info and path.read_bytes() == data
    path.write_bytes(data.replace(b'r28 = 511u;', b'r28 = 510u;',1))
    rechazo(mod.verificar,temp)
    rechazo(mod.parchear,temp)
    path.write_bytes(data)
    actual = fn(path.read_text(),'f_7F1D093C')
    anterior = actual
    for punto, codigo in mod.PUNTOS.items():
        anterior = anterior.replace('    '+mod.MARCA+punto[:8]+codigo+'\n','')
    assert mod._procesar(anterior) == actual
    rechazo(mod._procesar,anterior.replace('r30 = r29 + r3;','r30 = r29;'))
    path.write_bytes(data.replace(actual.replace('\n','\r\n').encode(),
                                  anterior.replace('\n','\r\n').encode()) if b'\r\n' in data
                     else data.replace(actual.encode(),anterior.encode()))
    rechazo(mod.verificar,temp)
    assert mod.parchear(temp) == info and path.read_bytes() == data
    procs['f_7F1D093C'] = actual
    cpu = (rt/'cpu.cpp').read_text()
    aux = [fn(cpu,k) for k in ('coldSave','coldBack','ldSlow','stSlow')]
    code = '\n'.join(procs.values())
    stubs = sorted(set(re.findall(r'(f_[A-F0-9]{8})\(c\)',code))-set(procs))
    llamadas = {
        'f_7F00FA94': 'c.f[1] = atan2(c.f[1], c.f[2]);',
        'f_7F1CDC00': 'c.r[3] = 0;',
        'f_7F013904': 'c.r[3] = 0;',
        'f_7F1CE34C': '++choques; c.r[3] = pared;'
    }
    assert set(llamadas)<=set(stubs)
    lines = ['namespace rt {', *aux, 'namespace GGSPA4 {','u8 g_fnFlags[32768]{};']
    for name in stubs:
        lines.append('void '+name+'(Ctx& c){'+llamadas.get(name,'abort();')+'}')
    lines.extend([code, anterior.replace('void f_7F1D093C(', 'void original('), '}}'])
    (temp/'incluir.inc').write_text('\n'.join(lines))
    print(info, 'Funciones locales',len(procs),flush=True)


def instrucciones(cd1,cd2):
    sys.path[:0] = [str(BASE.parents[1]), str(BASE.parents[2]/'src')]
    from psx import gcx_psx as p
    from percepcion import preparar, _leer
    perfil = preparar(cd1,cd2)['salas']
    assert len(perfil) == 10
    data = cd1.read_bytes()
    [fila] = [x for x in p.stage_index(data) if x[0]=='s00a']
    [overlay] = [v for k,t,v in p.iter_stage(data,*fila) if t==b'b']
    assert perfil['s00a']['deteccion'] == 0x6e2c
    for pos in (0x1e10,0x6f44,0x6f54,0x6f68,0x6f88,0x6fb0,0x6fe8):
        roto = bytearray(overlay)
        roto[pos] ^= 1
        rechazo(_leer,roto,'s00a')
    # Instrucciones originales, desde la selección del guardia activo
    # hasta la escritura del resultado visual. Se envían por stdin.
    return overlay[0x6f40:0x6ffc]


def main(gen,rt,*cd):
    datos = instrucciones(*cd) if cd else b''
    with tempfile.TemporaryDirectory(dir=BASE) as carpeta:
        temp = Path(carpeta)
        incluir(gen,rt,temp)
        for flags in ([], ['-DR2_NO_FASTMEM=1']):
            print('Memoria',flags or 'directa',flush=True)
            comando = ['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=6',*flags,
                       '-I'+str(temp),'-I'+str(gen),'-I'+str(rt),str(BASE/'sensor.cpp'),'-o',str(temp/'sensor')]
            subprocess.run(comando, check=True)
            subprocess.run([temp/'sensor'], input=datos, check=True, timeout=30)


if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
