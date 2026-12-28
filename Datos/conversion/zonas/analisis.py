"""Cruce de activadores HZM con las órdenes de radio de ambos intérpretes."""
from collections import defaultdict as D
import re, struct
from psx import gcx_psx as p, psx_extract as ext
from Narrativa_S22 import gcl_principal as g, stage_full as sf
from .rejilla import celdas,registros,convertir,sha,comprobar
U=struct.unpack_from


def id24(name):
    v=0
    for b in name.encode('ascii'):
        v=(((v<<5)|(v>>19))+b)&0xffffff
    return v


ALIAS={'r_track':'r_truck','r_hashigo':'r_ladder','pool':'puddle',
       **{f'trdoor{i}':f'tr_door{i}' for i in (1,2,4)}}
ESPACIALES={'ashioto':0xf22374,'asioto':0x19501e,'r_shitai':0x587961}
EVENTOS={'0dd2':'88dd18','d5cc':'346d94','14c9':'00003f'}
RESTAURAR={'area04a':{'trdoor1','trdoor2','trdoor4'},'area07a':{'trdoor1','trdoor2','trdoor4'},
           'area05a':{'act_1'},'area15a':{'r_call'},'area17e':{'r_sniper'}}
CAMBIOS_CAPA={'area04a':{0:2,1:3,2:1,3:0},'area07a':{0:2,1:3,2:1,3:0,4:4},'area06a':{0:0,8:2,1:7,6:10}}
EXCLUIR={'act_00':'activaciones diferentes entre conductos y hangar',
          'r_airlock':'límites diferentes en dos variantes del hangar',
          'hidden':'refugio compartido con otras funciones del motor',
          'r_base':'procedimientos adicionales de escena','r_door1':'otra acción en la misma zona',
          'duct':'procedimientos adicionales en conducto','tr_ldmg':'también activa daños',
          'r_gas':'también se referencia desde otras acciones',
          'in_room':'uso compartido con otros actores','angle28':'procedimientos adicionales de escena',
          'r_call1':'callback de progreso y planta no coincidente',
          'r_call2':'callback de progreso en una planta con distinta altura'}

def ps_boxes(raw,offset=(0,0,0)):
    for i,_,_ in ext.hzm_areas(raw,'PSX'):
        n=U('<H',raw,28+24*i)[0]
        start=U('<I',raw,44+24*i)[0]
        for j in range(n):
            pos=start+32*j
            if raw[pos+29]==255: break
            name=raw[pos+16:pos+29].split(b'\0')[0].decode('ascii').strip()
            a,c,b,q,d,f,e,r=U('<8h',raw,pos)
            coords=tuple(x+y for x,y in zip((a,b,c,d,e,f),offset*2))
            if a<d and b<e and c<f: yield name,coords,i

def ps_traps(raw,names):
    # La cabecera localiza candidatos. Se analiza cada comando y el bloque completo
    # de su callback, sin aceptar como prueba la coincidencia del marcador binario.
    for m in re.finditer(rb'\x60..(\xd4\xcb|\xdb\xab).\x06(..)\x06\x21\xca',raw,re.S):
        pos=m.start()
        end=pos+1+p.num(raw,pos+1)
        if end>len(raw) or raw[end-1]!=0 or m[2].hex() not in names:continue
        if b'\x24\xe1' not in raw[pos:end]:continue
        cmd='trap' if m[1].hex()=='d4cb' else 'ntrap'
        item={'cmd':cmd,'at':pos}
        p.Reader(raw).payload(item,pos+6,end-1,1)
        ctx=list(p._nested(item,names))
        for sub,_,gate in ctx:
            events=[]
            for rec,guards,context in p.walk(sub,names):
                if rec['cmd']=='radio':
                    a=p._radio(rec)
                    events.append(a['option']+str(a['frequency'] or ''))
            if events:
                ev=EVENTOS.get(f"{item['args'][2]:04x}" if cmd=='trap' else f"{item['options'].get('m',[0x14c9])[0]:04x}",'?')
                yield gate['name'],(ev,tuple(events)),pos

def gc_boxes(raw):
    for i,j,off,o,paso,inicio,n in celdas(raw):
        for r in registros(raw,inicio,n):
            a,b,c,q,d,e,f,s,t=U('>8hI',r)
            yield t,(i,tuple(x+y for x,y in zip((a,b,c,d,e,f),o*2)))
