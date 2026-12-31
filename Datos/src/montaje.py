"""Mantener la misma selección de mods y comprobar el DVD antes de restaurar la RAM."""
from __future__ import annotations

STATE = 'src/runtime/savestate.cpp'
BOOT = 'src/runtime/boot.cpp'
MODS = 'src/runtime/file_mods.cpp'

# La huella comprueba la disposición y el origen de las sustituciones. La marca
# temporal evita leer cientos de MiB en cada carga. No es una prueba de contenido.
SELLO = r'''
// Fingerprint both the disc FST and the effective layout in guest memory.
// File names are relative to mods/, so moving the installation is OK.
u64 keyPal(const Overlay& o, u64 rawFst) {
    std::string info = std::to_string(rawFst) + "/" + std::to_string(o.imgSize) + "/" +
                       std::to_string(XXH3_64bits(o.fst.data(), o.fst.size()));
    const fs::path dir = pathOf(modsDir()).lexically_normal();
    for (const Replaced& r : o.files) {
        std::error_code ec;
        const auto modified = fs::last_write_time(r.file, ec);
        if (ec) return 0;
        info += "\n" + u8str(r.file.lexically_relative(dir).generic_u8string()) +
                "/" + std::to_string(modified.time_since_epoch().count());
    }
    const u64 h = XXH3_64bits(info.data(), info.size());
    return h ? h : 1;
}

// Do not replace the live table while checking another disc or a quick save.
bool build(Overlay& o, disc::Image& img, int number, u64 expected = 0) {'''

PUBLICO = r'''
// Called under s_imageMutex. Keep the current image, handles and table on failure.
bool mountPal(disc::Image& img, int number, u64 expected) {
    Overlay next;
    if (!build(next, img, number, expected)) return false;
    s_overlay[number] = std::move(next);
    s_open.clear();
    return true;
}
u64 mountedKeyPal(int number) {
    return number == 0 || number == 1 ? s_overlay[number].key : 0;
}
'''

INICIO = r'''namespace filemods { bool mountPal(disc::Image&, int, u64); }
static u32 s_palFstCapacity = 0;
u32 palFstCapacity() { return s_palFstCapacity; }
static bool openPal(const std::string& path, int number, u64 expected) {'''

VALIDAR = r'''    u8 id[32]{};
    if (number < 0 || number > 1 || img->size() <= 0x440 || !img->read(0, id, sizeof id) ||
        std::memcmp(id, "GGSPA4", 6) || id[6] != number || id[7] ||
        std::memcmp(id + 28, "\xc2\x33\x9f\x3d", 4)) {
        logf("disc", "DVD %d: not a readable GGSPA4 revision 0 disc", number + 1);
        return false;
    }
    std::lock_guard lk(s_imageMutex);
    if (s_palFstCapacity) {
        u8 raw[4]{};
        if (!img->read(0x428, raw, sizeof raw)) return false;
        const u32 needed = (u32(raw[0])<<24) | (u32(raw[1])<<16) | (u32(raw[2])<<8) | raw[3];
        if (needed > s_palFstCapacity) {
            logf("disc", "DVD %d: FST changed since boot, restart with the selected pair", number + 1);
            return false;
        }
    }
    if (!filemods::mountPal(*img, number, expected)) {
        logf("disc", "DVD %d: incompatible FST or replacement files", number + 1);
        return false;
    }
    s_image = std::move(img);
    s_discNow = number;
    return true;
}

bool discOpen(const std::string& path) {
    return openPal(path, 0, 0);'''

LEER = r'''    // The guest snapshot contains the FST, pending DVD offsets and file handles.
    // Validate the trailer only after checking the compressed payload and the build.
    // No guest stack, register or card is touched on a failed mount.
    constexpr size_t trailer = 3 * sizeof(u64);
    u64 dvd = 0, key = 0, reserve = 0;
    if (s_loadPayload.size() > trailer) {
        const auto* footer = s_loadPayload.data() + s_loadPayload.size() - trailer;
        memcpy(&reserve, footer + 2 * sizeof(u64), sizeof reserve);
        memcpy(&dvd, footer, sizeof dvd);
        memcpy(&key, footer + sizeof dvd, sizeof key);
    }
    if (reserve != palFstCapacity() || dvd > 1 || !key || !insertPal(int(dvd), key)) {
        s_loadPayload.clear();
        snprintf(buf, sizeof buf, "ESTADO %d: REVISA EL DVD %d Y LOS MODS", slot, dvd <= 1 ? int(dvd) + 1 : 0);
        s_error = buf;
        return false;
    }
    s_loadPayload.resize(s_loadPayload.size() - trailer);
    s_loadSavedTb = h.savedTb;'''


