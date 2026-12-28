"""Repite el recorte de pausas guardado en cada receta a 1×.""" 
import mgs_pcm as pcm
import numpy as np
from mgs_pcm import exigir
def muestras(ms):return round(ms*44.1)

def _montar(x, d):
    p, q = d["psx_f"]
    pos = p
    partes = []
    fundido = muestras(7)
    for t in d["cambios"]:
        a, z = t["corte_f"]
        exigir(pos <= a - fundido and z+fundido <= q, "Corte de pausa no válido")
        partes.append(x[pos:a-fundido])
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
    fuentes={}
    edicion=dict(f,bloques=[],ganancia_global=r['ganancia_global'])
    for i,b in enumerate(r['bloques']):
        if b['estado']!='INSERTADA':continue
        y=_montar(donante(b['fuente']),b)
        a,z=b['salida_f']
        exigir(len(y)==z-a,'La duración de la toma 1× ha cambiado')
        fuentes[i]=y
        edicion['bloques'].append(dict(accion='ES',fuente=i,receta=_mezcla(b)))
    return pcm.reconstruir(edicion,gc,fondo,fuentes.__getitem__,salida,registro=registro)
