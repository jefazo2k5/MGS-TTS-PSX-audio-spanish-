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
bool regionChosen(){return true;}
bool gameInPlay(){return true;}
u32 peekGuest32(u32 a){return rd32(a);}
int ajustes;
}
#include "alerta_psx.generated.h"
namespace rt {
bool fnEntry(Ctx& c,u32 addr,u32){
    auto n=rd32(alertapsx::director+60);
    alertapsx::ajustar(c,addr);
    ajustes+=n!=rd32(alertapsx::director+60);
    return false;
}
}
#include "incluir.inc"
namespace rt {
constexpr u32 actor=0x80700000, base=0x80710000, equipo=0x80730000,pila=0x81500000;
constexpr u32 director=0x805a1fc0, grupos=0x80740000, patrulla=0x80741000;
u32 slot=0x80566590;
void inicio(const char* sala, bool hayGuardia, int perfil){
    ajustes=0;
    memset(g_base+0x80500000,0,0x100000);
    memset(g_base+actor,0,0x60000);
    wr32(0x7f47d798,slot);
    Ctx c{}; c.r[1]=pila; c.r[4]=actor+1024;
    strcpy((char*)g_base+c.r[4],sala);
    GGSPA4::f_7F00A978(c);
    assert(strcmp((char*)g_base+slot+48,sala)==0 && c.r[1]==pila);
    wr16(slot+322,1);
    wr32(0x805a0c20,perfil);
    wr32(base+32,director);wr32(director+32,1024);
    wr32(director,1);wr32(director+4,grupos);
    wr32(grupos+4,1);wr32(grupos+8,patrulla);
    wr32(patrulla+4,hayGuardia?1:0);wr32(patrulla+44,actor);
    wr32(actor+916,equipo); wr16(actor+604,1024);
}
void paso(u32 ret,int senal,bool actualizar=true){
    Ctx c{}; c.r[1]=pila;c.r[3]=actor;c.r[31]=0x12abcdef;c.lr=ret;
    wr16(actor+390,senal);
    if(actualizar) GGSPA4::f_7F1D15B4(c);
    assert(c.lr==ret && c.r[31]==0x12abcdef && c.r[1]==pila);
    c.r[3]=base;
    GGSPA4::f_7F216E30(c);
    assert(c.r[31]==0x12abcdef && c.r[1]==pila);
    assert(rd32(director+32)==rd32(slot+1264));
}
int perder(const char* sala,bool hayGuardia,u32 ret,int senal,int perfil,bool lento=false){
    inicio(sala,hayGuardia,perfil);
    wr32(0x805a0c1c,lento?0xffffffffu:0);
    int n=0;
    for(;rd16(slot+322)==1&&n<1000;n++){
        const u32 antes=rd32(director+32);
        paso(ret,senal,hayGuardia);
        assert(rd32(director+32)<antes);
        if(hayGuardia) assert(rd32(director+32)>=rd16(actor+604));
    }
    assert(rd16(slot+322)==2 && rd32(director+32)==0 && rd32(director+60)==1200);
    if(perfil==5 && strcmp(sala,"area03a") && ret!=0x11111111) {
        assert(ajustes==0);
        int e=0;
        while(rd16(slot+322) && e<1200){ e++; paso(ret,0,hayGuardia); }
        if(e!=720) {
           printf("FAIL slot %x evasion %d ajustes %d\n",slot,e,ajustes);
           abort();
        }
        assert(ajustes==1);
        if(!strcmp(sala,"area01a") && hayGuardia && !senal)
            printf("slot=%x persecucion=%d evasion=%d ajustes=%d\n",slot,n,e,ajustes);
    }
    return n;
}
void excepciones(u32 ret){
    inicio("area01a",true,5);
    for(int i=0;i<80;i++) paso(ret,0);
    assert(rd32(director+32)>0 && rd32(director+32)<1024);
    u32 anterior=rd32(director+32);
    paso(ret,3);
    assert(rd32(director+32)>anterior);
    wr32(director+56,1024); paso(ret,0);
    assert(!rd32(director+56) && rd32(director+32)==1024);
    wr32(director+1476,8);
    for(int i=0;i<300;i++) paso(ret,0);
    assert(rd16(slot+322)==1 && rd32(director+32)==1024);
    inicio("area01a",true,5);
    wr32(actor+804,64);
    for(int i=0;i<300;i++) paso(ret,0);
    assert(rd16(actor+604)==1024 && rd32(director+32)==1024);
    inicio("area01a",true,5);
    wr16(slot+322,0); wr16(actor+604,32); wr32(director+32,96);
    paso(ret,0);
    assert(rd16(actor+604)==16 && rd32(director+32)==80 && !rd16(slot+322));
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    int n=0;
    rt::GGSPA4::g_fnFlags[8404]=1;
    for(u32 s:{0x80566590u,0x805680f8u}){
        slot=s;
        for(u32 ret:{0x7F1F97DCu,0x7F35A62Cu}){
            for(const char* sala:{"area01a","area02a","area04a","area06a","area07a",
                                  "area09a","area10a","area21a","area23a","area24a"}){
                int esperado=!strcmp(sala,"area09a")?307:
                    (!strcmp(sala,"area02a")||!strcmp(sala,"area21a"))?204:154;
                assert(perder(sala,false,ret,0,5)==154);
                assert(perder(sala,true,ret,0,5)==esperado);
                assert(perder(sala,true,ret,1,5)==esperado);
                assert(perder(sala,true,ret,0,5,true)==esperado);
                assert(perder(sala,true,ret,2,5)==612);
                n+=5;
            }
            assert(perder("area01a",false,ret,0,2700)==64);
            assert(perder("area01a",true,ret,0,2700)==253);
            assert(perder("area01a",true,ret,0,2700,true)==256);
            assert(perder("area03a",true,ret,0,5,true)==256);
            assert(perder("area01a",true,0x11111111,0,5,true)==256);
            excepciones(ret);
        }
    }
    printf("Persecución. %d secuencias con 154, 204, 307 o 612 ciclos, controles y alertas forzadas correctos.\n",n);
    munmap(g_base,1ull<<32);
}
