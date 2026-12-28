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
    'src/runtime/savestate.cpp': '57fa2263792b832e1b88a14ceba5a83902f2a894',
    'src/runtime/input.cpp':'7d1279b8fd49081a885485a98ec9a2413c29822a',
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
    'psx_codec_es.h': '17fca2231f046134366746491a29c85f18cfc92f9a5d5b898ecebdbf4f1d5b03',
    'demo_direct.h': 'b51ecf80f5202e726d6c6f855d12dfe95fbe4f108ca9e52bd9560e8e92598ae6',
}
HEADERS = [
    'alerta_psx.generated.h','fisica_psx.generated.h',
    'control_psx.h','mando_psx.h','rodar_psx.h',
    'historia_psx.h','peliculas_psx.generated.h',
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
    anchor='--hooks "${CMAKE_SOURCE_DIR}/config/GGSEA4/hooks.txt"'
    data=once(data,anchor,anchor+'\n        COMMAND "${MGS_PYTHON}" -B "${MGS_REGLAS}" "${_dir}"'
                      +'\n        BYPRODUCTS "${_dir}/caida_psx.generated.h" "${_dir}/danos_psx.generated.h"')
    deps='DEPENDS ${_r2_recomp_dep} "${_dol}" ${_deps}'
    data=once(data,deps,deps+' "${MGS_REGLAS}"')
    return data


def cpu_patch(data):
    if b'// S25: native PAL PSX CODEC' in data: raise ValueError('CPU ya parcheada S25')
    data = once(data, '#include "hw/gx_fifo.h"', '''#include "hw/gx_fifo.h"
// S25: native PAL PSX CODEC, DEMO direct, narrative observation.
#include "psx_codec_es.h"
#include "demo_direct.h"
#include "sonda.h"
#include "narrative_live.h"
#include "historia_psx.h"
#include "alerta_psx.generated.h"
#include "fisica_psx.generated.h"
#include "rodar_psx.h"''')
    # In 1.1.3 the region table is selected *after* traceFlagsApply() at start.
    # Hook after the disc's region has been selected, not before.
    data = once(data, 'void debugRegionChosen() {', '''void debugRegionChosen() {
    // S25: register PAL hooks AFTER selectRegion(GGSPA4).
    for (u32 i = 0; i < g_funcCount; ++i) {
        const u32 a = g_funcTable[i].addr;
        if ((a==rodarpsx::consulta || a==rodarpsx::permisoBorde) && rodarpsx::activo()) g_fnFlags[i] |= kFnTraced;
        if (a==alertapsx::entrada || a==fisicapsx::entrada || a==historiapsx::entrada || psxes::isHook(a) || demodirect::isHook(a)) g_fnFlags[i] |= kFnTraced;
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
    data = once(data,'    if (f & kFnChanged) return codepatch::runChanged(c, addr, index);',
        '''    if (f & kFnChanged) return codepatch::runChanged(c, addr, index);
    if ((addr==rodarpsx::consulta || addr==rodarpsx::permisoBorde) &&
        (f & kFnTraced) && index<g_funcCount && g_funcTable[index].addr==addr &&
        (rodarpsx::alternativa(c,addr) || rodarpsx::borde(c,addr))) return true;''')
    data = once(data, 'void traceEnter(Ctx& c, u32 addr) {', '''void traceEnter(Ctx& c, u32 addr) {
    // All callbacks check their own hook address. Native PAL program owns the schedule.
    alertapsx::ajustar(c, addr);
    fisicapsx::ajustar(c, addr);
    historiapsx::cine(c, addr);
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

def input_patch(data):
    data = once(data, 'u32 padMask(int action) {', '''constexpr const char* kPadPsx[settings::kPadActionCount] = {
    "x", "b", "a", "rightstick", "y", "none", "start", "back"};
inline bool perfilPSX();
u32 padMask(int action) {''')
    data = once(data, 'std::string(kPadDefaults[i])', 'std::string(perfilPSX() ? kPadPsx[i] : kPadDefaults[i])')
    data = once(data,'if (held(settings::PadFirst)) b |= PAD_TRIGGER_Z;','if ((!perfilPSX() || play) && held(settings::PadFirst)) b |= PAD_TRIGGER_Z;')
    data = once(data,'b &= ~auroraBitsOf(used & s_phys);','''if (perfilPSX() && play) used |= kPhysLb | kPhysRb;
    b &= ~auroraBitsOf(used & s_phys);''')
    data = once(data,'void lowerWeapon(PADStatus& p, bool muted) {','''#include "control_psx.h"
#include "mando_psx.h"
void lowerWeapon(PADStatus& p, bool muted) {''')
    data = once(data,'    if (s_pads) lowerWeapon(st[0], muted);','''    const bool accionRealPsx=(st[0].button & PAD_BUTTON_Y)!=0;
    if (s_pads) lowerWeapon(st[0], muted);
    const bool modoPsx=perfilPSX() && settings::get().buttonLayout==0;
    const bool jugandoPsx=modoPsx && s_pads && !muted && st[0].err==PAD_ERR_NONE &&
        gameInPlay() && gfx::frameHadWorld() && !codecOpen() && !gamePaused() &&
        !gfx::menuOpen() && !cinematicSkip() && s_pulse.frame<0;
    const bool filtrarVistaPsx=jugandoPsx && !disparoPalPSX();
    controlPsx(st[0], filtrarVistaPsx);
    // lowerWeapon starts a ten-poll action sequence by supplying Y.
    // If the weapon press was rejected in first person, there is nothing
    // to lower. Drop only the artificial Y, never a real action press.
    if(filtrarVistaPsx && s_lowerFrame==1 && !(st[0].button & PAD_BUTTON_A)) {
        s_lowerFrame=-1;
        if(!accionRealPsx) st[0].button=u16(st[0].button & ~PAD_BUTTON_Y);
    }
    const bool padPsx=jugandoPsx && s_physValid && !s_kbmActive;
    u32 ligadosPsx=0;
    if(padPsx) for(int j=0;j<settings::kPadActionCount;++j) ligadosPsx|=padMask(j);
    mandoPSX(st[0],jugandoPsx,s_phys,padPsx,ligadosPsx);''')
    data = once(data,'if (settings::get().triggerQuick && st[0].err == PAD_ERR_NONE && gameInPlay() && !codecOpen()', 'if (!padPsx && settings::get().triggerQuick && st[0].err == PAD_ERR_NONE && gameInPlay() && !codecOpen()')
    return data

PATCHERS = {
    'src/runtime/input.cpp': input_patch,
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
    return generar_fuentes(origin,package)

def generar_fuentes(origin,package):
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
        if name=='psx_codec_es.h' and (f.parent/'final_voz.generated.h').is_file():
            anterior=b'{0x003815u, 2u, 53536u, L"00128.wav"},'
            fila=(f.parent/'final_voz.generated.h').read_bytes().strip()
            if fila!=b'{0x003815u, 2u, 56826u, L"00128_fin.wav"},' or b.count(anterior)!=1:
                raise ValueError('Duración de voz del epílogo incorrecta')
            b=b.replace(anterior,fila)
        if name=='psx_codec_es.h':
            from vr_hangar import cabecera,pausas
            b=pausas(cabecera(b,package),package)
            from ascensor_cabecera import aplicar as ascensor
            b=ascensor(b,package)
            from campbell_cabecera import aplicar as campbell
            b=campbell(b,package)
            from otacon_cabecera import aplicar as otacon
            b=otacon(b,package)
            from mei_cabecera import aplicar as mei
            b=mei(b,package)
            from nastasha_cabecera import aplicar as nastasha
            b=nastasha(b,package)
            from miller_cabecera import aplicar as miller
            b=miller(b,package)
            from miller_extra_cabecera import aplicar as miller_extra
            b=miller_extra(b,package)
            # Muestras de salida del mezclador AX, independientes de la tasa del WAV.
            antes=b'"STOP id=%08X handle=%08X reason=%s native=%08X",playback.current->id,playback.handle,why,native);'
            despues=(b'"STOP id=%08X handle=%08X reason=%s native=%08X frames=%llu total=%llu",'
                     b'playback.current->id,playback.handle,why,native,static_cast<unsigned long long>(playback.cursor),'
                     b'static_cast<unsigned long long>(playback.output));')
            if b.count(antes)!=1:raise ValueError('Mezclador de radio desconocido')
            b=b.replace(antes,despues)
            # Cancelar la reserva de VOX fallida al entrar un archivo de otro tipo.
            anterior=b' if(addr==stream_create){\n  if(c.lr!=0x7F0105ACu)return;\n  auto p=lookup(c);\n  if(p&&p->id==c.r[6])p->creating=true;\n  else if(p)*p=Pending{};\n  return;\n }'
            nuevo=b' if(addr==stream_create){\n  // A failed VOX reservation gets no registered callback. Discard that\n  // request before this context can register a different file on another channel.\n  auto p=lookup(c);\n  if(p&&c.lr==0x7F0105ACu&&p->id==c.r[6])p->creating=true;\n  else if(p)*p=Pending{};\n  return;\n }'
            if b.count(anterior)!=1:raise ValueError('Reserva VOX distinta de la verificada')
            b=b.replace(anterior,nuevo)
            # F1 solo cambia la preferencia del siguiente arranque. Usar el montaje actual.
            activo=b'm.name=="SpanishCodec_ES" && m.on'
            if b.count(activo)!=1:raise ValueError('Selector de mod VOX no reconocido')
            b=b.replace(activo,b'm.name=="SpanishCodec_ES" && m.replacing>0')
        headers['src/runtime/'+name]=b
    edits={name:fn(origin[name]) for name,fn in PATCHERS.items()}
    from vr_texto import preparar_main
    nuevo_main=preparar_main(origin['src/runtime/main.cpp'],package/'source/discovery.generated')
    if nuevo_main!=origin['src/runtime/main.cpp']:edits['src/runtime/main.cpp']=nuevo_main
    from montaje import aplicar as preparar_montaje
    preparar_montaje(edits,origin,once)
    return {**edits,**headers}


def selftest():
    samples={
        'src/runtime/input.cpp': """u32 padMask(int action) {
std::string(kPadDefaults[i])
if (held(settings::PadFirst)) b |= PAD_TRIGGER_Z;
b &= ~auroraBitsOf(used & s_phys);
void lowerWeapon(PADStatus& p, bool muted) {
    if (s_pads) lowerWeapon(st[0], muted);
if (settings::get().triggerQuick && st[0].err == PAD_ERR_NONE && gameInPlay() && !codecOpen()
""",
        'CMakeLists.txt': '''set(R2_REGIONS_OTHER GGSPA4 GGSJA4)
file(GLOB R2_CONFIG "${CMAKE_SOURCE_DIR}/config/GGSEA4/*.txt")
set(R2_REGIONS GGSEA4)
if(_id STREQUAL "GGSEA4")
        set(_dol "${R2_DOL}")
COMMAND --hooks "${CMAKE_SOURCE_DIR}/config/GGSEA4/hooks.txt"
DEPENDS ${_r2_recomp_dep} "${_dol}" ${_deps}
''',
        'src/runtime/cpu.cpp': '''#include "hw/gx_fifo.h"
#include <string>
namespace rt {
bool fnEntry(Ctx& c, u32 addr, u32 index) {
    if (f & kFnChanged) return codepatch::runChanged(c, addr, index);
    return false;
}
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
        if name=='CMakeLists.txt':
            assert out.count(b'COMMAND "${MGS_PYTHON}" -B "${MGS_REGLAS}" "${_dir}"')==1
            assert out.count(b'"${MGS_REGLAS}"')==2 and b'BYPRODUCTS' in out
            assert out.index(b'--hooks') < out.index(b'COMMAND "${MGS_PYTHON}"') < out.index(b'DEPENDS')
        if name=='src/runtime/cpu.cpp':
            assert out.count(b'#include "alerta_psx.generated.h"')==1
            assert out.count(b'fisicapsx::ajustar(c, addr);')==1 and b'a==fisicapsx::entrada ||' in out
            assert out.count(b'a==alertapsx::entrada ||')==1
            assert out.count(b'alertapsx::ajustar(c, addr);')==1
        try:PATCHERS[name](out)
        except ValueError:pass
        else:raise AssertionError('La doble aplicacion NO se rechazo: '+name)
        crlf=PATCHERS[name](s.replace('\n','\r\n').encode())
        assert b'\r\n' in crlf and crlf.replace(b'\r\n',b'\n')==out
        try:PATCHERS[name](b'anchors missing')
        except ValueError:pass
        else:raise AssertionError('Anclaje ausente NO rechazado: '+name)
    assert git_blob(b'hello\n')=='ce013625030ba8dba906f756967f9e9ca394464a'
    print('SELFTEST S25: 5 fuentes; anclajes unicos; CRLF; segunda aplicacion rechazada; SHA Git OK')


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
    print('Motor v1.1.3 y PAL 50 Hz verificados')
    print('Fuentes preparadas · '+', '.join(n for n in changes if n in UPSTREAM))
    if args.check_only:
        print('PRECHECK S25 COMPLETO: ninguna fuente modificada')
        return
    for name,content in changes.items():
        p=repo/name
        if name not in PATCHERS and name not in ('src/runtime/main.cpp','src/runtime/savestate.cpp') and p.exists():raise ValueError('No se pisa cabecera existente: '+name)
    report={'upstream':'v1.1.3','mode':'PAL-GGSPA4-only','status':'SOURCE_PATCHED_NOT_COMPILED',
            'PAL_fps':'upstream-50hz',
            'S24_headers':len(HEADERS),'source_overlays':sum(n in UPSTREAM for n in changes),
            'files':{name:sha256(content) for name,content in changes.items()}}
    for name,content in changes.items():
        dst=repo/name;dst.write_bytes(content)
    (repo/'S25_PORT_SOURCE_OK.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Fuentes preparadas para compilar la versión de historia PSX')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,AssertionError) as e:
        print('ERROR S25:',e,file=sys.stderr)
        raise SystemExit(2)
