#pragma once
// Included inside rt::input. Controller layout and the stateful parts of the
// conversion run only on port 1. Do not write to the emulated game.
inline bool perfilPSX() {
    static const bool enabled = [] {
        const char* p = std::getenv("MGS_PSX_PLAY");
        return p && std::strcmp(p,"1")==0;
    }();
    return enabled;
}

struct CambioPSX {
    bool previo=false, pendiente=false;
    int pulsa=0, descanso=0, margen=0;
    bool aplicar(bool valido, bool libre, bool abriendo, bool btn, u8& analog) {
        const bool nuevo = btn && !previo;
        previo = btn;
        // Only follow the preview that began during our own pulse or its
        // release. PAL can keep it open for ~20 retraces. Abort on a full
        // window or a stale preview instead of replaying a tap much later.
        if(!valido || (!libre && (!abriendo || !margen))) {
            pendiente=false;
            pulsa=descanso=margen=0;
            return false;
        }
        if(nuevo) pendiente=true;
        if(libre && !pulsa && !descanso && pendiente) {
            pendiente=false;
            pulsa=6;
            margen=32;
        }
        if(pulsa>0) {
            analog=200;
            if(!--pulsa) descanso=4;
        } else if(descanso>0) {
            --descanso;
        }
        if(margen>0 && !--margen) pendiente=false;
        if(libre && !pulsa && !descanso && !pendiente) margen=0;
        return !libre;
    }
};

// PAL only. The model pointer, control pointer and current action must all
// agree. No guest write, no guess at the action of a scripted actor.
inline u32 posturaPSX() {
    if (!regionChosen() || gameSym("SnakeActorPtr")!=0x805577DCu) return 0;
    const u32 snake=peekGuest32(0x805B0B24u);
    if ((snake&3u) || snake<0x80000000u || snake>0x817FF000u ||
        peekGuest32(0x805B0B20u)!=snake+64 ||
        peekGuest32(0x805577DCu)!=snake+464 ||
        peekGuest32(snake+464+0x220)!=0xFFFFFFFFu) return 0;
    return peekGuest32(snake+2628);
}

// L/R have two input paths, the analog pull and the digital click. In an
// established, voluntary first-person view on foot, suppress a NEW lean.
// Never interrupt a pull which reached the game before the player looked.
struct InclinacionPSX {
    bool previo=false, retenido=false;
    void filtrar(PADStatus& p, u16 bit, u8& analog, bool valido, bool vista) {
        const bool ahora=analog>=30 || (p.button&bit);
        if (!ahora || !valido) retenido=false;
        else if (!previo && vista) retenido=true;
        previo=ahora;
        if (retenido) {
            analog=0;
            p.button=u16(p.button & ~bit);
        }
    }
};

inline void inclinacionPSX(PADStatus& p, bool disponible, bool pie) {
    static InclinacionPSX izq,der;
    bool valido=false, vista=false;
    if (disponible && pie && (izq.retenido || der.retenido || (p.button&PAD_TRIGGER_Z)) &&
        gameSym("FirstPersonFlag")==0x805576FCu) {
        u32 equipo=0;
        const u32 modo=peekGuest32(0x805576FCu);
        // Exclude special items, forced cameras and all scoped weapons.
        if (equipoPsx(equipo) && (equipo&0xFFFFu)==0) {
            const u32 arma=equipo>>16;
            valido=(arma==0 || arma==1 || arma==3 || arma==18) &&
                   (modo==0 || (modo==1 && firstPersonAim()));
            vista=modo==1 && (p.button&PAD_TRIGGER_Z);
        }
    }
    izq.filtrar(p,PAD_TRIGGER_L,p.triggerLeft,valido,vista);
    der.filtrar(p,PAD_TRIGGER_R,p.triggerRight,valido,vista);
}

inline void mandoPSX(PADStatus& p, bool enabled, u32 physical, bool pad, u32 bound) {
    static CambioPSX izquierda,derecha;
    static bool correr=false;
    const bool usando=enabled && pad;
    const bool mira=usando && ((p.button&PAD_TRIGGER_Z) || firstPersonAim());
    const bool pared=usando && snakeAgainstWall();
    bool abriendo=false;
    const int ventana=usando ? hudWindowSide(&abriendo) : 0;
    const bool libre=ventana==0;
    const bool normal=usando && !mira && !pared;
    const bool disponible=usando && libre && !pared && !(p.button&PAD_BUTTON_START);
    const u32 postura=disponible ? posturaPSX() : 0;
    const bool pie=postura==0x7F3CF178u;
    inclinacionPSX(p,disponible,pie);
    const bool l2=p.triggerLeft>=30 || (p.button&PAD_TRIGGER_L);
    const bool r2=p.triggerRight>=30 || (p.button&PAD_TRIGGER_R);
    const bool l1=(physical & kPhysLb & ~bound)!=0;
    const bool r1=(physical & kPhysRb & ~bound)!=0;
    const bool cambio=normal && !l2 && !r2;
    const bool item=izquierda.aplicar(cambio && !r1 && ventana!=1,libre,abriendo,l1,p.triggerLeft);
    const bool arma=derecha.aplicar(cambio && !l1 && ventana!=-1,libre,abriendo,r1,p.triggerRight);
    const bool propia=item || arma;
    if(!usando){ correr=false; return; }
    // A real L2 or R2 opens the selection window immediately. The quick
    // change above sends analog only, never the digital click.
    if(normal && l2)p.button|=PAD_TRIGGER_L;
    if(normal && r2)p.button|=PAD_TRIGGER_R;
    if((!libre && !propia) || l2 || r2){ correr=false; return; }
    // With our own short preview, keep the same movement as before it.
    const u32 estado=propia ? posturaPSX() : postura;
    const u16 dirs=PAD_BUTTON_UP|PAD_BUTTON_DOWN|PAD_BUTTON_LEFT|PAD_BUTTON_RIGHT;
    if(p.button&dirs) {
        const int x=int(bool(p.button&PAD_BUTTON_RIGHT))-int(bool(p.button&PAD_BUTTON_LEFT));
        const int y=int(bool(p.button&PAD_BUTTON_UP))-int(bool(p.button&PAD_BUTTON_DOWN));
        const float k=x&&y ? 0.70710678f : 1.f;
        if (normal && (estado==0x7F3CF178u || estado==0x7F3CF688u) &&
            gameSym("FirstPersonFlag")==0x805576FCu && peekGuest32(0x805576FCu)==0) {
            // Same full digital push as kbmApply. Stick sensitivity and
            // response curves should not turn a D-pad run into a walk.
            p.stickX=stickRaw(x*k,kStickMax);
            p.stickY=stickRaw(y*k,kStickMax);
        } else {
            mainStickToGame(x*k,(settings::get().invertY && firstPersonAim() ? -y : y)*k,p.stickX,p.stickY);
        }
        p.button=u16(p.button & ~dirs);
    }
    const bool weapon=(p.button&PAD_BUTTON_A)!=0;
    const bool duck=(p.button&PAD_BUTTON_X)!=0;
    if(!duck)correr=false;
    // A quick change can remove the gun mid-chord. Keep consuming crouch
    // until release but never synthesize a punch with empty hands.
    const bool armado=weapon && duck && normal && armaLibrePsx(false,propia);
    if(armado) correr=true;
    if(correr) {
        p.button=u16(p.button & ~PAD_BUTTON_X);
        if(armado)p.button|=PAD_BUTTON_B;
    }
}