def mods(data, once):
    # 'on' sigue siendo la preferencia del menú. 'mounted' es la sesión vigente.
    rules = [
        ('#include "file_mods.h"', '#include "file_mods.h"\n#include <xxhash.h>'),
        ('    bool on = true;', '    bool on = true, mounted = true;'),
        ('    bool built = false;', '    bool built = false;\n    u64 key = 0;'),
        ('        m.root = e.path();', '        m.mounted = m.on;\n        m.root = e.path();'),
        ('if (m.name == name) m.on = on;', 'if (m.name == name) { m.on = on; if (!s_started) m.mounted = on; }'),
        ('''bool anyOn() {
    for (const auto& m : s_mods)
        if (m.on && !m.files.empty()) return true;
    return false;
}
''', ''),
        ('if (!m.on) continue;', 'if (!m.mounted) continue;'),
        ('void gameStarted() { s_started = true; }', 'void gameStarted() { std::lock_guard lk(s_mutex); s_started = true; }'),
        ('void build(Overlay& o, disc::Image& img, int number) {', SELLO),
        ('    o.built = true;\n    if (!anyOn()) return;', '    // The base FST is checked even when all mods are off.'),
        ('if (!img.read(0, hdr, sizeof hdr)) return;', 'if (!img.read(0, hdr, sizeof hdr)) return false;'),
        ('if (fstSize < 12 || fstSize > 0x200000) return;',
         'if (fstSize < 12 || fstSize > 0x200000 || o.fstOff < sizeof hdr || u64(o.fstOff) + fstSize > img.size()) return false;'),
        ('''    if (!img.read(o.fstOff, o.fst.data(), fstSize)) {
        o.fst.clear();
        return;
    }''', '''    if (!img.read(o.fstOff, o.fst.data(), fstSize)) return false;
    const u64 rawFst = XXH3_64bits(o.fst.data(), o.fst.size());'''),
        ('''    if (u64(n) * 12 > fst.size()) {
        o.fst.clear();
        return;
    }''', '''    if (n < 2 || u64(n) * 12 >= fst.size() || fst[0] != 1) return false;'''),
        ('        if (no >= namesLen) continue;',
         '''        if (no >= namesLen || !std::memchr(names + no, 0, namesLen - no)) return false;
        if (e[0] ? (e[0] != 1 || be32(e + 8) <= i || be32(e + 8) > dirs.back().second)
                 : (u64(be32(e + 4)) + be32(e + 8) > img.size())) return false;'''),
        ('        const auto discFiles = filesForDiscS25(m, number);',
         '''        const auto discFiles = filesForDiscS25(m, number);
        if (lower(m.name) == "rebuildnarrativa" && !discFiles.count("stage.dat")) return false;
        if (lower(m.name) == "spanishcodec_es" &&
            (!discFiles.count("shared/codec.dat") || !discFiles.count("shared/vox.dat"))) return false;'''),
        ('    // each disc file the first mod (by name) has',
         '''    if (!entries.count("stage.dat") || !entries.count("shared/codec.dat") ||
        !entries.count("shared/vox.dat")) return false;
    // each disc file the first mod (by name) has'''),
        ('ec ? ec.message().c_str() : "too big");\n                continue;',
         'ec ? ec.message().c_str() : "too big");\n                return false;'),
        ('    std::string per;', '''    // Never combine a clock-only VOX with a different mod's codec or stage.
    for (size_t k = 0; k < s_mods.size(); ++k) {
        const auto& mod = s_mods[k];
        if (!mod.mounted) continue;
        const auto owns = [&](const char* path) {
            const auto it = o.byPath.find(path);
            return it != o.byPath.end() && o.files[it->second].mod == int(k) &&
                   o.files[it->second].size != 0;
        };
        if ((lower(mod.name) == "spanishcodec_es" && (!owns("shared/codec.dat") || !owns("shared/vox.dat"))) ||
            (lower(mod.name) == "rebuildnarrativa" && !owns("stage.dat"))) {
            logf("mods", "Rebuild PAL: missing, empty or conflicting files in %s", mod.name.c_str());
            return false;
        }
    }
    o.key = keyPal(o, rawFst);
    if (!o.key || (expected && expected != o.key)) return false;
    std::string per;'''),
        ('    s_replacing = perMod;', '    s_replacing = perMod;\n    o.built = true;\n    return true;'),
        ('std::string modsDir() {', PUBLICO+'\nstd::string modsDir() {'),
        ('    if (!o.built || o.img != &img || o.imgSize != img.size()) build(o, img, number);',
         '''    if ((!o.built || o.img != &img || o.imgSize != img.size()) && !mountPal(img, number, 0)) return false;'''),
    ]
    for before, after in rules:
        data = once(data,before,after)
    return data


