#pragma once
#include "estado.h"
#include <algorithm>
#include <cmath>
#include <imgui.h>

namespace rt::fin {
// A vector display. No movie, game textures or external fonts are loaded.
inline void draw() {
    static const bool native=std::getenv("MGS_GAMEOVER_GC")!=nullptr;
    if(native) return;
    const auto s=snapshot();
    const Time t=now();
    if ((!s.actor && t>=s.holdUntil) || (s.actor && t-s.updated>3000)) return;
    auto* dl=ImGui::GetBackgroundDrawList();
    const auto size=ImGui::GetIO().DisplaySize;
    const float k=std::min(size.x/1280.f,size.y/720.f);
    if(k<=0.f) return;
    auto point=[&](float x,float y){return ImVec2(size.x*.5f+(x-640)*k,size.y*.5f+(y-360)*k);};
    auto unit=[](float f){return std::clamp(f,0.f,1.f);};
    const float seconds=float(t-s.start)*.001f;
    dl->AddRectFilled({0,0},size,IM_COL32(0,0,0,255));
    if(!s.actor) return;
    const float fade=s.state>=2 ? unit(1.f-float(t-s.confirmed)/500.f) : 1.f;
    auto ink=[&](float a){return IM_COL32(118,235,222,int(255*fade*unit(a)));};
    auto line=[&](float x,float y,float a,float b,float alpha,float w) {
        dl->AddLine(point(x,y),point(a,b),ink(alpha),w*k);
    };
    float sweep=unit(seconds/2.1f)*1040.f;
    for(int i=0;i<104;++i) {
        float x=float(i)*10.f;
        if(x>sweep) break;
        float y=377.f+24.f*std::sin(x*.23f)*unit(1.7f-seconds);
        line(120+x,377,120+x,y,.68f,2);
        line(120+x,377,130+x,377,.32f,1);
        if(i%4==0) line(120+x,385,120+x,391,.33f,1);
    }
    // Each pair is a point in a 6 x 9 cell. Spaces start another stroke.
    static constexpr const char* glyphs[]={
        "6010010819696434","090210506269 0464","0900366069","60000969 0454",
        "100108195968615010","0006396660","60000969 0454","09005061635404 3469"};
    for(int i=0;i<8;i++) {
        const float u=unit((seconds-.35f-.24f*i)/.45f);
        if(!u) continue;
        const float x=148.f+116.f*i+(i>=4?100.f:0.f), y=226.f-42.f*(1-u)*(1-u);
        const char* p=glyphs[i];
        float px=0,py=0;
        bool pen=false;
        while(*p) {
            if(*p==' ') { ++p; pen=false; continue; }
            const float a=x+12.f*(p[0]-'0'), b=y+12.f*(p[1]-'0');
            if(pen) { line(px,py,a,b,u*.12f,19); line(px,py,a,b,u,7); }
            px=a;py=b;pen=true;p+=2;
        }
    }
    if(s.state==0 && seconds<4.68f) return;
    const float pulse=.77f+.23f*std::cos(float(t-s.changed)*.0147f);
    for(unsigned i=0;i<2;++i) {
        const bool on=i==(s.choice?1u:0u);
        const char* label=i?"SALIR":"CONTINUAR";
        const float center=i?820.f:460.f;
        const float px=36.f*k;
        const float width=ImGui::CalcTextSize(label).x*px/ImGui::GetFontSize();
        auto pos=point(center,475.f);
        pos.x-=width*.5f;
        dl->AddText(ImGui::GetFont(),px,pos,ink(on?pulse:.42f),label);
        if(on) line(center-90,529,center+90,529,pulse,3);
    }
}
}
