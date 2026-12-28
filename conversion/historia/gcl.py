"""Edición estructural y reversible de expresiones y listas de opciones PAL."""
from collections import defaultdict
import struct
from Narrativa_S22 import gcl_principal as g,stage_full as sf
from Narrativa_S22.darpa_stage_patch import need,block,container,command,option
from reglas.reglas import _table
from reglas.traducir import literal
from radio_pal import number
from psx import gcx_psx as p

OPS={'!':0xa2,'==':0xab,'!=':0xac,'<':0xad,'<=':0xae,'>':0xaf,'>=':0xb0,
     '||':0xb4,'&&':0xb5,'=':0xb6}
PROG='118015de'
FIN='14000044'
JUGADOR='1180012e'
LLAVE='21800368f1eb'  # 0x368 + 2 * 42 = 0x3bc
# Equivalencias de fase válidas en torno a la tarjeta PAL.
HITOS={237:288,238:289,239:290,240:291,241:292,242:293,243:294,244:295,245:296,
       246:297,247:298,248:299,249:300,250:301,251:302}
def translate(t):
    if isinstance(t,int):return t
    if isinstance(t,dict):return {'1100000a':PROG,'1403005c':FIN,'1180001e':JUGADOR,'11800082':LLAVE}[t['var']]
    op,l,r=t
    a,b=translate(l),translate(r)
    if a==PROG and type(b)==int:b=HITOS[b]
    if b==PROG and type(a)==int:a=HITOS[a]
    if a==JUGADOR:b={16:42}[b]
    if a==LLAVE:b={0:1,2:2,1:3}[b]
    return [op,a,b]
def expr(t):
    if isinstance(t,int):return literal(t)
    if isinstance(t,str):return bytes.fromhex(t)
    op,a,b=t
    return expr(a)+expr(b)+bytes([OPS[op]])
def formula(t):return container(3,expr(t)+b'\xa0')
def proc(k):return container(7,bytes.fromhex(k)[::-1]+b'\0')
def gate(t,action):return command(g.IF_COMMAND,[formula(t),block(action)])

class Body:
    def __init__(self,src):
        self.src=src
        nodes,self.opaque=g.nodes(src)
        self.by={n[0]:n for n in nodes}
        self.kids=defaultdict(list)
        for u,t,a,b,path in nodes:
            if path:self.kids[path[-1]].append(u)
        need(nodes[0][1]>>4==8 and nodes[0][3]==len(src),'Procedimiento GCX inválido')
    def bytes(self,u):return self.src[u:self.by[u][3]]
    def ident(self,u):
        _,t,a,b,_=self.by[u]
        return self.src[a:a+3] if t>>4==6 else None
    def find(self,part):
        return [u for u in self.by if self.src.startswith(part,u) and self.bytes(u)==part]
    def change(self,edits):
        path=set()
        for u in edits:path.update(self.by[u][4])
        need(not path.intersection(edits),'Edición anidada')
        def rec(u):
            if u in edits:return edits[u]
            if u not in path:return self.bytes(u)
            _,tag,a,b,_=self.by[u];hi=tag>>4
            ks=self.kids[u];new=[rec(k) for k in ks]
            need(ks and ks[-1]+len(self.bytes(ks[-1]))==b,'Rama truncada')
            if hi==6:
                start=g.command_args(self.src,a,b)
                i=next((i for i,k in enumerate(ks) if self.by[k][1]>>4==5 or self.by[k][1]==0),None)
                need(i is not None and ks[0]==start and self.bytes(ks[-1])==b'\0','Comando no delimitado')
                def join(args):
                    return command(self.src[a:a+3],args[:i],args[i:-1])
                need(join([self.bytes(k) for k in ks])==self.bytes(u),'Longitud de argumentos no canónica')
                return join(new)
            need(hi in (5,7,8),'Nodo padre no editable')
            return container(hi,self.src[a:ks[0]]+b''.join(new))
        result=rec(0)
        check=Body(result)
        need([x['sha256'] for x in check.opaque]==[x['sha256'] for x in self.opaque],'Cambio de código opaco')
        return result

def edit_main(raw,main):
    meta=sf.parse_gcx_payload(raw)
    a,b=meta['main_offset'],meta['trailing_offset']
    old=raw[b:]
    marker=b'\0\xcc\xcc\xcc'
    need(len(old) and old[:4]==marker[:len(old)],'Marcador GCX inesperado')
    q=old[4:8]
    if q:
        # RC3 amplió DARPA sin mover su pie. Se reconoce también ese pie.
        need(q==struct.pack('<I',b)[:len(q)] or (b>=152 and
             q==struct.pack('<I',b-152)[:len(q)]),'Pie GCX no reconocido')
    end=a+len(main)
    new=raw[:a-4]+struct.pack('<I',len(main))+main+marker+struct.pack('<I',end)+old[8:]
    new+=bytes((len(raw)-len(new))%32)
    result=sf.parse_gcx_payload(new)
    need(new[:a-4]==raw[:a-4] and result['trailing_offset']==end and
         new[end+8:end+8+len(old[8:])]==old[8:],'Reconstrucción de main fallida')
    return new

def edit_procedure(raw,which,updated):
    meta,bounds=_table(raw)
    a,b=bounds[which];off=meta['code_offset']
    head=bytearray(raw[:off])
    delta=len(updated)-(b-a)
    for i,rec in enumerate(meta['procedure_table']):
        if off+rec['offset']>=b:
            struct.pack_into('>I',head,8+8*i,rec['offset']+delta)
    struct.pack_into('<I',head,off-4,meta['code_bytes']+delta)
    end=meta['trailing_offset'];tail=raw[end:]
    need(tail[:4]==b'\0\xcc\xcc\xcc' and len(tail)>=6 and tail[4:8]==struct.pack('<I',end)[:len(tail[4:8])],'Pie de procedimiento inválido')
    new=bytes(head)+raw[off:a]+updated+raw[b:end]+tail[:4]+struct.pack('<I',end+delta)+tail[8:]
    new+=bytes((len(raw)-len(new))%32)
    info,newbounds=_table(new)
    need(info['trailing_offset']==end+delta and set(bounds)==set(newbounds),'Cambios de directorio')
    for k,(x,y) in newbounds.items():
        i,j=bounds[k]
        need(new[x:y]==(updated if k==which else raw[i:j]),'Cambio inesperado en '+k)
    return new
