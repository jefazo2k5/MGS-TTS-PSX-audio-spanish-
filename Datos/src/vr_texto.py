"""Línea de Discovery. Sin cambios en la tabla de textos ni el GCX del DVD."""
from hashlib import sha256
import struct

HUELLA='999e0e1a9648331c039a7bd5338de59d9ad8522e6ff7465e4128151aeafe342b'
FIRMA=b'VR_055F_7530\n'
ESPACIO=160


def exigir(ok,msg):
    if not ok:raise ValueError('Discovery, '+msg)


def validar(b):
    exigir(len(b)==142 and sha256(b).hexdigest()==HUELLA,'bloque de mensajes inesperado')
    return b


def generar(codec,radio,evento):
    from historia.gcl import Body, sf
    from Narrativa_S22.darpa_stage_patch import hash24,command,option,block
    n=int.from_bytes(radio[evento+2:evento+4],'big')
    origen=radio[evento+8:evento+2+n]
    exigir(sha256(origen).hexdigest()=='1e2a6a2911ecf509ed7dab00295675da513bacd8340844e139ab9b86db459e8d'
           and origen[:13]==bytes.fromhex('800060ff01005b21caf73b0000') and origen[-2:]==bytes(2),
           'texto o locutor PSX distinto')
    # Los códigos acentuados 1F xx son compartidos. El salto de línea cambia.
    s=origen[13:-2].replace(b'\x80#\x80N',b'\n')+b'\n\0'
    exigir(len(s)<128 and s.count(b'\n')==3 and b'\x80' not in s,'salto de línea desconocido')
    base=0xb04060
    d=codec[base:codec.find(sf.STAMP,base+4)]
    q=sf.parse_gcx_payload(d)
    exigir(q['code_sha256']=='d4c9e3c84df8c582a50382bad3fc5ac7a2d13a4f952057bd22bacaf1b3634ca1',
           'código de la conversación diferente')
    def cuerpo(proc):
        off,=[r['offset'] for r in q['procedure_table'] if r['hash']=='05'+proc]
        fin=min(r['offset'] for r in q['procedure_table'] if r['offset']>off)
        return Body(d[q['code_offset']+off:q['code_offset']+fin])
    # Primer parlamento de Snake, misma presentación y opción m, cadena en línea.
    inicial=cuerpo('29f502')
    rapido=cuerpo('c97258')
    def mensajes(b):
        voz,=[k for k in b.by if b.ident(k)==bytes.fromhex('58e601')]
        grupo,=[k for k in b.kids[voz] if b.by[k][1]>>4==8]
        m,n,fin=b.kids[grupo]
        exigir(b.bytes(fin)==bytes(1) and b.ident(m)==b.ident(n)==bytes.fromhex('eb913b'),
               'orden de los rótulos PAL distinto')
        return m,n
    u,_=mensajes(inicial)
    args=[inicial.bytes(k) for k in inicial.kids[u][:3]]
    exigir(args==[hash24(0xb7f564),hash24(0xeeef74),b'\xc1'],'retrato de Snake no reconocido')
    nuevo=command(inicial.ident(u),args,[option('m',bytes([7,len(s)])+s)])
    x,y=mensajes(rapido)
    comandos=[rapido.bytes(x),rapido.bytes(y),nuevo]
    prueba=Body(block(*comandos))
    exigir([prueba.bytes(j) for j in prueba.kids[0]]==[*comandos,bytes(1)],
           'secuencia de mensajes no legible')
    return validar(b''.join(comandos)+bytes(1))