def all_nodes(raw):
 q=sf.parse_gcx_payload(raw)
 offs=[q['code_offset']+r['offset'] for r in q['procedure_table']]+[q['main_offset']]
 for base in offs:
    root,_,end=g.token(raw,base,len(raw))
    ns,op=g.nodes(raw[base:end])
    for pos,t,a,z,parents in ns:
        yield (pos+base,t,a+base,z+base,tuple(k+base for k in parents))
def gc_traps(raw):
 ns=list(all_nodes(raw))
 for pos,t,a,z,parents in ns:
    if t>>4!=6 or raw[a:a+3]!=bytes.fromhex('90d43b'):continue
    arg=g.command_args(raw,a,z)
    if raw[arg]!=6:continue
    tag=int.from_bytes(raw[arg+1:arg+4],'little')
    actor=raw[arg+5:arg+8][::-1].hex() if raw[arg+4]==6 else '?'
    radio=[];cmds=[]
    trig=None
    for n,nt,na,nz,npar in ns:
        if n>=z:break
        if n<=pos:continue
        if nt>>4==5 and npar[-1]==pos and raw[na]==109:
            trig=raw[na+2:nz][::-1].hex()
        if nt>>4==6:
            code=raw[na:na+3]
            arg2=g.command_args(raw,na,nz)
            if code==g.EVAL_COMMAND and raw[arg2:arg2+4]==b'\x06'+g.RADIO_HASH:
                for x,xt,xa,xz,xpar in ns:
                    if x>=nz:break
                    if x<=n or xpar[-1]!=n or xt>>4!=5:continue
                    radio.append((chr(raw[xa]),raw[xa+1:xz].hex()))
            elif code!=g.IF_COMMAND:
                cmds.append(code.hex())
        elif nt>>4==7:cmds.append('p'+raw[na:na+3][::-1].hex())
    yield tag,actor,trig,radio,cmds,pos,raw[pos:z].hex()
def gcopt(a,b):
 if a=='r':return a
 b=bytes.fromhex(b)
 at=0 if a!='o' else (1 if b[0]==67 else 4)
 if b[at]!=1:return '?'
 return a+str(int.from_bytes(b[at+1:at+3],'little'))
def interseccion(a,b):
    return all(a[k]<b[k+3] and a[k+3]>b[k] for k in range(3))

def suelo(raw,capa,v):
    # Intersección de la planta del evento con una superficie horizontal.
    for i,j,off,(x,y,z),paso,inicio,n in celdas(raw):
        if i!=capa:continue
        count=U('>H',raw,off+22)[0]
        base=U('>I',raw,off+36)[0]
        for k in range(count):
            item=U('>hhhHhhhHII',raw,base+k*32)
            length,verts,ptr=item[3],item[7],item[8]
            if verts not in (3,4) or length%verts:continue
            for t in range(0,length,verts):
                face=[U('>hhhh',raw,ptr+8*(t+a)) for a in range(verts)]
                if not all(v[1]<=b+y<v[4] and b==face[0][1] for a,b,c,h in face):continue
                pts=[(x+a,z+c) for a,b,c,h in face]
                corners=[(a,b) for a in (v[0],v[3]) for b in (v[2],v[5])]
                axes=[(1,0),(0,1)]+[(b-d,c-a) for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1]) if (a,b)!=(c,d)]
                for dx,dz in axes:
                    s=[a*dx+b*dz for a,b in pts];r=[a*dx+b*dz for a,b in corners]
                    if max(s)<=min(r) or min(s)>=max(r):break
                else:return True
    return False

