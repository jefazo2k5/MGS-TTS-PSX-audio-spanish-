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
#include "funcs.h"
#include "danos_psx.generated.h"
namespace rt {
u8* g_base;
GuestFn* g_callTab=nullptr;
u32 g_callBase=0,g_callBytes=0;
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
void dispatch(Ctx&,u32 target){printf("dispatch %x\n",target);abort();}
void strayJump(Ctx&,u32 t,u32 pc){printf("salto %x a %x\n",pc,t);abort();}
bool fnEntry(Ctx&,u32,u32){return false;}

constexpr u32 snake=0x80700000, blanco=snake+1712, vida=snake+1922, pila=0x81600000,
              guardia=0x80710000, matriz=0x80720000, bala=0x80730000, ataque=bala+432,
              menu=0x80740000, pad=0x80741000, objeto=0x80750000, estado=0x80760000;
u32 slot=0x80566590, local=0x80569C60;
u32 velocidad;
void externa(Ctx& c,u32 addr) {
    u32 r3=0;
    switch(addr) {
        case 0x7F214A94:r3=estado;break;
        case 0x7F0FBBC0:r3=bala;break;
        case 0x7F1006BC:
            if(c.r[4]==bala+48){
                velocidad=u32(c.f[2]);
                assert(std::bit_cast<float>(rd32(c.r[3]+4))==-float(velocidad));
            }
            break;
    }
    c.r[3]=r3;
    c.r[4]=0;
}
}
#include "incluir.inc"
namespace rt {
void preparar(u32 d,u32 maximo,u32 n,u32 modo=0) {
    memset(g_base+0x80500000,0,0x100000);
    memset(g_base+snake,0,0x70000);
    velocidad=0;
    wr32(0x7F46D560u,0x43300000u); // sesgo de conversión de u32 a double, 2^52
    wr32(0x80556C68,slot+0x368);wr16(slot+0x36a,1);
    wr32(0x7F47D798,slot);wr32(0x7F47D7A0,local);
    wr16(slot+24,d);wr16(slot+0x124,maximo);wr16(slot+0x122,n);wr16(vida,n);
    wr32(0x805B0B24,snake);wr32(0x805B0B20,snake+64);wr32(0x805577DC,snake+464);
    wr32(0x805B0B04,blanco);
    if(modo==1) wr8(local+0xc4,2);
    if(modo==2) wr8(local+0x126,16);
    if(modo==3) wr32(slot+0x15e4,1);
    if(modo==4) wr32(0x805577DC,snake+468);
    if(modo==5) wr32(0x7F47D7A0,local+4);
    wr32(blanco+156,1);wr32(blanco+148,0x8000);wr32(blanco+164,snake+1904);
    wr16(snake+1920,1);
    wr32(snake+468,objeto);wr32(objeto+4,objeto+256);wr32(objeto+256+24,4);
    wr32(snake+2764,pad);wr32(menu+132,1);wr32(menu+32,pad);wr32(pad+8,128);
    wr32(0x7F486014,0x7F279FC4);
    wr32(guardia+3892,matriz);wr32(matriz,matriz+32);wr32(guardia+3896,matriz+16);
    wr32(guardia+3900,matriz+8192);wr32(matriz+8192+28,1);
    wr32(estado+1476,0x02000000);
}
void llamar(void(*f)(Ctx&),u32 r3,u32 r4=0,u32 r5=0) {
    Ctx c{};
    c.r[1]=pila;c.r[3]=r3;c.r[4]=r4;c.r[5]=r5;
    f(c);
}
void trayectoria(u32 largo,u32 paso) {
    assert(velocidad==paso);
    assert(std::bit_cast<float>(rd32(bala+660))==-float(largo));
    assert(rd16(bala+758)==largo/paso+1);
    assert(rd16(bala+96)==25 && rd16(bala+98)==50);
}
void impacto(u32 d,u32 maximo,bool vest,u32 modo,bool debil) {
    preparar(d,maximo,maximo,modo);
    wr32(snake+2504,vest?7:0);
    wr32(guardia+3876,debil?0x80000000u:0);
    llamar(GGSPA4::f_7F1D0320,guardia,1);
    const u32 nativo=debil?5:10;
    trayectoria(modo?20000u:10000u,modo?1000u:313u);
    assert(rd32(ataque+148)==0x8000 && rd32(ataque+144)==0x10000000 && rd16(ataque+212)==nativo);
    llamar(GGSPA4::f_7F3CC924,ataque,blanco,snake);
    const u32 psx=(d<=20?64:d==30?96:128)/(vest?2:1);
    const u32 dano=modo?nativo/(vest?2:1):(psx*100+128)/256;
    assert(rd16(vida)==maximo-dano && rd16(slot+370)==dano);
    assert(rd16(ataque+212)==nativo);
    llamar(GGSPA4::f_7F3E854C,snake);
    assert(rd16(slot+0x122)==maximo-dano && rd16(snake+696)==maximo-dano);
    if(!modo){
        const u32 maxpsx=maximo*256/100;
        assert((maxpsx+psx-1)/psx==(maximo+dano-1)/dano);
    }
}
void arma(u32 id,u32 retorno,bool final,u32 hp,u32 veto){
    preparar(30,150,125,veto<6?veto:0);
    wr32(0x805A0C20u,veto==6?150:5);
    wr16(local+0xb4,veto==7?2500:hp);
    wr16(local+0xb6,veto==8?8:7);
    wr16(slot+0x12c,veto==9?1:id);
    if(veto==10)wr16(slot+24,60);
    if(veto==11)wr16(slot+0x124,90);
    const bool rifle=id==4;
    const bool largo=retorno==0x7F37B88C;
    const u32 nominal=rifle?200000:largo?40000:20000;
    Ctx c{};
    c.lr=veto==12?0x7F38AFA8:retorno;
    c.r[1]=pila;c.r[3]=matriz;c.r[4]=rifle?0x4122:(largo?0x2122:0x2022)|u32(final);
    c.r[5]=veto==13?3:2;c.r[6]=25;c.r[7]=5;
    c.r[8]=nominal;c.r[9]=rifle?5500:1000;c.r[10]=id;
    GGSPA4::f_7F3A7FD8(c);
    trayectoria(veto?nominal:rifle?100000:10000,veto?(rifle?5500:1000):final?313:2084);
    assert(rd32(ataque+148)==(1u<<id) && rd32(ataque+144)==0 && rd16(ataque+212)==5);
}
void excluido(u32 tipo){
    preparar(30,150,125);
    if(tipo==0)wr32(guardia+3876,0x10);
    llamar(GGSPA4::f_7F1D0320,guardia,1);
    const u32 nativo=tipo==0?40:10;
    if(tipo==0)trayectoria(20000,1000);
    switch(tipo){
        case 0:assert(rd32(ataque+188)==50);break;
        case 1:wr16(bala+756,0x2603);break; // variante de jefe
        case 2:wr16(bala+756,0x8203);break;
        case 3:wr32(ataque+12,3);break;
        case 4:wr32(ataque+188,18);break;
        case 5:wr32(ataque+184,0);break;
        case 6:wr32(ataque+180,0);break;
        case 7:wr32(ataque+144,0);break;
        case 8:wr32(ataque+148,8);break;
    }
    llamar(GGSPA4::f_7F3CC924,ataque,blanco,snake);
    assert(rd16(vida)==125-nativo && rd16(slot+370)==nativo && rd16(ataque+212)==nativo);
}
void racion(u32 d,u32 maximo,bool automatico,u32 modo,u32 bloqueo) {
    u32 inicio=automatico?0:bloqueo==3?maximo:1;
    preparar(d,maximo,inicio,modo);
    wr32(snake+2504,1);
    if(bloqueo==1){wr32(0x805A3284,1);wr16(slot+0x15b8,2);}
    if(bloqueo==2) wr16(slot+0x36a,0);
    if(!automatico) llamar(GGSPA4::f_7F279F6C,menu);
    llamar(GGSPA4::f_7F3E854C,snake);
    const u32 puntos=modo?(d==10?maximo:maximo/2):(d<=20?150:100);
    const u32 esperado=bloqueo?inicio:(inicio+puntos>maximo?maximo:inicio+puntos);
    assert(rd16(vida)==esperado && rd16(slot+0x122)==esperado && rd16(snake+696)==esperado);
    assert(rd16(slot+0x36a)==u32(bloqueo==1 || bloqueo==3));
    assert(rd16(slot+0x15bc)==u32(!bloqueo));
}
void tiempo(void(*f)(Ctx&),u32 pasos,u32 modo) {
    preparar(30,100,80,modo);
    wr32(snake+260,2);wr32(snake+208,0x3f800000);
    if(f==GGSPA4::f_7F3CD290){wr32(snake+2492,estado);wr32(estado+8,64);}
    llamar(f,snake,1);
    const u32 n=modo?(f==GGSPA4::f_7F3CD290?120:60):pasos;
    assert(rd16(snake+3916)==n);
    for(u32 i=0;i<n;++i){
        llamar(GGSPA4::f_7F3C527C,snake);
        assert(rd16(snake+3916)==n-i-1);
    }
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    int impactos=0,raciones=0,tiempos=0,armas=0;
    for(u32 modo=0;modo<=5;modo++){
        for(u32 d=10;d<=50;d+=10)for(u32 maximo=100;maximo<=300;maximo+=25){
            for(bool vest:{false,true})for(bool debil:{false,true}){
                impacto(d,maximo,vest,modo,debil);impactos++;
            }
            for(bool automatico:{false,true})for(u32 b=0;b<(automatico?3u:4u);b++){
                racion(d,maximo,automatico,modo,b);raciones++;
            }
        }
        tiempo(GGSPA4::f_7F3E3A44,77,modo);tiempos++;
        tiempo(GGSPA4::f_7F3E3C98,77,modo);tiempos++;
        tiempo(GGSPA4::f_7F3E3DBC,77,modo);tiempos++;
        tiempo(GGSPA4::f_7F3E3ED8,77,modo);tiempos++;
        tiempo(GGSPA4::f_7F3E460C,58,modo);tiempos++;
        tiempo(GGSPA4::f_7F3CD290,77,modo);tiempos++;
        tiempo(GGSPA4::f_7F3E47B8,58,modo);tiempos++;
    }
    for(u32 hp:{2000,3000,4000}) for(u32 veto=0;veto<=13;veto++){
        for(u32 origen:{0x7F37B88C,0x7F37B8DC}){
            arma(3,origen,false,hp,veto);
            arma(18,origen,false,hp,veto);
            arma(18,origen,true,hp,veto);
            armas+=3;
        }
        arma(4,0x7F3838DC,false,hp,veto);armas++;
    }
    slot=0x805680F8;local=0x8056B860;
    for(u32 i=0;i<9;i++) excluido(i);
    impacto(30,200,true,0,false);impactos++;
    printf("Correctos %d impactos, %d raciones, %d tiempos, %d tiros de Snake y 9 exclusiones\n",impactos,raciones,tiempos,armas);
    munmap(g_base,1ull<<32);
}
