"""Informes de montaje por escena y por palabra. Los tiempos en muestras tienen fin excluido."""
import csv
from pathlib import Path
import re


_HZ = 44100
_MONTAJE = (
    'de a fragmento partes inicio fin accion motivo fuente psx_de psx_a afinidad enlace '
    'reintento psx_inicio psx_fin origen_s fin_origen_s inicio_es fin_es ritmo db '
    'proteccion_db pausa_ms mover_ms extra_db revisado metodo num_palabras pausas_alineadas '
    'desfase_inicio_ms desfase_fin_ms error_max_ms aviso_sync texto es'
)
_REVISION = (
    'dvd id bloque de a inicio_s fin_s accion fuente motivo rotulo_GC_ES frase_PSX rotulo_GC_EN'
)
_COMUN = 'de a fuente metodo'
_MARCA = 'n texto confianza estado parcial marca_inicio_f marca_fin_f'
_TIEMPOS = 'inicio_s fin_s inicio_f fin_f'
_PROCESO = 'operacion duracion_x tempo_x'
_NIVEL = 'ganancia_bloque_db fundido_bloque_ms'
_UNO = 'dvd id bloque de a fragmento fuente'


def _columnas(nombre, campos=_TIEMPOS):
    return ' '.join(nombre + '_' + k for k in campos.split())


_TRAMOS = ' '.join((_COMUN, 'tramo tipo', _PROCESO, _columnas('psx'),
                    _columnas('salida_plan'), _columnas('pausa_gc'), _NIVEL))
_PALABRAS = ' '.join((
    _COMUN, _columnas('es', _MARCA), _columnas('es'), _columnas('en', _MARCA),
    _columnas('en'), _PROCESO, 'tramos', _columnas('salida_estimada'),
    'salida_estimada_centro_f desfase_estimado_inicio_ms desfase_estimado_centro_ms',
    'desfase_estimado_fin_ms', _NIVEL,
))


def _celda(valor):
    if not isinstance(valor, str):
        return valor
    texto = valor.replace('\r', ' ').replace('\n', ' ')
    if texto.lstrip().startswith(('=', '-', '+', '@')):
        return "'" + texto
    return texto


