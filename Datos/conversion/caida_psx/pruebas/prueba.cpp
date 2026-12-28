#include <initializer_list>
#include <bit>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sys/mman.h>
#ifndef __clang__
#define __builtin_rotateleft32(x,n) std::rotl((x),int(n))
#endif
#include "runtime.h"
namespace rt {
u8* g_base;
QuantScales::QuantScales(){load[0]=store[0]=1.0f;} // signed coordinates at unit scale
const QuantScales g_quant;
volatile u32 g_irqPending=0;
u8* g_vmRead[kVmLen>>12]{};
u8* g_vmWrite[kVmLen>>12]{};
bool g_watch=false;
u8* vmMiss(u32 a,bool){return g_base+(a&~4095u);}
u32 rdSplit(u32,int){abort();}
void wrSplit(u32,u32,int){abort();}
void ioWrite(u32,u32,int){abort();}
u32 ioRead(u32,int){abort();}
void watchStore(u32,u32,int){abort();}
void safepoint(Ctx&,u32){abort();}
void dispatch(Ctx&,u32){abort();}
bool mundo=true,menu=false;
int lado=0;
bool region=true,juego=true,cine=false,pared=false,vista=false,ventana=false,pausa=false,radio=false;
bool regionChosen(){return region;}
bool gameInPlay(){return juego;}
bool cinematicSkip(){return cine;}
bool gamePaused(){return pausa;}
bool codecOpen(){return radio;}
bool firstPersonAim(){return vista;}
bool snakeAgainstWall(){return pared;}
int hudWindowSide(bool* o){*o=ventana;return lado;}
u32 gameSym(const char* x){assert(!strcmp(x,"SnakeActorPtr"));return 0x805577dc;}
u32 peekGuest32(u32 a){return rd32(a);}
namespace gfx {bool frameHadWorld(){return mundo;} bool menuOpen(){return menu;}}
namespace settings {struct Cfg { int buttonLayout=0; };Cfg& get(){static Cfg cfg;return cfg;}}
namespace codepatch {bool runChanged(Ctx&,u32,u32){abort();}}
namespace historiapsx {constexpr u32 entrada=0xcccccccc;}
namespace psxes {bool isHook(u32){return false;}}
namespace demodirect {bool isHook(u32){return false;}}
}
#include "caida_psx.generated.h"
#include <cmath>
namespace rt {
using namespace fisicapsx;
constexpr u32 s=0x80700000,modelo=0x80710000,anim=0x80720000,pad=0x7f47d860,slot=0x80566590,pila=0x81600000;
int llamadas=0;
void traceEnter(Ctx& c, u32 addr) {
    assert(c.lr==regreso && addr==entrada && c.r[3]==s && c.r[31]==s);
    ++llamadas;
    ajustar(c,addr);
}
}
#include "incluir.inc"
namespace rt {
void wf(u32 addr,float x){ wr32(addr,std::bit_cast<u32>(x)); }
void comprobar(float a,float b){if(std::abs(a-b)>0.01f){printf("Error %.7f esperado %.7f\n",a,b); abort();}}
void iniciar(const Equipo& e,u32 modo,int dir,int nuevo=-1) {
    memset(g_base+s,0,8192);
    memset(g_base+modelo,0,1024);
    memset(g_base+anim,0,1024);
    memset(g_base+pad,0,44);
    wr32(0x805b0b24,s); wr32(0x805b0b20,s+64);wr32(0x805577dc,s+464);
    wr32(0x7f47d798,slot);wr16(slot+300,e.arma);wr16(slot+322,0);
    wr32(s+464,modelo);wr32(s+468,anim);wr32(anim+4,anim+512);
    wr32(s+2628,modo);wr32(s+2480,e.arma);wr32(s+2640,1);wr32(s+2632,6);
    wr32(s+1320,modo==carrera ? e.correr : modo==avance ? e.frente : e.atras);
    wr32(s+2764,pad);wr32(pad+4,0x1000);wr16(pad+16,nuevo==-1?dir:nuevo);
    wr32(s+1024,rd16(pad+16));wr16(s+98,dir);wr8(s+218,1);
    wr32(s+1008,~0u);wr16(s+132,0x3031);
    wr32(0x7f495e70+4*e.arma,e.tabla);
    Ctx c{}; c.r[1]=pila;c.r[3]=e.arma;
    GGSPA4::f_7F3C2E78(c);assert(rd32(s+1032)==e.tabla);
    c.r[3]=s+464;c.r[4]=s+80;GGSPA4::f_7F03B404(c);assert(rd32(s+472)==s+80);
    const double ang=3.141592653589793*dir/2048.;
    wf(modelo+4,cos(ang));wf(modelo+12,-sin(ang));wf(modelo+36,sin(ang));wf(modelo+44,cos(ang));
    wf(modelo+24,1);wf(modelo+64,1);
    wf(anim+116,0.5f);wf(anim+124,70.f);
    wf(s+80,7.25f);wf(s+88,-3.5f);wf(s+84,2.f);
}
constexpr u32 tablaMapa=0x80730000, zona=tablaMapa+256, celda=zona+256, caras=celda+128;
constexpr float g=std::bit_cast<float>(0x42e66667u);
void mapa(){
    wr32(0x7f46de44,0x42e66667u);
    for(u32 p:{0x7f46da50,0x7f45e6a0,0x7f461938}) {
        wr32(p,0x43300000);wr32(p+4,0x80000000);
    }
    wr32(0x7f461940,0xff7fffee);wr32(0x7f461944,0x7f7fffee);
    wf(0x7f45e690,-32767);wf(0x7f45e694,-1e6f);wf(0x7f45e698,1e6f);
    wf(0x7f45e69c,0.1f);wf(0x7f45e6a8,2000);wf(0x7f45e6ac,10);
    wf(0x7f45e6b0,100);wf(0x7f45e678,1);
    wr32(0x8057e1a8,tablaMapa);wr32(tablaMapa+4,zona);
    for(int i=0;i<3;i++){
        wr32(zona+52+4*i,-20000);wr32(zona+64+4*i,40000);
        wr8(zona+76+i,1);
    }
    wr16(zona+80,1);wr32(zona+84,celda);
    wr32(celda+36,caras);
}
void plano(int i,int h) {
    u32 p=caras+32*i, v=caras+256+32*i;
    wr16(p,-10000);wr16(p+2,h);wr16(p+4,-10000);wr16(p+6,4);
    wr16(p+8,10000);wr16(p+10,h);wr16(p+12,10000);wr16(p+14,4);
    wr32(p+16,v);wr32(p+20,3);
    for(int j=0;j<4;j++) {
        wr16(v+8*j,(j==1||j==2)?10000:-10000);
        wr16(v+8*j+2,h);
        wr16(v+8*j+4,j<2?-10000:10000);
    }
}
void prepararCaso(const Equipo& e,u32 modo,int altura,int radioCuerpo=700){
    iniciar(e,modo,0);
    wr16(celda+22,2);plano(0,-altura);plano(1,6000);
    wr32(s+228,0x40000000);wr32(s+256,1);
    wf(s+116,radioCuerpo);wf(s+120,radioCuerpo);wf(s+2804,radioCuerpo);
    wf(anim+72,radioCuerpo);wf(s+68,radioCuerpo);wr32(s+260,1);
    wf(s+84,-g);wf(0x805b0a60,0);
}
void paso(int i){
    wr32(s+2640,i+5);wr32(s+2632,(i+5)*6);wr32(s+2636,i+4);
    wf(s+80,0);wf(s+88,0);
    const int antes=llamadas;
    Ctx c{}; c.r[1]=pila; c.r[3]=s;c.gqr[5]=7u<<16;
    GGSPA4::f_7F3E97DC(c);
    assert(llamadas==antes+1 && c.r[1]==pila);
}
int perfiles=0,muestras=0;
void ensayo(const Equipo& e,u32 modo,int altura,int r=700){
    prepararCaso(e,modo,altura,r);
    const bool aplicar=rodarpsx::activo() && altura>g && altura<=2000.f;
    float previsto=r,v=-g;
    for(int n=1;n<=32;n++) {
        paso(n-1);
        if(aplicar && previsto>r-altura) v=-8*n-4;
        previsto=((previsto-r)+r)+v;
        if(aplicar && n%2==0 && previsto>=r-altura)
            comprobar(previsto,r-16*(n/2)*(n/2+1));
        const bool suelo=previsto < r-altura;
        if(suelo)previsto=r-altura;
        v=(suelo?0:v)-g;
        if(std::abs(real(s+68)-previsto)>0.01f || std::abs(real(s+84)-v)>0.01f) {
            printf("Perfil %d, altura %d, n %d, y %f, v %f, radio %f, suelo %f, techo %f, flags %08x, contacto %d\n",
                  rodarpsx::activo(),altura,n,real(s+68),real(s+84),real(s+116),real(s+208),real(s+212),rd32(s+260),rd8(s+218));
        }
        comprobar(real(s+68),previsto);comprobar(real(s+84),v);
        comprobar(real(s+208),-altura);comprobar(real(s+212),6000);
        assert(rd8(s+218)==int(suelo));
        ++muestras;
        if(suelo){
            paso(n);
            comprobar(real(s+68),previsto);
            assert(rd8(s+218)==1);comprobar(real(0x805b0a60),-altura);
            ++perfiles;
            return;
        }
    }
    abort();
}
void exclusiones(){
    // Full control and collision path. Each negative case starts 1500 above
    // valid geometry, with contact set and all the normal movement fields.
    for(int i=0;i<34;i++){
        prepararCaso(equipos[0],carrera,1500);
        float v=-g;
        switch(i) {
            case 0:wr32(s+2628,0x7F3E78B4u);break; // ledge drop
            case 1:wr32(s+2628,0x7F3D02F4u);break; // roll
            case 2:wr32(s+2628,0x7F3D2DECu);break; // wall
            case 3:wr32(s+2628,0x7F3E806Cu);break; // fatal landing
            case 4:wr32(s+2628,0);break;
            case 5:wr32(s+1320,0xffu);break;
            case 6:wr32(s+2764,0x805b08b8u);break;
            case 7:wr32(s+3980,1);break;
            case 8:wr32(pad+4,0);break;
            case 9:wr32(s+1024,2);break;
            case 10:wr8(s+218,0);break;
            case 11:wr8(s+218,2);break;
            case 12:wf(s+84,v=-123);break;
            case 13:wf(s+84,v=45);break;
            case 14:wr32(s+2668,0x02000000);break;
            case 15:wr32(s+2668,0x10);break;
            case 16:wr16(slot+300,6);break;
            case 17:wr32(s+1032,0);break;
            case 18:menu=true;break;
            case 19:region=false;break;
            case 20:pausa=true;break;
            case 21:cine=true;break;
            case 22:juego=false;break;
            case 23:pared=true;break;
            case 24:mundo=false;break;
            case 25:radio=true;break;
            case 26:vista=true;break;
            case 27:ventana=true;break;
            case 28:lado=1;break;
            case 29:settings::get().buttonLayout=1;break;
            case 30:wr16(celda+22,0);break; // no floor
            case 31:wf(s+208,500);break;
            case 32:wr32(s+500,1);break;
            case 33:wf(anim+124,1100);break;
        }
        paso(0);
        comprobar(real(s+68),700+v);
        comprobar(real(s+84),v-g);
        assert(rd8(s+218)==0);
        settings::get().buttonLayout=0;lado=0;mundo=true;menu=false;
        juego=true;region=true;pausa=false;cine=false;pared=false;radio=false;vista=false;ventana=false;
    }
    // A changed floor, external impulse or forced hand-off must not be
    // reinterpreted as a second PSX step. The previous PAL speed persists.
    if(rodarpsx::activo())for(int i=0;i<5;i++){
        prepararCaso(equipos[0],carrera,1500);
        paso(0);comprobar(real(s+68),688);
        float v=-12-g;
        if(!i) plano(0,-1400);
        if(i==1) wf(s+84,v=-112.f);
        if(i==2) wr32(s+2764,0x805b08b8u);
        if(i==3) wr32(s+2628,0x7F3E78B4u);
        if(i==4) wf(0x805b0a60,123);
        paso(1);
        comprobar(real(s+68),688+v);comprobar(real(s+84),v-g);
    }
    // Same control used by a different caller must stay unmodified.
    prepararCaso(equipos[0],carrera,1500);
    Ctx c{}; c.r[1]=pila;c.r[3]=s+64; c.gqr[5]=7u<<16;
    c.lr=0x7f3e9e70u;
    GGSPA4::f_7F01B918(c);
    comprobar(real(s+68),700-g);
    // Compare the entire guest actor before/after one repeated frame.
    prepararCaso(equipos[0],carrera,1500);
    for(int i=0;i<5;i++)paso(i);
    u8 guardado[4096], siguiente[4096];
    memcpy(guardado,g_base+s,sizeof guardado);
    paso(5);
    memcpy(siguiente,g_base+s,sizeof siguiente);
    paso(6);paso(7);
    memcpy(g_base+s,guardado,sizeof guardado);
    paso(5);
    assert(memcmp(siguiente,g_base+s,sizeof siguiente)==0);
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    preparar();
    mapa();
    for(const auto& e:equipos) for(u32 modo:{carrera,avance,retroceso})
        for(int altura:{0,1,100,115,116,250,352,500,700,1400,1999,2000,2001,3200,6400}) ensayo(e,modo,altura);
    for(int h=0;h<=2001;h++) ensayo(equipos[0],carrera,h,500);
    exclusiones();
    printf("Perfil %d. Desniveles %d. Actualizaciones %d\n",rodarpsx::activo(),perfiles,muestras);
    munmap(g_base,1ull<<32);
}
