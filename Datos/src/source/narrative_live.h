#pragma once
#include "runtime.h"
#include "radio_probe.h"
#include "gc_state_live.h"
#include "radio_index.generated.h"
#include <atomic>
#include <cstdint>
#include <cstdio>
namespace rt::narrative_live {
inline constexpr u32 base=0x7f008000u;
inline bool enabled(){return envFlag("MGS_NARRATIVE_TRACE");}
inline bool isHook(u32 a){return gcstate_live22::isHook(a)||a==base+palradio::handler||a==base+palradio::base_target||a==base+palradio::incoming_target||a==base+palradio::over_target;}
inline unsigned maskBit(u32 a){if(gcstate_live22::isHook(a))return gcstate_live22::maskBit(a);return a==base+palradio::handler?1u:a==base+palradio::base_target?2u:a==base+palradio::incoming_target?4u:a==base+palradio::over_target?8u:0u;}
inline std::atomic<unsigned long long> sequence{0};
// A signature narrows the search; it does NOT identify a script or authorize playback.
inline void observe(Ctx const& c,u32 addr){
 gcstate_live22::observe_lifecycle(c,addr);
 if(!isHook(addr)||!enabled())return;
 const auto seq=++sequence;const unsigned dvd=unsigned(discNumber()+1);
 if(gcstate_live22::isHook(addr)){gcstate_live22::observe_extra(c,addr,seq);return;}
 if(addr==base+palradio::handler){
   logf("narrative","RADIO_HANDLER seq=%llu dvd=%u lr=%08X r1=%08X r3=%08X r4=%08X r5=%08X r6=%08X r7=%08X r8=%08X r13=%08X r31=%08X",seq,dvd,c.lr,c.r[1],c.r[3],c.r[4],c.r[5],c.r[6],c.r[7],c.r[8],c.r[13],c.r[31]);return;
 }
 auto o=palradio::inspect({addr,c.lr,c.r[3],c.r[4],c.r[5],c.r[6]},base,radio_blocks);
 if(!o){logf("narrative","RADIO_OTHER seq=%llu dvd=%u addr=%08X lr=%08X",seq,dvd,addr,c.lr);return;}
 gcstate_live22::observe(c,addr,seq,*o);
 const char k=o->kind==palradio::Kind::Base?'b':o->kind==palradio::Kind::Incoming?'c':'o';
 unsigned count=0,calls=0,strict=0;
 for(auto const& r:signatures){if(r.dvd==dvd&&r.kind==k&&r.frequency==o->frequency&&r.packed==o->packed){count=r.contexts;calls=r.calls;strict=r.strict;break;}}
 logf("narrative","RADIO_EVENT seq=%llu dvd=%u kind=%c frequency=%u packed=%08X block=%08X static=%u activation=%08X extra=%08X lr=%08X contexts=%u candidates=%u strict=%u authorized=0",seq,dvd,k,o->frequency,o->packed,o->block,unsigned(o->static_block),o->activation,o->extra,c.lr,count,calls,strict);
 // Record preserved registers on the actual dispatch path, never dereference guessed addresses.
 logf("narrative","RADIO_REGS seq=%llu r14=%08X r15=%08X r16=%08X r17=%08X r18=%08X r19=%08X r20=%08X r21=%08X r22=%08X r23=%08X r24=%08X r25=%08X r26=%08X r27=%08X r28=%08X r29=%08X r30=%08X r31=%08X",seq,c.r[14],c.r[15],c.r[16],c.r[17],c.r[18],c.r[19],c.r[20],c.r[21],c.r[22],c.r[23],c.r[24],c.r[25],c.r[26],c.r[27],c.r[28],c.r[29],c.r[30],c.r[31]);
}
}