def marcar(pista):
    # La cabecera de paquete es BE. Sus marcas internas son LE, en 1/300 s.
    h=struct.Struct('>4I')
    evento=struct.Struct('<5I')
    anterior=struct.pack('<I',40)+evento.pack(12,396,0x35d30d,20,0)+evento.pack(480,1032,0x35d30d,20,0)+bytes(4)
    t0=(82460*300+22049)//22050
    t1=166040*300//22050
    exigir((t0,t1)==(1122,2259),'reloj alternativo incompatible')
    nuevo=struct.pack('<I',60)+anterior[4:44]+evento.pack(t0,t1,0xb7f564,20,0)
    salida=[]; vistos=[]; i=0
    while i<len(pista):
        tipo,n,t,k=h.unpack_from(pista,i)
        exigir(16<=n<=len(pista)-i and not n%16,'tamaño de paquete inválido')
        b=pista[i:i+n]
        if tipo&65535==6:
            exigir(b[16:]==anterior and t==k==0,'marcas PAL no reconocidas')
            vistos.append(tipo>>16)
            b=h.pack(tipo,16+len(nuevo),0,0)+nuevo
        salida.append(b);i+=n
    exigir(vistos==[1,3,2,4,5,7] and tipo==240,'canales de marcas PAL incompletos')
    return b''.join(salida)


def _serie(b):return b','.join(str(v).encode() for v in b)


def _cambiar(b,antes,despues):
    exigir(b.count(antes)==1,'versión de fuente no reconocida')
    return b.replace(antes,despues)


def cabecera(b,programa):
    if not programa:return b
    validar(programa)
    b=_cambiar(b,b'return addr==request ||',b'return addr==0x7F0FB8E0u || addr==request ||')
    ancla=b'inline void trace(Ctx& c,u32 addr){'
    b=_cambiar(b,ancla,b'''
// The port reserves this guest block at boot in VR builds. Match its complete
// contents before use. Never modify a string table, script or actor in place.
inline bool vrTextReady(){
 constexpr u8 expected[]={'''+_serie(programa)+b'''};
 if(!g_base || g_textScratch<0x80010000u || g_textScratch>0x81800000u)return false;
 return !std::memcmp(g_base+(g_textScratch-160u),expected,sizeof(expected));
}
'''+ancla+b'''
 if(addr==0x7F0FB8E0u){
  // The PAL VOX command has resumed on the first subtitle cue.
  if(c.lr!=0x7F24C74Cu || c.r[31]!=0x558u || c.r[4]!=0 || discNumber()!=0)return;
  std::lock_guard lock(guard);
  if(!playback.current || playback.current->id!=0x55Fu || playback.disc!=0 ||
     !playback.codec_actor || !vrTextReady())return;
  const u32 actor=playback.codec_actor;
  if(actor>0xFFFFFFB0u || gcstate_live22::word(actor+64)!=0x558u ||
     gcstate_live22::word(actor+68)!=5001u)return;
  constexpr u8 original[]={'''+_serie(programa[:42]+bytes(1))+b'''};
  if(c.r[3]>0xFFFFFFC0u)return;
  for(u32 i=0;i<sizeof(original);++i){
   const auto v=gcstate_live22::byte(c.r[3]+i);
   if(!v || *v!=original[i])return;
  }
  c.r[3]=g_textScratch-160u;
  logf("psxes","VR subtitles: 3 native messages");
  return;
 }''')
    return _cambiar(b,b'if(id==0x558u && c.lr==0x7F249580u && discNumber()==0){',
                     b'if(id==0x558u && c.lr==0x7F249580u && discNumber()==0 && vrTextReady()){')

def preparar_main(b,marca):
    if not marca.exists():return b
    contenido=marca.read_bytes()
    exigir(contenido.startswith(FIRMA),'marca ausente')
    programa=contenido[len(FIRMA):]
    if not programa:return b
    validar(programa)
    # Reserve a separate aligned region below the port's own text scratch.
    viejo=b'    wr32(0x80000034, g_textScratch);'
    nuevo=b'''    {
        static constexpr unsigned char vrScript[]={'''+_serie(programa)+b'''};
        static_assert(sizeof(vrScript) <= 160);
        wr32(0x80000034, g_textScratch - 160u);
        memcpy(hp(g_textScratch - 160u), vrScript, sizeof(vrScript));
    }'''
    return _cambiar(b,viejo,nuevo)
