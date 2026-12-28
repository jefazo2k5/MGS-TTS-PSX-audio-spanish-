#pragma once
#include "runtime.h"
#include <cstdint>
#include <filesystem>
#include <string>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#endif

namespace rt::historiapsx {
// GGSPA4 loads the PAL REL at 0x7F008000. Offsets verified in conversion/rel.py.
inline constexpr u32 base=0x7f008000u, entrada=base+0x14a168u, retorno=base+0x14a63cu;
struct Pista { unsigned disco; u32 sector, fin, ms; const wchar_t* ruta; };
#include "peliculas_psx.generated.h"

inline bool proyectar(const Pista& p) {
#ifdef _WIN32
    namespace fs=std::filesystem;
    wchar_t exe[32768], root[32768];
    const auto n=GetEnvironmentVariableW(L"MGS_PSX_PLAYER",exe,32768);
    const auto r=GetModuleFileNameW(nullptr,root,32768);
    if (!n || n>=32768 || !r || r>=32768) return false;
    const auto programa=fs::path(exe);
    const auto fichero=fs::path(root).parent_path()/L"user"/L"psx_video"/p.ruta;
    std::error_code ec;
    if(!programa.is_absolute() || !fs::is_regular_file(programa,ec) ||
       !fs::is_regular_file(fichero,ec) || fs::file_size(fichero,ec)==0 || ec) return false;
    std::wstring cmd=L"\""+programa.wstring()+L"\" -hide_banner -loglevel error -nostats -autoexit -fs -sync audio -window_title \"Metal Gear Solid\" -i \""+fichero.wstring()+L"\"";
    STARTUPINFOW si{}; si.cb=sizeof(si);
    PROCESS_INFORMATION pi{};
    if (!CreateProcessW(exe,cmd.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,
                        nullptr,nullptr,&si,&pi)) return false;
    CloseHandle(pi.hThread);
    const auto state=WaitForSingleObject(pi.hProcess,p.ms+30000u);
    DWORD rc=1;
    const bool ok=state==WAIT_OBJECT_0 && GetExitCodeProcess(pi.hProcess,&rc) && rc==0;
    if (state==WAIT_TIMEOUT) { TerminateProcess(pi.hProcess,1); WaitForSingleObject(pi.hProcess,2000); }
    CloseHandle(pi.hProcess);
    return ok;
#else
    (void)p;
    return false;
#endif
}
template<class Reproducir>
inline bool interceptar(Ctx& c,u32 addr,Reproducir reproducir){
    if (addr!=entrada || c.lr!=retorno) return false;
    const u32 a=c.r[3];
    if ((a&3u)!=0 || !isMem1(a) || !isMem1(a+343u)) return false;
    const u32 f=rd32(a+292u), cb=rd32(a+272u);
    if (f>=0x80000000u) return false;
    for(const auto& p:videos) {
        if (!p.disco || p.disco!=unsigned(discNumber()+1) ||
            p.sector!=f || p.fin!=cb) continue;
        const bool ok=reproducir(p);
        logf("narrative","CINE_PSX dvd=%u sector=%08X fin=%08X ms=%u origen=%s",
                p.disco,f,cb,p.ms,ok?"PSX":"GC");
        if (!ok || rd32(a+292u)!=f || rd32(a+272u)!=cb) return false;
        // La vía PAL de -f negativo dispone el actor y ejecuta -p si existe.
        // No invocar otra vez a -p ni cambiar el contador de progreso aquí.
        wr32(a+292u,0xffffffffu);
        return true;
    }
    return false;
}
inline void cine(Ctx& c,u32 addr) {
    if (addr==entrada) interceptar(c,addr,proyectar);
}
}
