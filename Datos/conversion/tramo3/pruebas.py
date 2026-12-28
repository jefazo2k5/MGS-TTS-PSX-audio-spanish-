"""Relee el GCX compilado del DVD 2 y evalúa cada decisión nueva."""
import sys,itertools
from pathlib import Path
from . import preparar,objetivos,cuerpo,parsed_stage,formula,G,CNT,DR,proc,g,need
from historia.gcl import sf
from tramo1.pruebas import valor,condiciones

def prueba(cd1,cd2,disco):
    ps=preparar(cd1,cd2)
    d=Path(disco).read_bytes()
    archivos={}
    for z in sf.stage_index(d):
        if (z['name'],0x06180720) not in objetivos(2):continue
        for group,buf in sf._groups(d,z):
            for desc in group['resources']:
                if desc['tag']==0x06180720:archivos[z['name']]=buf[desc['offset']:desc['end']]
    need(len(archivos)==4,'Faltan zonas')
    pruebas=0
    for name,file in archivos.items():
        def cond(key,packed):
            [r]=[x for x in parsed_stage(file,name)['references'] if x['procedure']==key and x['packed']==packed]
            b=cuerpo(file,key)
            [k]=b.find(bytes.fromhex(r['command_hex']))
            return condiciones(b,k)
        if name in ('area22b','area22d'):
            [pred]=cond('389833',0x103a3af)
            for n,f,sala in itertools.product(range(6),range(240,307),(32,33,34,35,36)):
                esperado=n>=ps['contador']['umbral'] and sala in (33,35)
                need(valor(pred,{CNT:n,G:f,'118015b4':sala})==esperado,'Umbral incorrecto')
                pruebas+=1
        if name=='area22b':
            b=cuerpo(file,'main')
            [u]=b.find(proc('c59dd9'))
            pred=condiciones(b,u)[-1]
            [sub]=cond('c59dd9',0x30b5711)
            for orig,actual,entrada in itertools.product(range(246,259),range(246,259),(0x87fbab,0x87fbae)):
                res=evaluar(pred,{G:orig,DR:entrada}) and valor(sub,{G:actual})
                need(res==(entrada==0x87fbab and max(orig,actual)-47<ps['viaje']['limite']),'Aviso de bajada incorrecto')
                pruebas+=1
        if name=='area22a':
            b=cuerpo(file,'main')
            ref=next(r for r in parsed_stage(file,name)['references'] if r['packed']==0x20942ac and r['kind']=='o')
            x,y=b.find(bytes.fromhex(ref['command_hex']))
            [ida]=condiciones(b,x);[vuelta]=condiciones(b,y)
            for pos,f in itertools.product((0x87fba2,0x87fba8,0x87fbab,0x87fbae),range(240,301)):
                estado={G:f,DR:pos}
                need(evaluar(ida,estado)==(pos==0x87fba2),'Entrada de pasarela incorrecta')
                need(evaluar(vuelta,estado)==(pos==0x87fba2 and f<256),'Salida de pasarela incorrecta')
                pruebas+=2
        if name=='area24b':
            b=cuerpo(file,'0572bf')
            [x]=b.find(proc('f4191e'))
            [intervalo,final]=condiciones(b,x)
            [y]=b.find(formula('14020093'))
            rama=b.by[y][4][-1]
            need(b.kids[rama][2] in b.by[x][4] and b.src[b.by[b.kids[rama][2]][2]]==ord('e'),'Salida fuera de la alternativa')
            for f,m in itertools.product(range(280,320),(0,1)):
                estado={G:f,'14020093':m}
                res=valor(intervalo,estado) and not valor(b.bytes(y),estado) and valor(final,estado)
                need(res==(f==301 and not m),'Salida manual prematura')
                pruebas+=1
    return pruebas

def evaluar(d,estado):
    tag,i,end=g.token(d,0,len(d));stack=[]
    while i<end-1:
        t,a,z=g.token(d,i,end-1)
        if t in (0x11,0x16):stack.append(estado[d[i:z].hex()])
        elif t in (0x06,0x01,0x02):stack.append(int.from_bytes(d[a:z],'little'))
        elif t in (0xab,0xad,0xb5):
            y=stack.pop();x=stack.pop()
            stack.append({0xab:x==y,0xad:x<y,0xb5:bool(x and y)}[t])
        else:raise ValueError(d[i:z].hex())
        i=z
    [v]=stack
    return v

if __name__=='__main__':print(prueba(*sys.argv[1:]))
