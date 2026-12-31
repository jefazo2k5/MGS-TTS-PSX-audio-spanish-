"""Banco Linux x86-64, Python 3, g++ con C++20.

python -B probar.py gen/GGSPA4 src/runtime ruta_kit/conversion

Se usa el C++ local generado por mgsrecomp. No se toca el árbol de compilación.
La prueba puede ejecutarse sobre una salida limpia o con el ajuste ya aplicado.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

base=Path(__file__).resolve().parent


def fn(text,name):
    x=re.search('^(?:void|bool|u64) '+re.escape(name)+r'\([^\n]*\) \{.*?^\}',text,flags=re.M|re.S)
    if x is None:
        raise ValueError(name)
    return x.group()


def construir(gen,rt,conversion,temp):
    sys.path.insert(0,str(conversion))
    import danos_psx as d
    wanted=('7F3CC924 7F00D590 7F00D3B8 7F3E854C 7F279F6C 7F1D0320 7F3A7FD8 '
            '7F3A7E58 7F3A79FC 7F00D310 7F00D2F8 7F00D304 7F00CF20 7F00D024 '
            '7F3E3A44 7F3C2538 7F3C527C 7F3C25B8 7F27A2B8 7F3E8B5C 7F3E47B8 '
            '7F3E3C98 7F3E3DBC 7F3E460C 7F3E3ED8 7F3CD290 7F3C1B0C 7F3C1B28 '
            '7F3C6710 8000D6F0 7F017460 7F017508 7F256A5C 7F254D10 7F3A7634 7F01C724').split()
    procs={}
    tables=(gen/'table.cpp').read_text()
    functions=re.findall(r'\{0x([A-F0-9]{8})u, f_\1\}',tables.split('};',1)[0])
    cpu=(rt/'cpu.cpp').read_text()
    pattern=re.compile(rb'\nvoid f_('+'|'.join(wanted).encode()+rb')\(')
    for file in gen.glob('code_*.cpp'):
        data=file.read_bytes()
        if pattern.search(data):
            (temp/file.name).write_bytes(data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
    parches=d.parchear(temp)
    assert d.verificar(temp)==parches and d.parchear(temp)==parches
    partes=[p for p in temp.glob('code_*.cpp') if b'void f_7F3A7FD8(' in p.read_bytes()]
    assert len(partes)==1
    parte=partes[0]
    original=parte.read_bytes()
    assert original.count(b'// 7F3A8038: 1CBD0005\r\n')==1
    parte.write_bytes(original.replace(b'// 7F3A8038: 1CBD0005',b'// 7F3A8038: 1CBD0004'))
    for validar in (d.verificar,d.parchear):
        try:
            validar(temp)
        except ValueError:
            pass
        else:
            raise AssertionError('No detectó una función de otra revisión')
    parte.write_bytes(original)
    cab=temp/parches['cabecera']
    datos=cab.read_bytes()
    cab.write_bytes(datos[:-1])
    try:
        d.verificar(temp)
    except ValueError:
        pass
    else:
        raise AssertionError('No detectó una cabecera truncada')
    cab.write_bytes(datos)
    for file in sorted(temp.glob('code_*.cpp')):
        text=file.read_text()
        for addr in wanted:
            name='f_'+addr
            if 'void '+name+'(' in text:
                assert name not in procs
                procs[name]=fn(text,name)
                assert f'g_fnFlags[{functions.index(addr)}]' in procs[name]
    assert len(procs)==len(wanted),set('f_'+k for k in wanted)-set(procs)
    code='\n'.join(procs.values())
    stubs=sorted(set(re.findall(r'(f_[A-F0-9]{8})\(c\)',code))-set(procs))
    print(len(procs),'funciones GGSPA4,',len(stubs),'llamadas externas',flush=True)
    aux=[fn(cpu,k) for k in ('coldSave','coldBack','ldSlow','stSlow')]
    lines=['namespace rt {',*aux,'namespace GGSPA4 {','u8 g_fnFlags['+str(len(functions))+']{};']
    for name in stubs:
        lines.append('void '+name+'(Ctx& c){externa(c,0x'+name[2:]+'u);}')
    lines.extend([code,'}}'])
    (temp/'incluir.inc').write_text('\n'.join(lines))


def main(gen,rt,conversion):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        temp=Path(tmp)
        construir(gen,rt,conversion,temp)
        exe=temp/'prueba'
        for extra in ([],['-DR2_NO_FASTMEM=1']):
            print('Memoria',extra or 'directa',flush=True)
            subprocess.run(['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=8',*extra,
                            '-I'+str(temp),'-I'+str(gen),'-I'+str(rt),str(base/'prueba.cpp'),'-o',str(exe)],check=True)
            subprocess.run([exe],check=True,timeout=10)


if __name__=='__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
