"""Prueba de desplazamiento de Snake. Linux, Python >=3.10, g++ C++20.

python -B probar.py gen/GGSPA4 src/runtime kit cd1/STAGE.DIR cd2/STAGE.DIR mgso_pal.rel MGS1.EXE
"""
from pathlib import Path
import tempfile, os, re, sys, shutil, subprocess
BASE = Path(__file__).resolve().parent

def funcion(texto, nombre):
    hallado=re.search(r'^(?:void|bool|u64) '+nombre+r'\([^\n]*\) \{.*?^\}', texto, re.M|re.S)
    if hallado is None: raise ValueError(nombre)
    return hallado.group()

def main(gen,rt,kit,a,b,rel,exe):
    sys.path[:0] = [str(BASE.parent),str(kit/'conversion'),str(kit/'src')]
    import fisica_psx as f
    informe=f.preparar((a,b),rel.read_bytes(),exe.read_bytes())
    print('Módulo',f.__file__,'Pistas',len(informe['acciones']))
    assert len(informe['acciones'])==19 and informe['arranque']==3 and informe['giro']==1049
    for i,tot in {12:(17,2,1842),10:(17,1,1954),11:(17,1,1955),
                  73:(17,2,1953),23:(27,0,704),24:(27,0,-703)}.items():
        p=informe['acciones'][str(i)]
        assert (p['ciclos'],p['x'],p['z'])==tot
    for fallo,archivo,offset in ((f._psx,exe,0x52f50-0xf800),(f._pal,rel,0x3e9bc8-0x8000)):
        datos=bytearray(archivo.read_bytes())
        datos[offset]^=1
        try:fallo(datos)
        except ValueError:pass
        else:raise ValueError('Alteración sin detectar')
    with tempfile.TemporaryDirectory(dir=BASE) as carpeta:
        tmp=Path(carpeta)
        tabla=(gen/'table.cpp').read_text()
        direcs=re.findall(r'\{0x([A-F0-9]{8})u, f_\1\}',tabla.split('};',1)[0])
        procs={}
        buscar='7F3E97DC 7F03B1B4 7F3C4634 7F01B918 7F3C0EF4 7F3C0F14 7F3C2AD0 7F3C2EE4 7F03B404 7F3C2E78 7F1161A8'.split()
        for archivo in sorted(gen.glob('code_*.cpp')):
            texto=archivo.read_text()
            for k in buscar:
                nombre='f_'+k
                if 'void '+nombre+'(' in texto:
                    p=funcion(texto,nombre)
                    assert f'g_fnFlags[{direcs.index(k)}]' in p
                    procs[nombre]=p
        assert len(procs)==len(buscar),set('f_'+k for k in buscar)-set(procs)
        proc=procs['f_7F3E97DC']
        assert proc.index('0x7F3E9A0Cu')<proc.index('0x7F3E9BCCu')<proc.index('0x7F3E9E6Cu')
        code='\n'.join(procs.values())
        falsos=sorted(set(re.findall(r'(f_[A-F0-9]{8})\(c\)',code))-set(procs))
        print('Funciones PAL',len(procs),'Llamadas externas simuladas',len(falsos),flush=True)
        cpu=(rt/'cpu.cpp').read_text()
        aux=[funcion(cpu,k) for k in ('coldSave','coldBack','ldSlow','stSlow','fnEntry')]
        (tmp/'settings.h').write_text('#pragma once\n')
        (tmp/'runtime.h').write_text('#pragma once\n#include "funcs.h"\n#include "table.h"\n')
        (tmp/'fisica_psx.generated.h').write_text(f.cabecera(informe))
        shutil.copyfile(kit/'src/source/rodar_psx.h',tmp/'rodar_psx.h')
        lines=['namespace rt {','u32 g_funcCount='+str(len(direcs))+';',
             'static FuncEntry slots['+str(len(direcs))+']{};',
             'const FuncEntry *g_funcTable=slots;',
             'namespace GGSPA4 {u8 g_fnFlags['+str(len(direcs))+']{};}',
             'u8* g_fnFlags=GGSPA4::g_fnFlags;',
             'void preparar(){']
        lines.extend('slots[%d]={0x%su,GGSPA4::f_%s};'%(direcs.index(k),k,k) for k in buscar)
        lines+=['for (u32 i=0;i<g_funcCount;i++) if(g_funcTable[i].addr==fisicapsx::entrada) g_fnFlags[i]|=kFnTraced;',
                '}',*aux,'namespace GGSPA4 {']
        for k in falsos:
            cuerpo='c.r[3]=0; c.r[4]=0;'
            if k=='f_7F111688':cuerpo='assert(c.r[3]==anim);'
            if k=='f_7F3E8B8C':cuerpo='assert(c.r[3]==s);'
            lines.append('void '+k+'(Ctx& c){'+cuerpo+'}')
        lines.extend([code,'}}'])
        (tmp/'incluir.inc').write_text('\n'.join(lines))
        for extra in ([],['-DR2_NO_FASTMEM=1']):
            print('Memoria',extra or 'directa',flush=True)
            out=tmp/'prueba'
            subprocess.run(['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=8',*extra,
                            '-I'+str(tmp),'-I'+str(gen),'-I'+str(rt),str(BASE/'prueba.cpp'),'-o',str(out)],check=True)
            for perfil in ('0','1'):
                subprocess.run([out],env=dict(os.environ,MGS_PSX_PLAY=perfil),check=True,timeout=15)

if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
