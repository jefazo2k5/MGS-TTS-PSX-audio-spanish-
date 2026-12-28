namespace rt {
void contacto(u32 zona,bool vest,bool alternativo,u32 veto){
    preparar(30,150,125,veto<4?veto:0);
    wr32(snake+2504,vest?7:0);
    wr32(slot+48,0x61726561);
    wr32(slot+52,veto==4?0x30336100:zona);
    wr16(local+0xb4,3000);wr16(local+0xb6,7);
    wr32(0x805a0c20,veto==5?150:4);
    llamar(GGSPA4::f_7F3EB3A0,snake,0);
    Ctx c{}; c.r[1]=pila;c.r[3]=objeto;c.r[4]=guardia;
    c.r[5]=objeto+4096;c.r[6]=matriz;c.r[7]=veto==6?2000:3000;
    c.r[8]=veto==7?9:7;c.r[9]=6000;c.r[10]=0;
    wr32(guardia+4868,matriz+16);
    GGSPA4::f_7F1D5FEC(c);
    if(alternativo){
        c.r[3]=guardia;c.r[4]=0;c.r[5]=veto==8?2:1;c.r[6]=0;
        c.r[7]=20;c.r[8]=matriz+4096;c.r[9]=matriz+4100;
        GGSPA4::f_7F1D747C(c);
    }else{
        llamar(GGSPA4::f_7F1CF3BC,guardia,veto==8?132:87);
    }
    if(veto==9)wr32(guardia+3992,0);
    const u32 a=guardia+4512;
    assert(rd32(a+164)==a+192 && rd16(a+212)==5 && !rd32(a+148));
    if(veto!=8) assert(rd32(a+144)==0x10000001u);
    llamar(GGSPA4::f_7F00F1F8,a,blanco);
    const u32 perdida=veto?5:13;
    assert(rd16(vida)==125-perdida && rd16(slot+370)==perdida);
    assert(rd16(a+212)==5);
}
void verificar_guardia(u32 id, u32 origen, bool trazadora, u32 hp, u32 modo, u32 punto){
    arma(id,origen,trazadora,hp,0);
    Ctx c{}; c.r[1]=pila;
    c.r[3]=guardia+16;c.r[4]=hp;c.r[5]=7;c.r[6]=6000;
    GGSPA4::f_7F1BA0C8(c);
    assert(rd16(guardia+3844)==hp);
    wr32(guardia+3888,0x80900000u);
    u32 t=guardia+(punto<3?928+punto*192:punto<11?1600+(punto-3)*192:punto==11?3392:16);
    wr32(bala+752,estado+4096);wr32(estado+4096+184,estado+8192);
    llamar(GGSPA4::f_7F00F1F8,ataque,t);
    assert(rd32(t+148)==(1u<<id) && rd32(t+144)==0 && (rd32(t+156)&1));
    if(modo==0)llamar(GGSPA4::f_7F2068D8,guardia);
    if(modo==1)llamar(GGSPA4::f_7F1FED7C,guardia);
    if(modo==2)llamar(GGSPA4::f_7F1FDE0C,guardia);
    assert(s16(rd16(guardia+3844))==int(hp)-(id==4?4000:1000));
}
void verificar_snake(u32 dif, bool vest,u32 maximo,u32 nativo,bool evita){
    preparar(dif,maximo,maximo);
    wr32(snake+2504,vest?7:0);
    wr32(guardia+3876,nativo==5?0x80000000u:0);
    llamar(GGSPA4::f_7F3EB3A0,snake,0);
    assert(rd32(blanco+164)==snake+1904 && rd32(blanco+180)==0x7F3CC924 && rd32(blanco+184)==snake);
    assert(rd32(blanco+148)==0 && rd32(blanco+156)==0 && rd16(vida)==maximo);
    llamar(GGSPA4::f_7F1D0320,guardia,1);
    wr32(bala+752,estado+4096);wr32(estado+4096+184,estado+8192);
    if(evita)wr32(blanco+4,rd32(blanco+4)|0x1000u);
    llamar(GGSPA4::f_7F00F1F8,ataque,blanco);
    u32 original=(dif<=20?64:dif==30?96:128)/(vest?2:1);
    u32 perdida=(original*100+128)/256;
    assert(rd16(vida)==maximo-perdida && rd16(slot+370)==perdida);
    assert(rd16(ataque+212)==nativo);
    llamar(GGSPA4::f_7F3E854C,snake);
    assert(rd16(slot+0x122)==maximo-perdida && rd16(snake+696)==maximo-perdida);
}
}
int main(){
    using namespace rt;
    setbuf(stdout,nullptr);
    g_base=static_cast<u8*>(mmap(nullptr,1ull<<32,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
    assert(g_base!=MAP_FAILED);
    u32 n=0,r=0,g=0;
    for(u32 j=0;j<4;j++) {
        const u32 p=0x80a00000+512*j;wr32(0x7f4830f0u+24+4*j,p);
        for(u32 k=0;k<8;k++){wr32(p+8*k,100+k);wr8(p+8*k+4,k);}
    }
    for(int ranura:{0,1}){
        slot=ranura?0x805680F8:0x80566590;local=ranura?0x8056B860:0x80569C60;
        for(u32 zona:{0x30316100u,0x30326100u,0x30346100u,0x30366100u,0x30376100u,
                      0x30396100u,0x31306100u,0x32316100u,0x32336100u,0x32346100u})
        for(bool vest:{false,true})for(bool alternativo:{false,true})for(u32 veto=0;veto<=9;veto++){
            contacto(zona,vest,alternativo,veto);g++;
        }
        for(u32 d=10;d<=50;d+=10)for(u32 maximo=100;maximo<=300;maximo+=25)
        for(bool vest:{false,true})for(u32 nativo:{5,10})for(bool evita:{false,true}){
            verificar_snake(d,vest,maximo,nativo,evita);n++;
        }
        for(u32 hp:{2000,3000,4000}) for(u32 modo=0;modo<3;modo++)
        for(u32 punto=modo==2?12:0;punto<13;punto++){
            for(u32 origen:{0x7F37B88C,0x7F37B8DC}){
                verificar_guardia(3,origen,false,hp,modo,punto);
                verificar_guardia(18,origen,false,hp,modo,punto);
                verificar_guardia(18,origen,true,hp,modo,punto);
                r+=3;
            }
            verificar_guardia(4,0x7F3838DC,false,hp,modo,punto);r++;
        }
    }
    printf("Integración, %d balas a Snake, %d a guardias y %d pruebas de cuerpo a cuerpo\n",n,r,g);
    munmap(g_base,1ull<<32);
}
