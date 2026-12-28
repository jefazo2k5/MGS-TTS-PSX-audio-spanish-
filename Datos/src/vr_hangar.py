"""Activa la pista alternativa exclusivamente en builds con la marca VR preparada."""
def cabecera(b,src):
    marca=src/'source/discovery.generated'
    if not marca.exists():return b
    if not marca.read_bytes().startswith(b'VR_055F_7530\n'):raise ValueError('Firma de Discovery no válida')
    def cambia(anterior,nuevo):
        nonlocal b
        if b.count(anterior)!=1:raise ValueError('Versión del mezclador no reconocida')
        b=b.replace(anterior,nuevo)
    antes=b'{0x000558u, 1u, 3740u, L"00023.wav"},'
    cambia(antes,antes+b'\n    {0x00055Fu, 1u, 7530u, L"00023_vr.wav"},')
    cambia(b'#include "runtime.h"',b'#include "runtime.h"\n#include "gc_state_live.h"\n#include <utility>')
    pos=b' if(c.lr==0x7F249580u)slot->actor=c.r[31];'
    cambia(pos,pos+b'''
 const auto id=slot->id;
 // 0558 is requested by the fast branch only. 055F contains the same answer
 // followed by the VR line. Preserve 0558 for completed games or missing data.
 if(id==0x558u && c.lr==0x7F249580u && discNumber()==0){
  constexpr std::array<uint32_t,1> key{0x11800000u};
  const auto state=gcstate22::capture(key,gcstate_live22::byte);
  if(state.cells.size()==1 && state.cells[0].status==gcstate22::Status::Known && state.cells[0].value==0){
   const auto* ext=find(0x55Fu);
   if(ext&&loadWave(*ext,slot->prepared)){
    slot->prepared.current=ext;
    c.r[3]=slot->id=ext->id;
   }else slot->prepared=Playback{};
  }
 }''')
    from vr_texto import cabecera as texto, FIRMA
    return texto(b,marca.read_bytes()[len(FIRMA):])

def pausas(b,src):
    marca=src/'source/pausas.generated'
    if not marca.exists():return b
    antes=b'{0x00195Eu, 1u, 31808u, L"00224.wav"},'
    if marca.read_bytes()!=b'1970_2335_1980_6326\n' or b.count(antes)!=1:
        raise ValueError('Firma de pausas inesperada')
    return b.replace(antes,antes+b'''
    {0x001970u, 1u, 2335u, L"pausa_1970.wav"},
    {0x001980u, 1u, 6326u, L"pausa_1980.wav"},''')
