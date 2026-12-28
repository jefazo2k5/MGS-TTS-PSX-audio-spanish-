#include <bit>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include <sys/mman.h>
#ifndef __clang__
#define __builtin_rotateleft32(x,n) std::rotl((x),int(n))
#endif
#include "funcs.h"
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
bool fnEntry(Ctx&,u32,u32){abort();}
u32 siguiente=0;
void strayJump(Ctx&,u32,u32){abort();}
}
#include "incluir.inc"

namespace rt {
using namespace GGSPA4;
constexpr u32 actor=0x80700000, tabla=0x7f4830f0u, local=0x80569c60u, global=0x80566590u;
struct Resultado {
    int hp;
    u32 accion;
    u8 mem[4900];
    bool operator==(const Resultado&) const = default;
};
Resultado caso(bool psx,int modo,int punto,u32 mascara,int vida,int previo,int veto,int uno=0) {
    std::memset(g_base+actor,0,4900);
    const u32 g=global+(uno?0x1b68:0), l=local+(uno?0x1c00:0);
    wr32(0x7F47D798,g); wr32(0x7F47D7A0,l);
    wr32(0x805A0C20u,veto==1?150:4);
    wr8(l+0xc4,veto==2?2:0);wr8(l+0x126,veto==3?16:0);
    wr32(g+0x15e4,veto==4?1:0);wr16(l+0xb4,vida); wr16(l+0xb6,7);
    Ctx c{}; c.r[1]=0x81500000;
    c.r[3]=actor+16; c.r[4]=vida;c.r[5]=veto==5?9:7;c.r[6]=6000;
    f_7F1BA0C8(c);
    assert(rd16(actor+3844)==vida);
    wr16(actor+3844,previo);
    wr32(actor+3888,0x80900000u);
    u32 t=actor+(punto<3?928+punto*192:punto<11?1600+(punto-3)*192:punto==11?3392:16);
    c.r[3]=t;c.r[5]=veto==6?0x10000000u:0;c.r[6]=mascara;
    f_7F00D2F8(c);
    assert(rd32(t+148)==mascara);
    wr32(t+156,1);
    if(veto==7)wr16(l+0xb6,10);
    if(veto==8)wr32(0x7f47d7a0u,0);
    c.r[3]=actor;siguiente=0;
    if(modo==0)(psx?f_7F2068D8:ref_7F2068D8)(c);
    if(modo==1)(psx?f_7F1FED7C:ref_7F1FED7C)(c);
    if(modo==2)(psx?f_7F1FDE0C:ref_7F1FDE0C)(c);
    assert(c.r[1]==0x81500000);
    Resultado resultado={s16(rd16(actor+3844)),siguiente};
    memcpy(resultado.mem,g_base+actor,sizeof(resultado.mem));
    return resultado;
}
int run() {
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    for(u32 j=0;j<4;j++) {
        const u32 p=0x80a00000+512*j;wr32(tabla+24+4*j,p);
        for(u32 k=0;k<8;k++){wr32(p+8*k,100+k);wr8(p+8*k+4,k);}
    }
    unsigned golpes=0,distintos=0,controles=0;
    for(int modo=0;modo<3;modo++)for(int p=modo==2?12:0;p<=12;p++)
    for(int h:{2000,3000,4000})for(int resto=h;resto>=1000;resto-=1000)
    for(unsigned arma:{8u,16u,0x40000u})for(int slot:{0,1}) {
        auto actual=caso(true,modo,p,arma,h,resto,0,slot);
        auto anterior=caso(false,modo,p,arma,h,resto,0,slot);
        int esperado=resto-(arma==16u?4000:1000);
        if(actual.hp!=esperado || (modo==0 && p<12 && (actual.accion!=(esperado>0?0x7f2041dcu:0x7f2018e0u)))){
            fprintf(stderr,"modo %d blanco %d arma %x resto %d obtenido %d esperado %d accion %x\n",modo,p,arma,resto,actual.hp,esperado,actual.accion);abort();
        }
        ++golpes;distintos+=actual.hp!=anterior.hp;
        for(int veto=1;veto<=8;veto++){
            assert(caso(true,modo,p,arma,h,resto,veto,slot)==caso(false,modo,p,arma,h,resto,veto,slot));
            ++controles;
        }
    }
    for(int modo=0;modo<3;modo++)for(int p=modo==2?12:0;p<=12;p++)
    for(unsigned mascara:{2u,4u,0x8000u,0x80000u,0x100u,0x2000u,24u}){
        assert(caso(true,modo,p,mascara,3000,3000,0)==caso(false,modo,p,mascara,3000,3000,0));
        controles++;
    }
    assert(distintos>100);
    printf("Guardias PAL, %u impactos, %u con distinta vida, %u exclusiones intactas\n",golpes,distintos,controles);
    munmap(g_base,1ull<<32);return 0;
}
}
int main(){return rt::run();}
