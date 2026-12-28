"""Contraste de opciones del REL, selección en GCX, suelo y recompresión."""
from pathlib import Path
import argparse, itertools, json, struct
from collections import Counter
import stage,jefes_psx
from . import preparar,ACTORES,TAG,FUENTES,DIF_GC,RAVEN,_val,_op
from historia.gcl import Body,g,need,block
from radio_pal import parsed_stage
from reglas.reglas import _table
from equipo.pruebas import leer,ejecutar
from epilogo import CHARA
from jugable.guardias import entorno
from jugable.verificar import comprobar as validar_rel
from zonas.analisis import recursos


def verificar_motor(datos):
    validar_rel(datos)
    def u(i):return struct.unpack_from('>I',datos,i)[0]
    secs=[a&~1 for a,_ in struct.iter_unpack('>II',datos[u(16):u(16)+u(12)*8])]
    destinos={}
    for lib,base in struct.iter_unpack('>II',datos[u(40):u(40)+u(44)]):
        if lib!=1:continue
        while True:
            delta,t,sec,x=struct.unpack_from('>HBBI',datos,base)
            base+=8
            if t==203:break
            if t==202:
                at=secs[sec]
                continue
            at+=delta
            destinos[at&~3]=x+secs[sec]
    for pos,id_actor,destino in ((0x468948,0x8c801c,0x31fe4),(0x468660,0x465a47,0x183b0),
                                  (0x468bc0,0xbd71bd,0x5406c),(0x468d80,0xe20c49,0x49224),
                                  (0x468aa0,0xa50ab8,0x5eb64)):
        need(u(pos)==id_actor and destinos[pos+4]==destino,'Constructor REL de jefe desconocido')
    for pos,nombre in ((0x2fb24,b'OCELOT\0'),(0x52adc,b'RAVEN\0'),(0x5e888,b'MG-REX\0')):
        need(datos.startswith(nombre,destinos[pos]),'Etiqueta de barra de vida desconocida')
    palabras={
        # Ocelot. Lee h, guarda el máximo, crea la barra y consulta el valor al sufrir daño.
        0x30124:0x38600068,0x3012c:0x38800400,0x3017c:0x480c2741,0x30180:0x907f0ffc,
        0x2fb30:0x811e0ffc,0x2fb40:0x7d094378,0x2fb48:0x48377545,0x30968:0x809e0ffc,
        0x3096c:0xa8030016,0x30970:0x7c841670,0x30974:0x7c040050,0x30978:0xb0030016,
        # Raven. h llega al mismo constructor de barra, con otros campos para p y q.
        0x53740:0x38600068,0x53744:0x4809ec79,0x53754:0x907d12bc,0x52ae8:0x811e12bc,
        0x52af8:0x7d094378,0x52b00:0x4835458d,0x537d8:0x38600070,0x53814:0x38600071,
        # REX. d[0] y d[2] llegan a la barra MG-REX en las dos fases.
        0x5c3a8:0x38600064,0x5c424:0x48095f99,0x5c43c:0x48096081,0x5c440:0x907f17a4,
        0x5c4b0:0x4809600d,0x5c4b4:0x907f17ac,0x5e0f4:0x809f17a4,0x5e108:0x909f2eb8,
        0x5e150:0x809f17ac,0x5e164:0x909f2eb8,0x5e8b0:0x81032eb8,0x5e8c0:0x7d094378,
        0x5e8c8:0x483487c5,
        # Tanque. Cuarto valor de o y comparación del campo 3324.
        0x18da0:0x3860006f,0x18e10:0x480d96ad,0x18e14:0x907f0cfc,0x1c0a4:0x801e0cfc,
        0x1c0a8:0x7c030000,0x1cc04:0x80650cfc,0x1cc20:0xefe20032,
        # Wolf. Posiciones, umbral y sustitución del umbral en difícil y extremo.
        0x486f4:0x38600070,0x48924:0x3860006f,0x48938:0x907d1248,0x48958:0x2c000028,
        0x48960:0x2c000032,0x48968:0x38003e80,0x4896c:0x901d1248,0x4ba8c:0x809e1248,
        0x4bab0:0xfc020040,0x4bad0:0x809e1248,0x4baf4:0xfc020040,
    }
    need(all(u(pos)==word for pos,word in palabras.items()),'REL de jefes incompatible')
    return len(palabras)


