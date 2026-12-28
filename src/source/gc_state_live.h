#pragma once
#include "runtime.h"
#include "gc_state_snapshot.h"
#include "cuervos_resource.h"
#include "radio_probe.h"
#include <array>
#include <atomic>
#include <map>
#include <mutex>
#include <optional>

namespace rt::gcstate_live22 {
// These are GC identifiers. No identifier here is a GC->PSX equivalence.
inline constexpr std::array<uint32_t, 15> keys{
    0x110005c0u, 0x118015deu, 0x118015b4u, // cuervos predicates
    0x14050095u, 0x1100001au,             // Meryl branch/effect
    0x14000054u,                         // DARPA native post-voice flag
    0x12000021u,                         // Mantis native local counter
    0x1406001du, 0x1407001du, 0x1400002au, // Mantis actual STAGE flags
    0x110005b8u, 0x11000024u, 0x11000028u, // Mantis actual STAGE counters
    0x1406005du, 0x1406008eu // Otacon, tower alert and repeat flag
};
inline std::atomic<unsigned long long> epoch{1};
inline constexpr u32 selection_target = 0x7f2486e4u, selection_lr = 0x7f24ac74u;
inline constexpr u32 main_target = 0x7f0fb97cu, main_lr = 0x7f24d8d8u;
struct Selection { unsigned long long seq, generation; unsigned dvd; u32 packed; std::optional<u32> mode; };
inline std::map<u32, Selection> selected;
inline std::mutex guard;
inline int last_disc = -1;
inline bool isHook(u32 a) { return a == selection_target || a == main_target; }
inline unsigned maskBit(u32 a) { return a == selection_target ? 16 : a == main_target ? 32 : 0; }
inline void observe_lifecycle(Ctx const& c, u32 addr) {
    // These functions are already traced unconditionally by the unchanged S21
    // PCM hooks. Forget pending identity on the verified CODEC cancel callers.
    const bool cancel = addr == 0x7f010628u &&
        (c.lr == 0x7f249508u || c.lr == 0x7f249cdcu || c.lr == 0x7f249d9cu);
    if ((!cancel && addr != 0x7f010688u) || !envFlag("MGS_NARRATIVE_TRACE")) return;
    std::lock_guard lock(guard);
    const auto count = selected.size(); selected.clear();
    if (count) logf("narrative", "GC_PENDING_INVALIDATE reason=%s count=%u authorized=0",
                    cancel ? "codec_cancel" : "stream_stop_all", unsigned(count));
}
inline void invalidate() {
    std::lock_guard lock(guard);
    selected.clear(); last_disc = -1;
    const auto value = ++epoch;
    if (envFlag("MGS_NARRATIVE_TRACE"))
        logf("narrative", "GC_STATE_INVALIDATE epoch=%llu reason=load_state authorized=0", value);
}
inline std::optional<uint8_t> byte(u32 address) {
    if (!gcstate22::readable_address(address)) return {};
    if (isVm(address)) {
        auto* p = vmPeek(address, false);
        if (!p) return {};
        return *p;
    }
    if (!isMem1(address) || !g_base) return {};
    return *(g_base + address);
}
inline std::optional<u32> word(u32 address) {
    if (address > 0xfffffffcu) return {};
    u32 value = 0;
    for (unsigned n = 0; n < 4; ++n) {
        auto b = byte(address + n); if (!b) return {};
        value = (value << 8) | *b;
    }
    return value;
}
inline void check_disc() {
    const int now = discNumber();
    if (last_disc >= 0 && last_disc != now) { selected.clear(); ++epoch; }
    last_disc = now;
}
inline void dump(unsigned long long seq, char const* phase, gcstate22::Snapshot const& state) {
    const auto generation = epoch.load();
    logf("narrative", "GC_STATE_BASES seq=%llu epoch=%llu phase=%s local_known=%u local=%08X global_known=%u global=%08X authorized=0",
         seq, generation, phase, unsigned(state.local_known), state.local,
         unsigned(state.global_known), state.global);
    for (auto const& cell : state.cells) {
        if (cell.status == gcstate22::Status::Known)
            logf("narrative", "GC_STATE_VALUE seq=%llu epoch=%llu key=%08X address=%08X value=%lld width=%u bytes=%02X%02X namespace=GC",
                 seq, generation, cell.key, cell.address, static_cast<long long>(cell.value),
                 cell.size, unsigned(cell.bytes[0]), unsigned(cell.bytes[1]));
        else
            logf("narrative", "GC_STATE_MISSING seq=%llu epoch=%llu key=%08X reason=%u namespace=GC",
                 seq, generation, cell.key, unsigned(cell.status));
    }
    logf("narrative", "GC_STATE_END seq=%llu epoch=%llu count=%u authorized=0", seq,
         generation, unsigned(state.cells.size()));
}
inline void observe_extra(Ctx const& c, u32 addr, unsigned long long seq) {
    if (!isHook(addr) || !envFlag("MGS_NARRATIVE_TRACE")) return;
    std::lock_guard lock(guard); check_disc();
    const auto generation = epoch.load();
    if (addr == selection_target) {
        if (c.lr != selection_lr || word(c.lr - 4) != 0x4bffda75u ||
            word(addr) != 0x9421ffe0u || word(addr + 4) != 0x7c0802a6u) {
            logf("narrative", "GC_SELECT_REJECT seq=%llu lr=%08X authorized=0", seq, c.lr); return;
        }
        const u32 actor = c.r[3], packed = c.r[4];
        if (!gcstate22::readable_address(actor)) return;
        if (selected.size() >= 32 && !selected.contains(actor)) selected.clear();
        auto mode = word(actor + 0x80);
        selected[actor] = Selection{seq, generation, unsigned(discNumber() + 1), packed, mode};
        logf("narrative", "GC_CODEC_SELECTED seq=%llu epoch=%llu dvd=%u actor=%08X packed=%08X block=%08X mode_known=%u mode=%08X authorized=0",
             seq, generation, unsigned(discNumber() + 1), actor, packed, (packed & 0x00ffffffu) * 16,
             unsigned(bool(mode)),mode.value_or(0));
        return;
    }
    if (c.lr != main_lr || word(c.lr - 4) != 0x4beae0a9u ||
        word(addr) != 0x9421fff0u || word(addr + 4) != 0x7c0802a6u || c.r[31] < 0x3c) {
        logf("narrative", "GC_MAIN_REJECT seq=%llu lr=%08X authorized=0", seq, c.lr); return;
    }
    const u32 actor = c.r[31] - 0x3c;
    if (!gcstate22::readable_address(actor)) return;
    auto resource = word(actor + 0x64);
    auto buffer = word(actor + 0x68);
    auto mode = word(actor + 0x80);
    auto it = selected.find(actor);
    if (it == selected.end() || it->second.generation != generation ||
        it->second.dvd != unsigned(discNumber() + 1)) {
        logf("narrative", "GC_CODEC_MAIN_UNBOUND seq=%llu epoch=%llu actor=%08X resource_known=%u resource=%08X authorized=0",
             seq, generation, actor, unsigned(bool(resource)), resource.value_or(0));
    } else {
        auto const s = it->second;
        logf("narrative", "GC_CODEC_MAIN seq=%llu epoch=%llu dvd=%u selection_seq=%llu actor=%08X packed=%08X block=%08X resource_known=%u resource=%08X identity=actor_association authorized=0",
             seq, generation, s.dvd, s.seq, actor, s.packed, (s.packed & 0x00ffffffu) * 16,
             unsigned(bool(resource)), resource.value_or(0));
        logf("narrative", "GC_CODEC_MODE seq=%llu selected_known=%u selected=%08X main_known=%u main=%08X authorized=0",
             seq,unsigned(bool(s.mode)),s.mode.value_or(0),unsigned(bool(mode)),mode.value_or(0));
        if (s.packed == 0x0103a3afu && resource && buffer) {
            const auto proof = gcstate22::verify_crow_resource(s.packed,*buffer,*resource,byte);
            logf("narrative", "GC_CROW_RESOURCE seq=%llu epoch=%llu status=%u matched=%u expected=%u authorized=0",
                 seq,generation,unsigned(proof.status),proof.matched,unsigned(gcstate22::crow_resource_bytes.size()));
        }
        selected.erase(it); // The selection record is consumed exactly once.
    }
    // Read after the resource loader selected CODEC and immediately before main.
    // No frozen copy of state from registration time is reused here.
    dump(seq, "CODEC_MAIN", gcstate22::capture(keys, byte));
}
inline void observe(Ctx const& c, u32 addr, unsigned long long seq,
                    palradio::Observation const& o) {
    if (!envFlag("MGS_NARRATIVE_TRACE")) return;
    std::lock_guard lock(guard); check_disc();
    // A snapshot belongs to this exact recognized call, not to the subsequent voice ID.
    auto state = gcstate22::capture(keys, byte);
    const auto generation = epoch.load();
    logf("narrative", "GC_STATE_BEGIN seq=%llu epoch=%llu dvd=%u addr=%08X lr=%08X kind=%u frequency=%u packed=%08X local_known=%u local=%08X global_known=%u global=%08X authorized=0",
         seq, generation, unsigned(discNumber() + 1), addr, c.lr, unsigned(o.kind),
         o.frequency, o.packed, unsigned(state.local_known), state.local,
         unsigned(state.global_known), state.global);
    dump(seq, "RADIO_SETTER", state);
}
}
