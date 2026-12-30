"""Conserva la caída real de la voz de PSX dentro de los huecos de la receta."""
import numpy as np

HZ = 44100
PASO = 441                       # 10 ms a 44,1 kHz
MAXIMO = 24 * PASO               # 240 ms
GUARDA = round(.015*HZ)


def marcar_limite(b, marcas):
    """Se ejecuta al resolver la receta, antes de retirar los índices de palabra."""
    if b.get('accion') != 'ES':
        return
    r = b['receta']
    q = r['psx_f'][1]
    limite = r['ventana_psx_f'][1]
    if '_fragmento' in b or not marcas:
        limite = q
    else:
        for _, _, t0, t1, *_ in marcas:
            if t0 is None or t1 is None:
                continue
            a, z = round(t0*HZ), round(t1*HZ)
            if a < q < z:
                limite = q
            elif a >= q:
                limite = min(limite, a - round(.035*HZ))
    b['limite_cola_f'] = max(q, limite)


def espacios(f, uno=None):
    """Respeta la próxima entrada real, incluso cuando falta una voz española."""
    limites = []
    eventos = []
    tomas = []
    for i, b in enumerate(f['bloques']):
        x = uno['bloques'][i] if uno is not None else b.get('receta')
        activo = x.get('estado') == 'INSERTADA' if uno is not None else b.get('accion') == 'ES'
        if activo:
            a, z = x['salida_f']
            eventos.append((a, i))
            tomas.append((i, b['fuente'], x['psx_f'][0]))
            limites.append([z, b.get('limite_cola_f', x['psx_f'][1])])
        else:
            eventos.append((round(b['inicio']*HZ), i))
            limites.append(None)
    salida = {}
    for a, i in eventos:
        if limites[i] is None:
            continue
        z, final = limites[i]
        # Tomas sucesivas de la misma fuente pueden tener aire antes de la palabra.
        prox = min((p for h, k, p in tomas if h != i and k == f['bloques'][i]['fuente']
                    and p >= f['bloques'][i]['receta']['psx_f'][1]), default=final)
        siguiente = min((p for p, h in eventos if h != i and p >= a), default=f['n'])
        salida[i] = (max(0, min(f['n'], siguiente)-z-GUARDA), min(final, prox))
    return salida


def decidir(x, b, libre, bloque):
    """Filtro conservador. La amplitud por sí sola no identifica una reverberación."""
    q = b['receta']['psx_f'][1]
    t = b['receta']['salida_f'][1]
    hueco, limite = libre
    n = min(MAXIMO, hueco, limite-q, len(x)-q) // PASO
    log = dict(bloque=bloque, fuente=b['fuente'], fin_psx_f=q, fin_salida_f=t,
               margen_f=max(0, n*PASO), cola_f=0)
    def omitir(motivo):
        log['decision'] = motivo
        return None, log
    if n < 4 or q < 4*PASO:
        return omitir('Sin margen seguro')
    # Ambos canales comparten envolvente. La diferencia primera avisa de
    # consonantes o golpes agudos aunque el nivel de banda ancha apenas suba.
    local = x[q-4*PASO:q+n*PASO]
    def db(y):
        nivel = np.mean(y.reshape(-1,PASO,2)**2, axis=(1,2), dtype=np.float64)
        return 10*np.log10(1.e-14 + nivel)
    rms = db(local)
    agudo = db(np.diff(local, axis=0, prepend=local[:1]))
    ref = float(np.mean(rms[2:4]))
    log['dbfs_antes'] = round(ref, 2)
    if ref < -68 or rms[4] < -71 or rms[4] < ref-16:
        return omitir('Señal insuficiente')
    if rms[3] > np.mean(rms[:3])+5 or rms[4] > ref+3.5:
        return omitir('Ataque en el corte')
    tope = n
    for i in range(4,len(rms)):
        # Alejar el final de una nueva sílaba, de un golpe o de un residuo.
        if (rms[i] > ref+4 or rms[i] > np.mean(rms[i-3:i])+5.5 or
                (agudo[i] > np.mean(agudo[i-3:i])+7 and agudo[i] > -76)):
            tope = max(0, i-4-2)
            break
        if rms[i] < -73:
            tope = i-4
            break
    if tope < 4:
        return omitir('Caída demasiado corta')
    # Evitar sostener ruido de fondo o prolongar una vocal estable.
    curva = rms[4:4+tope]
    caida = ref - float(np.mean(curva[-min(4,tope//2):]))
    if caida < 3 or np.mean(curva[-(tope//2):]) > np.mean(curva[:tope//2])+1:
        return omitir('Sin caída clara')
    m = tope * PASO
    post = x[q:q+m].copy()
    # El último grano WSOLA termina en q. El primer frame real siguiente
    # enlaza a ganancia unitaria y la última muestra termina exactamente a cero.
    env = np.sin(np.linspace(np.pi/2, 0, m, dtype=np.float32))**2
    post *= env[:,None]
    log.update(cola_f=m, decision='Caída original', caida_db=round(caida,2))
    return post, log


def cruzar_pausa(x, a, z, fundido, pausas):
    """Cruza los dos extremos de una pausa ya validada sin cambiar su duración."""
    valida = any(p['interior_f'][0] <= a-fundido and z+fundido <= p['interior_f'][1]
                 for p in pausas)
    if not valida or z-a < 2*fundido:
        return None
    izq = x[a-fundido:a+fundido]
    der = x[z-fundido:z+fundido]
    # Evitar reponer una sílaba si la separación de voces cambió esa pausa.
    def energia(y):
        return float(np.mean(y*y, dtype=np.float64))
    antes, despues = energia(izq[:fundido]), energia(der[fundido:])
    umbral = max(10**(-64/10), antes, despues)
    if max(energia(izq[fundido:]), energia(der[:fundido])) > 3*umbral:
        return None
    t = np.linspace(0, np.pi/2, 2*fundido, dtype=np.float32)[:,None]
    c, s = np.cos(t), np.sin(t)
    c[-1] = 0.
    # Compensar la suma si ambos márgenes contienen sonido correlacionado.
    rho = np.clip(np.mean(izq*der,dtype=np.float64) /
                  max(1e-14,np.sqrt(energia(izq)*energia(der))), 0., 1.)
    return (izq*c + der*s) / np.sqrt(1 + 2*float(rho)*c*s)
