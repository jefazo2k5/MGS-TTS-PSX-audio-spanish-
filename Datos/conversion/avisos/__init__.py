"""Conserva las llamadas del segundo montacargas únicamente en su recorrido jugable PSX."""
from pathlib import Path
from historia import sustituir
from historia.gcl import Body,formula,block,proc,PROG as G,LLAVE,need,g,translate
from historia.origen import items
from Narrativa_S22.darpa_stage_patch import hash24,TRAP
from reglas.reglas import _table
from radio_pal import parsed_stage
from psx import gcx_psx as p
from llave import RUTAS,CAMBIOS,TEMP

TAG=0x06180720
_datos=None

def objetivos(disc):
    return {('area24a',TAG)} if disc==2 else set()

def buscar(path):
    data=Path(path).read_bytes()
    hallados={}
    salas=set()
    voces={v[3]&0xffffff for v in RUTAS}
    for reg in p.stage_index(data):
        z=reg[0]
        if z[:1] not in ('s','d') or not z[1:2].isdigit():continue
        for k,e,raw in p.iter_stage(data,*reg):
            if k!='ea54' or e!=b'g':continue
            guion=p.Reader(raw).script()
            salas.add(z)
            for pr,programa in guion.items():
                for x,guardas in items(programa):
                    if x['cmd']!='radio':continue
                    for opcion,argumentos in x.get('options',{}).items():
                        for valor in argumentos:
                            if type(valor)!=int or valor&0xffffff not in voces:continue
                            need(z=='s14e' and opcion=='c' and pr not in hallados,
                                 'La conversación PSX ya existe fuera del montacargas')
                            need(guardas and guardas[-1][1],'Aviso PSX sin fase conocida')
                            [ret]=guion[x['options']['p'][0]['proc']]['commands']
                            hallados[pr]=dict(zona=z,pc=x['at'],frecuencia=argumentos[0],
                                voz=valor,condicion=guardas[-1][0],avance=ret['args'][0]['hex'])
    need({'s14e','s16a','s16b','s16c','s16d'}<=salas and len(salas)>=61,
         'Escaneo incompleto de escenarios PSX')
    for pr,_,freq,voz,*rest in RUTAS:
        need(pr in hallados and hallados[pr]['voz']==voz and hallados[pr]['frecuencia']==freq,
             'Faltan los avisos originales de s14e')
    return dict(salas=sorted(salas),avisos=hallados)

def preparar(ps1,ps2):
    global _datos
    _datos=None
    a,b=buscar(ps1),buscar(ps2)
    need(a==b,'Las referencias del montacargas difieren entre CD')
    _datos=a
    return a

def cuerpo(d,k):
    return Body(d[slice(*_table(d)[1][k])])

def huella(ref):
    return ref['procedure'],ref['command_hex']

def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):return raw,[]
    need(_datos is not None,'Falta la búsqueda de avisos en PSX')
    need(all(cuerpo(raw,k).src==block(formula(['=',TEMP,TEMP])) for k,_ in CAMBIOS),
         'La conversión de la llave debe aplicarse antes de los avisos')
    filas=[]
    refs=parsed_stage(raw,name)['references']
    retiradas=set()
    out=raw
    for pr,_,freq,voz,ret,dirgc,packed,cb in RUTAS:
        x=_datos['avisos'][pr]
        [r]=[a for a in refs if a['packed']==packed]
        k=r['procedure']
        need((r['kind'],r['frequency'],r['activation'],r['callback'])==('c',freq,3,cb),
             'El aviso de respaldo no corresponde al montacargas')
        avance=translate(p.decode_expr(x['avance']))
        need(cuerpo(out,cb).src==block(formula(avance)),'El aviso secundario tiene efectos adicionales')
        b=cuerpo(out,k)
        [u]=b.find(bytes.fromhex(r['command_hex']))
        rama=b.by[u][4][-1]
        need(b.bytes(rama)==block(b.bytes(u)),'La rama secundaria contiene otras acciones')
        padre=b.by[rama][4][-1]
        prueba=b.kids[padre][0]
        principal=cuerpo(out,'main')
        if k=='25dac6':
            volumen=0x625af7
            [llamada]=principal.find(proc(k))
            condicion=['&&',['&&',['<=',293,G],['<',G,294]],['==',LLAVE,3]]
            need(b.ident(padre)==g.IF_COMMAND and b.kids[0][:-1]==[padre] and
                 b.kids[padre][:-1]==[prueba,rama],'Procedimiento de reserva distinto')
        else:
            need(k=='main' and b.by[padre][1]>>4==5 and b.src[b.by[padre][2]]==ord('i'),
                 'Se esperaba un aviso alternativo en main')
            volumen=0x625af5
            llamada=u
            condicion=['&&',['&&',['<=',295,G],['<=',G,296]],['==',LLAVE,3]]
            decision=b.by[padre][4][-1]
            need(b.ident(decision)==g.IF_COMMAND and
                 b.bytes(b.kids[decision][0])==formula(['<',G,276]),
                 'El primer aviso del volumen no es el de la llegada a la base')
        [trap]=[t for t in principal.by[llamada][4] if principal.ident(t)==TRAP]
        args=principal.kids[trap]
        need([principal.bytes(q) for q in args[:3]]==[hash24(volumen),hash24(0xf6d542),
            bytes.fromhex('556d0618dd88')] and b.bytes(prueba)==formula(condicion),
            'Volumen o condición de acceso al aviso distintos')
        # Se retira exclusivamente el comando de radio. Se preservan la
        # trampa, la prueba de fase, el callback y la rama temprana de 14112.
        out=sustituir(out,k,[(rama,b.bytes(rama),block())])
        retiradas.add(huella(r))
        filas.append(dict(tipo='aviso_fuera_de_zona',origen_psx='s14e/'+pr,pc=x['pc'],
                          frecuencia=freq,voz_psx=hex(voz),registro_eliminado=hex(packed),
                          volumen=hex(volumen),condicion_gc=condicion,
                          conservado_en='area22b',avance=avance[-1]))
    finales=parsed_stage(out,name)['references']
    need(len(retiradas)==2 and len(finales)==len(refs)-2 and
         [huella(a) for a in finales]==[huella(a) for a in refs if huella(a) not in retiradas],
         'Se alteraron otros avisos de la base')
    return out,filas
