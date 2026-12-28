#pragma once
// Intérprete parcial del bloque de detección de 6e9a en s00a. La entrada
// siempre procede de los discos locales después de comprobar ambos CD.
// Se modelan el turno activo, el ángulo y las dos consultas de oclusión.
// Termina al escribir 0, 1 o 2. Ninguna instrucción se guarda en la entrega.
namespace psx {
using rt::u32;
using rt::s32;
using rt::s16;
constexpr u32 inicio=0x6f40, fin=0x6ffc;
u32 bloque[(fin-inicio)/4];
bool leer() {
    size_t n=fread(bloque,1,sizeof(bloque),stdin);
    assert(n==0||n==sizeof(bloque));
    return n!=0;
}
int ver(int distancia, int altura, int cara, int radio, int bloqueo) {
    u32 r[32]{};
    constexpr u32 actor=0x5000, mapa=0x6000;
    r[4]=altura; r[16]=actor; r[17]=0; r[18]=distancia;
    r[21]=actor+2962; r[29]=0x10000;
    u32 siguiente=0, consulta=0;
    for(u32 pc=inicio; pc<fin;){
        const u32 op=bloque[(pc-inicio)/4];
        const u32 rs=(op>>21)&31, rt=(op>>16)&31, rd=(op>>11)&31;
        const s32 valor=s16(op);
        const u32 ea=r[rs]+valor;
        const u32 despues=siguiente?siguiente:pc+4;
        const u32 retorno=consulta;
        siguiente=consulta=0;
        switch(op>>26){
            case 0:
                if(!op) break;
                if((op&63)==0x21) r[rd]=r[rs]+r[rt];
                else if((op&63)==0x2a) r[rd]=s32(r[rs])<s32(r[rt]);
                else abort();
                break;
            case 2: siguiente=((op&0x3ffffff)*4)-0xc4380;break;
            case 3: consulta=(op&0x3ffffff)*4;break;
            case 4: if(r[rs]==r[rt]) siguiente=pc+4+4*valor;break;
            case 5: if(r[rs]!=r[rt]) siguiente=pc+4+4*valor;break;
            case 9:r[rt]=ea;break;
            case 10:r[rt]=s32(r[rs])<valor;break;
            case 15:r[rt]=op<<16;break;
            case 33:
            case 35:
                switch(ea){
                    case 0x800e3104:case actor+2960:r[rt]=radio;break;
                    case actor+2956:r[rt]=cara;break;
                    case actor+2958:r[rt]=512;break;
                    case actor+76:r[rt]=mapa;break;
                    case mapa:case mapa+8:r[rt]=1;break;
                    default:abort();
                }
                break;
            case 41:
                assert(ea==actor+2962 && r[rt]<=2);
                return int(r[rt]);
            case 43:assert(ea==0x10010 && r[rt]==4);break;
            default:abort();
        }
        // El resultado de jal se asigna tras su ranura de retardo.
        switch(retorno){
            case 0:break;
            case 94608:{
                int giro=(r[4]-r[5])&4095;
                r[2]=giro<=2048 ? giro : 4096-giro;
                break;
            }
            case 167188:r[2]=bloqueo==1;break;
            case 191692:r[2]=bloqueo==2;break;
            default:abort();
        }
        r[0]=0;
        assert(despues>pc && despues<=fin);
        pc=despues;
    }
    abort();
}
}
