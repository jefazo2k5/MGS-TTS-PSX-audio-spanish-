"""Repite el recorte de pausas guardado en cada receta a 1×.""" 
import mgs_pcm as pcm
import numpy as np
from mgs_pcm import exigir
def muestras(ms):return round(ms*44.1)

def _montar(x, d, registro=None, bloque=None):
    p, q = d["psx_f"]
    pos = p
    partes = []
    fundido = muestras(7)
    for t in d["cambios"]:
        a, z = t["corte_f"]
        exigir(pos <= a - fundido and z+fundido <= q, "Corte de pausa no válido")
        partes.append(x[pos:a-fundido])
        if registro is not None:
            from colas_voz import cruzar_pausa
            cruce = None if t["insertar_f"] else cruzar_pausa(x,a,z,fundido,d["pausas"])
            registro.setdefault("empalmes",[]).append(dict(
                bloque=bloque, corte_f=[a,z], cruce_f=0 if cruce is None else len(cruce)))
            if cruce is not None:
                partes.append(cruce)
                pos=z+fundido
                continue
        env = pcm.rampa(2*fundido, 7.)
        partes.append(x[a-fundido:a] * env[fundido:])
        if t["insertar_f"]:
            partes.append(np.zeros((t["insertar_f"], 2), np.float32))
        partes.append(x[z:z+fundido] * env[:fundido])
        pos = z + fundido
    partes.append(x[pos:q])
    return np.concatenate(partes) if len(partes) > 1 else partes[0].copy()


def _mezcla(d):
    m = d["salida_f"][1] - d["salida_f"][0]
    r = {k:d[k] for k in ("salida_f", "zona_f", "ganancia", "reduccion", "ajuste_pico",
                           "fundido_ms", "fundido_base_ms")}
    # El donante temporal ya contiene los cortes de pausa. Siempre se copia.
    r.update(psx_f=[0, m], mapa_f=[[0, 0], [m, m]], algoritmo={"tipo":"copiar"})
    return r



def reconstruir(f, r, gc, fondo, donante, salida, registro=None):
    exigir(r['modo']=='pausas_1x' and f['n']==r['n'] and f['id']==r['id'] and f['dvd']==r['dvd'],'Modo 1× incompatible')
    from colas_voz import decidir, espacios
    libres=espacios(f,r) if registro is not None else {}
    fuentes={}
    edicion=dict(f,bloques=[],_previstas_1x=True,ganancia_global=r['ganancia_global'])
    for i,b in enumerate(r['bloques']):
        if b['estado']!='INSERTADA':continue
        don=donante(b['fuente'])
        y=_montar(don,b,registro,i+1)
        cola=None
        if registro is not None:
            origen=f['bloques'][i]
            exigir(b['fuente']==origen['fuente'] and b['psx_f']==origen['receta']['psx_f'],
                   'La fuente de la pausa no coincide con la toma de PSX')
            cola=decidir(don,dict(origen,receta=b),libres[i],i+1)
        a,z=b['salida_f']
        exigir(len(y)==z-a,'La duración de la toma 1× ha cambiado')
        fuentes[i]=y
        edicion['bloques'].append(dict(accion='ES',fuente=i,receta=_mezcla(b),_cola=cola))
    return pcm.reconstruir(edicion,gc,fondo,fuentes.__getitem__,salida,registro=registro)
