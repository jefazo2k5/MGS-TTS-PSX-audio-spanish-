"""Adaptación de tiempos GGSPA4 de Rickubik para el generador 1.2.0. Ver pal60/LICENSE.txt."""
from pathlib import Path
import struct,sys,collections
HERE=Path(__file__).with_name('pal60')

def tablas():
    edits=[]; data=[]; floats=[]; seen=set(); counts=collections.Counter()
    for line in (HERE/'timing.txt').read_text('utf8').splitlines():
        if not line or line.startswith('#'):continue
        kind,addr,*args=line.split()
        if addr in seen or int(addr,16)%4:raise ValueError(addr)
        seen.add(addr); counts[kind]+=1
        if kind=='data':
            data.append(f'{{0x{addr}u,0x{args[0]}u,0x{args[1]}u}},')
        elif kind=='word':
            edits.append(f'{{0x{addr}u,1,0,0x{args[0]}u}},')
        elif kind=='imm':
            edits.append(f'{{0x{addr}u,0,{int(args[0])},uint32_t({int(args[1])})}},')
        elif kind in ('f32','f64'):
            op,fmt=(48,'>f') if kind=='f32' else (50,'>d')
            bits=struct.pack(fmt,float(args[1])).hex()
            edits.append(f'{{0x{addr}u,{op},0,0}},')
            floats.append(f'case 0x{addr}u: v=0x{bits}ull; break;')
        else:raise ValueError(kind)
    if counts!=dict(imm=3715,word=57,data=88,f32=649,f64=1):raise ValueError(counts)
    hooks={'before':[],'after':[]}
    for line in (HERE/'eventos.txt').read_text('utf8').splitlines():
        _,when,addr,code=line.split(maxsplit=3)
        hooks[when].append(f'case 0x{addr}u: body += "    {code}\\n"; break;')
    if sum(map(len,hooks.values()))!=47:raise ValueError('Eventos incompletos')
    return '\n'.join(edits),'\n'.join(data),'\n'.join(floats),hooks