def elegir_actor(b,u,mem):
    def evalua(q):
        stack=[]
        for t in leer(b.bytes(q)):
            if callable(t):
                der=stack.pop()
                stack.append(t(stack.pop(),der))
            elif type(t)==str:stack.append(mem[t])
            else:stack.append(t)
        [r]=stack
        return r
    a,y,*opts,zero=b.kids[u]
    need(b.ident(u)==g.IF_COMMAND and b.bytes(zero)==b'\0','Falta selector de jefe')
    elegido=y if evalua(a) else None
    for q in opts:
        if elegido is not None:break
        args=b.kids[q]
        if len(args)==1 or evalua(args[0]):elegido=args[-1]
    actor,zero=b.kids[elegido]
    need(b.bytes(zero)==b'\0' and b.ident(actor)==CHARA,'La rama no crea exactamente un jefe')
    return actor


def comprobar(nombre,old,new,hzm):
    if nombre=='area25a':
        from . import rex
        return comprobar_rex(rex,old,new)
    _,z,k,*_=ACTORES[nombre]
    def cuerpos(raw):return {q:raw[slice(*r)] for q,r in _table(raw)[1].items()}
    def voces(raw):return [(x['procedure'],x['command_hex']) for x in parsed_stage(raw,nombre)['references']]
    need(voces(old)==voces(new),'Cambio de códec')
    a,c=cuerpos(old),cuerpos(new)
    need(set(a)==set(c) and [q for q in a if a[q]!=c[q]]==[k],'Cambio en otro procedimiento')
    aa,bb=Body(a[k]),Body(c[k])
    need(len(aa.kids[0])==len(bb.kids[0]),'Cambió el número de instrucciones')
    [(orig,u)]=[(x,y) for x,y in zip(aa.kids[0],bb.kids[0]) if aa.bytes(x)!=bb.bytes(y)]
    need(bb.change({u:aa.bytes(orig)})==aa.src,'No se recupera el procedimiento')
    m=Counter()
    for d,dp in ((10,0),(20,0),(30,1),(40,2),(50,3)):
        for surv,gal,special in itertools.product((0,1),repeat=3):
            mem={DIF_GC:d,'140100c4':surv,'14040126':gal,'198015e4':special}
            normal=not (surv or gal or special)
            if z=='s15a':
                script=Body(block(bb.bytes(u)))
                ejecutar(script,0,mem)
                indice=dp if normal else min(3,d//10-1)
                need([mem[v] for v in RAVEN]==FUENTES[z]['filas'][indice],'Rama de Raven incorrecta')
            else:
                actor=elegir_actor(bb,u,mem)
                if not normal:
                    need(bb.bytes(actor)==aa.bytes(orig),'Se cambió el modo especial')
                else:
                    if z=='s04b':
                        need(_val(bb,actor,'h')==[[50,60,65,70][dp]],'Vida de Ocelot incorrecta')
                        claves=['h']
                    if z=='s05a':
                        need(_val(bb,actor,'o')==[2,4,140,[12000,11000,10000,9000][dp],2,1],'Tanque incorrecto')
                        claves=['o']
                    if z=='s12a':
                        puntos=_val(bb,actor,'p')
                        need(_val(bb,actor,'o')==[17000] and puntos[0::3]==FUENTES[z]['puntos'][0::3]
                             and puntos[2::3]==FUENTES[z]['puntos'][2::3] and set(puntos[1::3])=={-16275},
                             'Posiciones de Wolf diferentes de lo previsto')
                        claves=['o','p']
                    # Cada copia conserva la identidad, los retornos y las restantes opciones.
                    b=Body(block(bb.bytes(actor)))
                    p0=b.kids[0][0]
                    need(b.change({_op(b,p0,r):aa.bytes(_op(aa,orig,r)) for r in claves})==block(aa.bytes(orig)),
                         'Opciones ajenas alteradas')
            m['campaña' if normal else 'modos_especiales']+=1
    if z=='s12a':
        libre=entorno(hzm)
        antes=_val(aa,orig,'p')
        for q in range(0,57,3):
            x,y,z0=antes[q:q+3]
            z1=puntos[q+2]
            if z0==z1:continue
            need(0 in libre((x,z0,y),(x,z1,y)),'Obstáculo o falta de suelo en el desplazamiento de Wolf')
            m['desplazamientos_sobre_suelo']+=1
    return m


def comprobar_rex(rex,old,new):
    a,u,bases=rex._base(old)
    aa,bb=_table(old)[1],_table(new)[1]
    need(set(aa)==set(bb) and all(old[slice(*r)]==new[slice(*bb[k])] for k,r in aa.items()
         if k!=rex.PROCEDIMIENTO),'Cambio ajeno al constructor de REX')
    b=Body(new[slice(*bb[rex.PROCEDIMIENTO])])
    [v]=b.find(a.bytes(u))
    padre=b.by[v][4][-1]
    rama=b.kids[padre][b.kids[padre].index(v)-1]
    need(b.ident(rama)==g.IF_COMMAND,'No hay selector de REX antes del combate')
    inst=Body(block(b.bytes(rama)))
    need(b.change({rama:b''})==a.src,'Se alteraron instrucciones de REX ajenas a la vida')
    m=Counter()
    for i,d in enumerate((10,20,30,40,50)):
        for surv,gal,special in itertools.product((0,1),repeat=3):
            mem={DIF_GC:d,'140100c4':surv,'14040126':gal,'198015e4':special}
            normal=not (surv or gal or special)
            mem.update(dict.fromkeys(rex.VARIABLES,bases[i]))
            esperado=dict(mem)
            if normal:esperado.update(dict.fromkeys(rex.VARIABLES,[117,117,140,152,163][i]))
            ejecutar(inst,0,mem)
            need(mem==esperado,'Vida o modo de REX incorrectos')
            m['campaña' if normal else 'modos_especiales']+=1
    return m


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('cd1','cd2','dvd1','dvd2','rel'):cli.add_argument(k,type=Path)
    cli.add_argument('--convertidos',nargs=2,type=Path)
    a=cli.parse_args()
    cuenta=Counter(palabras_rel=verificar_motor(a.rel.read_bytes()))
    preparar(a.cd1,a.cd2)
    for i,archivo in enumerate((a.dvd1,a.dvd2),1):
        datos=archivo.read_bytes()
        nombres={n for n,_ in jefes_psx.objetivos(i)}
        fuente={n:(h,d) for n,t,h,d in recursos(datos,nombres)}
        if a.convertidos:
            salida=a.convertidos[i-1].read_bytes()
        else:
            salida,info=stage.rebuild(datos,i,(jefes_psx,))
            cuenta['recursos_releidos']+=info['recursos_releidos']
        del datos
        for n,t,h,d in recursos(salida,nombres):
            prev,script=fuente.pop(n)
            need(prev==h,'Cambio de geometría')
            cuenta.update(comprobar(n,script,d,h))
            cuenta['guiones']+=1
            # Rechazar la aplicación sobre un guion ya modificado.
            try:jefes_psx.aplicar(i,n,TAG,d)
            except ValueError:cuenta['reaplicaciones_rechazadas']+=1
            else:raise ValueError('Se permitió un segundo cambio de jefe')
        need(not fuente,'Faltan salas de jefe')
        del salida
    print(json.dumps(cuenta,ensure_ascii=False))


if __name__=='__main__':main()
