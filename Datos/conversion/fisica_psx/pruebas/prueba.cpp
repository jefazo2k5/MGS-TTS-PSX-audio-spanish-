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
#include "fisica_psx.generated.h"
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
    wr32(s+1008,~0u);wr16(s+132,0x3033); // espacio libre, sin captadores ni desniveles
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
void paso(int i){
    wr32(s+2640,i+1);wr32(s+2632,(i+1)*6);wr32(s+2636,i);
    wf(s+80,7.25f);wf(s+88,-3.5f);wf(s+84,2.f);wr8(s+218,1);
    const int antes=llamadas;
    Ctx c{}; c.r[1]=pila; c.r[3]=s;
    GGSPA4::f_7F3E97DC(c);
    assert(llamadas==antes+1 && c.r[1]==pila);
}
}
namespace rt {
int tecleos=0,modos=0,muestras=0;
void ensayo(const Equipo& e,u32 modo,int dir,int alerta) {
    iniciar(e,modo,dir);
    wr16(slot+322,alerta);
    const int n=modo==carrera ? 40 : 54;
    float x=0,z=0;
    for(int i=0;i<n;++i){
        const int t=i/2;
        const Paso p=modo==avance? e.suelo[t] : modo==retroceso?e.vuelta[t] :
                    t<3 ? e.salida[t] : (alerta?e.alerta:e.normal)[t-3];
        wf(anim+116,0.5f+i);wf(anim+124,70.f-i);
        wf(modelo+256,p.x*0.5f);wf(modelo+264,p.z*0.5f);
        Ctx c{}; c.r[1]=pila;c.r[3]=modelo+4;c.r[4]=modelo+256;c.r[5]=modelo+272;
        GGSPA4::f_7F1161A8(c);
        float dx=real(modelo+272),dz=real(modelo+280);
        if(!rodarpsx::activo()){dx=real(anim+116);dz=real(anim+124);}
        x+=7.25f+dx;z+=-3.5f+dz;
        paso(i);
        comprobar(real(s+64),x);comprobar(real(s+72),z);comprobar(real(s+68),0);
        ++tecleos;
    }
    ++modos;
}
void controles(){
    for(u32 n=0;n<40;++n){
        iniciar(equipos[0],carrera,0);
        Ctx c{};c.r[3]=s;c.r[31]=s;c.lr=regreso;
        u32 a=entrada;
        switch(n) {
            case 0:c.r[3]+=4;break;
            case 1:c.r[31]+=4;break;
            case 2:c.lr+=4;break;
            case 3:a+=4;break;
            case 4:juego=false;break;
            case 5:region=false;break;
            case 6:pausa=true;break;
            case 7:cine=true;break;
            case 8:pared=true;break;
            case 9:menu=true;break;
            case 10:radio=true;break;
            case 11:vista=true;break;
            case 12:mundo=false;break;
            case 13:lado=1;break;
            case 14:ventana=true;break;
            case 15:settings::get().buttonLayout=1;break;
            case 16:wr32(s+472,s+88);break;
            case 17:wr32(s+500,1);break;
            case 18:wr8(s+218,0);break;
            case 19:wr32(s+2668,0x02000000);break;
            case 20:wr32(s+2668,0x10);break;
            case 21:wr32(s+2628,0x7f3d02f4);break;
            case 22:wr32(s+2636,1);break;
            case 23:wr32(s+2640,0);break;
            case 24:wr32(s+2632,0);break;
            case 25:wr32(s+2764,0x805b08b8);break;
            case 26:wr32(pad+4,0);break;
            case 27:wr32(s+1024,-1u);break;
            case 28:wr32(s+2480,1);break;
            case 29:wr32(s+1032,0);break;
            case 30:wr16(slot+300,3);break;
            case 31:wr32(s+1320,0);break;
            case 32:wr32(s+464,3);break;
            case 33:wr32(s+468,0);break;
            case 34:wr32(modelo+68,1);break;
            case 35:wf(modelo+36,10);break;
            case 36:wf(anim+124,300);break;
            case 37:wr32(s+468,0x81800000);break;
            case 38:wr32(pad+16,0x800000);break;
            case 39:wr32(s+1320,17);break;
        }
        ajustar(c,a); comprobar(real(s+80),7.25f); comprobar(real(s+88),-3.5f);
        comprobar(real(s+84),2.f);
        settings::get().buttonLayout=0;lado=0;mundo=true;menu=false;
        juego=true;region=true;pausa=false;cine=false;pared=false;radio=false;vista=false;ventana=false;
    }
}
void barridos(){
    const bool activo=rodarpsx::activo();
    for(int i=0;i<4096;i++){
        iniciar(equipos[0],carrera,0,i);
        paso(8);
        comprobar(real(s+72),-3.5f+(!activo ? 70.f : i>=1049 && i<=4096-1049 ? 0.f : 54.5f));
    }
    iniciar(equipos[0],carrera,0);
    wr16(pad+18,4);
    wr32(0x7f46da50,0x43300000);wr32(0x7f46da54,0x80000000);
    wf(0x7f46da74,256);wf(0x7f46da78,127);
    for(int i=-128;i<=127;i++) for(int j=-128;j<=127;j++){
        wr8(pad+22,i+128);wr8(pad+23,j+128);
        Ctx c{};c.r[1]=pila;c.r[3]=pad;
        GGSPA4::f_7F3C2AD0(c);
        const int mayor=std::max(std::abs(i),std::abs(j));
        assert(c.r[3]==u32(std::max(0,mayor-1)*256/127));
        wr32(s+1028,c.r[3]);
        c.r[3]=s;GGSPA4::f_7F3C2EE4(c);
        assert(c.r[3]==u32(mayor<=1?0:mayor<91?1:2));
        if(!c.r[3])continue;
        wr32(s+1320,c.r[3]==2?18:17);
        c.r[3]=s;c.r[31]=s;c.lr=regreso;
        wf(s+80,7.75f);wf(s+88,66.5f);wf(s+84,2.f);
        ajustar(c,entrada);
        const bool cambia=activo && i*i+j*j>=91*91;
        comprobar(real(s+88),cambia?2.f:66.5f);
        comprobar(real(s+84),2.f);
        ++muestras;
    }
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    preparar();
    for(const auto& e:equipos) for(u32 modo:{carrera,avance,retroceso})
        for(int dir=0;dir<4096;dir+=512)for(int alerta:{0,1})ensayo(e,modo,dir,alerta);
    controles();
    barridos();
    printf("Perfil %d. Trayectorias %d, actualizaciones %d, giros 4096, pares 65536, en movimiento %d, exclusiones 40\n",
           rodarpsx::activo(),modos,tecleos,muestras);
    munmap(g_base,1ull<<32);
}
