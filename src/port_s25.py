#!/usr/bin/env python3
"""MGS S25: apply guarded, PAL-only integrations to clean Twin Snakes Recomp v1.1.3.

Only source overlays; never changes the donor S24 installation, ISO or OGG files.
Requires Python 3.10+ and a clean clone of v1.1.3. No downloads performed here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

VERSION = 'v1.1.3'
# Git blob hashes checked against the tag via the GitHub connector, 14 Dec 2026.
UPSTREAM = {
    'CMakeLists.txt': '42dcf4b43aa7ead6bd30d0471d43e1ee17b7748b',
    'src/runtime/cpu.cpp': '158d07aecf49f465c1ee13c5055f498c3f6ef4a0',
    'src/runtime/hw/ax_dsp.cpp': 'af6de20e539062c96a29c8238d907c38f6ef5d77',
    'src/runtime/file_mods.cpp': 'a2b5aeea2b9c05fd6c70dd607b4c978ecf90caa0',
    'src/runtime/settings.cpp': '863238cf230550b0bab64c731f9abebb9ec8abed',
    'src/runtime/region.cpp': '7d7456a528d2318b41c3acab60063b1b6118f7d5',
    'src/runtime/main.cpp': '3a408f5516ce90ec5b94abb4b870e4f43d5d0323',
    'config/GGSPA4/layout.txt': 'd7ab2776f130ee68baede7264a69323903dee3b5',
    'config/GGSPA4/symbols.txt': 'd188f47d9a0eb6de8ddfae810bb0c0210125d567',
    'config/GGSEA4/hooks.txt': '1fd0b6be3cdaf6ebc708affb4cfb955ea877e8d2',
}
ASSET_SHA = {
    'psx_codec_es.h': '75525766536c3c4b20083879a8055c652202666a0971b77d4fe0d4cbd8360e87',
    'demo_direct.h': 'cb74ae96d927a7d37dc5d8ff8f8e6144fd19715ec6669e2e1ce80b0853914ec5',
}
HEADERS = [
    'psx_codec_es.h','demo_direct.h','narrative_live.h','radio_probe.h',
    'radio_index.generated.h','gc_state_live.h','gc_state_snapshot.h',
    'cuervos_resource.h','cuervos_resource.generated.h','rutas.h','sonda.h',
]
S22_SELECTOR = '''// MGS S25: disc1/ and disc2/ have priority over common file mods.
// This restores the verified S22 DARPA stage overrides on each PAL disc.
std::map<std::string, fs::path> filesForDiscS25(const ModFolder& m, int number) {
    std::map<std::string, fs::path> out;
    const std::string active = (number & 1) ? "disc2/" : "disc1/";
    for (const auto& [rel, file] : m.files) {
        if (rel.starts_with("disc1/") || rel.starts_with("disc2/")) continue;
        out.emplace(rel, file);
    }
    for (const auto& [rel, file] : m.files) {
        if (rel.starts_with(active) && rel.size() > active.size())
            out[rel.substr(active.size())] = file;
    }
    return out;
}

'''


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    data = data.replace(b'\r\n', b'\n')
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def once(data, before, after):
    """Require exactly one anchor, leave all other bytes unchanged, including CRLF."""
    crlf = b'\r\n' in data
    if crlf:
        before, after = before.replace('\n','\r\n'), after.replace('\n','\r\n')
    old, new = before.encode('utf-8'), after.encode('utf-8')
    if data.count(old) != 1:
        raise ValueError(f'Anclaje v1.1.3 ausente o repetido ({data.count(old)}): {before[:110]!r}')
    return data.replace(old,new)


def cmake_patch(data):
    rules = [
        ('set(R2_REGIONS_OTHER GGSPA4 GGSJA4)',
         'set(R2_REGIONS_OTHER GGSJA4)  # S25 PAL-only: GGSPA4 is the primary region'),
        ('file(GLOB R2_CONFIG "${CMAKE_SOURCE_DIR}/config/GGSEA4/*.txt")',
         'file(GLOB R2_CONFIG "${CMAKE_SOURCE_DIR}/config/GGSPA4/*.txt")'),
        ('set(R2_REGIONS GGSEA4)',
         'set(R2_REGIONS GGSPA4)  # S25: compile from the user\'s PAL disc, not a USA disc'),
        ('if(_id STREQUAL "GGSEA4")\n        set(_dol "${R2_DOL}")',
         'if(_id STREQUAL "GGSPA4")\n        set(_dol "${R2_DOL}")'),
    ]
    for a,b in rules:
        data = once(data,a,b)
    if b'--hooks "${CMAKE_SOURCE_DIR}/config/GGSEA4/hooks.txt"' not in data:
        raise ValueError('Falta lista de hooks por NOMBRE para el recompiler PAL')
    return data


def cpu_patch(data):
    if b'// S25: native PAL PSX CODEC' in data: raise ValueError('CPU ya parcheada S25')
    data = once(data, '#include "hw/gx_fifo.h"', '''#include "hw/gx_fifo.h"
// S25: native PAL PSX CODEC, DEMO direct, narrative observation.
#include "psx_codec_es.h"
#include "demo_direct.h"
#include "sonda.h"
#include "narrative_live.h"''')
    # In 1.1.3 the region table is selected *after* traceFlagsApply() at start.
    # Hook after the disc's region has been selected, not before.
    data = once(data, 'void debugRegionChosen() {', '''void debugRegionChosen() {
    // S25: register PAL hooks AFTER selectRegion(GGSPA4).
    for (u32 i = 0; i < g_funcCount; ++i) {
        const u32 a = g_funcTable[i].addr;
        if (psxes::isHook(a) || demodirect::isHook(a)) g_fnFlags[i] |= kFnTraced;
    }
    if (narrative_live::enabled()) {
        unsigned mask = 0;
        for (u32 i = 0; i < g_funcCount; ++i) {
            const u32 a = g_funcTable[i].addr;
            if (narrative_live::isHook(a)) {
                g_fnFlags[i] |= kFnTraced;
                mask |= narrative_live::maskBit(a);
            }
        }
        logf("narrative", "S25_RADIO_HOOK_TABLE mask=%u expected=63 authorized=0", mask);
    }''')
    data = once(data, 'void traceEnter(Ctx& c, u32 addr) {', '''void traceEnter(Ctx& c, u32 addr) {
    // All callbacks check their own hook address. Native PAL program owns the schedule.
    narrative_live::observe(c, addr);
    psxmap::observe(c, addr);
    psxes::trace(c, addr);
    demodirect::trace(c, addr);''')
    return data


def ax_patch(data):
    if b'#include "../demo_direct.h"' in data: raise ValueError('AX ya parcheado S25')
    rules = [
        ('#include "../runtime.h"', '''#include "../runtime.h"
#include "../demo_direct.h"
#include "../psx_codec_es.h"
#include "../gc_state_live.h"'''),
        ('        last = smp[kSub - 1];', '''        last = smp[kSub - 1];
        if (demodirect::muteVoice(pbAddr, ms)) std::fill_n(smp, kSub, 0);'''),
        ('void runList(u32 addr) {', '''void runList(u32 addr) {
    demodirect::frameBegin();
    psxes::frameBegin();'''),
        ('                DiscreteBlock& blk = s_blocks[s_blockNext];', '''                demodirect::mix(s_main[L], s_main[R], kN);
                psxes::mix(s_main[L], s_main[R], kN);
                DiscreteBlock& blk = s_blocks[s_blockNext];'''),
        ('void axLoadState(state::Reader& r) {', '''void axLoadState(state::Reader& r) {
    demodirect::reset();
    psxes::reset();
    gcstate_live22::invalidate();'''),
    ]
    for a,b in rules:
        data=once(data,a,b)
    return data


def mod_patch(data):
    if b'filesForDiscS25' in data: raise ValueError('File mods ya parcheado S25')
    data=once(data,'std::vector<std::string> offList() {',S22_SELECTOR+'std::vector<std::string> offList() {')
    data=once(data,
        '        for (const auto& [rel, file] : m.files) {\n            const auto it = entries.find(rel);',
        '        const auto discFiles = filesForDiscS25(m, number);\n        for (const auto& [rel, file] : discFiles) {\n            const auto it = entries.find(rel);')
    return data

PATCHERS = {
    'CMakeLists.txt': cmake_patch,
    'src/runtime/cpu.cpp': cpu_patch,
    'src/runtime/hw/ax_dsp.cpp': ax_patch,
    'src/runtime/file_mods.cpp': mod_patch,
}


def prepare(repo, package, check_hashes=True):
    if not (repo/'VERSION').is_file() or (repo/'VERSION').read_text(encoding='utf-8-sig').strip()!='1.1.3':
        raise ValueError('Fuentes incorrectas: exige el tag v1.1.3 limpio')
    if (repo/'src/runtime/psx_codec_es.h').exists():
        raise ValueError('Fuente ya modificada; exige checkout v1.1.3 limpio')
    origin = {}
    for name,want in UPSTREAM.items():
        p=repo/name
        if not p.is_file():raise ValueError('Falta fuente upstream: '+name)
        content=p.read_bytes()
        if check_hashes and git_blob(content)!=want:
            raise ValueError('Fuente distinta de la v1.1.3 verificada: '+name)
        origin[name]=content
    if b'if (palTiming()) return 50;' not in origin['src/runtime/settings.cpp']:
        raise ValueError('Falta la correccion PAL 50 Hz upstream')
    if b'if (settings::palTiming()) {' not in origin['src/runtime/main.cpp']:
        raise ValueError('El runtime no activa los 50 Hz del disco GGSPA4')
    if b'rel shared/mgso_pal.rel 7F008000 8054A180' not in origin['config/GGSPA4/layout.txt']:
        raise ValueError('Layout PAL esperado no encontrado')
    symbols=origin['config/GGSPA4/symbols.txt']
    for text in (b'8003167C AXInit',b'7F116840 MakeProjection'):
        if text not in symbols:raise ValueError('Simbolo PAL ausente: '+text.decode())
    headers={}
    for name in HEADERS:
        f=package/'source'/name
        if not f.is_file():raise ValueError('Falta cabecera original S24: '+name)
        b=f.read_bytes()
        if name in ASSET_SHA and sha256(b)!=ASSET_SHA[name]:
            raise ValueError('Cabecera S24 alterada: '+name)
        headers['src/runtime/'+name]=b
    edits={name:fn(origin[name]) for name,fn in PATCHERS.items()}
    return {**edits,**headers}


def selftest():
    samples={
        'CMakeLists.txt': '''set(R2_REGIONS_OTHER GGSPA4 GGSJA4)
file(GLOB R2_CONFIG "${CMAKE_SOURCE_DIR}/config/GGSEA4/*.txt")
set(R2_REGIONS GGSEA4)
if(_id STREQUAL "GGSEA4")
        set(_dol "${R2_DOL}")
COMMAND --hooks "${CMAKE_SOURCE_DIR}/config/GGSEA4/hooks.txt"
''',
        'src/runtime/cpu.cpp': '''#include "hw/gx_fifo.h"
#include <string>
namespace rt {
void debugRegionChosen() {
}
void traceEnter(Ctx& c, u32 addr) {
}
''',
        'src/runtime/hw/ax_dsp.cpp': '''#include "../runtime.h"
        last = smp[kSub - 1];
void runList(u32 addr) {
                DiscreteBlock& blk = s_blocks[s_blockNext];
void axLoadState(state::Reader& r) {
''',
        'src/runtime/file_mods.cpp': '''std::vector<std::string> offList() {
        for (const auto& [rel, file] : m.files) {
            const auto it = entries.find(rel);
''',
    }
    assert len(samples)==len(PATCHERS)
    for name,s in samples.items():
        out=PATCHERS[name](s.encode());assert out!=s.encode()
        assert len(out)>len(s)
        try:PATCHERS[name](out)
        except ValueError:pass
        else:raise AssertionError('La doble aplicacion NO se rechazo: '+name)
        crlf=PATCHERS[name](s.replace('\n','\r\n').encode())
        assert b'\r\n' in crlf and crlf.replace(b'\r\n',b'\n')==out
        try:PATCHERS[name](b'anchors missing')
        except ValueError:pass
        else:raise AssertionError('Anclaje ausente NO rechazado: '+name)
    assert git_blob(b'hello\n')=='ce013625030ba8dba906f756967f9e9ca394464a'
    print('SELFTEST S25: 4 fuentes; anclajes unicos; CRLF; segunda aplicacion rechazada; SHA Git OK')


def main():
    parser=argparse.ArgumentParser(description='Port S24 source hooks to official v1.1.3 PAL-only (no user data).')
    parser.add_argument('--repo',type=Path)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--selftest',action='store_true')
    args=parser.parse_args()
    if args.selftest:
        selftest();return
    if not args.repo:parser.error('Indica --repo con el checkout limpio de v1.1.3')
    repo=args.repo.resolve(strict=True)
    changes=prepare(repo,Path(__file__).resolve().parent)
    print('ANCLAS V1.1.3: OK | PAL 50 Hz upstream: OK | 11 cabeceras S24 verificadas')
    print('Fuente modificables:',', '.join(PATCHERS))
    if args.check_only:
        print('PRECHECK S25 COMPLETO: ninguna fuente modificada')
        return
    for name,content in changes.items():
        p=repo/name
        if name not in PATCHERS and p.exists():raise ValueError('No se pisa cabecera existente: '+name)
    report={'upstream':'v1.1.3','mode':'PAL-GGSPA4-only','status':'SOURCE_PATCHED_NOT_COMPILED',
            'PAL_fps':'upstream-50hz',
            'S24_headers':len(HEADERS),'source_overlays':len(PATCHERS),
            'files':{name:sha256(content) for name,content in changes.items()}}
    for name,content in changes.items():
        dst=repo/name;dst.write_bytes(content)
    (repo/'S25_PORT_SOURCE_OK.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('S25: 4 fuentes modificadas, 11 cabeceras S24 integradas. LISTO PARA COMPILAR (sin datos ni EXE)')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,AssertionError) as e:
        print('ERROR S25:',e,file=sys.stderr)
        raise SystemExit(2)
