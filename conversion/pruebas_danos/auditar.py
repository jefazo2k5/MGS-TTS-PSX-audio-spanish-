"""Verificación complementaria de la ruta completa de la bala. Requiere el C++ ya ajustado."""
from pathlib import Path
import tempfile,subprocess,sys,re
base=Path(__file__).resolve().parent
def run(gen,rt,conversion):
    sys.path.insert(0,str(conversion))
    from pruebas_danos.probar import fn
    from danos_psx import verificar
    from resistencia import verificar as verificar_resistencia
    verificar(gen)
    verificar_resistencia(gen)
    wanted=('7F3CC924 7F00D590 7F00D3B8 7F3E854C 7F279F6C 7F1D0320 7F3A7FD8 '
            '7F3A7E58 7F3A79FC 7F00D310 7F00D2F8 7F00D304 7F00CF20 7F00D024 '
            '7F3E3A44 7F3C2538 7F3C527C 7F3C25B8 7F27A2B8 7F3E8B5C 7F3E47B8 '
            '7F3E3C98 7F3E3DBC 7F3E460C 7F3E3ED8 7F3CD290 7F3C1B0C 7F3C1B28 '
            '7F3C6710 8000D6F0 7F017460 7F017508 7F256A5C 7F254D10 7F3A7634 7F01C724 '
            '7F3EB3A0 7F00F1F8 7F3A6DF0 7F1BA0C8 7F1FEC50 7F1FEA9C 7F1FEC00 7F1FEB48 '
            '7F204C80 7F1FED7C 7F2068D8 7F1FDE0C 7F1D5FEC 7F1B9FA8 7F1CF3BC 7F1D747C').split()
    procs={}
    tables=(gen/'table.cpp').read_text()
    functions=re.findall(r'\{0x([A-F0-9]{8})u, f_\1\}',tables.split('};',1)[0])
    cpu=(rt/'cpu.cpp').read_text()
    pattern=re.compile(rb'\nvoid f_('+'|'.join(wanted).encode()+rb')\(')
    for file in gen.glob('code_*.cpp'):
        data=file.read_bytes()
        if not pattern.search(data):continue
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
    src=(conversion/'pruebas_danos/prueba.cpp').read_text().split('int main()')[0]
    src=src.replace('void dispatch(Ctx&,u32 target){', '''void dispatch(Ctx& c,u32 target){
        if(target==0x7F3A6DF0u)return GGSPA4::f_7F3A6DF0(c);
        if(target==0x7F3CC924u)return GGSPA4::f_7F3CC924(c);
        ''').replace('case 0x7F214A94:', 'case 0x7F1CAAD0:r3=113;break;case 0x7F214A94:')
    src+=(base/'auditar.cpp').read_text()
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        temp=Path(tmp)
        (temp/'incluir.inc').write_text('\n'.join(lines))
        (temp/'a.cpp').write_text(src)
        exe=temp/'prueba'
        for extra in ([],['-DR2_NO_FASTMEM=1']):
            print('Memoria',extra or 'directa',flush=True)
            subprocess.run(['g++','-std=c++20','-O1','-Wno-attributes','-fmax-errors=8',*extra,
                            '-I'+str(temp),'-I'+str(gen),'-I'+str(rt),str(temp/'a.cpp'),'-o',str(exe)],check=True)
            subprocess.run([exe],check=True,timeout=12)

if __name__=='__main__':run(*(Path(x).resolve() for x in sys.argv[1:]))