def _tabla(ruta, columnas, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open('w', encoding='utf-8-sig', newline='') as archivo:
        salida = csv.writer(archivo, delimiter=';')
        salida.writerow(columnas.split())
        for fila in filas:
            salida.writerow([_celda(valor) for valor in fila])


def _campos(fila, nombres):
    return [fila.get(k) for k in nombres.split()]


def _tiempos(fila, prefijo=''):
    inicio = fila.get(prefijo + 'inicio_f')
    if inicio is None:
        return [None] * 4
    fin = fila[prefijo + 'fin_f']
    return [round(inicio / _HZ, 6), round(fin / _HZ, 6), inicio, fin]


def _marca(fila):
    return _campos(fila, _MARCA) + _tiempos(fila)


def _detalle(carpeta, bloques):
    tramos, palabras = [], []
    for bloque in bloques:
        receta = bloque.get('receta') or {}
        detalle = receta.get('detalle')
        if not detalle:
            continue
        prefijo = _campos(bloque, _COMUN)
        nivel = _campos(receta, 'ganancia_db fundido_ms')
        for t in detalle['tramos']:
            tramos.append(prefijo + [t['n'], t['tipo']] + _campos(t, _PROCESO) +
                          _tiempos(t) + _tiempos(t, 'salida_') + _tiempos(t, 'gc_') + nivel)

        # Se conservan las marcas sin pareja de ambos idiomas.
        ingles = detalle['palabras_en']
        pares = [(x, ingles[x['pareja'] - 1] if x.get('pareja') else {})
                 for x in detalle['palabras_es']]
        pares.extend(({}, y) for y in ingles if not y.get('pareja'))
        pares.sort(key=lambda par: par[0].get('salida_inicio_f', par[1].get('inicio_f')))
        for x, y in pares:
            indices = ' '.join(map(str, x.get('tramos', ())))
            errores = _campos(x, 'salida_centro_f desfase_inicio_ms desfase_ms desfase_fin_ms')
            palabras.append(prefijo + _marca(x) + _marca(y) + _campos(x, _PROCESO) +
                            [indices] + _tiempos(x, 'salida_') + errores +
                            (nivel if x else [None, None]))
    _tabla(carpeta / 'Tramos.csv', _TRAMOS, tramos)
    _tabla(carpeta / 'Procesos_palabras.csv', _PALABRAS, palabras)
    _tabla(carpeta / 'Montaje.csv', _MONTAJE, (_campos(b, _MONTAJE) for b in bloques))


def _revision(resumen, dvd, escena, numero, b, guion):
    prefijo = [dvd, escena, numero, b['de'], b['a'], b.get('inicio_es', b['inicio']),
               b.get('fin_es', b['fin']), b['accion'], b.get('fuente')]
    ingles = ' '.join(guion[i - 1]['ingles'] for i in range(b['de'], b['a'] + 1))
    textos = [b['texto'], b.get('es'), ingles]
    if b['accion'] != 'ES':
        motivo = b.get('motivo')
        if b.get('clase') == 'Solo escucha':
            motivo = 'La identidad del personaje o la toma requiere confirmación.'
        elif motivo == 'Sin pareja fiable':
            motivo = 'Sin réplica completa y compatible localizada en el audio PSX.'
        resumen['Pendientes'].append(prefijo + [motivo] + textos)
        return
    if b.get('aviso_sync'):
        resumen['Avisos'].append(prefijo + [b['aviso_sync']] + textos)
    ajuste = b.get('criterio') or b.get('reintento') or b.get('clase')
    if not ajuste and 'Corte' in b.get('enlace', ''):
        ajuste = b['enlace']
    if ajuste:
        resumen['Ajustes'].append(prefijo + [ajuste] + textos)


def _uno(carpeta, dvd, escena, originales, bloques, pendientes, montaje):
    palabras, pausas = [], []
    if len(originales) != len(bloques):
        raise ValueError(f'Bloques a 1× incompletos en {dvd}_{escena}.')
    for i, (b, u) in enumerate(zip(originales, bloques), 1):
        if (b['de'], b['a']) != (u['de'], u['a']):
            raise ValueError(f'Bloques a 1× desordenados en {dvd}_{escena}.')
        prefijo = [dvd, escena, i, u['de'], u['a'], u.get('fragmento', 1), u['fuente']]
        estado = u['estado']
        fila = prefijo + [estado, b['inicio'], b['fin']]
        inicio = fin = None
        if estado == 'INSERTADA':
            inicio, fin = (x / _HZ for x in u['salida_f'])
            for w in u['palabras']:
                palabras.append(prefijo + [w['texto'], *w['psx_f'], *w['salida_f'], 1] +
                                _campos(w, 'en desfase_ms parcial estado'))
            for cambio in u['cambios']:
                pausas.append(prefijo + [*cambio['corte_f'], cambio['delta_f']])
        else:
            motivo = u['motivo'] if estado == 'SIN_HUECO' else b.get('motivo')
            pendientes.append(fila + [b['texto'], b.get('es'), motivo])
        montaje.append(fila + [inicio, fin, u.get('motivo'), u.get('texto')])
    _tabla(carpeta / 'Palabras_1x.csv', _UNO + ' palabra inicio_PSX_f fin_PSX_f '
           'inicio_salida_f fin_salida_f tempo referencia_ingles desfase_ms parcial estado', palabras)
    _tabla(carpeta / 'Pausas_1x.csv', _UNO + ' inicio_corte_f fin_corte_f cambio_f', pausas)


def crear(raiz, pares, guiones):
    """Genera los CSV de revisión a partir de las dos recetas locales por escena."""
    raiz = Path(raiz)
    resumen = {k: [] for k in ('Pendientes', 'Avisos', 'Ajustes')}
    pendientes, montaje = [], []
    for clave, ficha, uno in pares:
        if not re.fullmatch(r'DVD[12]_[0-9A-F]{6}', clave):
            raise ValueError('Identificador de escena incorrecto.')
        dvd, escena = clave.split('_')
        bloques = ficha['bloques']
        guion = guiones[clave]
        if len(guion) != ficha['lineas']:
            raise ValueError(f'Guion de DVD incompleto en {clave}.')
        _detalle(raiz / 'Edicion' / dvd / escena, bloques)
        for i, bloque in enumerate(bloques, 1):
            _revision(resumen, dvd, escena, i, bloque, guion)
        _uno(raiz / 'Edicion_1x' / dvd / escena, dvd, escena, bloques, uno['bloques'],
             pendientes, montaje)

    for nombre, filas in resumen.items():
        _tabla(raiz / (nombre + '.csv'), _REVISION, sorted(filas, key=lambda x: x[:3]))
    _tabla(raiz / 'Pendientes_1x.csv', _UNO + ' estado inicio_gc_s fin_gc_s '
           'texto_GC texto_PSX motivo', sorted(pendientes, key=lambda x: x[:3]))
    _tabla(raiz / 'Montaje_1x.csv', _UNO + ' estado inicio_gc_s fin_gc_s inicio_voz_s '
           'fin_voz_s motivo texto', sorted(montaje, key=lambda x: x[:3]))


def guardar_registro(raiz, local, plan):
    """Conservar las recetas que utiliza la instalación, con los cortes y los niveles."""
    import json
    import shutil

    revision = local / 'Revision_DEMO'
    revision.mkdir(exist_ok=True, parents=True)
    fijo = plan['modo'] == '1x'
    for escena in plan['escenas']:
        if escena['accion'] != 'automatica':
            continue
        dvd, clave = 'DVD' + str(escena['dvd']), escena['id']
        origen = raiz / 'Edicion' / dvd / clave
        destino = revision / dvd / clave
        destino.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(origen / 'Guion_GC.csv', destino / 'Guion_GC.csv')
        if fijo:
            origen = raiz / 'Edicion_1x' / dvd / clave
            archivos = ('Receta_1x.json', 'Palabras_1x.csv', 'Pausas_1x.csv')
        else:
            archivos = ('Receta.json', 'Procesos_palabras.csv', 'Tramos.csv', 'Montaje.csv')
        for nombre in archivos:
            shutil.copyfile(origen / nombre, destino / nombre)
        (destino / 'Separacion.json').write_text(
            json.dumps(escena['separacion'], ensure_ascii=False, indent=2, allow_nan=False), encoding='utf8')
    import csv
    with (revision/'Colas.csv').open('w', encoding='utf-8-sig', newline='') as fp:
        tabla = csv.writer(fp, delimiter=';')
        tabla.writerow(['DVD', 'Escena', 'Bloque', 'Fuente', 'Fin_PSX_f', 'Fin_salida_f',
                        'Margen_f', 'Cola_f', 'Cola_ms', 'Decision', 'Nivel_previo_dBFS', 'Caida_dB'])
        for escena in plan['escenas']:
            for c in escena.get('separacion', {}).get('colas', []):
                tabla.writerow([escena['dvd'], escena['id'], c['bloque'], c['fuente'],
                                c['fin_psx_f'], c['fin_salida_f'], c['margen_f'], c['cola_f'],
                                round(c['cola_f']/44.1), c['decision'], c.get('dbfs_antes', ''),
                                c.get('caida_db', '')])
    tablas = ('Pendientes_1x.csv', 'Montaje_1x.csv') if fijo else ('Pendientes.csv', 'Avisos.csv', 'Ajustes.csv')
    for nombre in tablas:
        shutil.copyfile(raiz / nombre, revision / nombre)
    (revision / 'LEEME.txt').write_text(
        """Resumen.csv identifica las pistas activadas durante la instalación.
Colas.csv indica qué finales de voz se han conservado y qué cortes no tenían una caída aprovechable.
Separacion.csv identifica el modelo y el dispositivo utilizados.
Las carpetas de cada DVD guardan los tiempos y los cortes de los montajes automáticos.
Las parejas de palabras son referencias temporales. Los sufijos _f cuentan muestras por canal a 44.100 Hz.
Consulta Separacion.json para conocer los niveles y la protección de picos aplicados.
Los listados de pendientes y ajustes corresponden a las recetas base y excluyen las ediciones personales.
Estos informes describen la instalación inicial. Las sustituciones posteriores no actualizan estos informes.
""", encoding='utf-8-sig')
