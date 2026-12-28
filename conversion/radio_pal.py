"""Inventario de solo lectura de la radio del muelle de The Twin Snakes PAL."""
from __future__ import annotations
from collections import defaultdict, Counter
import argparse, hashlib, json, struct
from pathlib import Path
from Narrativa_S22 import gcl_principal as g, stage_full as sf

REL_SHA='1fef55de3a3a522b258055a54a20abca4dd214f4a46bb57fe30d3c813ccc9b1f'
STAGES=('area01a','demo01a')
OPS=('fin','-','!','~','+','-','*','/','%','<<','>>','==','!=','<','<=','>','>=','|','&','^','||','&&','=','derecho')

def require(value,msg):
    if not value:
        raise ValueError(msg)

def compact(tag):
    require(192<=tag<256,'Se esperaba una constante compacta')
    return (tag&63)-1

def pal_ticks(t):
    return (5*t+1)//6 if t>3 else t

def number(d,n):
    p,t,a,b,_=n
    if t>=192:
        return compact(t)
    if t in (1,2,3,4,6,8,9,10):
        return int.from_bytes(d[a:b],'little',signed=t==1)
    return None

def expression(d,n):
    """Traducción descriptiva RPN. No ejecuta código de juego ni evalúa trampas."""
    pos,tag,i,end,_=n
    stack=[]
    while i<end:
        tag,a,b=g.token(d,i,end)
        raw=d[i:b]
        num=number(d,(i,tag,a,b,()))
        if num is not None:
            stack.append(f'0x{num:06X}' if tag in (6,8) else str(num))
        elif tag in (0x11,0x12,0x13,0x14,0x19):
            kind={17:'s16',18:'u8',19:'u8',20:'bit',25:'u32'}[tag]
            region={0:'local',8:'global'}.get(d[a]>>4,'otra')
            offs=int.from_bytes(d[a+1:b],'big')
            bit='.'+str(d[a]&15) if tag==20 else ''
            stack.append(f'{region}.{kind}[0x{offs:04X}{bit}]')
        elif tag>>4==4:
            stack.append(f'arg({tag&15})')
        elif tag==0xa0:
            break
        elif 0xa1<=tag<=0xb7:
            if len(stack)<2:
                return None
            right,left=stack.pop(),stack.pop()
            op=OPS[tag&31]
            if tag<=0xa3:
                stack.append(f'{op}{right}')
            elif tag==0xb7:
                stack.append(right)
            else:
                stack.append(f'({left} {op} {right})')
        elif tag>>4==2:
            index_tag,ia,ib=g.token(d,b,end)
            k=number(d,(b,index_tag,ia,ib,()))
            if k is None:
                return None
            if tag==0x21 and d[a]>>4 in (0,8) and k>=0 and raw[-1]>=192:
                offs=int.from_bytes(raw[2:4],'big')+2*k
                region='global' if d[a]>>4==8 else 'local'
                stack.append(f'{region}.s16[0x{offs:04X}]')
            else:
                stack.append(f'indexed(0x{raw.hex()},{k})')
            b=ib
        elif tag>>4==8:
            stack.append(f'block(0x{raw.hex()})')
        else:
            return None
        i=b
    return stack[0] if len(stack)==1 else None

