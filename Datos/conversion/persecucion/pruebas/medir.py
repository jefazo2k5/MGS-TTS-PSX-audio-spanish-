"""Prueba las funciones del director y sus guardias en Linux con g++ C++20."""
from pathlib import Path
import tempfile
import re
import sys
import subprocess
import shutil
import importlib.util
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
spec = importlib.util.spec_from_file_location('psx',BASE.parent/'parchear.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fn(text, name):
    match = re.search(r'^(?:void|bool|u64) '+name+r'\([^\n]*\) \{.*?^\}', text, re.M|re.S)
    if not match:
        raise ValueError('Falta la función '+name)
    return match.group()


def rechazo(callback,*args):
    try:
        callback(*args)
    except ValueError:
        return
    raise AssertionError('Cambio incompleto admitido')


def incluir(gen,rt,temp):
    wanted = list(mod.PUNTOS)+['7F216E30','7F21600C','7F00A978']
    procs = {}
    for path in sorted(gen.glob('code_*.cpp')):
        data = path.read_bytes()
        if any(('f_'+k+'(').encode() in data for k in mod.PUNTOS):
            shutil.copyfile(path,temp/path.name)
        for key in wanted:
            name = 'f_'+key
            if ('void '+name+'(').encode() in data:
                assert name not in procs
                procs[name] = fn(data.decode().replace('\r\n', '\n'),name)
    assert len(procs)==len(wanted)
    info = mod.parchear(temp)
    assert info==mod.verificar(temp)==mod.parchear(temp)
    for k,file in info['funciones'].items():
        texto = (temp/file).read_text()
        actual = fn(texto,'f_'+k)
        previo = actual
        for pc,codigo in mod.PUNTOS[k].items():
            previo = previo.replace('    '+mod.MARCA+pc[:8]+codigo+'\n','')
        assert previo!=actual and mod._procesar(previo,k)==actual
        rechazo(mod._procesar,actual.replace('1024u','1023u',1),k)
        procs['f_'+k]=actual
    cpu = (rt/'cpu.cpp').read_text()
    aux = [fn(cpu,k) for k in ('coldSave','coldBack','ldSlow','stSlow')]
    code = '\n'.join(procs.values())
    stubs = sorted(set(re.findall(r'(f_[A-F0-9]{8})\(c\)',code))-set(procs))
    llamadas = {
        'f_7F1D70F0': 'c.r[3]=0x80750000u;',
        'f_800140FC': 'strcpy((char*)g_base+c.r[3],(const char*)g_base+c.r[4]);',
        'f_7F211670': 'c.r[3]=0xffffffffu;',
    }
    assert set(llamadas)<=set(stubs)
    lines = ['namespace rt {', *aux, 'namespace GGSPA4 {','u8 g_fnFlags[32768]{};']
    for name in stubs:
        lines.append('void '+name+'(Ctx& c){'+llamadas.get(name,'')+'}')
    lines.extend([code,'}}'])
    (temp/'incluir.inc').write_text('\n'.join(lines))
    print(info, 'Funciones locales',len(procs),flush=True)


def main(gen,rt,*cd):
    if cd:
        sys.path[:0] = [str(BASE.parents[1]),str(BASE.parents[2]/'src')]
        from persecucion import preparar
        assert len(preparar(*cd)['salas']) == 10
    with tempfile.TemporaryDirectory(dir=BASE) as carpeta:
        temp = Path(carpeta)
        incluir(gen,rt,temp)
        plantilla=(BASE.parents[1]/"alerta_psx/alerta.h.in").read_text("ascii")
        (temp/"alerta_psx.generated.h").write_text(plantilla.replace("@ESPERA@", "713").replace("@PRECAUCION@", "5"),"ascii")
        for flags in ([], ['-DR2_NO_FASTMEM=1']):
            print('Memoria',flags or 'directa',flush=True)
            comando = ['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=6',*flags,
                       '-I'+str(temp),'-I'+str(gen),'-I'+str(rt),str(BASE/'tiempos.cpp'),'-o',str(temp/'tiempos')]
            subprocess.run(comando, check=True)
            subprocess.run([temp/'tiempos'], check=True, timeout=30)


if __name__=='__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
