"""Verifica los mensajes de barandilla a los que se limita rodar_psx.h."""
from historia.gcl import Body,g,need,literal,sf
from reglas.reglas import _table

SALAS={'area01a','area02a','area04a','area07a','area09a','area15a','area17b','area17c','area17e','area21a','area24a'}
RUTAS={'1930c6','e99142','f2a142','c924c5'}
MSG=bytes.fromhex('c72238')
PREFIJO=[bytes.fromhex('0642d5f6'),bytes.fromhex('06000000')]
CONTROL=bytes.fromhex('3d138d0e6cc92b08040646c06c5266c10000c2aba0')

def revisar(disc,datos):
    from stage import assets
    rutas={}
    for r in sf.stage_index(datos):
        n=r['name']
        if n not in SALAS:continue
        for offset,grupo in sf._groups(datos,r):
            for tag,raw in assets(grupo,offset):
                if tag!=0x06180720:continue
                _,t=_table(raw)
                for k in sorted(RUTAS.intersection(t)):
                    a,z=t[k]
                    guion=Body(raw[a:z])
                    mensajes=[]
                    for pc in guion.by:
                        if guion.ident(pc)!=MSG:continue
                        args=[guion.bytes(j) for j in guion.kids[pc]]
                        if args[:2]!=PREFIJO:continue
                        if len(args)!=10 or args[5]!=literal(4):continue
                        need(args[2] in (literal(0),literal(1)) and args[3] in
                             [literal(v) for v in (0,1024,3072,2049,2050,2051,2055)] and
                             args[4]==literal(-1) and args[6]==literal(0x403) and
                             any(guion.ident(j)==g.IF_COMMAND and guion.bytes(guion.kids[j][0])==CONTROL
                                 for j in guion.by[pc][4]),'Variante de suspensión desconocida en '+n)
                        mensajes.append(pc)
                    if mensajes:
                        need(len(mensajes)==6,'Mensajes de borde incompletos')
                        rutas.setdefault(n,{})[k]=mensajes
    return dict(dvd=disc,reglas=rutas,peticiones=sum(len(v) for a in rutas.values() for v in a.values()))
