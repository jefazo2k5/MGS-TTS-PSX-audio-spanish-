#pragma once
#include "estado.h"
// GGSPA4 actor layout and confirmation timing documented by Rickubik.
// The original actor handles every input, audio event, decision and transition.
namespace rt {
void hle_GameOverUpdate(Ctx& c) {
    static const GuestFn original=lookupOrig(0x7F3434CCu);
    if (!original) fatal("GGSPA4: GameOverUpdate");
    const u32 a=c.r[3];
    original(c);
    if (!(a&3u) && a>=0x80000000u && a<=0x81800000u-0x3A2C0u)
        fin::update(a,rd32(a+0x3A2BCu),rd32(a+0x34u),fin::now());
}
void hle_GameOverFree(Ctx& c) {
    static const GuestFn original=lookupOrig(0x7F3439E8u);
    if (!original) fatal("GGSPA4: GameOverFree");
    fin::release(c.r[3],fin::now());
    original(c);
}
}
