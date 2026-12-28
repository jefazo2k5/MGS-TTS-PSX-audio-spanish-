"""Contrasta límites y bytes ajenos. El ensayo no guarda ningún STAGE."""
from collections import Counter
import argparse, json, struct
from pathlib import Path
import jugable, stage, zonas
from .rejilla import sha,comprobar
from .analisis import perfil,recursos

def tablas(raw):
    # Lector de contraste que no usa la función de enumeración del conversor.
    n=int.from_bytes(raw[2:4],'big')
    capas=int.from_bytes(raw[60:64],'big')
    for layer in range(n):
        info=capas+layer*92
        sx,sy,sz=struct.unpack_from('>3I',raw,info+64)
        total,inicio=struct.unpack_from('>HI',raw,info+82)
        for celda in range(total):
            off=inicio+celda*52
            x,z,y=struct.unpack_from('>3i',raw,off)
            n,clave=struct.unpack_from('>HH',raw,off+28)
            addr=int.from_bytes(raw[off+48:off+52],'big')
            comprobar(clave==celda and addr+20*n<=len(raw),'Tabla inválida')
            datos=[]
            for rec in struct.iter_unpack('>8hI',raw[addr:addr+20*n]):
                a,b,c,m,d,e,f,q,t=rec
                comprobar(m==q==0,'Marcador de caja inesperado')
                datos.append((t,(a+x,b+y,c+z,d+x,e+y,f+z)))
            yield (layer,celda),off,(x,y,z),(sx,sy,sz),addr,datos

def ver_cajas(orig,mod,perfil,numeros):
    previstos=perfil['grupos']
    ids={int(p['id'],16) for p in previstos}
    lhs=list(tablas(orig));rhs=list(tablas(mod))
    comprobar(len(lhs)==len(rhs),'Rejilla alterada')
    copia=bytearray(mod[:len(orig)])
    for antes,despues in zip(lhs,rhs):
        comprobar(antes[:4]==despues[:4],'Posición o tamaño de la celda')
        (capa,celda),off,centro,paso,old_at,old=antes
        new_at,new=despues[4:]
        numeros['celdas']+=1
        numeros['entradas_de_origen']+=len(old)
        ajenas=[r for r in old if r[0] not in ids]
        comprobar(ajenas==[r for r in new if r[0] not in ids],'Se alteraron eventos ajenos a la conversión')
        numeros['entradas_ajenas_intactas']+=len(ajenas)
        if old_at!=new_at:
            comprobar(new_at>=len(orig) and len(old)<len(new),'Puntero reubicado sin crecimiento')
            copia[off+48:off+52]=orig[off+48:off+52]
            numeros['tablas_ampliadas']+=1
        else:
            comprobar(len(new)<=len(old),'Escritura fuera de la tabla anterior')
            copia[old_at:old_at+20*len(new)]=orig[old_at:old_at+20*len(new)]
        copia[off+28:off+30]=orig[off+28:off+30]
        for tag,v in old:
            if any(2*(v[i]-centro[i])>=paso[i] or 2*(v[i+3]-centro[i]) < -paso[i] for i in range(3)):
                raise ValueError('La tabla de origen no sigue el criterio de intersección')
            if any(2*(v[i+3]-centro[i])==-paso[i] for i in range(3)):
                numeros['bordes_superiores_de_origen']+=1
        esperado=Counter()
        for grupo in previstos:
            for layer,*v in grupo['cajas']:
                if capa!=layer:continue
                if any(v[k]>=centro[k]+paso[k]/2 or v[k+3]<centro[k]-paso[k]/2 for k in range(3)):continue
                caja=tuple(max(o-32000,min(w,o+32000)) for o,w in zip(centro*2,v))
                esperado[int(grupo['id'],16),caja]+=1
        comprobar(esperado==Counter(z for z in new if z[0] in ids),'Coordenada o celda distinta')
        numeros['entradas_en_perfiles']+=sum(esperado.values())
    comprobar(copia==orig,'Hay cambios sin justificar en la estructura HZM')
    comprobar(len(mod)%32==len(orig)%32,'No se conserva la alineación')

