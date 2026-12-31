"""Cruza los dos CD, las funciones PAL y las superficies de cada DVD al instalar."""
from pathlib import Path
import csv
from collections import Counter
from . import suelo,guardias,puertas,verificar,pruebas
from Narrativa_S22 import stage_full as sf
from Narrativa_S22.darpa_stage_patch import need,sha
from stage import assets
GCL=suelo.GCL
mapas={}
cd={}
patrullas={}
accesos_pal={}
def preparar(ps1,ps2):
    accesos_pal.clear();mapas.clear();cd.clear();patrullas.clear();suelo.planes.clear();puertas.planes.clear()
    with Path(__file__).with_name('salas.csv').open(encoding='utf8') as f:
        atlas=list(csv.DictReader(f))
    cd['atlas']=atlas
    cd['objetos'],cd['cantidad']=suelo.origen(ps1,ps2,atlas)
    fuentes=[guardias.perfiles_cd(Path(c).read_bytes()) for c in [ps1,ps2]]
    for area,(esc,pares) in guardias.PARES.items():
        [fila]=[r for r in atlas if r['PSX']==esc and r['GC']==area]
        key=esc,fila['HZM']
        h=fuentes[0][key]
        rutas=guardias.extraer_psx(h)
        refs=guardias.referencias_ps(fuentes[0][esc,'ea54'])
        need(fuentes[1][key]==h and refs==guardias.referencias_ps(fuentes[1][esc,'ea54']) and set(pares)<=set(refs),
             'Los guardias difieren entre CD en '+esc)
        puntos={str(s):[list(v) for v in rutas[s]] for s in sorted(pares)}
        m=sorted([[r,s] for s in pares for r in pares[s]])
        need(len(set(r for r,_ in m))==len(m),'Rutas solapadas en '+area)
        mapas[area]=dict(origen=esc,desfase=[int(fila['pared_d'+a]) for a in 'XYZ'],pares=m,
                         hzm=fila['HZM'],sha_psx=sha(h),psx=puntos,refs_psx={str(s):refs[s] for s in pares})
    return dict(patrullas={a:dict(psx=t['origen'],referencias=t['refs_psx'],huella=t['sha_psx']) for a,t in mapas.items()},
        cantidades={nombre:cd['cantidad'][tipo] for _,tipo,nombre in suelo.PARES.values()})

def _accesos(raw):
    return sorted((z['proc'],z['zona'],z['actor'],z['nivel']) for z in puertas.identificar(raw))

def verificar_accesos(disco,datos):
    # Releer los sensores tras todas las conversiones, ignorando los cambios
    # de posición de los procedimientos ajenos a la puerta.
    esperados=accesos_pal[disco]
    n=sum(map(len,esperados.values()))
    need(n==(30 if disco==1 else 14),'Número de sensores PAL inesperado')
    vistos={}
    for reg in sf.stage_index(datos):
        nombre=reg['name']
        if nombre not in esperados:continue
        for grupo,blob in sf._groups(datos,reg):
            for tag,raw in assets(blob,grupo):
                if tag!=GCL:continue
                need(nombre not in vistos,'Guion duplicado en '+nombre)
                vistos[nombre]=_accesos(raw)
                need(vistos[nombre]==esperados[nombre],'Acceso automático PAL alterado en '+nombre)
    need(vistos==esperados,'Faltan salas con tarjeta automática en el DVD '+str(disco))
    return n

def leer_dvd(disco,base,manual=False):
    accesos_pal[disco]={}
    suelo.planes[disco]={};puertas.planes[disco]={};patrullas[disco]={}
    for reg in sf.stage_index(base):
        zona=reg['name']
        if not zona.startswith('area'):continue
        recurso=[(t,d) for grp,blob in sf._groups(base,reg) for t,d in assets(blob,grp) if t==GCL or t>>24==7]
        gcx=[d for t,d in recurso if t==GCL]
        if not gcx:continue
        [guion]=gcx
        hzm=[(t,d) for t,d in recurso if t>>24==7]
        cambios=suelo.plan(disco,zona,guion,hzm,cd['atlas'],cd['objetos'],cd['cantidad'])
        if cambios:suelo.planes[disco][zona]=cambios
        if manual:
            links=puertas.identificar(guion)
            if links:puertas.planes[disco][zona]=links
        else:
            accesos=_accesos(guion)
            if accesos:accesos_pal[disco][zona]=accesos
        if zona in mapas:
            [(tag,pal)]=hzm
            perfil=mapas[zona]
            refs=guardias.referencias_gc(guion)
            need(all(r in refs for r,s in perfil['pares']),'Faltan rutas PAL en '+zona)
            nuevo,rows=guardias.convertir(pal,perfil)
            if rows:
                need(len(nuevo)==len(pal),'Cambio de tamaño de la geometría')
                patrullas[disco][zona,tag]=(sha(pal),sha(nuevo),rows)
    n=sum(map(len,puertas.planes[disco].values()))
    need(n==((30 if disco==1 else 14) if manual else 0),'Cambió el número de puertas')
    return dict(salas_objetos=len(suelo.planes[disco]),sensores=n,salas_guardias=len(patrullas[disco]))

def objetivos(disc):
    return {(n,GCL) for n in set(suelo.planes[disc])|set(puertas.planes[disc])}|set(patrullas[disc])

def aplicar(disc,name,tag,raw):
    if (name,tag) in patrullas[disc]:
        a,b,referencia=patrullas[disc][name,tag]
        need(sha(raw)==a,'Cambió el recorrido de entrada')
        out,rows=guardias.convertir(raw,mapas[name])
        need(sha(out)==b and rows==referencia,'Cambió el recorrido de salida')
        return out,rows
    if tag!=GCL:return raw,[]
    out,items=suelo.aplicar(disc,name,tag,raw)
    out,accesos=puertas.aplicar(disc,name,tag,out)
    pruebas.verificar(disc,name,out)
    return out,items+accesos