def instalar(repo,previo=None):
    changes={}
    def read(name):
        if name in changes:return changes[name]
        if previo is not None:
            import subprocess
            b=previo[name] if name in previo else subprocess.check_output(['git','-C',str(repo),'show','HEAD:'+name])
            return b.decode('utf8').replace('\r\n','\n')
        return (repo/name).read_text('utf8')
    def patch(name,a,b):
        s=read(name)
        if s.count(a)!=1:raise ValueError('Motor incompatible: '+name+' / '+a[:60])
        changes[name]=s.replace(a,b)
    r='src/runtime/'
    g='src/recompiler/'
    edits,data,floats,hooks=tablas()
    patch(g+'image.h','#include <vector>','#include <vector>\n#include <unordered_map>')
    patch(g+'image.h','uint32_t word(uint32_t a) const {','''std::unordered_map<uint32_t,uint32_t> palWords;
    uint32_t word(uint32_t a) const {
        auto i=palWords.find(a);
        return i==palWords.end()? original(a) : i->second;
    }
    uint32_t original(uint32_t a) const {''')
    patch(g+'main.cpp','    Analysis an(img, cfg);','''
    if (region!="GGSPA4") return 2;
    static constexpr struct Edit { uint32_t a; int op,from; uint32_t to; } edits[] = {
'''+edits+'''
    };
    for (auto e:edits) {
        uint32_t w=img.original(e.a), op=w>>26;
        bool uns=op==10 || (op>=24 && op<=29);
        if (!img.isText(e.a) || (e.op>1 && op!=uint32_t(e.op)) ||
            (!e.op && (uns?int(w&65535):int(int16_t(w)))!=e.from)) {
            fprintf(stderr,"PAL 60: unexpected instruction at %08X\\n",e.a); return 1;
        }
        if(e.op<=1) img.palWords[e.a]=e.op ? e.to : ((w&0xffff0000u)|(e.to&65535));
    }
    static constexpr struct Data { uint32_t a,from,to; } words[] = {
'''+data+'''
    };
    for(auto d:words) if (img.original(d.a)!=d.from && !img.isText(d.a)) {
        fprintf(stderr,"PAL 60: unexpected data at %08X\\n",d.a); return 1;
    }
    Analysis an(img, cfg);''')
    # Hash the unchanged guest memory. Otherwise code_patch would fall back to the interpreter.
    patch(g+'emit.cpp','const u32 w = img_.word(a);','const u32 w = img_.original(a);')
    anchor='void loadF(int bits, bool idx, bool upd) {'
    patch(g+'emit.cpp',anchor,anchor+'''
        unsigned long long v=0;
        bool replace=true;
        switch(n.pc) {
'''+floats+'''
        default: replace=false;
        }
        if (replace) {
            if(bits==32) out=fmt("{ const u32 t_ = 0x%08Xu; %s = t_; %s = %s = s2dq(t_); }",unsigned(v),W(D).c_str(),F(D).c_str(),P(D).c_str());
            else out=fmt("%s = bdbl(0x%016llXull);",F(D).c_str(),v);
            return;
        }''')
    anchor=r'if (!n.pre.empty()) body += "    " + n.pre + "\n";'
    def switch(key):return 'switch(n.pc) {\n'+'\n'.join(hooks[key])+'\n        }\n'
    patch(g+'emit.cpp',anchor,switch('before')+anchor+'\n'+switch('after'))
    changes[r+'pal60_clock.h']=(HERE/'reloj.h').read_text('utf8')
    changes[r+'gen.h']=read(r+'gen.h')+'\n#include "pal60_clock.h"\n'
    changes['config/GGSPA4/symbols.txt']=read('config/GGSPA4/symbols.txt')+'\n7F3434CC GameOverUpdate\n7F3439E8 GameOverFree\n'
    changes['config/GGSPA4/hooks.txt']=read('config/GGSEA4/hooks.txt')+'\nhle GameOverUpdate\nhle GameOverFree\n'
    patch(r+'settings.cpp','if (palTiming()) return 50;', 'if (palTiming()) return 60;')
    patch(r+'hw/hw.cpp','fps == 60 ? 60000.0','fps == 60 && !settings::palTiming() ? 60000.0')
    patch(r+'main.cpp','the European release counts 50 frames a second: it runs at 50 Hz, as on a PAL console','GGSPA4 Rebuild PAL 60 Hz')
    for f in ('input','gyro'):patch(r+f+'.cpp','palTiming() ? 1.f / 50.f','palTiming() ? 1.f / 60.f')
    patch(r+'hle_game.cpp','kRollFastSecs * (settings::palTiming() ? 50 : 60)','kRollFastSecs * 60')
    anchor='codepatch::moduleLinked(module, bss);'
    patch(r+'hle_game.cpp',anchor,anchor+'''
    if (module==0x7F008000u && bss==0x8054A180u && c.r[3]) {
        static constexpr struct Word { u32 addr,from,to; } data[] = {
'''+data+'''
        };
        for(auto d:data) if(rd32(d.addr)==d.from) wr32(d.addr,d.to);
    }''')
    menu=r+'gfx/menu.cpp'
    a=read(menu).index('    if (settings::palTiming()) {')
    b=read(menu).index('    if (!settings::kGameHighFps)',a)
    patch(menu,read(menu)[a:b],'''    if (settings::palTiming()) {
        infoRow(text, "60 Hz", "Rebuild PAL 60 Hz", kDim);
        return false;
    }
''')
    for name in ('fin.h','pantalla.h','estado.h'):changes[r+name]=(HERE/name).read_text('utf8')
    changes[r+'fin_psx.generated.h']=(HERE.parent/'source/fin_psx.generated.h').read_text('ascii')
    patch(r+'hle_game.cpp','#include "table.h"','#include "table.h"\n#include "fin.h"')
    patch(r+'hle_game.cpp','void hleAfterLoad() {}','void hleAfterLoad() { fin::reset(); }')
    patch(menu,'namespace rt::gfx {','#include "../pantalla.h"\nnamespace rt::gfx {')
    patch(menu,'    // R2_MENU_AT=<seconds>', '    fin::draw();\n    // R2_MENU_AT=<seconds>')
    if previo is not None:return {n:s.encode("utf8") for n,s in changes.items()}
    for path,s in changes.items():(repo/path).write_bytes(s.encode('utf8'))
    print('PAL 60 Hz · 4510 ajustes, 47 eventos y dos enlaces de fin de partida')

if __name__=='__main__':instalar(Path(sys.argv[1]))