def elegir(area,k,tag,hzm,gcx,ps,pssig,old,traps):
    if k in EXCLUIR:return EXCLUIR[k]
    if not traps:return 'sin registro de radio PAL inequívoco'
    if gcx.count(tag.to_bytes(3,'little'))!=len(traps):return 'otras referencias GC'
    if any(actor!='f6d542' or not radio or any(c!='a79265' for c in cmds)
           for actor,ev,radio,cmds,pos,data in traps):return 'uso adicional fuera de la radio'
    gc_sig={(ev,tuple(gcopt(a,b) for a,b in radio)) for actor,ev,radio,cmds,pos,data in traps}
    note='mismo identificador y firma' if k not in ALIAS else 'alias '+ALIAS[k]+' y firma'
    if gc_sig!=pssig:
        if k=='r_wwc' and {(ev,frozenset(r)) for ev,r in gc_sig}=={(ev,frozenset(r)) for ev,r in pssig}:
            note='mismas frecuencias, se conserva la repetición de PAL'
        else:return 'los eventos o las frecuencias difieren'
    if not old and k not in RESTAURAR.get(area,set()):return 'sin caja PAL de referencia'
    capas=sorted({i for i,v in old})
    candidatos=set()
    for name,i,v in sorted(ps):
        if area in CAMBIOS_CAPA and k in ('r_sensor','r_hall','trdoor1','trdoor2','trdoor4','ashioto'):
            destinos=[CAMBIOS_CAPA[area][i]]
        elif not old: destinos=[0]
        else: destinos=capas
        for layer in destinos:
            u=v
            if k in ('r_scamera1','r_scamera2'):
                # La pasarela GC está en Y=4250. Se conserva la tolerancia de su cámara.
                nativa,={a for ll,a in old if ll==layer}
                u=(v[0],nativa[1],v[2],v[3],nativa[4],v[5])
                note='XZ de PSX y margen de altura PAL'
            candidatos.add((layer,u))
    if k in ESPACIALES:
        if not old or sum(any(i==j and interseccion(a,b) for i,a in candidatos) for j,b in old)<0.8*len(old):
            return 'el alias espacial no cubre las cajas PAL'
        note='alias inferido por ubicación, evento, actor y secuencia de frecuencias'
    if not old:
        if not all(suelo(hzm,i,v) for i,v in candidatos):return 'no se acredita un suelo GC en todas las cajas'
        note+=' con suelo comprobado'
    if not candidatos:return 'falta geometría'
    return dict(nombre=k,id=f'{tag:06x}',psx=sorted({nm for nm,i,v in ps}),
                cajas=[[i,*v] for i,v in sorted(candidatos)],criterios=note,
                firma=[[ev,list(opts)] for ev,opts in sorted(gc_sig)],
                comandos_gc=[pos for actor,ev,radio,cmds,pos,data in traps])

def perfil(area,dvd,gctag,hzm,gcx,psdatos,pares):
    disponibles=D(set);firmas=D(set);locs=D(set)
    for name,tag,t in pares:
        psdata=psdatos[name,tag]
        cajas=list(ps_boxes(psdata,t));names={p.strcode(k):k for k,v,i in cajas}
        comprobar(len(names)==len({k for k,v,i in cajas}),'Colisión PSX '+name)
        keys=set()
        for k,sig,pos in ps_traps(psdatos[name,'ea54'],names):
            firmas[k].add(sig);locs[k].add(f'{name}+{pos:04x}');keys.add(k)
        for k,v,i in cajas:
            if k in keys:disponibles[k].add((name,i,v))
    gcboxes=D(set);gctraps=D(list)
    for tag,v in gc_boxes(hzm):gcboxes[tag].add(v)
    for t,*row in gc_traps(gcx):gctraps[t].append(row)
    grupos=[];filas=[]
    for k in sorted(firmas):
        t=ESPACIALES.get(k,id24(ALIAS.get(k,k)))
        r=elegir(area,k,t,hzm,gcx,disponibles[k],firmas[k],gcboxes[t],gctraps[t])
        if isinstance(r,str):
            filas.append([dvd,area,k,'conservada',0,0,0,r])
        else:
            r['comandos_psx']=sorted(locs[k]);grupos.append(r)
    raw,log=convertir(hzm,grupos)
    for x in log:
        filas.append([dvd,area,x['nombre'],x['estado'],x['cajas_psx'],x['entradas_antes'],x['entradas_despues'],x['criterios']])
    if not filas:filas.append([dvd,area,'','sin zona directa',0,0,0,'sin radio directa en trap/ntrap PSX del HZM'])
    return dict(area=area,dvd=[dvd],recurso=f'{gctag:08x}',antes=sha(hzm),despues=sha(raw),grupos=grupos),filas

def recursos(data,nombres):
    for rec in sf.stage_index(data):
        if rec['name'] not in nombres:continue
        tipos=D(list)
        for group,blob in sf._groups(data,rec):
            for r in group['resources']:
                if r['tag']>>24 in (6,7):
                    tipos[r['tag']>>24].append((r['tag'],blob[r['offset']:r['end']]))
        ((hid,hzm),),((gid,gcx),)=tipos[7],tipos[6]
        yield rec['name'],hid,hzm,gcx