def comprobar_dvd(i,file,export,vistos):
    data=file.read_bytes()
    numer=Counter()
    jugable.leer_dvd(i,data)
    resumen=zonas.leer_dvd(i,data)
    plan=zonas.planes[i]
    esperados=zonas.objetivos(i)
    for area,tag,hzm,gcx in recursos(data,zonas.pares):
        p=plan[area,tag]
        hzm=zonas.con_patrullas(i,area,tag,hzm)
        comprobar(p['antes']==sha(hzm),'No se reprodujeron las patrullas')
        salida,log=zonas.aplicar(i,area,tag,hzm)
        comprobar(sha(salida)==p['despues'],'Firma de salida inesperada')
        ver_cajas(hzm,salida,p,numer)
        numer['areas_examinadas']+=1
        if log:
            esperados.remove((area,tag))
            numer['areas_modificadas']+=1
            if (area,tag) in jugable.patrullas[i]:
                numer['con_patrullas']+=1
            for fila in log:
                numer[fila['estado']]+=1
                numer['cajas_por_area_y_nombre']+=fila['cajas_psx']
                key=area,fila['nombre']
                critica={k:v for k,v in fila.items() if k!='comandos_gc'}
                comprobar(vistos.setdefault(key,critica)==critica,'Diferencia entre los dos DVD en '+area)
            for entrada in (salida,hzm[:-1],bytes([hzm[0]^1])+hzm[1:]):
                try:zonas.aplicar(i,area,tag,entrada)
                except ValueError:numer['rechazos_correctos']+=1
                else:raise ValueError('Se ha aceptado una entrada alterada')
    comprobar(not esperados and numer['areas_examinadas']==len(plan),'No se cubre el atlas')
    comprobar(resumen['cajas_psx']==numer['cajas_por_area_y_nombre'],'Recuento de cajas distinto')
    if export:
        resultado=export.read_bytes()
    else:
        resultado,rep=stage.rebuild(data,i,(jugable,zonas))
        numer['recursos_releidos']=rep['recursos_releidos']
    del data
    for area,tag,hzm,gcx in recursos(resultado,zonas.pares):
        p=plan[area,tag]
        comprobar(sha(hzm)==p['despues'],'Difiere el HZM instalado en '+area)
        # Exigir que los registros sigan sirviendo para las mismas cajas después
        # de convertir GCL, sin depender de las direcciones de los comandos.
        copia,_=perfil(area,i,tag,hzm,gcx,zonas.fuentes[i],zonas.pares[area])
        comprobar(copia['antes']==copia['despues'],'La geometría resultante no es estable en '+area)
        def clave(f):
            return [(g['id'],g['nombre'],g['firma'],g['cajas'],g['comandos_psx']) for g in f['grupos']]
        comprobar(clave(copia)==clave(p),'Cambió el destino de radio GC en '+area)
        numer['verificadas_en_archivo_instalado']+=1
    comprobar(numer['verificadas_en_archivo_instalado']==len(plan),'Falta un área al releer')
    return numer


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('cd1','cd2','dvd1','dvd2'):
        parser.add_argument(k,type=Path)
    parser.add_argument('--convertidos',nargs=2,type=Path)
    args=parser.parse_args()
    jugable.preparar(args.cd1,args.cd2)
    info={'origen':zonas.preparar(args.cd1,args.cd2)}
    vistos={}
    for i,dvd in enumerate((args.dvd1,args.dvd2),1):
        salida=args.convertidos[i-1] if args.convertidos else None
        info['dvd'+str(i)]=comprobar_dvd(i,dvd,salida,vistos)
    info['total']=dict(areas=len({a for a,_ in vistos}),grupos=len(vistos),
                       cajas=sum(g['cajas_psx'] for g in vistos.values()),
                       estados=dict(Counter(g['estado'] for g in vistos.values())))
    print(json.dumps(info,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
