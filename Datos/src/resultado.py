"""Informe breve de lo que ha generado esta instalación concreta."""
from pathlib import Path
import json

def mandos(dest,agacharse):
    puertas=set()
    rutas=set()
    avisos=set()
    puntos=set()
    vista=set()
    objetos=set()
    vida=set()
    for i in (1,2):
        etapa=json.loads((dest/f'STAGE_{i}.json').read_text('utf8'))
        for a in etapa['escenarios']:
            nombre=a['nombre']
            for cambio in a['ediciones']:
                for grupo in cambio['detalle']:
                    for v in grupo['cambios']:
                        if grupo['origen']=='zonas':
                            avisos.add((nombre,v['nombre']))
                            for b in v['cajas']:puntos.add((nombre,v['nombre'],tuple(b[1:])))
                        tipo=v.get('tipo')
                        if tipo=='tarjeta_manual':puertas.add((nombre,v['zona']))
                        if tipo=='patrulla':rutas.add(nombre)
                        if tipo=='vision_guardias':vista.add(nombre)
                        if tipo=='posicion_objeto':objetos.add((nombre,v['objeto'],tuple(v['despues'])))
                        if tipo=='progresion_equipo':vida.add(v['nivel'])
    if len(vida)!=9 or len(vista)!=10 or len(rutas)!=10 or not objetos:
        raise ValueError('Conversión incompleta de jugabilidad')
    lineas=['','Qué cambia al jugar','',
         'JUGAR_MIXTO.cmd conserva el mando PSX y habilita voltereta, barandilla y disparo en primera persona.',
         'OPCIONES_MANDO.cmd guarda las tres preferencias del modo mixto por separado.',
         'JUGAR.cmd activa los controles adaptados en la disposición MGS2.',
         'Usa la cruceta para correr. Con la SOCOM o el FA-MAS, mantén cuadrado y pulsa equis para correr armado.',
         'En JUGAR_MIXTO.cmd, mantén triángulo y usa cuadrado con la SOCOM. En JUGAR.cmd se dispara con la vista normal. R3 es acción.',
         'L1 y R1 hacen el cambio rápido. L2 y R2 abren los inventarios.',
         'MANDO_PAL.cmd permite usar el mando de GameCube sin cambiar los guiones ni tus partidas.']
    if agacharse is not None:
        lineas.append('Se encontró la función para agacharse en carrera. Falta comprobarla en partida.' if agacharse else
                      'La recompilación no expone la consulta de carrera. Se conserva la voltereta de GameCube.')
    if puertas:
        lineas.append(f'En {len(puertas)} sensores de {len(set(z for z,_ in puertas))} salas, equípate la tarjeta antes de entrar. Si ya estás pegado a la puerta, retrocede y vuelve a entrar.')
    else:lineas.append('Conservas el acceso automático de GameCube.')
    lineas.extend([f'Guardias con recorridos y alcance visual adaptados en {len(vista & rutas)} salas.',
                   f'Los avisos de radio cambian en {len({x for x,y in avisos})} áreas. Se ajustan {len(puntos)} zonas físicas de PSX.',
                   f'{len(objetos)} ubicaciones de recogida ajustadas contando una vez las variantes que comparten posición y objeto.',
                   f'{len(vida)} niveles de vida y capacidad de inventario, desde el muelle hasta Raven.',
                   '', 'Ejemplo de radio en el muelle',
                   'Se registra el avance antes de llamar a Campbell. Al volver, el guion puede distinguir si la llamada inicial ya se lanzó.',
                   'El audio se verifica por separado. Encontrar la misma grabación en los dos juegos no indica cuándo sonará.'])
    return lineas