FST_PAL = r'''// DVDChangeDisk compares the new FST size with the boot reserve in low memory.
// Compare both PAL headers before placing the FST, BI2, text scratch and arena.
static u32 palFstReserve(const u8* hdr, int current, const std::string& otherPath) {
    auto required = [](const u8* h, int number, u64 imageSize) -> u32 {
        const u32 offset = be32(h + 0x424);
        const u32 size = be32(h + 0x428);
        const u32 cap = be32(h + 0x42c);
        if (std::memcmp(h, "GGSPA4", 6) || h[6] != number || h[7] ||
            be32(h + 28) != 0xc2339f3du || offset < 0x440 || size < 12 ||
            size > 0x200000 || cap > 0x200000 || u64(offset) + size > imageSize)
            fatal("DVD %d: invalid PAL FST header", number + 1);
        return (size > cap ? size : cap);
    };
    const u32 first = required(hdr, current, s_image->size());
    u32 second = 0;
    if (!otherPath.empty()) {
        std::string err;
        auto other = disc::open(otherPath, err);
        u8 peer[0x440]{};
        if (other && other->read(0, peer, sizeof peer)) {
            second = required(peer, 1 - current, other->size());
            logf("boot", "PAL FST: DVD %d size=%u max=%u", 2 - current,
                 be32(peer + 0x428), be32(peer + 0x42c));
        }
    }
    if (!second) logf("boot", "PAL FST: other DVD unavailable, recheck both paths before switching");
    const u32 capacity = ((first > second ? first : second) + 31u) & ~31u;
    logf("boot", "PAL FST: DVD %d size=%u max=%u, reserved=%u",
         current + 1, be32(hdr+0x428), be32(hdr+0x42c), capacity);
    s_palFstCapacity = capacity;
    return capacity;
}

u32 bootDisc() {'''


def arranque(data, once):
    data = once(data, 'u32 bootDisc() {', FST_PAL)
    data = once(data, 'fstMax = be32(hdr + 0x42C);',
                'fstMax = palFstReserve(hdr, s_discNow, discPath(1 - s_discNow));')
    data = once(data, 'bool discOpen(const std::string& path) {', INICIO)
    data = once(data, '''    const bool ok = img->size() > 0x440;
    std::lock_guard lk(s_imageMutex);
    s_image = std::move(img);
    return ok;''', VALIDAR)
    data = once(data, 'bool discInsert(int number) {', 'bool insertPal(int number, u64 expected) {')
    data = once(data, '''    if (number == s_discNow) return true;
    if (!discOpen(s_discPaths[number])) return false;
    s_discNow = number;''',
        '''    if (number == s_discNow && !expected) return true;
    if (!openPal(s_discPaths[number], number, expected)) return false;''')
    return once(data, '''    if (discRead(0, hdr, sizeof hdr)) logDiscIdentity(hdr);
    return true;
}''', '''    if (discRead(0, hdr, sizeof hdr)) logDiscIdentity(hdr);
    return true;
}
bool discInsert(int number) { return insertPal(number, 0); }''')


def estados(data, once):
    data = once(data, 'namespace rt::state {', '''namespace rt {
bool insertPal(int, u64);
u32 palFstCapacity();
namespace filemods { u64 mountedKeyPal(int); }
}
namespace rt::state {''')
    data = once(data, 'constexpr u32 kVersion = 4;', 'constexpr u32 kVersion = 0x50535803u;')
    data = once(data, '    w.section("END ");', '''    w.section("END ");
    w.pod(u64(discNumber()));
    w.pod(filemods::mountedKeyPal(discNumber()));
    w.pod(u64(palFstCapacity()));''')
    return once(data, '    s_loadSavedTb = h.savedTb;', LEER)


def aplicar(edits, origin, once):
    edits[MODS] = mods(edits[MODS], once)
    edits[BOOT] = arranque(origin[BOOT], once)
    edits[STATE] = estados(origin[STATE], once)
