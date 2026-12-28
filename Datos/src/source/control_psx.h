#pragma once
// Included by input.cpp inside rt::input. The caller has already checked
// profile, pad validity, gameplay, rendered world, mute, pause and codec.
// Read only the active PAL status record. No guest writes, no cached pointer.
inline bool equipoPsx(u32& equipo, bool propia=false) {
    if (!regionChosen() || cinematicSkip()) return false;
    bool opening = false;
    const int side = hudWindowSide(&opening);
    if ((side != 0 || opening) && !(propia && side != 0 && opening)) return false;
    // peekGuest32 does not fault in missing VM pages. Unrecognized or
    // unmapped records leave the input exactly as the PAL engine received it.
    const u32 table = gameSym("StageSlotTable");
    if (table != 0x7F47D798u) return false;
    const u32 slot = peekGuest32(table);
    if (slot != 0x80566590u && slot != 0x805680F8u) return false;
    // REL 03BC60..03BC70, big-endian s16 weapon then s16 item.
    equipo = peekGuest32(slot + 0x12Cu);
    return true;
}

inline bool armaLibrePsx(bool granadas = false, bool propia = false) {
    u32 equipo = 0;
    if (!equipoPsx(equipo,propia)) return false;
    const u32 weapon = equipo >> 16;
    // CHAFF.G, STUN.G and GRENADE share the A/Z exclusion, never A+X run.
    // Keep launchers, scoped weapons, mines and placed charges untouched.
    const bool lanzar = granadas && (weapon == 10 || weapon == 11 || weapon == 17);
    if (!lanzar && weapon != 1 && weapon != 3 && weapon != 18) return false;
    const u32 camera = gameSym("FirstPersonFlag");
    if (camera != 0x805576FCu) return false;
    const u32 mode = peekGuest32(camera);
    // Normal play (including the first Z poll), or voluntary aiming.
    // Preserve forced cameras such as crawling.
    return mode == 0 || (mode == 1 && firstPersonAim());
}

// Only restore PAL aiming with M9, SOCOM and FA-MAS. The original PSX
// grenade lock, scopes, inventory, forced views and quick changes stay intact.
inline bool disparoPalPSX() {
    static const bool pal=[]{
        const char* p=std::getenv("MGS_PAL_AIM");
        return p && std::strcmp(p,"1")==0;
    }();
    return pal && armaLibrePsx(false);
}

inline void controlPsx(PADStatus& p, bool enabled) {
    // A fires on RELEASE. Never manufacture a release of an A that was sent.
    static bool sentA = false, sentZ = false, blockedA = false;
    const bool a = (p.button & PAD_BUTTON_A) != 0;
    const bool z = (p.button & PAD_TRIGGER_Z) != 0;
    if (!a) blockedA = false;
    if (!enabled || (p.button & PAD_BUTTON_START) != 0 ||
        (!(blockedA || z || (a && sentZ))) || !armaLibrePsx(true)) {
        blockedA = false;
    } else if (sentA) {
        // A came first: keep the weapon in third person through its release.
        p.button = u16(p.button & ~PAD_TRIGGER_Z);
    } else {
        // Z came first or together with A. Do not start a delayed shot when
        // Z is released while A is still down. Wait for a fresh A press.
        if (a && (z || (sentZ && firstPersonAim()))) blockedA = true;
        if (blockedA) p.button = u16(p.button & ~PAD_BUTTON_A);
    }
    sentA = (p.button & PAD_BUTTON_A) != 0;
    sentZ = (p.button & PAD_TRIGGER_Z) != 0;
}