def resumen(dest,agacharse=None,evasion=None):
    dest=Path(dest)
    doc=json.loads((dest/'HISTORIA.json').read_text('utf8'))
    voces=json.loads((dest/'VOZ_HISTORIA.json').read_text('utf8'))
    allids={v['call'] for v in voces}
    pending={v['call'] for v in voces if not v['ok']}
    activos={x['id'] for x in doc['activos']}
    total={x['id'] for x in doc['enlaces_cine']}
    texto=['MGS · Jugabilidad PSX sobre GameCube PAL · Edición 13 UVR2 + Colas y Game Over · Recomp 1.2.0','',
        'Comprobación de archivos. Queda por probar la partida.',
        'Instalación independiente. La historia sigue en conversión.','']
    if (dest/'DEMO_AUTOMATICAS.json').is_file():
        rec=json.loads((dest/'DEMO_AUTOMATICAS.json').read_text('utf8'))['resumen']
        texto.append('Cinemáticas · '+('duración de voz original' if rec['modo']=='1x' else 'ajuste local de duración'))
        for dvd in ('DVD1','DVD2'):
            v=rec[dvd]
            texto.append(f"{dvd} · {v['total']} pistas. {v['automaticas']} montajes PSX, {v['parciales']} de ellos parciales. {v['sustituidas']} de {v['lineas']} líneas cubiertas por el montaje automático.")
            texto.append(f"{v['personales']} mezclas personales, {v['inyectadas']} pistas ya modificadas en disco, {v['nativas']} originales y {v['excluidas']} con firma ambigua.")
            texto.append(f"{v['activas']} WAV del juego verificados. Revisar el nivel de {v['revisar_nivel']} bloques de voz baja.")
        texto.extend(['Consulta Revision_DEMO/Resumen.csv y DEMO_AUTOMATICAS.json para ver el detalle.', ''])
    if (dest/'GAME_OVER.json').is_file():
        plan_go=json.loads((dest/'GAME_OVER.json').read_text('utf8'))['pares']
        for d in (1,2):
            cuenta=sum(1 for r in plan_go if r['dvd']==d and r['accion']=='INSTALAR')
            texto.append(f'DVD {d} · {cuenta} de 19 variantes estéreo de Game Over en castellano.')
        texto.append('El registro de cada variante está en GAME_OVER.json.')
    if (dest/'REVISION_STREAM.json').is_file():
        plan=json.loads((dest/'REVISION_STREAM.json').read_text('utf8'))
        for numero in (1,2):
            disco=[r for r in plan if r['dvd']==numero]
            cambios=[r['stream'] for r in disco if r['action'] in ('INSTALL','REPLACE')]
            camara='PSX en castellano' if '0354' in cambios else 'se conserva el audio del DVD'
            texto.append(f"DVD {numero} · {len(cambios)} de {len(disco)} pistas STREAM instaladas. Cámara del helipuerto (0354) · {camara}.")
        texto.append('El detalle de las pistas conservadas está en REVISION_STREAM.json.')
    for i,dvd in enumerate(doc['dvd'],1):
        texto.append(f"DVD {i} · {dvd['recursos_modificados']} recursos cambiados y {dvd['recursos_releidos']} recursos releídos.")
    if (dest/'MOTOR_PAL.json').is_file():
        motor=json.loads((dest/'MOTOR_PAL.json').read_text('utf8'))
        texto.append(f"Motor PAL · {len(motor['entradas'])} entradas de función y {len(motor['retornos'])} retornos comprobados en C++.")
    labios=doc['labios']
    texto.extend(['','Retratos del códec',
                  f"{labios['pistas']} pistas sincronizadas, {labios['con_varios_interlocutores']} con varios interlocutores.",
                  f"Se han recuperado los gestos de {labios['continuaciones']} continuaciones largas.",
                  'Se ha incluido la respuesta VR de Discovery.' if labios['discovery'] else 'Instalación sin la respuesta VR de Discovery.',
                  'El último cierre del muelle se calcula en 41,48 s a 50 Hz. Falta comprobarlo en pantalla.',
                  ''])
    subs=doc['subtitulos_codec']
    texto.extend(['Subtítulos del códec',
                  f"{subs['paginas']} páginas verificadas en {subs['pistas']} pistas. Se modificaron los tiempos de {subs['paginas_modificadas']} páginas.",
                  'Se conservan las voces, los gestos y el contenido de cada página.', ''])
    texto.append('Build05 · Se han comprobado el regreso a las cuevas y el sensor de captura en los archivos del DVD 1. Falta probarlos en partida.')
    texto+=mandos(dest,agacharse)
    if 'resistencia' in doc['guiones'] and 'desnivel' in doc:
        perfiles=doc['guiones']['resistencia']
        bala=doc['danos']
        texto.extend(['','Enemigos, daño y movimiento','',
            f"Guardias de {len(perfiles)} zonas con visión, oído, persecución y resistencia adaptados.",
            f"Muelle. Un patrullero sin daño previo aguanta hasta el impacto número {perfiles['s00a']['impactos']} de SOCOM o FA-MAS.",
            f"Normal. Un disparo común de guardia resta {bala['dano_gc'][2]} puntos a Snake, o {bala['chaleco_gc'][2]} con chaleco.",
            f"El golpe físico ordinario del guardia resta {bala['cuerpo_a_cuerpo']['pal']} puntos, también con chaleco.",
            f"Ración en Normal. Recupera hasta {bala['racion_gc'][2]} puntos de la barra de GameCube.",
            f"JUGAR.cmd usa {len(doc['movimiento']['acciones'])} pistas de desplazamiento de PSX y ajusta la caída en desniveles con suelo.",
            'MANDO_PAL.cmd restaura el movimiento de GameCube. Se mantienen los ajustes de combate.',
            'Siguen pendientes las pruebas de campaña, los ataques especiales, el daño ambiental y la IA de los jefes.',''])
    if 'suministros' in doc['guiones']:
        texto.extend(['El PSG1 de la armería aparece tras la llamada de Wolf y trae cinco balas.',
                      'En la primera recogida, el Nikita trae cuatro misiles y el Stinger trae uno.',
                      'Se conservan los objetos que ya llevas y la reserva del combate del Hind.'])
    if 'finales.continuidad' in doc['guiones']:
        texto.extend(['Los dos desenlaces incluyen la última pareja de escenas y el paso al epílogo.',
                      'Guarda con Mei Ling para conservar la partida. Los estados rápidos dependen de la compilación, el disco y los mods.'])
    texto+=['',f'Voces de historia · {len(allids-pending)} de {len(allids)} llamadas distintas revisadas con resultado favorable.',
            'Esta cifra solo incluye las llamadas de las secuencias comprobadas.']
    if evasion is not None:
        texto.append('El motor permite adaptar el reloj de evasión. Falta medirlo en partida.' if evasion else 'No se encontró el reloj de evasión. La cuenta de evasión será la de GameCube y la precaución seguirá abreviada.')
    texto.extend(['',f"Se identificó un destino para {len(doc['entrantes'])} llamadas entrantes distintas de PSX. Se contrastaron sus voces y se trataron por separado cuatro casos especiales.",
                  'Se ha comprobado el contenido. Queda por jugar cada variante en su momento y lugar.',
                  'Las respuestas manuales y los avisos opcionales también entran en la comparación general que sigue.',
                  'Se conserva el guardado de GameCube. El ascensor usa la variante de cancelar con círculo.',
                  'Escalera. Se quitó una repetición de Campbell. Ascensor. Se recuperó la advertencia del CD 1.',
                  'Mantis. Los consejos y las estatuas consultan el avance del combate y los reintentos.',
                  'Ocelot y REX usan vida proporcional. Raven, el tanque y Wolf II reciben ajustes de PSX.'])
    r=doc['consultas']
    total_radio=len(r['referencias'])+len(r['pendientes'])
    texto+=['',doc['discovery']['detalle'],
            'Pausas del interrogatorio recuperadas de PSX en dos pistas independientes.',
            f"Radio de los dos CD · {len(r['referencias'])} de {total_radio} referencias con destino identificado.",
            'La cifra incluye los números que marcas, los avisos que puedes ignorar y las llamadas entrantes.',
            'Algunas referencias se usan de varias formas. Una misma llamada puede tener muchas respuestas.',
            "También se han verificado las 42 páginas de subtítulos de las 21 pistas añadidas.",
            'En el muelle, Campbell vuelve a ofrecer once temas de entrenamiento.',
            'En el duelo con Ocelot, tras cinco consejos se sortea uno de esos cinco.',
            'Nastasha distingue las tres cajas. Miller recupera el aviso de la llave y el cuarto consejo de visión nocturna.',
            'Mei Ling conserva el guardado del PC. Se omiten los avisos de avería de tarjeta de memoria de PSX.',
            'Torre de Otacon. Primera respuesta y repetición comprobadas. Falta confirmar el segundo acceso al mismo diálogo.',
            'Se conserva un consejo adicional de GameCube sobre Wolf fuera de la sala del combate.',
            'El informe comprueba archivos y programas. Falta validar en partida todas las ramas.']
    for x in r['pendientes']:
        texto.append(f"Revisar el programa PSX {x['call']:06X} en la frecuencia {x['frecuencia']/100:.2f}.")
    for c in sorted(pending):
        v=next(x for x in voces if x['call']==c and not x['ok'])
        texto.append(f"{v['escena']} · {c:06X} · {v['detalle']}")
    texto+=['',doc['voz_final']['detalle'],'',f'Vídeos PSX preparados · {len(activos)} de {len(total)}']
    for r in sorted(doc['enlaces_cine'],key=lambda x:(x['dvd'],x['sector'])):
        texto.append(f"DVD {r['dvd']} · {r['escena']} · {r['id']} · "+('PSX con FFplay' if r['id'] in activos else 'Se mantiene GC'))
    if not doc['ffplay']:texto+=['Falta FFplay. Los vídeos usarán GC hasta que el reproductor esté en el PATH de Windows.']
    for d in doc['videos']:
        texto.extend(f"CD {d['cd']} · {msg}" for msg in d['avisos'])
    texto+=['','Abre JUGAR_MIXTO.cmd en esta carpeta. Conserva los DVD en sus ubicaciones.',
            'Para registrar la sesión usa JUGAR_MIXTO_CON_REGISTRO.cmd o JUGAR_CON_REGISTRO.cmd con mando clásico. Consulta PARTIDA.txt en Registro.',
            'Las secuencias que aún no tienen traducción usan las reglas de GameCube.']
    (dest/'RESULTADO.txt').write_text('\n'.join(texto)+'\n',encoding='utf-8-sig')
    return len(pending)
