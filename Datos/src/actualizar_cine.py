"""Actualización opcional de RC2. Reutiliza el directorio de compilación de esa instalación."""
import hashlib,json,os,subprocess,sys,shutil,tempfile
from pathlib import Path
from discs import check,digest
from motor_pal import comprobar
from jugabilidad import cine_pal,verificar

def leer(p):
    return json.loads(p.read_text('utf-8-sig'))

def candidato(dest):
    meta=leer(dest/'INSTALACION_OK.json')
    check((meta['edicion'],meta['build'],meta['pal_hz'],meta['recomp'])==(13,7,60,'v1.2.0'),'No se reconoce la RC2')
    juego=dest/'Juego'
    check(digest(juego/'mgs_snakes.exe')==meta['exe'],'El motor de la RC2 ha cambiado')
    for w in sorted(dest.parent.glob('rb-????????'),key=lambda p:p.stat().st_mtime,reverse=True):
        build=w/'build'
        if not (build/'build.ninja').is_file() or not (build/'mgs_snakes.exe').is_file():continue
        if digest(build/'mgs_snakes.exe')!=meta['exe']:continue
        cache={}
        for line in (build/'CMakeCache.txt').read_text('utf-8-sig').splitlines():
            if '=' in line and not line.startswith(('#','//')):cache[line.split(':',1)[0]]=line.split('=',1)[1]
        if Path(cache['CMAKE_HOME_DIRECTORY']).resolve()!=(w/'engine').resolve():continue
        if not Path(cache['R2_DOL']).is_file():continue
        if any(cache.get(k)!=v for k,v in dict(R2_RELEASE='OFF',R2_GEN_FILES='96',CMAKE_GENERATOR='Ninja',CMAKE_BUILD_TYPE='Release').items()):continue
        if digest(w/'src/jugabilidad.py')!='c580b43845b30e74dbd402858a74b0b0fa9e7d6d9626305d1fce82d2ccee7d59':continue
        script=w/'engine/tools/build.ps1'
        if hashlib.sha256(script.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!='1c317230b3b1cdf8da953a37178b88590e62d3c5ae59aa42551845bb64112d95':continue
        return meta,w,cache['CMAKE_CXX_COMPILER']
    raise ValueError('No se encuentra una carpeta rb-XXXXXXXX compatible con la RC2 y su DVD 1.')

def compilar(w,clang):
    build=w/'build'
    env=dict(os.environ,CMAKE_BUILD_PARALLEL_LEVEL='4')
    env['PATH']=str(build/'_deps/zlib-build')+os.pathsep+env['PATH']
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    subprocess.run([ps,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
        w/'engine/tools/build.ps1','-BuildDir',build,'-Target','mgs_snakes','-Config','Release','-ClangCl',clang],
        cwd=w/'engine',env=env,check=True)

def actualizar(dest,cache):
    meta,w,clang=candidato(dest)
    build=w/'build'
    gen=build/'gen/GGSPA4'
    fichero,previo=cine_pal.localizar(gen)
    nuevo=dest/'Juego/mgs_snakes_rc3.exe'
    check(not nuevo.exists(),'Ya existe un motor RC3 en esa carpeta.')
    exe=build/'mgs_snakes.exe'
    print('Compilando la corrección de las DEMO con',w,flush=True)
    with tempfile.TemporaryDirectory(dir=build) as temp:
        copia=Path(temp)/exe.name
        shutil.copy2(exe,copia)
        try:
            cine_pal.parchear(gen)
            compilar(w,clang)
            comprobar(gen)
            verificar(gen)
            with exe.open('rb') as f:check(f.read(2)==b'MZ','Motor incorrecto')
            firma=digest(exe)
            check(firma!=meta['exe'],'El motor no se ha recompilado')
            meta.update(build=8,exe=firma,origen_rc2=meta['exe'],reloj_demo_hz=300)
            # Mantener el lanzador anterior y sus controles. El lanzador RC3 comprueba su propio ejecutable.
            cmd=(Path(__file__).resolve().parents[1]/'JUGAR_MIXTO.cmd').read_bytes()
            cmd=cmd.replace(b'mgs_snakes.exe',b'mgs_snakes_rc3.exe').replace(b'%~dp0',b'%RB_RC3_DEST%\\')
            cmd=cmd.replace(b'%RB_RC3_DEST%\\INSTALACION_OK.json',b'%~dp0INSTALACION_OK.json')
            cmd=cmd.replace(b"Join-Path $env:RB_ROOT 'INSTALACION_OK.json'",b"Join-Path $env:RB_LAUNCH_CACHE 'INSTALACION_OK.json'")
            check(cmd.count(b'mgs_snakes_rc3.exe')==2 and b'$env:RB_LAUNCH_CACHE' in cmd,'Lanzador inesperado')
            (cache/'JUGAR_MIXTO.cmd').write_bytes(cmd)
            (cache/'INSTALACION_OK.json').write_text(json.dumps(meta,ensure_ascii=True),'ascii')
            with exe.open('rb') as origen,nuevo.open('xb') as salida:
                shutil.copyfileobj(origen,salida)
            check(digest(nuevo)==firma,'Copia de motor incorrecta')
        finally:
            if fichero.read_bytes()!=previo:fichero.write_bytes(previo)
            if not exe.exists() or digest(exe)!=meta.get('origen_rc2',meta['exe']):os.replace(copia,exe)
    (cache/'rc2.txt').write_text(str(dest),encoding='utf8')
    print('RC3 preparada. Se conserva el acceso de la RC2.',flush=True)

if __name__=='__main__':
    actualizar(*(Path(p).resolve() for p in sys.argv[1:]))
