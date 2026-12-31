#pragma once
#include "estado.h"
#include "fin_psx.generated.h"
#include <algorithm>
#include <cmath>
#include <imgui.h>

// PAL CD1. Geometry and both 4-plane sprites are read from the player's
// own disc during installation. Keep the 320 x 224 playfield in a 4:3 view.
// The native GGSPA4 actor still handles input, sound and the next scene.
namespace rt::fin {
inline void draw() {
    static const bool native=std::getenv("MGS_GAMEOVER_GC")!=nullptr;
    if(native) return;
    const auto s=snapshot();
    const Time t=now();
    if ((!s.actor && t>=s.holdUntil) || (s.actor && t-s.updated>3000)) return;
    auto* dl=ImGui::GetBackgroundDrawList();
    const auto size=ImGui::GetIO().DisplaySize;
    const float h=std::min(size.y,size.x*.75f);
    if(h<=0.f) return;
    dl->AddRectFilled({0,0},size,IM_COL32(0,0,0,255));
    if(!s.actor) return;
    const auto xy=[&](float x,float y) {
        return ImVec2(size.x*.5f+(x-160)*h/240.f,size.y*.5f+(y-112)*h/224.f);
    };
    const Time age=std::max<Time>(0,t-s.start);
    const int fade=s.state<2?255:std::clamp(int(255-(t-s.confirmed)*255/500),0,255);
    if(!fade)return;
    const auto tint=[&](int red,int green,int blue){
        return IM_COL32(red*fade/255,green*fade/255,blue*fade/255,255);
    };
    dl->PushClipRect(xy(0,0),xy(320,224),true);
    // The Spanish executable draws two new segments every three PAL fields.
    int tick=int(std::min<Time>(age/60,68));
    if(s.choice || s.state>=2) tick=68;
    const int last=std::min(119,tick*2);
    const auto uv=ImGui::GetFontTexUvWhitePixel();
    auto triangle=[&](ImVec2 a,ImVec2 b,ImVec2 c,ImU32 ca,ImU32 cb,ImU32 cc){
        dl->PrimReserve(3,3);
        dl->PrimVtx(a,uv,ca);dl->PrimVtx(b,uv,cb);dl->PrimVtx(c,uv,cc);
    };
    for(int i=last;i>=0;--i){
        const auto& g=pal::segmentos[i];
        const int phase=tick*2-i;
        int x=g[0],y=g[1],u=g[2],v=g[3];
        const float k=512.f/std::hypot(float(u-x),float(v-y));
        const int dx=int((u-x)*k),dy=int((v-y)*k);
        if(phase<7){
            const int sign=(i%4==2)?-1:1;
            const int rx=sign*(dx>>(phase+1)),ry=sign*(dy>>(phase+1));
            x+=rx;y+=ry;u+=2*rx;v+=2*ry;
        }
        const int a=std::clamp(phase-8,0,8);
        auto color=[&](int pos){
            const int c=std::max(0,255-std::abs(pos-160)*a/8);
            return tint(128-16*a,c,c);
        };
        ImVec2 p=xy(float(x),float(y)),q=xy(float(u),float(v));
        const float length=std::hypot(q.x-p.x,q.y-p.y);
        if(length>.001f){
            const float m=std::max(1.f,h/224.f)*.5f/length;
            const float nx=(p.y-q.y)*m,ny=(q.x-p.x)*m;
            ImVec2 corners[]={{p.x+nx-ny,p.y+ny+nx},{p.x-nx-ny,p.y-ny+nx},
                              {q.x-nx+ny,q.y-ny-nx},{q.x+nx+ny,q.y+ny-nx}};
            const auto c=color(x),d=color(u);
            triangle(corners[0],corners[1],corners[2],c,c,d);
            triangle(corners[2],corners[3],corners[0],d,d,c);
        }
        if(phase>=8 && phase<=13){
            const int rx=-(dy>>(phase-6)),ry=dx>>(phase-6);
            const ImVec2 outline[]={xy(x-rx,y-ry),xy(u-rx,v-ry),xy(u+rx,v+ry),xy(x+rx,y+ry)};
            const ImVec2 mid=xy((x+u)/2,(y+v)/2);
            for(int j=0;j<4;++j)triangle(outline[j],outline[(j+1)%4],mid,0,0,IM_COL32(0,90,180,fade*3/4));
        }
    }
    if(tick==68){
        const auto elapsed=std::max<Time>(0,t-std::max(s.changed,s.start+4080));
        const int phase=s.state>=2?32:int((elapsed/40)%64);
        for(unsigned option=0;option<2;++option){
            const int x=option?199:70;
            const int level=option==unsigned(s.choice!=0)?112+3*std::min(phase,64-phase):64;
            const auto& image=pal::botones[option];
            for(int row=0;row<10;++row){
                for(int col=0;col<64;){
                    const int value=image[row*64+col];
                    int end=col+1;
                    while(end<64 && image[row*64+end]==value)++end;
                    const int luma=std::min(255,(value&248)*level/128);
                    if(luma)dl->AddRectFilled(xy(x+col,126+row),xy(x+end,127+row),tint(0,luma,luma));
                    col=end;
                }
            }
        }
    }
    dl->PopClipRect();
}
}
