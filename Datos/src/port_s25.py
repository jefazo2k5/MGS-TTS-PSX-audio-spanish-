#!/usr/bin/env python3
"""MGS S25: apply guarded, PAL-only integrations to clean Twin Snakes Recomp v1.2.0.

Only source overlays; never changes the donor S24 installation, ISO or OGG files.
Requires Python 3.10+ and a clean clone of v1.2.0. No downloads performed here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

VERSION = 'v1.2.0'
COMMIT = '678b5e8f3d6802413824b8d64e9f2c38cbfc98d8'
# Git blobs from the pinned v1.2.0 tree, including the boot split and AX consumer.
UPSTREAM = {
    'src/runtime/savestate.cpp': '61cf00ec17e9249ca00c38c43ac5a9504f9e63b0',
    'src/runtime/input.cpp': '1e7d7dba0876b6f9b3d2dee4fe009204dc00f77b',
    'CMakeLists.txt': '7e7bdd1f60c69884da44cbc35d10a70fd1438e73',
    'src/runtime/cpu.cpp': '5cad3a49100a2294efd74b3d507e88ac8d4d4274',
    'src/runtime/hw/ax_dsp.cpp': 'af6de20e539062c96a29c8238d907c38f6ef5d77',
    'src/runtime/file_mods.cpp': 'a2b5aeea2b9c05fd6c70dd607b4c978ecf90caa0',
    'src/runtime/settings.cpp': '3c97e44be47cd656dae3223d0e4d93030ab97a25',
    'src/runtime/region.cpp': '7d7456a528d2318b41c3acab60063b1b6118f7d5',
    'src/runtime/main.cpp': '5f29f1bb32b78e4035bf553a85d2fc5ed0a5dcc3',
    'config/GGSPA4/layout.txt': 'd7ab2776f130ee68baede7264a69323903dee3b5',
    'config/GGSPA4/symbols.txt': 'f4e5bd8440032e9102e9dcc2d9c85dfaf7b27f5c',
    'config/GGSEA4/hooks.txt': '020a79c6c2fb6438ceb4fffe58fa4eca1eea1791',
    'src/runtime/boot.cpp': '0ff1bf1f738a56c0c101ab404cdaca8a00073280',
    'src/runtime/boot.h': 'bdba7e37cddd71b712c7867ccaf58f31562b51f0',
    'src/runtime/audio.cpp': '3a83b9263d794ca6976ce2ad24363e4e9344cde5',
    'src/runtime/runtime.h': 'caa063823eaf08aa82d92981e948fdf9bc801ce3',
    'src/runtime/ctx.h': '1c6722c95bfbd1b13bff460e77501d0bbe57538a',
    'src/runtime/gen.h': '10a0e5ab599e155b9da0263b8fb6de37ca59e3f8',
    'src/runtime/settings.h': '07ff0870372e6e1805e5231cc4c911eab6083ae9',
    'src/runtime/file_mods.h': '66a53666ccbcb2d58d3b08b8a7e321ceec54bff2',
    'src/runtime/table.h': 'cbdf3d9afe3a292e17de78f1c4ed36288be912f2',
    'src/runtime/update.cpp': '90eff1704ff9a557167fab7a89477930a006083b',
    'src/recompiler/emit.cpp': 'b0c969a5a56ef54bedebc6e4f48dc995b4091d8e',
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
        raise ValueError(f'Anclaje v1.2.0 ausente o repetido ({data.count(old)}): {before[:110]!r}')
    return data.replace(old,new)


def cmake_patch(data):
    rules = [
        ('set(R2_REGIONS_OTHER GGSPA4 GGSJA4)',
         'set(R2_REGIONS_OTHER "")  # GGSPA4 only'),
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
    data=once(data,deps,deps+' "${MGS_REGLAS}" "${CMAKE_SOURCE_DIR}/config/GGSEA4/hooks.txt"')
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
    # In 1.2.0 the region table is selected *after* traceFlagsApply() at start.
    # Hook after the disc's region has been selected, not before.
    data = once(data, 'void debugRegionChosen() {', '''void debugRegionChosen() {
    // Register the observers only after the actual PAL table is selected.
    if (!regionChosen() || std::strcmp(regionId(), "GGSPA4") != 0)
        fatal("Rebuild PAL 13 requires GGSPA4");
    for (u32 i = 0; i < g_funcCount; ++i) {
        const u32 a = g_funcTable[i].addr;
        if ((a==rodarpsx::consulta || a==rodarpsx::permisoBorde) && rodarpsx::activo()) g_fnFlags[i] |= kFnTraced;
        if (a==alertapsx::entrada || a==fisicapsx::entrada || a==historiapsx::entrada || psxes::isHook(a) || demodirect::isHook(a)) g_fnFlags[i] |= kFnTraced;
    }
    const bool traceRadio = narrative_live::enabled();
    unsigned codecHooks = 0, demoHooks = 0, radioMask = 0;
    for (u32 i = 0; i < g_funcCount; ++i) {
        const u32 a = g_funcTable[i].addr;
        if (psxes::isHook(a) && (g_fnFlags[i] & kFnTraced)) ++codecHooks;
        if (demodirect::isHook(a) && (g_fnFlags[i] & kFnTraced)) ++demoHooks;
        if (narrative_live::isHook(a)) {
            if (traceRadio) g_fnFlags[i] |= kFnTraced;
            radioMask |= narrative_live::maskBit(a);
        }
    }
    if (traceRadio) logf("narrative", "S25_RADIO_HOOK_TABLE mask=%u expected=63 authorized=0", radioMask);
    logf("psxes", "REBUILD_PAL_13 v1.2.0 VOX=%u DEMO=%u RADIO=%u", codecHooks, demoHooks, radioMask);
    if (codecHooks != (psxes::isHook(0x7F0FB8E0u) ? 7u : 6u) || demoHooks != 4 || radioMask != 63)
        fatal("Rebuild PAL 13: missing GGSPA4 audio or radio hooks");''')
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
inline bool botonesPsx() {
    // R3 is reserved by the alternate camera. Restore the native action on Y.
    return perfilPSX() && !(settings::get().fpsMode && settings::get().fpsShooter);
}
u32 padMask(int action) {''')
    data = once(data, 'if (!init || binds != seen) {', """static bool wasPsx = false;
    const bool psx = botonesPsx();
    if (!init || binds != seen || wasPsx != psx) {
        wasPsx = psx;""")
    data = once(data, 'std::string(kPadDefaults[i])', 'std::string(psx ? kPadPsx[i] : kPadDefaults[i])')
    data = once(data,'if (held(settings::PadFirst)) b |= PAD_TRIGGER_Z;','if ((!botonesPsx() || play) && held(settings::PadFirst)) b |= PAD_TRIGGER_Z;')
    data = once(data,'b &= ~auroraBitsOf(used & phys);','''if (botonesPsx() && play) used |= kPhysLb | kPhysRb;
    b &= ~auroraBitsOf(used & phys);''')
    data = once(data,'void lowerWeapon(PADStatus& p, bool muted) {','''#include "control_psx.h"
#include "mando_psx.h"
void lowerWeapon(PADStatus& p, bool muted) {''')
    data = once(data,'    if (s_pads) lowerWeapon(st[0], muted);','''    const bool accionRealPsx=(st[0].button & PAD_BUTTON_Y)!=0;
    if (s_pads) lowerWeapon(st[0], muted);
    const bool modoPsx=botonesPsx() && settings::get().buttonLayout==0;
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


def leer_motor(repo):
    if not (repo/'VERSION').is_file() or (repo/'VERSION').read_text(encoding='utf-8-sig').strip()!='1.2.0':
        raise ValueError('Fuentes incorrectas: exige el tag v1.2.0 limpio')
    if (repo/'src/runtime/psx_codec_es.h').exists():
        raise ValueError('Fuente ya modificada; exige checkout v1.2.0 limpio')
    origin = {}
    for name,want in UPSTREAM.items():
        p=repo/name
        if not p.is_file():raise ValueError('Falta fuente upstream: '+name)
        content=p.read_bytes()
        if git_blob(content)!=want:
            raise ValueError('Fuente distinta de la v1.2.0 verificada: '+name)
        origin[name]=content
    return origin


def prepare(repo, package):
    return generar_fuentes(leer_motor(repo),package)


def motor_base(origin):
    # The disc and text arena moved to boot.cpp. main.cpp still selects the region.
    main = origin['src/runtime/main.cpp'].replace(b'\r\n', b'\n')
    order = [b'filemods::init();', b'if (!discOpen(disc))', b'selectRegion(r);', b'debugRegionChosen();']
    if any(main.count(x)!=1 for x in order) or sorted(order,key=main.index)!=order:
        raise ValueError('Orden de arranque PAL distinto')
    if b'    wr32(0x80000034, g_textScratch);' not in origin['src/runtime/boot.cpp']:
        raise ValueError('Falta el espacio de Discovery en el arranque')
    if b'constexpr int kN = 160;' not in origin['src/runtime/hw/ax_dsp.cpp']:
        raise ValueError('Bloque de salida AX incompatible')
    if b'if (palTiming()) return 50;' not in origin['src/runtime/settings.cpp']:
        raise ValueError('Falta la correccion PAL 50 Hz upstream')
    if b'if (settings::palTiming()) {' not in origin['src/runtime/main.cpp']:
        raise ValueError('El runtime no activa los 50 Hz del disco GGSPA4')
    if b'rel shared/mgso_pal.rel 7F008000 8054A180' not in origin['config/GGSPA4/layout.txt']:
        raise ValueError('Layout PAL esperado no encontrado')
    symbols=origin['config/GGSPA4/symbols.txt']
    for text in (b'8003167C AXInit',b'7F116840 MakeProjection'):
        if text not in symbols:raise ValueError('Simbolo PAL ausente: '+text.decode())
    edits={name:fn(origin[name]) for name,fn in PATCHERS.items()}
    from montaje import aplicar
    aplicar(edits,origin,once)
    return edits


def generar_fuentes(origin,package):
    edits=motor_base(origin)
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
    from vr_texto import preparar_main
    boot='src/runtime/boot.cpp'
    edits[boot]=preparar_main(edits[boot],package/'source/discovery.generated')
    return {**edits,**headers}


def selftest():
    samples={
        'src/runtime/input.cpp': """u32 padMask(int action) {
if (!init || binds != seen) {
std::string(kPadDefaults[i])
if (held(settings::PadFirst)) b |= PAD_TRIGGER_Z;
b &= ~auroraBitsOf(used & phys);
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
    parser=argparse.ArgumentParser(description='Port S24 source hooks to official v1.2.0 PAL-only (no user data).')
    parser.add_argument('--repo',type=Path)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--check-engine',action='store_true',help='Verifica el motor antes de procesar los discos')
    parser.add_argument('--selftest',action='store_true')
    args=parser.parse_args()
    if args.selftest:
        selftest();return
    if not args.repo:parser.error('Indica --repo con el checkout limpio de v1.2.0')
    repo=args.repo.resolve(strict=True)
    if args.check_engine:
        motor_base(leer_motor(repo))
        print('Recomp 1.2.0 verificado. Huellas, anclajes y montaje PAL correctos.')
        return
    changes=prepare(repo,Path(__file__).resolve().parent)
    print('Motor v1.2.0 y PAL 50 Hz verificados')
    print('Fuentes preparadas · '+', '.join(n for n in changes if n in UPSTREAM))
    if args.check_only:
        print('PRECHECK S25 COMPLETO: ninguna fuente modificada')
        return
    for name,content in changes.items():
        p=repo/name
        if name not in PATCHERS and name not in ('src/runtime/boot.cpp','src/runtime/savestate.cpp') and p.exists():raise ValueError('No se pisa cabecera existente: '+name)
    report={'commit':COMMIT,'upstream':VERSION,'mode':'PAL-GGSPA4-only','status':'SOURCE_PATCHED_NOT_COMPILED',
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
