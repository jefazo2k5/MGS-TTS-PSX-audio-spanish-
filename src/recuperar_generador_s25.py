#!/usr/bin/env python3
"""Resume the existing S25 v1.1.3 build. Read-only source verification; only writes in build tree.
If Windows reports a missing/invalid DLL image, recover matching x64 DLLs from the existing build tree.
Inspect candidate images and keep a backup before replacing any local DLL.
Never reads/writes the S24 donor or game images except mgsrecomp's normal read-only ISO input.
"""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

import port_s25 as port

COMMIT = 'f8279fa0a6cd63f96a14bbb3ed01b22270a5ba48'
DLL_MISSING = 0xC0000135
INVALID_IMAGE = 0xC000007B
RECOVERABLE = {DLL_MISSING, INVALID_IMAGE}
LABELS = {DLL_MISSING:'STATUS_DLL_NOT_FOUND', 0xC0000005:'STATUS_ACCESS_VIOLATION',
          0xC00000FD:'STATUS_STACK_OVERFLOW', 0xC000007B:'STATUS_INVALID_IMAGE_FORMAT',
          0xC0000139:'STATUS_ENTRYPOINT_NOT_FOUND', 0xC000001D:'STATUS_ILLEGAL_INSTRUCTION'}
HOOKS = ['7F01055C','7F0102D0','7F010838','7F010628','7F00FDE4','7F010688','7F0110D4','7F011218','7F010CBC']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def describe(code):
    n = code & 0xFFFFFFFF
    return f'{code} (0x{n:08X}) {LABELS.get(n, "")}'.rstrip()


