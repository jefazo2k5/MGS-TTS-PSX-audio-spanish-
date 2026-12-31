"""Banco Linux. python -B motor.py gen/GGSPA4 src/runtime"""
import importlib.util
import re,sys,shutil,tempfile,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
spec=importlib.util.spec_from_file_location('resistencia_motor',base.parent/'parchear.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def funcion(t,n):
    r=re.search('^(?:void|bool|u64) '+n+r'\([^\n]*\) \{.*?^\}',t,re.S|re.M)
    if not r:raise ValueError(n)
    return r.group()

def main(gen,rt):
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        nativos={}
        for p in gen.glob('code_*.cpp'):
            data=p.read_bytes()
            if any(('void f_'+fn+'(').encode() in data for fn in m.RUTAS):
                shutil.copyfile(p,w/p.name)
            for x in ['7F1BA0C8','7F1FEC50','7F1FEA9C','7F1FEC00','7F1FEB48','7F00D2F8',*m.RUTAS]:
                n='f_'+x
                if ('void '+n+'(').encode() in data:nativos[n]=funcion(data.decode().replace('\r\n','\n'),n)
        assert len(nativos)==10
        assert not any('psxBala' in s for s in nativos.values()),'Usar el generado de referencia previo al parche'
        info=m.parchear(w)
        assert m.verificar(w)==m.parchear(w)==info
        originals='\n'.join(nativos['f_'+fn] for fn in m.RUTAS)
        for fn,z in info['funciones'].items():
            originals=originals.replace('f_'+fn+'(', 'ref_'+fn+'(')
            nativos['f_'+fn]=funcion((w/z['archivo']).read_text(),'f_'+fn)
        funcs='\n'.join(nativos.values())
        externos=set(re.findall(r'(f_[0-9A-F]{8})\(c\)',funcs))-nativos.keys()
        cpu=(rt/'cpu.cpp').read_text()
        aux=[funcion(cpu,n) for n in ('coldSave','coldBack','ldSlow','stSlow')]
        lines=['namespace rt {',*aux,'namespace GGSPA4 {','u8 g_fnFlags[32768]{};']
        for n in sorted(externos):
            accion={'f_7F1BA160':'siguiente=c.r[4];','f_7F1FD610':'c.r[3]=0;',
                    'f_7F1FD31C':'c.r[3]=0;', 'f_7F1CAAD0':'c.r[3]=113;'}.get(n,'')
            lines+=['void '+n+'(Ctx& c){'+accion+'}']
        (w/'incluir.inc').write_text('\n'.join([*lines,funcs,originals,'}}']))
        print('Funciones PAL',len(nativos),'externas simuladas',len(externos))
        bad=w/info['funciones']['7F204C80']['archivo']
        bad.write_bytes(bad.read_bytes().replace(b'4000u : 1000u',b'4999u : 1000u',1))
        try:m.verificar(w)
        except ValueError:pass
        else:raise AssertionError('No detecta la alteración del cálculo')
        for flags in ([],['-DR2_NO_FASTMEM=1']):
            subprocess.run(['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=4',*flags,
                            '-I'+str(w),'-I'+str(gen),'-I'+str(rt),str(base/'prueba.cpp'),'-o',str(w/'motor')],check=True)
            subprocess.run([w/'motor'],check=True,timeout=45)

if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
