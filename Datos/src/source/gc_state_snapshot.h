#pragma once
#include <array>
#include <cstdint>
#include <limits>
#include <map>
#include <optional>
#include <span>
#include <vector>

// PAL GGSPA4 revision 0. This namespace describes GC memory, never PSX memory.
// The caller must pin the original REL before installing this observer.
namespace gcstate22 {
using U = uint32_t;
using I = int64_t;
inline constexpr U local_pointer = 0x7f47d7a0u;
inline constexpr U global_pointer = 0x7f47d798u;
enum class Status { Known, Unavailable, Unsupported, InvalidPointer };
struct Cell {
    U key = 0, address = 0;
    I value = 0;
    Status status = Status::Unavailable;
    std::array<uint8_t, 2> bytes{};
    unsigned size = 0;
};
struct Snapshot {
    U local = 0, global = 0;
    bool local_known = false, global_known = false;
    std::vector<Cell> cells;
};

inline bool readable_address(U a) {
    // Guest VM or MEM1+the upstream heap extension. No I/O and no paging.
    return (a >= 0x7e000000u && a < 0x82000000u) ||
           (a >= 0xc0000000u && a < 0xc2000000u);
}

// Reader is a nonfaulting uint8_t getter returning std::optional<uint8_t>.
// Each address is sampled once, including aliases, so one snapshot is coherent.
template<class Reader>
Snapshot capture(std::span<const U> keys, Reader&& reader) {
    std::map<U, std::optional<uint8_t>> sampled;
    auto byte = [&](U a) -> std::optional<uint8_t> {
        if (!readable_address(a)) return {};
        auto it = sampled.find(a);
        if (it != sampled.end()) return it->second;
        auto value = reader(a);
        sampled.emplace(a, value);
        return value;
    };
    auto pointer = [&](U a) -> std::optional<U> {
        U value = 0;
        for (unsigned n = 0; n < 4; ++n) {
            auto b = byte(a + n);
            if (!b) return {};
            value = (value << 8) | *b;
        }
        return value;
    };
    Snapshot out;
    auto local = pointer(local_pointer), global = pointer(global_pointer);
    out.local_known = local.has_value(); out.global_known = global.has_value();
    out.local = local.value_or(0); out.global = global.value_or(0);
    for (U key : keys) {
        Cell c; c.key = key;
        const unsigned type = key >> 24, region = (key >> 20) & 15;
        const unsigned bit = (key >> 16) & 15;
        if ((type != 0x11 && type != 0x12 && type != 0x13 && type != 0x14) ||
            (region != 0 && region != 8)) {
            c.status = Status::Unsupported; out.cells.push_back(c); continue;
        }
        auto base = region == 8 ? global : local;
        if (!base) { out.cells.push_back(c); continue; }
        const U offset = (key & 0xffffu) + (type == 0x14 ? bit / 8 : 0);
        const unsigned size = type == 0x11 ? 2 : 1;
        if (*base > std::numeric_limits<U>::max() - offset - size + 1 ||
            !readable_address(*base) || !readable_address(*base + offset + size - 1)) {
            c.status = Status::InvalidPointer; out.cells.push_back(c); continue;
        }
        c.address = *base + offset; c.size = size;
        bool known = true;
        for (unsigned n = 0; n < size; ++n) {
            auto b = byte(c.address + n);
            if (!b) { known = false; break; }
            c.bytes[n] = *b;
        }
        if (known) {
            U value = c.bytes[0];
            if (type == 0x11) {
                value = (value << 8) | c.bytes[1];
                c.value = value >= 0x8000 ? I(value) - 0x10000 : I(value);
            } else if (type == 0x14) c.value = (value >> (bit % 8)) & 1;
            else c.value = value;
            c.status = Status::Known;
        }
        out.cells.push_back(c);
    }
    return out;
}
}