def parsed_stage(d,name):
    q=sf.parse_gcx_payload(d)
    top={q['code_offset']+r['offset']:r['hash'][-6:] for r in q['procedure_table']}
    top[q['main_offset']]='main'
    require(len(top)==q['procedures']+1,'Procedimientos con offsets repetidos')
    procs={}; refs=[]; calls=[]; other=[]; opaque=[]
    for base,key in sorted(top.items()):
        root,_,end=g.token(d,base,len(d))
        expected=min((x for x in top if x>base),default=q['trailing_offset'])
        require(root>>4==8 and end==expected-(4 if expected==q['main_offset'] else 0),'Procedimiento incompleto')
        b=d[base:end]
        ns,op=g.nodes(b)
        for rec in op:
            opaque.append(dict(rec,procedure=key,offset=base+rec['offset'],end=base+rec['end']))
        procs[key]=dict(start=base,end=end,sha256=sf.sha256(b))
        by={}; children=defaultdict(list)
        for pos,tag,a,z,parents in ns:
            t=pos+base,tag,a+base,z+base,tuple(k+base for k in parents)
            by[pos+base]=t
            children[t[4][-1] if parents else -1].append(t)
        def opt(t):
            return chr(d[t[2]]) if t[1]>>4==5 else None
        def chunk(t):
            return d[t[0]:t[3]]
        def statements(t):
            p,tag,s,z,pa=t
            code=d[s:s+3].hex() if tag>>4==6 else None
            obj=dict(offset=p,end=z,token=f'{tag:02x}')
            if code:
                obj['opcode']=code
            if tag>>4==7:
                obj['call']=d[s:s+3][::-1].hex()
            if tag>>4==3:
                obj['expression']=expression(d,t)
            obj['raw_prefix']=chunk(t)[:24].hex()
            return obj
        def context(n):
            pos,_,_,_,parents=n
            trail=parents+(pos,)
            blocks=[]
            for j,p in enumerate(parents):
                _,tag,s,z,_=by[p]
                if tag>>4!=6:
                    continue
                code=d[s:s+3].hex()
                path=by[trail[j+1]]
                ctx=dict(offset=p,opcode=code,option=opt(path))
                if code=='860d00':
                    gates=[]
                    for child in children[p]:
                        if child[0]>path[0]:
                            break
                        expr=None
                        if child[1]>>4==3:
                            expr=child
                        elif opt(child)=='i':
                            expr=next((x for x in children[child[0]] if x[1]>>4==3),None)
                        if expr:
                            gates.append(dict(offset=expr[0],hex=chunk(expr).hex(),expression=expression(d,expr),required=False))
                    if gates and opt(path)!='e':
                        gates[-1]['required']=True
                    ctx['tests']=gates
                if code in ('90d43b','a79265','c92b08'):
                    ctx['ids']=[f'{number(d,x):06x}' for x in children[p] if x[1]==6]
                    for child in children[p]:
                        if opt(child) in ('m','t'):
                            args=children[child[0]]
                            if args:
                                value=number(d,args[0])
                                if opt(child)=='m' and value is not None:
                                    ctx['message']=f'{value:06x}'
                                elif ctx['ids'][:1]==['bd685b'] and value is not None:
                                    ctx['delay_t']=value
                                    ctx['pal_ticks_initial']=pal_ticks(value)
                blocks.append(ctx)
            return blocks
        for pos,t,s,e,parents in by.values():
            if t>>4==7 or t==8:
                target=d[s:s+3][::-1].hex()
                calls.append(dict(procedure=key,offset=pos,target=target,form='direct' if t>>4==7 else 'reference',context=context(by[pos])))
            if t>>4!=6 or d[s:s+3]!=g.EVAL_COMMAND:
                continue
            arg=g.command_args(d,s,e)
            if d[arg:arg+4]!=b'\x06'+g.RADIO_HASH:
                continue
            opts={opt(node):node for node in children[pos] if opt(node)}
            anchor=dict(procedure=key,command=pos,end=e,command_hex=d[pos:e].hex(),
                        sha256=sf.sha256(d[pos:e]),context=context(by[pos]))
            siblings=children[parents[-1]] if parents else []
            anchor['following']=[statements(x) for x in siblings if x[0]>pos and x[1]][:4]
            anchor['options']={letter:chunk(node).hex() for letter,node in opts.items()}
            count=0
            for kind,node in opts.items():
                if kind not in ('c','b','o'):
                    continue
                args=children[node[0]]
                for i,token in enumerate(args):
                    if token[1]!=10 or i==0 or args[i-1][1]!=1:
                        continue
                    packed=number(d,token)
                    block=(packed&0xffffff)*16
                    callback=next((f'{number(d,x):06x}' for x in args[i+1:] if x[1]==8),None)
                    activation=number(d,args[i+1]) if kind=='c' and i+1<len(args) else None
                    rec=dict(anchor,kind=kind,frequency=number(d,args[i-1]),packed=packed,block=block,
                             option=node[0],token=token[0],operand=token[2],activation=activation,callback=callback)
                    refs.append(rec)
                    count+=1
            if not count:
                other.append(dict(anchor,kind='r' if 'r' in opts else 'dynamic'))
    require(len({x['command'] for x in refs+other})==d.count(b'\x06'+g.RADIO_HASH),'Faltan comandos radio')
    for item in refs:
        if item['callback']:
            require(item['callback'] in procs,'Callback externo al script')
            info=procs[item['callback']]
            item['callback_start']=info['start']
            item['callback_hex']=d[info['start']:info['end']].hex()
    return dict(name=name,sha256=sf.sha256(d),bytes=len(d),tag='06180720',main=q['main_offset'],
                references=refs,other_radio=other,procedures=procs,call_graph=calls,opaque=opaque,
                totals=dict(Counter(r['kind'] for r in refs+other)))

def extract(paths):
    stages={}
    for disc,path in enumerate(paths,1):
        d=Path(path).read_bytes()
        require(sf.sha256(d)==sf.REFERENCES[disc]['sha256'],f'DVD {disc}: stage.dat no coincide con PAL rev. 0')
        found=set()
        for row in sf.stage_index(d):
            name=row['name']
            if name not in STAGES:
                continue
            for group,raw in sf._groups(d,row):
                for a in group['resources']:
                    if a['tag']!=0x06180720:
                        continue
                    require(name not in found,'El mismo GCX aparece dos veces')
                    found.add(name)
                    payload=raw[a['offset']:a['end']]
                    if name not in stages:
                        stages[name]=dict(parsed_stage(payload,name),discs=[],sources=[])
                    r=stages[name]
                    require(r['sha256']==sf.sha256(payload),'GCX distinto entre discos')
                    r['discs'].append(disc)
                    r['sources'].append(dict(disc=disc,stage_index=row['index'],stage_offset=row['start'],
                        group_index=group['index'],compressed_offset=group['compressed_offset'],
                        compressed_bytes=group['compressed_bytes'],raw_gcx_offset=a['offset']))
        require(found==set(STAGES),'Falta un GCX del muelle')
    return [stages[n] for n in STAGES]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dvd1',type=Path)
    p.add_argument('dvd2',type=Path)
    p.add_argument('--rel',type=Path)
    p.add_argument('-o','--output',type=Path,default=Path('radio_pal.json'))
    args=p.parse_args()
    require(args.output.resolve() not in {a.resolve() for a in (args.dvd1,args.dvd2,args.rel) if a},'La salida coincide con un original')
    report=dict(schema=1,stages=extract([args.dvd1,args.dvd2]))
    if args.rel:
        from validate_rel import verify
        report['binary_evidence']=verify(args.rel.read_bytes())
        report['rel_sha256']=REL_SHA
    args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    for r in report['stages']:
        print(r['name'],r['totals'],len(r['procedures'])-1,'procedimientos')