def normalize(b):
    return b.replace(b'\r\n', b'\n')


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def verify_sources(repo, build, disc):
    require(git(repo, 'rev-parse', 'HEAD').decode().strip() == COMMIT,
            'El checkout existente no es el commit v1.1.3 del log S25.')
    require((repo/'VERSION').read_text(encoding='utf-8-sig').strip() == '1.1.3', 'VERSION inesperada.')
    for name, want in port.UPSTREAM.items():
        base = git(repo, 'show', 'HEAD:'+name)
        require(port.git_blob(base) == want, 'Git upstream distinto: '+name)
        expected = port.PATCHERS[name](base) if name in port.PATCHERS else base
        require(normalize((repo/name).read_bytes()) == normalize(expected), 'Fuente S25 distinta: '+name)
    for name in port.HEADERS:
        source = (Path(__file__).parent/'source'/name).read_bytes()
        require((repo/'src/runtime'/name).read_bytes() == source, 'Cabecera S25 distinta: '+name)
        if name in port.ASSET_SHA:
            require(hashlib.sha256(source).hexdigest() == port.ASSET_SHA[name], 'Hash de audio distinto: '+name)
    cache = {}
    for line in (build/'CMakeCache.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith(('#','//')) or '=' not in line or ':' not in line.split('=',1)[0]:
            continue
        left,value = line.split('=',1)
        cache[left.split(':',1)[0]] = value
    require(Path(cache['CMAKE_HOME_DIRECTORY']).resolve() == repo, 'CMakeCache apunta a otras fuentes.')
    require(Path(cache['R2_DOL']).resolve() == disc, 'CMakeCache apunta a otro DVD1.')
    for key, value in {'R2_RELEASE':'OFF','R2_GEN_FILES':'96','CMAKE_GENERATOR':'Ninja','CMAKE_BUILD_TYPE':'Release'}.items():
        require(cache.get(key) == value, 'CMakeCache distinto: '+key+'='+str(cache.get(key)))
    require(not cache.get('R2_HOST_RECOMP'), 'CMake usa otro generador externo.')
    require((build/'build.ninja').is_file(), 'Falta build.ninja.')
    require((build/'mgsrecomp.exe').is_file(), 'Falta mgsrecomp.exe, no es el fallo del log recibido.')
    print('FUENTES S25 Y CMAKE: OK (4 modificaciones y 11 cabeceras; sin volver a aplicar el port).', flush=True)


# Minimal PE32+ import reader; do not guess DLL names or copy DLLs from S24.
def pe_imports(path):
    data = path.read_bytes()
    require(data[:2] == b'MZ' and len(data) >= 64, 'PE invalido: '+str(path))
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    require(data[pe:pe+4] == b'PE\0\0', 'Firma PE invalida: '+str(path))
    machine, count, _, _, _, opt_size, characteristics = struct.unpack_from('<HHIIIHH',data,pe+4)
    opt = pe+24
    magic = struct.unpack_from('<H',data,opt)[0]
    require(magic == 0x20B and machine == 0x8664, 'Se esperaba un PE Windows x64: '+str(path))
    require(opt_size >= 128 and count <= 96, 'Cabecera PE incoherente: '+str(path))
    import_rva, import_size = struct.unpack_from('<II',data,opt+120)
    if not import_rva:
        return characteristics, []
    sections = []
    for i in range(count):
        vsize, va, rawsize, rawptr = struct.unpack_from('<IIII',data,opt+opt_size+40*i+8)
        sections.append((va, max(vsize,rawsize), rawptr,rawsize))
    def offset(rva):
        for va, span, rawptr, rawsize in sections:
            delta = rva-va
            if 0 <= delta < span and delta < rawsize and rawptr+delta < len(data):
                return rawptr+delta
        raise ValueError('RVA PE invalido: '+hex(rva))
    names = []
    for i in range(min(import_size//20+1, 1024)):
        desc = struct.unpack_from('<IIIII',data,offset(import_rva+20*i))
        if not any(desc):
            return characteristics,names
        pos = offset(desc[3])
        end = data.find(b'\0',pos,min(len(data),pos+512))
        require(end > pos, 'Nombre de importacion PE invalido')
        name = data[pos:end].decode('ascii')
        require(Path(name).name == name and '/' not in name and '\\' not in name and ':' not in name,
                'Nombre de DLL no valido: '+name)
        names.append(name)
    raise ValueError('Tabla de importacion PE sin terminador')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pe_machine(path):
    """Architecture of the actual PE header, independent of file name."""
    with path.open('rb') as f:
        dos = f.read(64)
        require(len(dos) == 64 and dos[:2] == b'MZ', 'Cabecera MZ invalida')
        pe = struct.unpack_from('<I', dos, 0x3c)[0]
        f.seek(pe)
        hdr = f.read(26)
    require(len(hdr) == 26 and hdr[:4] == b'PE\0\0', 'Cabecera PE invalida')
    machine = struct.unpack_from('<H', hdr, 4)[0]
    flags = struct.unpack_from('<H', hdr, 22)[0]
    magic = struct.unpack_from('<H', hdr, 24)[0]
    return machine, flags, magic


def image_label(path):
    try:
        machine, flags, magic = pe_machine(path)
        arch = {0x8664:'x64', 0x014c:'x86', 0xaa64:'ARM64'}.get(machine,hex(machine))
        return arch + (' DLL' if flags & 0x2000 else ' EXE') + f' PE=0x{magic:04X}'
    except (OSError,ValueError,struct.error) as exc:
        return 'imagen invalida: '+str(exc)


def log_import_candidates(exe, build):
    """Read-only inventory. Windows may resolve KnownDLL/API-set imports differently."""
    print('IMAGEN EJECUTABLE: '+str(exe)+' | '+image_label(exe), flush=True)
    _, imports = pe_imports(exe)
    print('IMPORTACIONES DIRECTAS: '+', '.join(imports), flush=True)
    roots = [build]
    windows = os.environ.get('SystemRoot')
    if windows:
        native = Path(windows)/'Sysnative'
        roots += [native if native.is_dir() else Path(windows)/'System32', Path(windows)]
    roots += [Path(p.strip('"')) for p in os.environ.get('PATH','').split(os.pathsep) if p.strip('"')]
    for name in imports:
        if name.lower().startswith(('api-ms-win-', 'ext-ms-win-')):
            print('  '+name+' | API-set de Windows (no copiar).', flush=True)
            continue
        seen = set()
        found = False
        for root in roots:
            p = root/name
            try:
                if not p.is_file(): continue
                key = str(p.resolve()).casefold()
                if key in seen: continue
                seen.add(key)
                found = True
                print('  '+name+' | '+image_label(p)+' | '+str(p), flush=True)
            except OSError as exc:
                print('  '+name+' | no inspeccionable: '+str(exc), flush=True)
        if not found: print('  '+name+' | no visible en carpeta local, System32 ni PATH.', flush=True)
    print('Inventario de candidatos, no una traza del cargador de Windows.', flush=True)


def candidate_dll(name, build):
    """Select only exact imported name, matching x64, from zlib/zstd build products."""
    roots = [build/'_deps/zlib-build', build/'_deps/zstd-build']
    good = []
    for root in roots:
        for p in sorted(root.rglob('*.dll')):
            if p.name.casefold() != name.casefold() or not p.is_file(): continue
            # Do not follow a link outside the existing build tree.
            require(p.resolve().is_relative_to(root.resolve()), 'DLL fuera del directorio de compilacion: '+str(p))
            try:
                flags,_ = pe_imports(p)
                require(flags & 0x2000, 'No tiene indicador DLL')
            except (OSError, ValueError, struct.error) as exc:
                print('CANDIDATO DESCARTADO: '+str(p)+' | '+image_label(p)+' | '+str(exc), flush=True)
                continue
            print('CANDIDATO X64 DE ESTA BUILD: '+str(p), flush=True)
            good.append(p)
    if not good: return None
    hashes = {sha(p) for p in good}
    require(len(hashes)==1, 'Varias DLL x64 diferentes con el mismo nombre: '+name)
    return good[0]


def restore_built_dlls(exe, build):
    _, imports = pe_imports(exe)
    print('Importaciones reales de mgsrecomp.exe: '+', '.join(imports), flush=True)
    plans = []
    seen = set()
    # Include imports of selected project-built DLLs. Never take DLLs from PATH,
    # S24, system folders or the Internet.
    todo = list(imports)
    while todo:
        name = todo.pop(0)
        if name.casefold() in seen or not name.lower().endswith('.dll'): continue
        seen.add(name.casefold())
        src = candidate_dll(name,build)
        if src is None: continue
        dst = build/name
        require(not dst.is_symlink() and (not dst.exists() or dst.is_file()), 'Destino DLL no es archivo ordinario: '+str(dst))
        want = sha(src)
        if dst.is_file() and sha(dst) == want:
            print('DLL LOCAL YA CORRECTA: '+str(dst)+' | '+want, flush=True)
        else:
            if dst.is_file():
                print('DLL LOCAL A SUSTITUIR (con respaldo): '+str(dst)+' | '+image_label(dst), flush=True)
            plans.append((src,dst,want))
        _,children = pe_imports(src)
        todo.extend(children)
    # All candidates and ambiguities checked before changing any DLL.
    for src,dst,want in plans:
        if dst.is_file():
            backups = build/'s25_loader_backups'
            require(not backups.is_symlink(), 'Directorio de respaldo es un enlace')
            backups.mkdir(exist_ok=True)
            backup = backups/(dst.name+'.'+sha(dst)+'.bak')
            if not backup.exists(): shutil.copy2(dst,backup)
            require(sha(backup)==sha(dst), 'No coincide el respaldo de '+dst.name)
            print('RESPALDO: '+str(backup), flush=True)
        with tempfile.NamedTemporaryFile(dir=build,prefix='s25_dll_',suffix='.tmp',delete=False) as out:
            tmp = Path(out.name)
            try:
                with src.open('rb') as f: shutil.copyfileobj(f,out)
            except Exception:
                out.close(); tmp.unlink(missing_ok=True); raise
        try:
            require(sha(tmp)==want, 'Copia de DLL no coincide: '+dst.name)
            flags,_=pe_imports(tmp)
            require(flags & 0x2000, 'Copia no es DLL x64: '+dst.name)
            os.replace(tmp,dst)
        finally:
            tmp.unlink(missing_ok=True)
        require(sha(dst)==want, 'Hash final de DLL no coincide: '+dst.name)
        print('DLL X64 RESTAURADA: '+str(src)+' -> '+str(dst)+' | '+want, flush=True)
    return len(plans)


def run_generator(exe, args, build):
    cmd = [str(exe), *map(str,args)]
    print('Ejecutando: '+subprocess.list2cmdline(cmd), flush=True)
    # Inherit a mode that suppresses Windows loader/crash dialog boxes in the child.
    kernel = ctypes.windll.kernel32
    old = kernel.SetErrorMode(0x0001 | 0x0002 | 0x8000)
    try:
        proc = subprocess.run(cmd,cwd=build,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=600)
    finally:
        kernel.SetErrorMode(old)
    text = proc.stdout.decode('utf-8',errors='replace')
    print(text, end='' if text.endswith('\n') else '\n', flush=True)
    print('CODIGO_GENERADOR='+describe(proc.returncode), flush=True)
    return proc.returncode, text


def recover(repo, build, disc, startup_only=False):
    verify_sources(repo,build,disc)
    exe = build/'mgsrecomp.exe'
    print('PRUEBA DE ARRANQUE (sin argumentos debe devolver 2 y usage).', flush=True)
    code,text = run_generator(exe,[],build)
    if (code & 0xFFFFFFFF) in RECOVERABLE:
        print('FALLO DEL CARGADOR: '+describe(code)+'. Comprobando arquitectura e importaciones.', flush=True)
        log_import_candidates(exe,build)
        count=restore_built_dlls(exe,build)
        require(count>0, 'No hay DLL x64 de esta compilacion que restaurar; revisar inventario. No se toca Windows ni S24.')
        code,text = run_generator(exe,[],build)
        if (code & 0xFFFFFFFF) in RECOVERABLE:
            log_import_candidates(exe,build)
    require(code == 2 and 'usage: mgsrecomp' in text.lower(),
            'El generador no supera su prueba de arranque: '+describe(code)+'. No se reanuda Ninja.')
    print('ARRANQUE DEL GENERADOR: OK.', flush=True)
    if startup_only: return
    out = build/'gen/GGSPA4'
    out.mkdir(parents=True,exist_ok=True)
    print('PRUEBA DE GENERACION PAL CON EL DVD1 ORIGINAL.', flush=True)
    code,_ = run_generator(exe,[disc,repo/'config/GGSPA4',out,'--files','96','--region','GGSPA4','--hooks',repo/'config/GGSEA4/hooks.txt'],build)
    require(code==0,'Fallo real al generar GGSPA4: '+describe(code)+'. No se reanuda Ninja.')
    for name in ['table.cpp','funcs.h','functions.txt']+[f'code_{i:03}.cpp' for i in range(96)]:
        p = out/name
        require(p.is_file() and p.stat().st_size>0,'Salida incompleta del generador: '+str(p))
    text = (out/'functions.txt').read_text(encoding='utf-8',errors='replace').upper()
    for a in HOOKS:
        require(a in text,'Hook PAL ausente en la tabla generada: '+a)
    print('GENERACION GGSPA4: OK, 96 ficheros C++ y los 9 enganches PAL. Ya se puede reanudar la compilacion.',flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    for name in ('repo','build','disc'):
        parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--startup-only',action='store_true')
    args=parser.parse_args()
    try:
        require(os.name=='nt','La recuperacion del generador se ejecuta en Windows.')
        recover(*(getattr(args,n).resolve(strict=True) for n in ('repo','build','disc')),startup_only=args.startup_only)
    except (OSError,ValueError,KeyError,struct.error,subprocess.SubprocessError) as e:
        print('ERROR RECUPERACION S25: '+str(e),file=sys.stderr,flush=True)
        sys.exit(2)
