"""Límites de activación de radio. Se aplica a los HZM después de jugable."""
from collections import Counter,defaultdict
from pathlib import Path
from psx import psx_extract as ext
import jugable
from .analisis import perfil,recursos
from .rejilla import convertir,comprobar,sha

pares=defaultdict(list)
fuentes={}
planes={}
CD_SHA=('2f47ad0aaf12ef6bba457fb0ac60e95eaf3c095a19b47ddd3f34db2fbd202eb5',
        '66bbd49ee162d0b40bbc4f91bd05f80636c77be4b3c42d9df2ea9ea04af2e9a9')


def origen(cd,i,necesarios):
    raw=Path(cd).read_bytes()
    comprobar(sha(raw)==CD_SHA[i-1],'Revisión PSX incompatible en el CD '+str(i))
    datos={}
    for row in ext.stage_index(raw):
        nombre=row[0]
        if nombre not in necesarios: continue
        for tag,kind,blob in ext.iter_stage(raw,*row):
            if (kind==b'h' and tag in necesarios[nombre]) or (kind==b'g' and tag=='ea54'):
                clave=nombre,tag
                comprobar(clave not in datos or datos[clave]==blob,'Identificador PSX ambiguo en '+nombre)
                datos[clave]=blob
    comprobar(set(datos)=={(k,t) for k,v in necesarios.items() for t in v|{'ea54'}},'Faltan guiones o geometría en PSX')
    return datos


def preparar(ps1,ps2):
    fuentes.clear()
    pares.clear()
    planes.clear()
    necesarios=defaultdict(set)
    for row in jugable.cd['atlas']:
        for tag in row['HZM'].split():
            nombre=row['PSX']
            pares[row['GC']].append((nombre,tag,tuple(int(row['pared_d'+a]) for a in 'XYZ')))
            necesarios[nombre].add(tag)
    for i,cd in enumerate((ps1,ps2),1):
        fuentes[i]=origen(cd,i,necesarios)
    return dict(areas=len(pares),guiones_por_cd=len(necesarios),hzm_por_cd=sum(map(len,necesarios.values())))


def con_patrullas(disco,area,tag,hzm):
    if (area,tag) in jugable.patrullas[disco]:
        hzm,_=jugable.aplicar(disco,area,tag,hzm)
    return hzm


def leer_dvd(disco,base):
    comprobar(disco in jugable.patrullas,'Se necesita leer el DVD de jugable antes de proyectar las zonas')
    plan={}
    estados=Counter()
    auditoria=[]
    cajas=0
    for area,tag,hzm,gcx in recursos(base,pares):
        comprobar((area,tag) not in plan,'Destino duplicado en '+area)
        hzm=con_patrullas(disco,area,tag,hzm)
        ficha,filas=perfil(area,disco,tag,hzm,gcx,fuentes[disco],pares[area])
        plan[area,tag]=ficha
        for _,_,nombre,estado,n,antes,despues,motivo in filas:
            estados[estado]+=1
            if estado in ('restaurada','convertida'):
                cajas+=n
            else:
                auditoria.append(dict(area=area,origen_psx=nombre,estado=estado,motivo=motivo))
    comprobar(len(plan)=={1:24,2:29}[disco],'Cambió la lista de áreas del atlas')
    planes[disco]=plan
    return dict(dvd=disco,areas=len(plan),modificadas=len(objetivos(disco)),
                cajas_psx=cajas,estados=dict(estados),sin_cambios=auditoria)


def objetivos(disc):
    return {k for k,v in planes[disc].items() if v['antes']!=v['despues']}


def aplicar(disc,name,tag,raw):
    if (name,tag) not in objetivos(disc):
        return raw,[]
    ficha=planes[disc][name,tag]
    comprobar(sha(raw)==ficha['antes'],'Recurso de origen desconocido o falta aplicar patrullas en '+name)
    salida,informe=convertir(bytes(raw),ficha['grupos'])
    comprobar(sha(salida)==ficha['despues'],'El resultado no coincide en '+name)
    grupos={g['nombre']:g for g in ficha['grupos']}
    for row in informe:
        grupo=grupos[row['nombre']]
        row.update({k:grupo[k] for k in ('cajas','firma','comandos_psx','comandos_gc')})
    return salida,[i for i in informe if i['estado']!='coincide']
