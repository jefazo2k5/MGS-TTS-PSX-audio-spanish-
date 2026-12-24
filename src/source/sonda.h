#pragma once
#include "runtime.h"
#include "rutas.h"
// PAL rev0. Read-only evidence. A nearby command need not be the active one.
namespace rt::psxmap {
inline void observe(Ctx& c, u32 addr) {
 if(addr!=0x7F01055Cu || c.lr!=0x7F249580u || !envFlag("MGS_RADIO_MAP")) return;
 const u32 id=c.r[3];
 logf("psxmap","RADIO_REQ id=%08X actor=%08X dvd=%u",id,c.r[31],unsigned(discNumber()+1));
 psxroutes::match(c.r[31],u32(discNumber()+1),id);
 u32 hits[16]={};unsigned n=0;
 auto probe=[&](u32 ptr){
  if(ptr<0x80000040u || ptr>0x81FFFFC0u || n==16)return;
  auto p=physPtr((ptr-64)&0x1ffffffu,128);if(!p)return;
  for(unsigned j=0;j<=96 && n<16;++j){
   auto b=p+j;
   if(b[0]!=109 && b[0]!=110)continue;
   unsigned k=b[0]==109?2:3;
   if(b[k]!=0x58||b[k+1]!=0xe6||b[k+2]!=1)continue;
   k+=3;k+=(b[k]&128)?2:1;
   if(b[k++]!=10)continue;
   u32 code=u32(b[k])|(u32(b[k+1])<<8)|(u32(b[k+2])<<16)|(u32(b[k+3])<<24);
   if(code!=id)continue;
   u32 a=ptr-64+j;bool seen=false;
   for(unsigned u=0;u<n;++u)if(hits[u]==a)seen=true;
   if(seen)continue;
   hits[n++]=a;u32 h=2166136261u;
   for(unsigned v=0;v<32;++v)h=(h^b[v])*16777619u;
   logf("psxmap","RADIO_NEAR id=%08X hash=%08X",id,h);
  }
 };
 for(int i=4;i<32;++i)probe(c.r[i]);
 const u32 actor=c.r[31];
 if(actor>=0x80000000u && actor<=0x81FFFE80u){
  auto p=physPtr(actor&0x1ffffffu,0x180);
  if(p)for(unsigned j=0;j<0x180;j+=4)
   probe((u32(p[j])<<24)|(u32(p[j+1])<<16)|(u32(p[j+2])<<8)|u32(p[j+3]));
 }
}
}
