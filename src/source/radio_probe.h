#pragma once
#include <cstdint>
#include <optional>
#include <span>
#include <algorithm>
namespace palradio {
using U=uint32_t;
// File-relative offsets of verified direct BL targets and return sites, GGSPA4 rev.0.
inline constexpr U handler=0x243d20, base_target=0x245b84, base_lr=0x243d78,
 incoming_target=0x243afc, incoming_lr=0x243eb8, over_target=0x245bbc, over_lr=0x243dd4;
struct Registers {U address,lr,r3,r4,r5,r6;};
enum class Kind {Base,Incoming,Temporary};
struct Observation {Kind kind;U frequency,packed,block,activation,extra;bool static_block;};
// Observer only. Caller must independently verify loaded REL and layout before invoking.
// Does not write guest memory, call guest functions, schedule new audio, or suppress GC callbacks.
inline std::optional<Observation> inspect(Registers const& r,U rel_base,std::span<const U> blocks){
 if(r.address<rel_base||r.lr<rel_base)return {};
 auto addr=r.address-rel_base,lr=r.lr-rel_base;Observation o{};
 if(addr==base_target&&lr==base_lr)o={Kind::Base,r.r3,r.r4,0,0,r.r5,false};
 else if(addr==incoming_target&&lr==incoming_lr)o={Kind::Incoming,r.r4,r.r5,0,r.r3,r.r6,false};
 else if(addr==over_target&&lr==over_lr)o={Kind::Temporary,r.r3,r.r4,0,0,0,false};
 else return {};
 // A temporary value may be computed and/or carry mode flags; preserve raw bits.
 // Do not infer the meaning of activation/extra from numeric value alone.
 o.block=(o.packed&0x00ffffffu)*16u;
 o.static_block=std::binary_search(blocks.begin(),blocks.end(),o.block);
 return o;
}
}
