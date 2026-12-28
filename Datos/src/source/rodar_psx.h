#pragma once
#include "runtime.h"
#include "settings.h"
#include <cstdlib>
#include <cstring>

namespace rt::rodarpsx {
inline constexpr u32 consulta = 0x7F3C7000u;
inline bool activo(){
    static const bool perfil=[]{
        const char* p=std::getenv("MGS_PSX_PLAY");
        return p && std::strcmp(p,"1")==0;
    }();
    return perfil;
}

// These flags only opt out of the voluntary action filters. Keep activo()
// independent: the PSX movement and descent code relies on it too.
inline bool volteretaPal(){
    static const bool pal=[]{
        const char* p=std::getenv("MGS_PAL_ROLL");
        return p && std::strcmp(p,"1")==0;
    }();
    return pal;
}
inline bool barandillaPal(){
    static const bool pal=[]{
        const char* p=std::getenv("MGS_PAL_RAIL");
        return p && std::strcmp(p,"1")==0;
    }();
    return pal;
}

// PAL. The helper is a leaf test of a list of 24-bit surface flags. Its
// caller in StandRun already has a crouching path when the test succeeds.
// Neither X, the movement vector nor any guest memory is modified.
inline bool alternativa(Ctx& c, u32 addr){
    if (addr!=consulta || c.lr!=0x7F3CF9C8u || c.r[4]!=0x00CAF155u ||
        c.r[3]!=c.r[28] || !activo() || volteretaPal()) return false;
    if (!regionChosen() || settings::get().buttonLayout!=0 || !gameInPlay() ||
        cinematicSkip() || !gfx::frameHadWorld() || gfx::menuOpen() || gamePaused() ||
        codecOpen() || firstPersonAim() || snakeAgainstWall()) return false;
    bool opening=false;
    if (hudWindowSide(&opening) || opening) return false;
    // peekGuest32 never causes a VM page fault. Read only aligned guest words.
    // These limits also keep all reads on one page per word and prevent wraparound.
    auto guest=[](u32 p){
        return !(p&3u) && ((p>=0x7E000000u && p<=0x81FFF000u) ||
                           (p>=0xC0000000u && p<=0xC1FFF000u));
    };
    const u32 snake=c.r[3];
    if (!guest(snake) || gameSym("SnakeActorPtr")!=0x805577DCu ||
        peekGuest32(0x805B0B24u)!=snake || peekGuest32(0x805B0B20u)!=snake+64 ||
        peekGuest32(0x805577DCu)!=snake+464 || peekGuest32(snake+2628)!=0x7F3CF688u)
        return false;
    const u32 pad=peekGuest32(snake+2764);
    if (!guest(pad) || !(peekGuest32(pad+8)&0x40u)) return false;
    // 7F3CF9C8 tests only whether r3 is nonzero. Its original branch selects
    // 7F3D1004 and takes care of all normal state transitions and cleanup.
    c.r[3]=0x00CAF155u;
    return true;
}
// Gate the standard 8-word rail message in both the read and consume
// stages. The game's own refusal path runs before status or grip changes.
// Leave 9-word, forced (0x2000), cut-scene and fall requests to PAL.
inline constexpr u32 permisoBorde = 0x7F3CAED8u;
inline bool borde(Ctx& c,u32 addr) {
    if (addr!=permisoBorde || (c.lr!=0x7F3CB4D4u && c.lr!=0x7F3CB058u) ||
        c.r[4] || !activo() || barandillaPal() || !regionChosen() || settings::get().buttonLayout!=0 ||
        !gameInPlay() || cinematicSkip() || !gfx::frameHadWorld() || gfx::menuOpen() ||
        gamePaused() || codecOpen() || firstPersonAim() || snakeAgainstWall()) return false;
    bool abriendo=false;
    if (hudWindowSide(&abriendo) || abriendo) return false;
    auto valido=[](u32 p){
        return !(p&3u) && ((p>=0x7E000000u && p<=0x817FF000u) ||
                           (p>=0xC0000000u && p<=0xC17FF000u));
    };
    const u32 s=c.r[3], msg=c.r[5];
    if (!valido(s) || !valido(msg) || gameSym("SnakeActorPtr")!=0x805577DCu ||
        peekGuest32(0x805B0B24u)!=s || peekGuest32(0x805B0B20u)!=s+64 ||
        peekGuest32(0x805577DCu)!=s+464 || peekGuest32(msg+12)!=8u) return false;
    const u32 estado=peekGuest32(s+2628);
    if (estado!=0x7F3CF178u && estado!=0x7F3CF688u) return false;
    const u32 a=peekGuest32(msg+8);
    if (!valido(a) || peekGuest32(a)!=0u || peekGuest32(a+4)>1u ||
        peekGuest32(a+12)!=0xFFFFFFFFu || peekGuest32(a+16)!=4u ||
        peekGuest32(a+20)!=0x403u) return false;
    switch(peekGuest32(a+8)) {
        case 0u: case 1024u: case 3072u: case 2049u:
        case 2050u: case 2051u: case 2055u: break;
        default: return false;
    }
    c.r[3]=0;
    return true;
}
} // namespace rt::rodarpsx
