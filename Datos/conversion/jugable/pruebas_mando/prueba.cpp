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
namespace fisicapsx {constexpr u32 entrada=0x7f3c4634;}
namespace historiapsx {constexpr u32 entrada=0xcccccccc;}
namespace psxes {bool isHook(u32){return false;}}
namespace demodirect {bool isHook(u32){return false;}}
}
#include "rodar_psx.h"
#include "alerta_psx.generated.h"
namespace rt {
int consultas=0,ajustes=0;
void traceEnter(Ctx& c,u32 addr) {
    if(addr==rodarpsx::consulta && c.lr!=0x7F3CAFB4u){
        assert(c.lr==0x7F3CF9C8 && c.r[3]==c.r[28]);
        consultas++;
    }
    const u32 n=rd32(alertapsx::director+60);
    alertapsx::ajustar(c,addr);
    ajustes+=(n!=rd32(alertapsx::director+60));
}
}
#include "incluir.inc"
namespace rt {
constexpr u32 snake=0x80700000, mando=0x80720000, superficies=0x80730000,pila=0x81600000,grupo=0x80740000;
void limpiar() {
    memset(g_base+0x80500000,0,0x100000);
    memset(g_base+snake,0,0x50000);
    wr32(0x7F47D798,alertapsx::globales);
    consultas=0; ajustes=0;
}
void carrera(int tick,bool original,int mascara) {
    limpiar();
    juego=!(mascara&1);cine=mascara&2;pared=mascara&4;vista=mascara&8;
    ventana=mascara&16;pausa=mascara&32;radio=mascara&64;region=!(mascara&128);
    mundo=!(mascara&256);menu=mascara&512;lado=(mascara>>10)&1;
    settings::get().buttonLayout=(mascara>>11)&1;
    Ctx c{};
    c.r[1]=pila;c.r[3]=snake;c.r[4]=tick;c.r[28]=0x12345678;
    wr32(0x805B0B24,snake);wr32(0x805B0B20,snake+64);wr32(0x805577DC,snake+464);
    wr32(snake+2628,0x7F3CF688);wr32(snake+2764,mando);wr32(mando+8,0x40);
    wr32(snake+1032,superficies);wr32(snake+1320,1);wr8(snake+218,1);
    if(original){wr16(snake+308,1);wr32(snake+312,0x00caf155);}
    GGSPA4::f_7F3CF688(c);
    bool activo=rodarpsx::activo();
    bool agacha=original||(activo&&mascara==0);
    auto dest=rd32(snake+2628);
    if(tick==1 && !original && (mascara==0 || mascara==4)) printf("mando %d, llamadas %d, postura %08x, auxiliar %u\n",activo,consultas,dest,rd32(snake+2672));
    assert(dest==(agacha?0x7F3D1004u:0x7F3D02F4u));
    assert(rd32(snake+2672)==u32(agacha));
    assert(consultas==int(activo));
    assert(rd32(mando+8)==0x40);
    assert(((rd32(snake+2668)&0x02000000)!=0)==!agacha);
    assert(c.r[1]==pila && c.r[28]==0x12345678);
}
void alerta(int vigilar, int prec, int inicial){
    using namespace alertapsx;
    limpiar();
    Ctx c{};
    c.r[1]=pila;
    wr32(grupo+32,director);wr16(globales+322,2);
    wr32(director+60,inicial);wr32(0x805A0C20,prec);
    const bool aplicar=prec==4&&inicial==1000&&region&&juego;
    const int esperaReal=aplicar?594:inicial;
    const int hasta=vigilar>esperaReal?vigilar:esperaReal;
    int n=0,cambio=0;
    for(;rd16(globales+322)&&n<1500;n++){
        c.r[3]=grupo;
        wr32(director+36,n<vigilar?1:0);
        GGSPA4::f_7F216E30(c);
        if(!cambio&&rd16(globales+322)==3)cambio=n+1;
        assert(c.r[1]==pila);
    }
    if(aplicar) printf("Vigilancia %d, precaución %d, patrulla %d, ajustes %d\n",vigilar,cambio,n,ajustes);
    assert(cambio==hasta+1);
    assert(n==hasta+prec+2 && ajustes==int(aplicar));
    assert(rd16(globales+322)==0);
}
void barandillas(){
    int n=0;
    for(u32 ret:{0x7F3CB4D4u,0x7F3CB058u})
    for(u32 pos:{0x7F3CF178u,0x7F3CF688u})
    for(u32 ang:{0u,1024u,3072u,2049u,2050u,2051u,2055u})
    for(u32 ladoMsg:{0u,1u})
    for(unsigned caso=0;caso<=13;++caso){
        limpiar();
        Ctx c{};
        region=juego=mundo=true;menu=pared=pausa=radio=vista=ventana=false;lado=0;
        cine=caso==1;settings::get().buttonLayout=caso==2;
        c.r[1]=pila;c.r[3]=snake;c.r[4]=caso==3;c.r[5]=grupo;c.lr=caso==4?0:ret;
        wr32(0x805B0B24,snake);wr32(0x805B0B20,snake+64);wr32(0x805577DC,snake+464);
        wr32(snake+2628,caso==5?0x7F3E78B4:pos);
        wr32(grupo+8,mando);wr32(grupo+12,caso==6?9:8);
        wr32(mando,caso==7?1:0);wr32(mando+4,caso==8?3:ladoMsg);
        wr32(mando+8,caso==9?45:ang);wr32(mando+12,caso==10?1:0xFFFFFFFFu);
        wr32(mando+16,caso==11?5:4);wr32(mando+20,caso==12?0x2403:caso==13?3:0x403);
        wr8(snake+218,1);
        GGSPA4::f_7F3CAED8(c);
        assert(c.r[1]==pila && c.r[3]==u32(!rodarpsx::activo() || caso!=0));
        assert(rd32(snake+1072)==0);
        ++n;
    }
    cine=false;settings::get().buttonLayout=0;
    printf("Bordes %d casos correctos\n",n);
}
void forzada(){
    using namespace alertapsx;
    limpiar();
    Ctx c{};
    c.r[1]=pila;c.r[3]=grupo;
    wr32(grupo+32,director);wr16(globales+322,2);
    wr32(director+60,1000);wr32(0x805A0C20,4);
    wr32(director+32,853);
    GGSPA4::f_7F216E30(c);
    assert(ajustes==0 && rd16(globales+322)==1);
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    preparar();barandillas();
    int ensayos=0;
    for(int tick : {0,1,149,150}){
        for(int original=0;original<2;original++){
            for(int i=-1;i<12;i++){
                carrera(tick,original,i<0?0:1<<i);
                ensayos++;
            }
        }
    }
    settings::get().buttonLayout=0;
    printf("Carrera %d casos correctos\n",ensayos);
    alerta(0,4,1000);alerta(700,4,1000);
    alerta(0,5,1000);alerta(0,4,999);
    juego=false;alerta(0,4,1000);juego=true;
    region=false;alerta(0,4,1000);region=true;
    forzada();
    puts("Evasión 7 casos correctos");
    munmap(g_base,1ull<<32);
}
