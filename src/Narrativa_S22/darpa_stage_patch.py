#!/usr/bin/env python3
"""Restore DARPA's retained duct volume using native PAL traps and CODEC.

Takes original PAL ISO/GCM or extracted STAGE. Writes a NEW override; never
edits an input ISO/STAGE or an existing destination. No external dependencies.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,mmap,os,struct,tempfile,zlib
from pathlib import Path
if __package__:
    from . import stage_full as sf
    from . import gcl_principal as gp
else:
    import stage_full as sf
    import gcl_principal as gp

STAGE_SHA={1:'918700e2f0b4a2bdbea4443ba65873c2592ec6b2f2ffe54208c7d8ae83ca654f',2:'17d30c8e266dbf63b3988e5eeef455238772ec9219d39b10a6cd71b4d3798441'}
TARGETS={1:('area05a','demo05a'),2:('demo05b',)}
BLOCK=0x2a1750
PACKED=BLOCK>>4
BASE_ANCHOR=bytes.fromhex('6d13c92b080406cbcb4a59620105370afd9d020100')
PHASE=bytes.fromhex('37118015dee2ada0')
COMPLETE=bytes.fromhex('8d0e747c6cdd003714000054c2b6a000')
TRAP=bytes.fromhex('90d43b')
EVAL=bytes.fromhex('c92b08')

def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def u32(b,p):return struct.unpack_from('>I',b,p)[0]
def put32(b,p,v):struct.pack_into('>I',b,p,v)
def aligned(n):return (n+2047)&~2047
def container(high,body):
    n=len(body)
    if n<=12:return bytes([(high<<4)|n])+body
    k=1 if n<256 else 2 if n<65536 else 3
    need(n<1<<24,'GCL container too large')
    return bytes([(high<<4)| (12+k)])+n.to_bytes(k,'little')+body
def arglen(n):
    need(0<=n<32768,'Native command argument span too large')
    return bytes([n]) if n<128 else (n|0x8000).to_bytes(2,'big')
def option(letter,*parts):return container(5,letter.encode()+b''.join(parts))
def block(*parts):return container(8,b''.join(parts)+b'\0')
def command(h,args=(),opts=()):
    args=b''.join(args)
    return container(6,h+arglen(len(args))+args+b''.join(opts)+b'\0')
def hash24(v):return b'\x06'+v.to_bytes(3,'little')
def radio(kind):
    freq=b'\x01'+(14085).to_bytes(2,'little')
    packed=b'\x0a'+PACKED.to_bytes(4,'little')
    args={'o':[b'\x43',freq,packed],'c':[freq,packed,b'\xc3'],'r':[]}[kind]
    return command(EVAL,[bytes.fromhex('06cbcb4a')],[option(kind,*args)])
def new_traps():
    # Native trap filter/enter/exit and argument3 convention are taken from the
    # existing adjacent `duct` trap in this same phase of the PAL main.
    heard=bytes.fromhex('37c114000054a2a0')
    guarded=command(bytes.fromhex('860d00'),[heard,block(radio('c'))])
    entry=command(TRAP,[hash24(0x6a8c32),hash24(0xf6d542)],
                  [option('m',hash24(0x88dd18)),option('e',block(radio('o'),guarded))])
    leave=command(TRAP,[hash24(0x6a8c32),hash24(0xf6d542)],
                  [option('m',hash24(0x346d94)),option('e',block(radio('o'),radio('r')))])
    for data in (entry,leave):
        n,o=gp.nodes(data);need(not o,'New trap has opaque arguments')
        need(len([x for x in n if x[4]==()])==1,'Not one trap')
    return entry+leave

def rewrite_main(main,target,extra,remove=None):
    nodes,opaque=gp.nodes(main)
    by={n[0]:n for n in nodes};children=collections.defaultdict(list)
    for n in nodes:children[n[4]].append(n)
    target_path=by[target][4]+(target,)
    def rewrite(n):
        p,t,s,e,parents=n
        if p!=target and p not in target_path:return main[p:e]
        kids=children[parents+(p,)]
        need(kids,'Modified ancestor has no parsed children')
        if t>>4 in (6,8):need(kids[-1][1]==0,'Modified sequence lacks final terminator')
        changed=[rewrite(c) for c in kids]
        if p==target:
            need(t>>4==8,'Insertion target must be a block')
            if remove is None:
                changed.insert(-1,extra)
            else:
                matches=[]
                for first in range(len(changed)):
                    for last in range(first+1,len(changed)+1):
                        if b''.join(changed[first:last])==remove:matches.append((first,last))
                need(len(matches)==1,'Reversal pair must match complete sibling nodes')
                first,last=matches[0];changed[first:last]=[]
        high=t>>4
        if high==6:
            # Command header is the native BE15 span of fixed arguments.
            fixed=[]
            for c,raw in zip(kids,changed):
                if c[1]>>4==5 or c[1]==0:break
                fixed.append(raw)
            old_start=gp.command_args(main,s,e);old_hdr=main[s+3:old_start]
            old_value=int.from_bytes(old_hdr,'big')&0x7fff
            old_fixed=0
            for c in kids:
                if c[1]>>4==5 or c[1]==0:break
                old_fixed+=c[3]-c[0]
            need(old_value==old_fixed,'Original command fixed span mismatch')
            body=main[s:s+3]+arglen(sum(map(len,fixed)))+b''.join(changed)
        elif high==5:body=main[s:s+1]+b''.join(changed)
        elif high==8:body=b''.join(changed)
        else:raise ValueError('Unsupported changed ancestor')
        return container(high,body)
    result=b''.join(rewrite(n) for n in children[()])
    parsed,newopaque=gp.nodes(result)
    need([(x['command'],x['sha256']) for x in newopaque]==[(x['command'],x['sha256']) for x in opaque],
         'Rewriting changed an opaque command or created a parse gap')
    return result

def patch_gcx(payload):
    layout=sf.parse_gcx_payload(payload)
    start=layout['main_offset'];end=start+layout['main_length'];main=payload[start:end]
    nodes,opaque=gp.nodes(main)
    by={n[0]:n for n in nodes};children=collections.defaultdict(list)
    for n in nodes:children[n[4]].append(n)
    anchors=[n for n in nodes if main[n[0]:n[3]]==BASE_ANCHOR]
    need(len(anchors)==1,'Expected one original duct base setter')
    anchor=anchors[0];phase_nodes=[]
    for p in anchor[4]:
        n=by[p]
        if n[1]>>4==6 and main[n[2]:n[2]+3]==bytes.fromhex('860d00'):
            kids=children[n[4]+(p,)]
            if kids and main[kids[0][0]:kids[0][3]]==PHASE:phase_nodes.append((n,kids))
    need(len(phase_nodes)==1,'Expected one native duct phase <33')
    phase,kids=phase_nodes[0];body=kids[1]
    need(body[1]>>4==8 and body[0] in anchor[4],'Duct setter is not in first phase branch')
    need(b'\x06\x32\x8c\x6a' not in main,'DARPA trap already present')
    # Both native events must be in the retained phase. Their handler identity
    # and filter are copied by semantic arguments, not guessed callback PCs.
    for message in (0x88dd18,0x346d94):
        needle=hash24(0x33e0d4)+hash24(0xf6d542)+option('m',hash24(message))
        need(needle in main[body[2]:body[3]],'Original duct enter/exit anchor absent')
    extra=new_traps();newmain=rewrite_main(main,body[0],extra)
    result=payload[:layout['main_length_offset']]+struct.pack('<I',len(newmain))+newmain+payload[end:]
    newlayout=sf.parse_gcx_payload(result)
    need(result[:layout['main_length_offset']]==payload[:layout['main_length_offset']],'Procedures/string table changed')
    need(result[newlayout['trailing_offset']:]==payload[end:],'Original opaque tail changed')
    # Removing the complete inserted trap pair through the same structural
    # writer must reproduce the original bytes exactly, including all lengths.
    nn,oo=gp.nodes(newmain)
    need([(x['command'],x['sha256']) for x in oo]==[(x['command'],x['sha256']) for x in opaque],
         'Opaque commands changed')
    occurrences=[i for i in range(len(newmain)) if newmain.startswith(extra,i)]
    need(len(occurrences)==1,'Inserted pair must be unique')
    new_trap_count=sum(n[1]>>4==6 and newmain[n[2]:n[2]+3]==TRAP and newmain[n[2]+4:n[2]+8]==hash24(0x6a8c32) for n in nn)
    need(new_trap_count==2,'Expected two DARPA trap registrations')
    newby={n[0]:n for n in nn};newanchor=next(n for n in nn if newmain[n[0]:n[3]]==BASE_ANCHOR)
    newphase=next(newby[p] for p in newanchor[4] if newby[p][1]>>4==6 and newmain[newby[p][2]:newby[p][2]+3]==bytes.fromhex('860d00') and any(c[4]==newby[p][4]+(p,) and newmain[c[0]:c[3]]==PHASE for c in nn))
    newbody=next(n for n in nn if n[4]==newphase[4]+(newphase[0],) and n[1]>>4==8)
    reversed_main=rewrite_main(newmain,newbody[0],b'',extra)
    need(reversed_main==main,'Structural inverse does not reproduce original main')
    return result,{'original_gcx_sha256':sha(payload),'patched_gcx_sha256':sha(result),'original_main_sha256':sha(main),'patched_main_sha256':sha(newmain),'original_main_bytes':len(main),'patched_main_bytes':len(newmain),'growth':len(result)-len(payload),'phase_if':phase[0],'phase_body':body[0],'base_setter':anchor[0],'inserted_pair_offset_new_main':occurrences[0],'inserted_pair_hex':extra.hex(),'inserted_pair_sha256':sha(extra),'opaque_tail_preserved':True,'procedure_and_string_bytes_preserved':True,'structural_inverse_byte_identical':True}

def volume_evidence(groups):
    found=[]
    for g,raw in groups:
        for a in g['resources']:
            if a['tag']>>24!=7:continue
            payload=raw[a['offset']:a['end']]
            positions=[];p=0
            while True:
                p=payload.find(bytes.fromhex('006a8c32'),p)
                if p<0:break
                positions.append(p);p+=4
            if positions:found.append({'resource_tag':hex(a['tag']),'group':g['index'],'resource_offset':a['offset'],'resource_bytes':len(payload),'resource_sha256':sha(payload),'duct_darpa_offsets_resource':positions})
    need(found,'No retained DARPA volume in this stage')
    return found

def patch_stage_blob(data,disc):
    need(sha(data)==STAGE_SHA[disc],'STAGE does not match original PAL DVD'+str(disc))
    rows=sf.stage_index(data);header=bytearray(data[:2048]);chunks=[];records=[];nextpos=2048;changed=set()
    for row in rows:
        original=data[row['start']:row['end']]
        if row['name'] not in TARGETS[disc]:
            patched=original
        else:
            groups=list(sf._groups(data,row));volumes=volume_evidence(groups)
            count=u32(original,0);table_len=aligned(4+8*count);table=bytearray(original[:table_len]);streams=[];streamoff=0;edits=[]
            for group,raw in groups:
                candidates=[a for a in group['resources'] if a['tag']>>24==6]
                rawnew=raw
                if candidates:
                    need(len(candidates)==1,'Expected one GCX per changed group')
                    a=candidates[0];need(a['end']==len(raw),'GCX is not last resource: relocation not authorized')
                    resource,edit=patch_gcx(raw[a['offset']:a['end']]);rawnew=raw[:a['offset']]+resource
                    need(rawnew[:a['offset']]==raw[:a['offset']],'Other resources changed')
                    edits.append({**edit,'group':group['index'],'resource_offset':a['offset'],'resource_tag':hex(a['tag']),'group_sha256_before':sha(raw),'group_sha256_after':sha(rawnew)})
                    compressed=zlib.compress(rawnew,9);padding=bytes(aligned(len(compressed))-len(compressed))
                else:
                    p=group['compressed_offset'];n=group['compressed_bytes'];compressed=data[p:p+n];padding=data[p+n:p+aligned(n)]
                i=group['index'];need(len(compressed)<1<<24,'Compressed group exceeds tagged size')
                put32(table,4+8*i+4,len(rawnew));put32(table,4+8*(i+1),0x7e000000|len(compressed));put32(table,4+8*(i+1)+4,streamoff)
                terminator=i+2+len(group['resources']);need(u32(table,4+8*terminator)==0x7f000000,'Group terminator mismatch');put32(table,4+8*terminator+4,len(rawnew))
                streams.append(compressed+padding);streamoff+=aligned(len(compressed))
            need(len(edits)==1,'Expected exactly one changed GCX in stage')
            patched=bytes(table)+b''.join(streams);changed.add(row['name'])
            records.append({'stage':row['name'],'index':row['index'],'original_bytes':len(original),'patched_bytes':len(patched),'original_sha256':sha(original),'patched_sha256':sha(patched),'volumes':volumes,'edits':edits})
        need(len(patched)%2048==0,'Patched stage is not sector aligned')
        put32(header,24+row['index']*12,nextpos//2048);chunks.append(patched);nextpos+=len(patched)
    need(changed==set(TARGETS[disc]),'Target stage inventory differs')
    result=bytes(header)+b''.join(chunks);newrows=sf.stage_index(result)
    need([(x['name'],x['index']) for x in rows]==[(x['name'],x['index']) for x in newrows],'Stage index identity changed')
    unchanged=0
    for old,new in zip(rows,newrows):
        if old['name'] not in changed:
            need(data[old['start']:old['end']]==result[new['start']:new['end']],'Unrelated stage changed');unchanged+=1
        else:
            list(sf._groups(result,new)) # Checks every group, resource boundary, size and EOF.
    return result,{'disc':disc,'stage_sha256_before':sha(data),'stage_sha256_after':sha(result),'bytes_before':len(data),'bytes_after':len(result),'untouched_stages_byte_identical':unchanged,'changes':records,'note':'Only original named duct phase receives two native trap registrations. Native CODEC completes its own flag write. No PSX callback or foreign state is executed.'}

def fst_files(mm,disc):
    need(len(mm)>=0x440 and mm[:8]==b'GGSPA4'+bytes([disc-1,0]),'Need original PAL GGSPA4 revision0 ISO for the specified DVD')
    need(u32(mm,0x1c)==0xc2339f3d,'Invalid GameCube disc header')
    base,size=struct.unpack_from('>II',mm,0x424);need(size>=12 and base+size<=len(mm),'Invalid FST')
    root,_,count=struct.unpack_from('>III',mm,base);need(root>>24==1 and 1<=count<=size//12,'Invalid FST root')
    strings=base+12*count;stack=[(count,[])];result={}
    for i in range(1,count):
        while stack and i>=stack[-1][0]:stack.pop()
        need(stack,'Invalid FST hierarchy');t,off,n=struct.unpack_from('>III',mm,base+12*i);p=strings+(t&0xffffff);need(p<base+size,'Invalid FST name')
        end=mm.find(b'\0',p,base+size);need(end>=p,'Unterminated FST name');name=mm[p:end].decode('ascii');need(name not in ('','.','..') and '/' not in name and '\\' not in name,'Unsafe FST component')
        path=stack[-1][1]+[name]
        if t>>24:
            need(i<n<=stack[-1][0],'Invalid FST subtree');stack.append((n,path))
        else:
            need(off+n<=len(mm),'Truncated disc file');key='/'.join(path).lower();need(key not in result,'Duplicate FST path');result[key]=(off,n)
    return result
def input_stage(path,disc,is_iso):
    if not is_iso:return path.read_bytes()
    with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        files=fst_files(mm,disc);need('stage.dat' in files,'Missing stage.dat on original disc');p,n=files['stage.dat'];return bytes(mm[p:p+n])
def write_new(path,data):
    need(not path.exists(),'Output already exists: '+str(path));path.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive publication leaves existing files untouched even on a race.
    with path.open('xb') as f:f.write(data)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--disc',type=int,choices=(1,2),required=True)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--iso',type=Path);g.add_argument('--stage',type=Path)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    need(not a.out.exists() and not a.report.exists(),'Choose new output/report paths')
    source=a.iso or a.stage;need(source.resolve()!=a.out.resolve(),'Source and output must differ')
    data=input_stage(source,a.disc,a.iso is not None);result,report=patch_stage_blob(data,a.disc)
    write_new(a.out,result);write_new(a.report,(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'disc':a.disc,'output':str(a.out),'bytes':len(result),'sha256':sha(result),'changed_stages':[x['stage'] for x in report['changes']]}))
if __name__=='__main__':main()
