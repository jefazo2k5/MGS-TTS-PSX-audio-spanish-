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
int choques=0;
bool pared=false;
void strayJump(Ctx&,u32,u32){abort();}
}
#include "incluir.inc"
#include "mips.h"

namespace rt {
constexpr u32 actor=0x80700000, base=0x80710000, huesos=0x80720000, equipo=0x80730000;
constexpr u32 pos=0x80740000, pila=0x81500000, global=0x805B0A50;
struct Resultado {
    u32 estado, antes, distancia, radio, margen, pruebas;
    bool operator==(const Resultado&) const = default;
};
Resultado caso(bool psx,u32 retorno,int alcance,int angulo,int z,int y,int variante=0){
    memset(g_base+actor,0,1100);
    memset(g_base+base,0,4100);
    memset(g_base+global,0,256);
    choques=0;
    u32 objetivo=global+u32(variante==3)*0x1000;
    u32 sensor=actor+(variante==2 ? 404 : 364);
    wr32(actor+4,pos); wr32(actor+16,base); wr32(actor+916,equipo);
    wr32(base+3892,huesos); wr32(huesos,huesos+128);
    wr16(actor+552,angulo); wr16(actor+556,variante==5 ? 420 : 512);
    wr32(actor+560,alcance); wr32(sensor,objetivo); wr32(sensor+12,pos+200);
    wr32(objetivo,0); wr32(objetivo+4,fbits(float(y))); wr32(objetivo+8,fbits(float(z)));
    wr32(0x805A0C20,variante==1 ? 2700 : 5);
    wr32(0x805A2588,variante==6 ? 0x4000 : 0);
    if(variante==7) wr32(base+3876,0x400);
    if(variante==8) wr32(actor+820,0x10);
    if(variante==9) wr32(0x805B0AD8,0x40);
    if(variante==10) wr32(0x805B0ADC,0x1000);
    if(variante==11) wr16(sensor+28,1);
    if(variante==12){wr32(0x805B0B24,equipo); wr32(equipo+2504,6);}
    if(variante==13) wr32(0x805B0AD0,0x80000000);
    wr32(0x7F47D798,0x80566590);
    Ctx c{}; c.lr=variante==4?0x7F35A604:retorno;
    c.r[1]=pila; c.r[3]=actor; c.r[4]=sensor; c.r[28]=0x1234; c.r[30]=0x5678;
    (psx?GGSPA4::f_7F1D093C:GGSPA4::original)(c);
    assert(c.r[1]==pila && c.r[28]==0x1234 && c.r[30]==0x5678);
    return {rd16(sensor+26),rd16(sensor+30),rd32(sensor+20),rd32(sensor+32),rd32(sensor+36),u32(choques)};
}
void oido(){
    // El selector recibe la posición común de ruido. La tabla de saltos
    // se limita a las entradas 6 (un receptor) y 8 (radio directo).
    constexpr u32 com=0x805a1fc0, foco=0x80556dd4, grupos=0x80750000, patrulla=0x80751000;
    wr32(0x7f483120+(6-3)*4,0x7f213c98);
    wr32(0x7f483120+(8-3)*4,0x7f213cec);
    wr32(0x7f47d798,0x80566590);
    wr32(com,1); wr32(com+4,grupos); wr32(grupos+4,1); wr32(grupos+8,patrulla);
    wr32(patrulla+4,1); wr32(patrulla+44,actor);
    memset(g_base+actor,0,1100);
    memset(g_base+base,0,4100);
    wr32(actor+4,pos); wr32(actor+16,base);
    auto invocar=[](auto fn,u32 objeto){
        Ctx c{}; c.r[1]=pila; c.r[3]=objeto; fn(c);
        assert(c.r[1]==pila);return c.r[3];
    };
    int total=0;
    for(int r:{5000,6000,7000,8000,10000})
    for(int d:{1499,5000,r-1,r,r+1,8001,9999}){
        wr32(actor+564,r);
        wr32(foco+8,fbits(float(d)));
        wr16(com+116,6); wr32(com+120,0);
        wr32(0x80556dd0,1); wr32(pos+160,1);
        invocar(GGSPA4::f_7F215258,com);
        assert(rd8(com+124)==(d<r?0:255));
        assert(rd32(com+120)==u32(d<r?d:0));
        assert(invocar(GGSPA4::f_7F213B60,actor)==u32(d<r?6:0));
        wr32(pos+160,2);
        invocar(GGSPA4::f_7F215258,com);
        assert(rd8(com+124)==255);
        assert(invocar(GGSPA4::f_7F213B60,actor)==0);
        wr16(com+116,8);
        assert(invocar(GGSPA4::f_7F213B60,actor)==u32(d<=r?8:0));
        total+=3;
    }
    printf("Oído. %d casos, receptor por distancia, exclusión por mapa y radio directo correctos.\n",total);
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    wr64(0x7F45E708,dbits(0.5)); wr64(0x7F45E710,dbits(3.0));
    wr32(0x7F4658DC,fbits(3.14159265358979f)); wr32(0x7F4658E0,fbits(2048.f));
    const bool mips=psx::leer();
    int activos=0, distintos=0, preservados=0;
    for(u32 ret:{0x7F1F97CCu,0x7F35A5E8u})
    for(int r:{4000,5000,6000,7000,8000,9600})
    for(int a:{0,511,512,513,2048,3583,3584,3585,4095})
    for(int z:{0,250,251,499,500,501,2200,r-1,r,r+1,r+2000,r+2001,r+r/2})
    for(int y:{-2001,-2000,-1999,0,1999,2000,2001})
    for(int muro:{0,1}){
        pared=muro;
        auto pal=caso(false,ret,r,a,z,y);
        auto nuevo=caso(true,ret,r,a,z,y);
        const int d=int(std::sqrt(double(z)*z+double(y)*y));
        const int delta=a<=2048 ? a : 4096-a;
        const bool prueba=d<=r+2000 && std::abs(y)<=2000 && (d<500 || delta<512);
        const int estado=!prueba ? 0 : pared ? 1 : d<=r ? 3 : 2;
        if(nuevo.estado!=u32(estado) || nuevo.pruebas!=u32(prueba)){
            printf("Error r=%d a=%d z=%d y=%d pared=%d previsto=%d obtenido=%u d=%u pruebas=%u\n",
                   r,a,z,y,muro,estado,nuevo.estado,nuevo.distancia,nuevo.pruebas);
            abort();
        }
        assert(nuevo.antes==nuevo.estado && nuevo.distancia==u32(d));
        assert(nuevo.radio==u32(r) && nuevo.margen==u32(r+2000));
        if(mips){
            // PAL reserva 1 para oclusión. En PSX equivale a 0.
            int estadoPS=nuevo.estado>=2 ? int(nuevo.estado)-1 : 0;
            assert(psx::ver(d,std::abs(y),a,r,muro)==estadoPS);
            if(muro) assert(psx::ver(d,std::abs(y),a,r,2)==estadoPS);
        }
        activos++; distintos+=pal.estado!=nuevo.estado;
        if(r!=6000 || muro || (a!=512 && a!=0 && a!=2048)) continue;
        for(int i=1;i<=13;i++){
            auto original=caso(false,ret,r,a,z,y,i);
            auto fuera=caso(true,ret,r,a,z,y,i);
            if(!(original==fuera)){printf("Variante %d alterada, z=%d a=%d y=%d\n",i,z,a,y);abort();}
            preservados++;
        }
    }
    assert(distintos>100);
    printf("Visión. %d casos adaptados, %d con cambio de estado, %d de control idénticos\n",
           activos,distintos,preservados);
    if(mips) puts("MIPS de PSX verificado con barrera de mapa y obstáculo dinámico.");
    oido();
    munmap(g_base,1ull<<32);
}
