#pragma once
// MGS_DEMO_DIRECT_V3: PAL-only, external PCM, native timeline untouched.
// Derived from the MASTER's verified DEMO signature recognition. No OGG or guest ring writes.
#include "runtime.h"
#include <SDL3/SDL_filesystem.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <vector>
namespace rt::demodirect {
inline constexpr u32 fill=0x7F0110D4u, init=0x7F011218u, destroy=0x7F010CBCu, sizefn=0x7F13A6C0u;
inline constexpr u32 soundBase=0x8020E180u, soundStride=212, streamBase=0x8021A070u, streamStride=268;
inline constexpr u32 vpbBase=0x801FEB00u, vpbStride=556, pbBase=0x801F5E00u, pbStride=244;
inline bool isHook(u32 a){return a==fill||a==init||a==destroy||a==sizefn;}
inline bool enabled(){static bool b=envFlag("MGS_DEMO_DIRECT")&&!envFlag("MGS_DEMO_EXTERNAL");return b&&gameSym("AXInit")==0x8003167Cu;}
inline const u8* mem(u32 a,u32 n){if(a<0x80000000u||a>=0x82000000u||n>0x82000000u-a)return nullptr;return physPtr(a&0x1fffffffu,n);}
inline u32 be(const u8* p){return (u32(p[0])<<24)|(u32(p[1])<<16)|(u32(p[2])<<8)|p[3];}
inline u32 le(const u8* p){return u32(p[0])|(u32(p[1])<<8)|(u32(p[2])<<16)|(u32(p[3])<<24);}
inline u16 be16(const u8* p){return (u16(p[0])<<8)|p[1];}
inline u16 le16(const u8* p){return u16(p[0])|(u16(p[1])<<8);}
inline u32 word(u32 addr){auto p=mem(addr,4);return p?be(p):0;}
inline bool slot(u32 a,u32 base,u32 stride,u32 count){return a>=base&&a-base<stride*count&&(a-base)%stride==0;}
inline std::filesystem::path root(int disc=discNumber()){if(disc!=0&&disc!=1)return {};const char* p=SDL_GetBasePath();if(!p||!*p)return {};return std::filesystem::path(std::u8string(p,p+std::strlen(p)))/"user"/"demo_audio"/(disc==0?"DVD1":"DVD2");}
inline bool load(const std::filesystem::path& p,std::vector<u8>& b,size_t max){
 std::ifstream f(p,std::ios::binary|std::ios::ate);if(!f)return false;auto len=f.tellg();if(len<=0||static_cast<unsigned long long>(len)>max)return false;
 b.resize(static_cast<size_t>(len));f.seekg(0);return bool(f.read(reinterpret_cast<char*>(b.data()),static_cast<std::streamsize>(b.size())));
}
struct Signature{u32 id;std::vector<u8> bytes;};
inline std::vector<Signature> readDiscSignatures(int disc){
    std::vector<Signature> out;
    std::vector<u8> b;
    auto r=root(disc);
    if(r.empty()||!load(r/"signatures.bin",b,4*1024*1024)||b.size()<12||memcmp(b.data(),"MGSDEM01",8))return {};
    u32 count=le(b.data()+8);
    if(count>(disc==0?98u:384u))return {};
    size_t pos=12;
    for(u32 i=0;i<count;++i){
        if(pos+8>b.size())return {};
        u32 id=le(b.data()+pos),len=le(b.data()+pos+4);
        pos+=8;
        if(!id||id>0xffffffu||len<64||len>8192||pos+len>b.size())return {};
        if(memcmp(b.data()+pos,"OggS",4))return {};
        for(const auto& item:out) if(item.id==id)return {};
        out.push_back({id,std::vector<u8>(b.begin()+pos,b.begin()+pos+len)});
        pos+=len;
    }
    if(pos!=b.size())return {};
    logf("demodirect","MGS_DEMO_DIRECT_V3 SIGNATURES %u DVD%d",unsigned(out.size()),disc+1);
    return out;
}
inline const std::vector<Signature>& signatures(int disc=discNumber()){
    static const std::vector<Signature> empty;
    if(disc==0){static const auto first=readDiscSignatures(0);return first;}
    if(disc==1){static const auto second=readDiscSignatures(1);return second;}
    return empty;
}
inline bool allowed(u32 id){static const char* only=std::getenv("MGS_DEMO_DIRECT_ID");if(!only||!*only)return true;char* end=nullptr;auto x=std::strtoul(only,&end,16);return end&&!*end&&x==id;}
// PCM RIFF, exactly stereo 32 kHz signed 16-bit. No compressed decoder in the runtime.
inline bool loadWav(int disc,u32 id,std::vector<s16>& pcm){char name[32];std::snprintf(name,sizeof(name),"demo_%06X.wav",id);auto r=root(disc);std::vector<u8> b;if(r.empty()||!load(r/"WAV"/name,b,256u*1024u*1024u))return false;
 if(b.size()<44||memcmp(b.data(),"RIFF",4)||memcmp(b.data()+8,"WAVE",4)||size_t(le(b.data()+4))+8!=b.size())return false;
 bool fmt=false,got=false;size_t data=0,bytes=0;
 for(size_t p=12;p+8<=b.size();){u32 n=le(b.data()+p+4);size_t q=p+8;if(n>b.size()-q)return false;
  if(!memcmp(b.data()+p,"fmt ",4)){if(fmt||n<16||le16(b.data()+q)!=1||le16(b.data()+q+2)!=2||le(b.data()+q+4)!=32000||le(b.data()+q+8)!=128000||le16(b.data()+q+12)!=4||le16(b.data()+q+14)!=16)return false;fmt=true;}
  if(!memcmp(b.data()+p,"data",4)){if(got||!n||n%4)return false;got=true;data=q;bytes=n;}
  p=q+n+(n&1u);if(p>b.size())return false;
 }
 if(!fmt||!got)return false;
 pcm.resize(bytes/2);for(size_t i=0;i<pcm.size();++i)pcm[i]=static_cast<s16>(le16(b.data()+data+i*2));return true;
}
struct State{int disc=-1;u32 obj=0,handle=0,id=0,container=0;std::vector<s16> pcm;size_t cursor=0;bool started=false,eof=false;unsigned waitFrames=0;};
inline State state;
inline u32 candidate=0;
inline int observedDisc=-1;
inline std::array<u32,2> voices{};
inline int firstMs=5;
inline bool mixed=false,framePaused=false;
inline void close(const char* why){if(state.obj)logf("demodirect","CLOSE DVD%d id=%06X frames=%u/%u reason=%s",state.disc+1,state.id,unsigned(state.cursor),unsigned(state.pcm.size()/2),why);state=State{};candidate=0;voices={};firstMs=5;mixed=false;}
inline bool firstFill(u32 obj){auto p=mem(obj,0xcc);if(!p||be(p+0x30)!=1)return false;u32 base=be(p+0xc8),cap=be(p+0xb8),chunk=be(p+0x40);return cap>0&&cap<=4*1024*1024&&chunk>0&&chunk<=8192&&cap%chunk==0&&mem(base,cap)&&be(p+0xbc)==0&&be(p+0xc0)==base&&be(p+0xc4)==base&&!be(p+0xb0);}
inline void trace(Ctx& c,u32 addr){
 if(!enabled()||!isHook(addr))return;
 const int disc=discNumber();
 if(observedDisc!=disc){close("disc-change");observedDisc=disc;}
 if(disc!=0&&disc!=1)return;
 if(addr==init||addr==destroy){if(state.obj&&state.obj==c.r[3])close(addr==init?"init":"destroy");if(candidate==c.r[3])candidate=0;return;}
 if(addr==fill){candidate=(!state.obj&&firstFill(c.r[3]))?c.r[3]:0;return;}
 if(addr!=sizefn||c.lr!=0x7F011178u||!candidate||candidate!=c.r[31]||state.obj)return;
 u32 obj=candidate,payload=c.r[4];candidate=0;if(!firstFill(obj)||payload<16)return;auto h=mem(payload-16,16);if(!h||be(h)!=0x81u)return;u32 total=be(h+4),len=be(h+12);if(total<16||len<64||len>8192||len>total-16||total-16>word(obj+0xb8))return;auto p=mem(payload,len);if(!p||memcmp(p,"OggS",4))return;
 const Signature* match=nullptr;for(const auto& e:signatures(disc))if(e.bytes.size()==len&&!memcmp(e.bytes.data(),p,len)){if(match){logf("demodirect","AMBIGUOUS %06X/%06X; original",match->id,e.id);return;}match=&e;}
 if(!match||!allowed(match->id))return;
 u32 handle=word(obj+0x44),container=word(obj+0x38);if(!handle||!container){logf("demodirect","NO NATIVE HANDLE %06X; original",match->id);return;}
 std::vector<s16> pcm;if(!loadWav(disc,match->id,pcm)){logf("demodirect","NO VALID WAV %06X; original",match->id);return;}
 state.disc=disc;state.obj=obj;state.handle=handle;state.id=match->id;state.container=container;state.pcm=std::move(pcm);logf("demodirect","ARM DVD%d id=%06X handle=%08X frames=%u",state.disc+1,state.id,state.handle,unsigned(state.pcm.size()/2));
}
// PAL main.dol 41dc43d7...: 800502F0 maps logical handle -> sound slot; 80054084 maps stream handle -> slot;
// 80054958/80054B30 use stream+0x20 as AXVPB; 80033330 maps AXVPB index -> DSP AXPB.
inline u32 pbFor(u32 stream){if(!slot(stream,streamBase,streamStride,8))return 0;auto s=mem(stream,streamStride);if(!s||!be(s)||!be(s+0xdc)||!be(s+0x20))return 0;u32 v=be(s+0x20);if(!slot(v,vpbBase,vpbStride,64))return 0;auto p=mem(v,vpbStride);if(!p)return 0;u32 index=be(p+0x18);if(index>=64||index!=(v-vpbBase)/vpbStride)return 0;u32 pb=pbBase+pbStride*index;if(be(p+0x13c)!=pb)return 0;auto a=mem(pb,pbStride);if(!a||be(a+4)!=pb)return 0;return pb&0x1fffffffu;}
inline bool resolve(std::array<u32,2>& out){out={};if(!state.obj||word(state.obj+0x44)!=state.handle||word(state.obj+0x38)!=state.container||word(state.obj+0x30)!=1)return false;u32 snd=soundBase+(state.handle&63u)*soundStride;auto p=mem(snd,soundStride);if(!p||p[0xd0]!=1||be(p)!=state.handle)return false;u32 streamHandle=be(p+4);if(!streamHandle)return false;u32 s=0;for(u32 i=0;i<8;i++){u32 a=streamBase+i*streamStride;if(word(a)==streamHandle&&word(a+0xdc)){if(s)return false;s=a;}}if(!s)return false;u32 pair=word(s+0x18);if(!slot(pair,streamBase,streamStride,8)||pair==s||word(pair+0x18)!=s)return false;auto q=mem(s,streamStride),t=mem(pair,streamStride);if(!q||!t||be16(q+0x104)!=be16(p+0xc4)||be16(t+0x104)!=be16(p+0xc4))return false;out={pbFor(s),pbFor(pair)};return out[0]&&out[1]&&out[0]!=out[1];}
inline void frameBegin(){voices={};firstMs=5;mixed=false;framePaused=false;if(!enabled()||!state.obj)return;if(discNumber()!=state.disc){close("disc-change");return;}if(!resolve(voices)){voices={};if(state.started||++state.waitFrames>400)close("native-handle-unavailable");return;}framePaused=gamePaused();}
// Called only for a native voice that is running, after its per-ms parameter updates.
// Its decoding, resampling, address advancement and all native state remain intact.
inline bool muteVoice(u32 pb,int ms){if(!state.obj||!voices[0]||!voices[1])return false;pb&=0x1fffffffu;if(pb!=voices[0]&&pb!=voices[1])return false;firstMs=std::min(firstMs,ms);return true;}
// Host mixer only: add PCM once per 5 ms AX output, never to the OGG/DEMO ring.
inline void mix(s32* l,s32* r,int n){if(mixed||!state.obj||!voices[0]||!voices[1]||framePaused||firstMs>=5)return;mixed=true;if(!state.started){state.started=true;logf("demodirect","PLAY DVD%d id=%06X PCM32K frames=%u PB=%08X/%08X",state.disc+1,state.id,unsigned(state.pcm.size()/2),voices[0],voices[1]);}
 const size_t frames=state.pcm.size()/2;for(int i=firstMs*32;i<n&&state.cursor<frames;++i,++state.cursor){l[i]+=state.pcm[2*state.cursor];r[i]+=state.pcm[2*state.cursor+1];}
 if(state.cursor==frames&&!state.eof){state.eof=true;logf("demodirect","WAV_EOS id=%06X frames=%u; native remains silent until close",state.id,unsigned(frames));}
}
inline void reset(){close("save-state-load");observedDisc=-1;}
}
