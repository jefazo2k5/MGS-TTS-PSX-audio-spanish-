"""Contraste de las referencias de escenario. Las direcciones salen de los dos STAGE."""
from collections import Counter,defaultdict
from historia.gcl import need
from .bifurcaciones import ramas_psx
from . import mei,nastasha
from .guion import uno

CABECERAS={(14112,0x5c625):14011,(14112,0x5c757):14012,
 (14180,0x8f947):14085,(14180,0xa613b):14085,
 (14152,0x1a042e):14085,(14152,0x1a1ff0):14252}

def analizar(ids_psx,ids_gc,estructuras,pcm_gc,pcm_psx,reducir,entrantes,radios,ediciones):
    entran={(x['frecuencia'],x['call']):x for x in entrantes}
    camaras={};verificadas={}
    for e in ediciones:
        for x in e.get('camaras',[]):camaras[x['frecuencia'],x['call']]=x
        if e.get('familia') in ('campbell','otacon','miller','miller_extra','mei','nastasha'):
            [pc]=e['psx']
            verificadas[pc]=e['packed']
    sonidos=defaultdict(set)
    for (f,pk),v in estructuras.items():
        seq=tuple(pcm_gc(n) for n,_,_ in v)
        for t in (seq,reducir(seq,v)):sonidos[f,t].add(pk)
        if f==14152:
            t=tuple(pcm_gc(n) for n,_ in nastasha._plegar(v))
            sonidos[f,t].add(pk)
    res=[];resto=[]
    for (f,c),usos in sorted(ids_psx.items()):
        cab=CABECERAS.get((f,c),f)
        origen=ramas_psx(radios,c,cab)
        modos=sorted({x[2] for x in usos})
        tipos=[];extra=[];faltan=[];sensor=None
        if cab!=f:tipos.append('frecuencia_del_escenario')
        if (f,c) in entran:
            v=entran[f,c];pk=v['packed'];tipos.append('entrante')
            if v['tipo']!='secuencia':tipos.append(v['tipo'])
        else:
            voces=origen
            if f==14096 and len(voces)>1:
                voces=mei._errores(voces);tipos.append('guardado_pc')
            if (f,c)==(14085,0x103430):
                need(len(voces)==4 and voces[1][1]=={1:41954},'Cambio en el botón del ascensor')
                voces=voces[:1]+voces[2:];tipos.append('cancelar_circulo')
            ps=tuple(pcm_psx(s) for _,s,_ in voces)
            if c in (0x10e4c0,0xaa00b) and f==14085:
                j=uno(i for i,v in enumerate(voces) if v[1].get(1)==48650)
                ps=ps[:j]+(pcm_gc(0x4c8d),pcm_gc(0x4c9a))+ps[j+1:]
                tipos.append('consejo_en_dos_pistas')
            if (f,c)==(14112,0x6b76e):
                need(len(voces)==21 and all((['!',0,{'var':'14020203'}],False) in w[2] for w in voces[-2:]),
                     'Otra condición de salida de Otacon')
                faltan=[x[0] for x in voces[-2:]]
                ps=ps[:-2];tipos.append('torre_parcial')
            opciones=set(sonidos.get((f,ps),set()))
            if c==0xb515d and f==14085:
                pk=verificadas[c];v=estructuras[f,pk]
                j=uno(i for i,x in enumerate(v) if x[:2]==(0x56f8,'e27470'))
                need(j==90 and not v[j][2][-1][1] and tuple(pcm_gc(n) for n,_,_ in v[:j]+v[j+1:])==ps,
                     'Ruta de regreso de Wolf diferente')
                opciones={pk};extra.append('wolf_fuera_de_la_sala');tipos.append('rama_pal_adicional')
            if c in (0x1543c4,0x160287) and f==14152:
                pk=verificadas[c]
                v=nastasha._plegar(estructuras[f,pk])
                # El conversor de la frecuencia acaba de cotejar el PCM concatenado.
                need(pk in nastasha.REX and v[4][0]==0x9573 and v[5][0]==0x959d and
                     tuple(pcm_gc(n) for n,_ in v)==ps[:4]+(pcm_gc(0x9573),)+ps[5:],
                     'Las tomas unidas de REX ya no coinciden')
                opciones={pk};tipos.append('union_rex')
            if len(opciones)>1:
                if (f,c) in camaras:
                    sensor=camaras[f,c]
                    opciones&={sensor['packed']};tipos.append('sensor_de_camara')
                elif f==14085 and c in (0xbedd9,0x10da4b,0xbf4ab,0x10e127):
                    muelle=any(z=='s00a' for z,_,_ in usos)
                    opciones={pk for pk in opciones if any(z=='area01a' for z,_,_ in ids_gc[f,pk])==muelle}
                    tipos.append('sala_de_ayuda')
                else:
                    opciones={pk for pk in opciones if {x[2]for x in ids_gc[f,pk]}==set(modos)}
                    tipos.append('tipo_de_consulta')
            if len(opciones)!=1:
                resto.append(dict(frecuencia=f,call=c,opciones=sorted(opciones),modos=modos))
                continue
            [pk]=opciones
            if c in verificadas:need(verificadas[c]==pk,'La edición y la comprobación de radio discrepan')
            if len(estructuras[f,pk])>len(ps)+len(extra):tipos.append('retratos_alternativos')
        if not tipos:tipos.append('secuencia')
        destino=ids_gc[f,pk]
        pal=sorted({x[2] for x in destino})
        res.append(dict(frecuencia=f,cabecera=cab,call=c,packed=pk,modos=modos,modos_pal=pal,
                        usos_sin_destino=sorted(set(modos)-set(pal)),origen=sorted(usos),destino=sorted(destino),
                        criterios=tipos,sensor=sensor,fragmentos_psx=len(origen),fragmentos_pal=len(estructuras[f,pk]),
                        ramas_psx_pendientes=faltan,ramas_pal_extra=extra,
                        ids_voz=sorted({n for n,_,_ in estructuras[f,pk]})))
    return dict(referencias=res,pendientes=resto,
                variantes_sin_destino=sum(bool(x['usos_sin_destino']) for x in res),
                casos_por_canal=dict(Counter(x['frecuencia'] for x in res)))
