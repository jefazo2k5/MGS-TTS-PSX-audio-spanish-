"""Contrasta los avisos del montacargas, los volúmenes del hangar y los lectores PAL."""
import itertools,sys
from pathlib import Path
from Narrativa_S22 import stage_full as sf
from . import preparar,aplicar,TAG,need,cuerpo,G,LLAVE,parsed_stage,hash24,g,TRAP
import llave
from llave.pruebas import RUTA,comprobar_viajes,check_card,comprobar_ruta,ejecutar

def prueba(ps1,ps2,dvd,final=False):
    origen=preparar(ps1,ps2)
    llave.preparar(ps1,ps2)
    data=Path(dvd).read_bytes()
    salas={}
    hzm={}
    for reg in sf.stage_index(data):
        z=reg['name']
        if z not in RUTA:continue
        for grupo,raw in sf._groups(data,reg):
            for x in grupo['resources']:
                if x['tag']==TAG:salas[z]=raw[x['offset']:x['end']]
                if z=='area24a' and x['tag']==0x0781680b:
                    payload=raw[x['offset']:x['end']]
                    for k in (0x625af7,0x625af5):
                        hzm[hex(k)]=payload.count(k.to_bytes(4,'big'))
    need(hzm=={'0x625af7':1,'0x625af5':2},'Faltan los volúmenes de aviso del hangar')
    zona='area24a'
    if not final:
        before=salas[zona]
        despues,filas=aplicar(2,zona,TAG,before)
        need(len(filas)==2,'Cantidad de avisos incorrecta')
        salas[zona]=despues
        antes=parsed_stage(before,zona)
        need(len(antes['opaque'])==len(parsed_stage(despues,zona)['opaque']),'Instrucción opaca alterada')
        for v in filas:
            [ref]=[a for a in antes['references'] if a['packed']==int(v['registro_eliminado'],16)]
            b=cuerpo(before,ref['procedure'])
            [u]=b.find(bytes.fromhex(ref['command_hex']))
            k=b.by[u][4][-2]
            expr=b.bytes(b.kids[k][0])
            casos=[(f,c) for f,c in itertools.product(range(360),range(4))
                   if ejecutar(expr,{G:f,LLAVE:c})]
            esperado=[(293,3)] if v['frecuencia']==14180 else [(295,3),(296,3)]
            need(casos==esperado,'Condición de origen no demostrada')
    main=cuerpo(salas[zona],'main')
    for k in (0x625af7,0x625af5):
        [u]=main.find(hash24(k))
        need(main.ident(main.by[u][4][-1])==TRAP,'Se eliminó una trampa del hangar')
    refs=parsed_stage(salas[zona],zona)['references']
    need(not any(a['packed'] in (0x50b80c3,0xa0b8921) for a in refs),'Aviso duplicado en base')
    need(any(a['packed']==0x70b6b47 and a['callback']=='24264c' for a in refs),'Pérdida de la primera llamada')
    return dict(guiones_por_cd=len(origen['salas']),volumenes=hzm,viajes=comprobar_viajes(salas['area22b']),
                lectores=check_card(salas['area24b']),**comprobar_ruta(salas))

if __name__=='__main__':print(prueba(*sys.argv[1:4],final='--final' in sys.argv))
