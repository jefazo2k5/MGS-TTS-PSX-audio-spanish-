"""Prueba de carrera y evasión PAL en Linux x86-64 con Python y g++ C++20.

python -B probar.py gen/GGSPA4 src/runtime ruta_del_kit ruta/alerta_psx.generated.h

Los dos primeros directorios pertenecen a la compilación local v1.1.3.
El tercero contiene src/port_s25.py y el cuarto argumento es el fichero
de alerta que el instalador genera con los discos originales del usuario.
Las funciones externas a las ocho bajo prueba y el estado del juego se
simulan en prueba.cpp. Se ejecutan las rutas de memoria directa y por TLB.
"""
from pathlib import Path
import os,sys,subprocess,re,shutil,tempfile
base=Path(__file__).resolve().parent
def fn(text,name):
    x=re.search('^(?:void|bool|u64) '+re.escape(name)+r'\([^\n]*\) \{.*?^\}',text,flags=re.M|re.S)
    if x is None:raise ValueError(name)
    return x.group()
def construir(gen,rt,kit,alerta,temp):
    sys.path.insert(0,str(kit/'src'))
    import port_s25
    cpu=(rt/'cpu.cpp').read_bytes()
    if b'rodarpsx::alternativa' not in cpu:cpu=port_s25.cpu_patch(cpu)
    cpu=cpu.decode('utf-8')
    tables=(gen/'table.cpp').read_text()
    functions=re.findall(r'\{0x([A-F0-9]{8})u, f_\1\}',tables.split('};',1)[0])
    assert len(functions)>15015
    wanted='7F3CAED8 7F3CF688 7F3C7000 7F3C16F8 7F3C0E2C 7F3C0DDC 7F216E30 7F21600C'.split()
    procs={}
    for file in sorted(gen.glob('code_*.cpp')):
        text=file.read_text()
        for addr in wanted:
            name='f_'+addr
            if 'void '+name+'(' in text:
                assert name not in procs
                procs[name]=fn(text,name)
                assert f'g_fnFlags[{functions.index(addr)}]' in procs[name]
    assert len(procs)==len(wanted)
    code='\n'.join(procs.values())
    stubs=sorted(set(re.findall(r'(f_[A-F0-9]{8})\(c\)',code))-set(procs))
    print('Funciones GGSPA4',list(procs),'Llamadas externas',len(stubs),flush=True)
    for path in (kit/'src/source/rodar_psx.h',alerta):
        shutil.copyfile(path,temp/path.name)
    (temp/'settings.h').write_text('#pragma once\n')
    (temp/'runtime.h').write_text('#pragma once\n#include "funcs.h"\n#include "table.h"\n')
    aux=[fn(cpu,k) for k in ('coldSave','coldBack','ldSlow','stSlow','fnEntry')]
    tr=fn(cpu,'traceEnter')
    assert 'alertapsx::ajustar(c, addr);' in tr
    setup=fn(cpu,'debugRegionChosen')
    setup=setup[setup.index('for (u32'):setup.index('if (narrative_live::enabled())')]
    assert 'rodarpsx::consulta' in setup and 'alertapsx::entrada' in setup
    lines=['namespace rt {','u32 g_funcCount='+str(len(functions))+';', 
           'static FuncEntry slots['+str(len(functions))+']{};',
           'const FuncEntry *g_funcTable=slots;',
           'namespace GGSPA4 {u8 g_fnFlags['+str(len(functions))+']{};}',
           'u8* g_fnFlags=GGSPA4::g_fnFlags;',
           'void preparar(){']
    lines.extend('slots[%d]={0x%su,GGSPA4::f_%s};'%(functions.index(k),k,k) for k in wanted)
    lines += [setup,'}',*aux,'namespace GGSPA4 {']
    for name in stubs:
        # External queries about collision are clear. Other actor calls have
        # no side effects on the guest in this fixture.
        ret='c.r[3]=0;' if name in ('f_7F3C89F8','f_7F034AA0','f_7F3C7144','f_7F3C0EF4','f_7F00A7A0') else ''
        lines.append('void '+name+'(Ctx& c){'+ret+'}')
    lines.extend([code,'}}'])
    (temp/'incluir.inc').write_text('\n'.join(lines))
    return temp/'prueba'
def main(gen,rt,kit,alerta):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        temp=Path(tmp)
        exe=construir(gen,rt,kit,alerta,temp)
        for extra in ([],['-DR2_NO_FASTMEM=1']):
            print('Memoria',extra or 'directa',flush=True)
            subprocess.run(['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=8',*extra,
                            '-I'+str(temp),'-I'+str(gen),'-I'+str(rt),str(base/'prueba.cpp'),'-o',str(exe)],check=True)
            for perfil in ('0','1'):
                subprocess.run([exe],env=dict(os.environ,MGS_PSX_PLAY=perfil),check=True,timeout=10)
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
