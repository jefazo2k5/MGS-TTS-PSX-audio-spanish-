# Comprobaciones de los subtítulos de la revisión 12.1

- Se analizaron 1.002 rótulos de 48 bloques del DEMO.DAT del CD 2 español. Los 345 marcadores 807C pasaron a ser saltos de línea. El resto de los textos y los tiempos coincidieron. Esta muestra de codificación no incluye las películas completas de ZMOVIE.STR.
- Con `python -B conversion/videos/probar.py` se comprueban los controles del texto y la conversión de imágenes de prueba de ambos CD. Se probaron también dos vídeos con las marcas antiguas. Los 120 fotogramas reparados coincidieron con los de referencia con saltos válidos y la huella del audio quedó intacta.
- El reparador se probó en Linux con una instalación simulada. Se ensayaron la selección del CD equivocado, el rechazo de un vídeo modificado, el respaldo, la repetición sin cambios y la reversión tras un error de escritura. Falta ejecutar el lanzador en Windows y comprobar los vídeos reales del jugador.

# Verificación del paquete

## Edición 12 · Mando mixto

- Se comprobó el código de entrada del motor v1.1.3 por su firma y se compilaron fragmentos reales en C++20. Las pruebas cubrieron 32 combinaciones de variables y 196.704 lecturas por versión, tanto en la 11 como en la 12. Se simularon SDL, el mando, el teclado y el estado de la partida. Se comprobaron pulsaciones simultáneas, ambos órdenes de pulsación, liberación del disparo, L3, cambios de postura, el menú y las granadas.
- Se contrastó el módulo PAL con la ruta de carrera y se leyeron los mensajes de barandilla de los dos STAGE. Se localizaron 108 peticiones en el DVD 1 y 114 en el DVD 2. Son mensajes de guion y varias peticiones corresponden al mismo obstáculo. En 3.618 comprobaciones de los filtros de carrera y barandilla, la opción individual deja decidir al motor PAL sin cambiar el perfil de movimiento.
- Se ensayó la preparación y la copia del complemento en seis instalaciones de prueba que representan las ediciones 9, 10 y 11 con y sin entrenamiento VR. Se utilizaron los materiales PAL en un contenedor reducido, las fuentes generadas y binarios simulados en la prueba de copia. Los archivos previos permanecieron idénticos. También se ensayó el rechazo de una segunda instalación en la misma carpeta.
- Pasaron las pruebas locales del registro, las DEMO y la sincronización de los retratos. Estas pruebas se hicieron en Linux. Los scripts de Windows, la compilación final del ejecutable y una partida en el motor completo quedan por confirmar.

## Edición 11 · Pruebas de audio

Se usaron Linux, los archivos aportados y contenedores de prueba con las tablas de archivos de ambos DVD. Para los dos DVD de prueba se usó la misma extracción STREAM. El instalador comprueba cada disco por separado.

| Prueba | Resultado |
|---|---|
| Actualización normal | 21 archivos nuevos por DVD. Los 355 de la edición 10 coinciden byte a byte. Se decodificaron las salidas y se comprobaron frecuencias, longitudes y señal. |
| Instalador completo | 808 decisiones para los dos DVD. Se instalaron 752 archivos de audio y se conservaron las 56 copias ya dobladas. |
| Instalación anterior | Mismo resultado desde la edición 10 y desde la 9 con las voces 10. La segunda ejecución añadió cero archivos. Al revertir se recuperaron los 710 archivos de partida sin tocar los guardados. |
| Protección | Se ensayaron archivos alterados, otras carpetas de mods, firmas erróneas, discos intercambiados, reintentos, registro manipulado y reversión. |
| Perfil de discos originales | Se produjeron las 28 voces opcionales desde los CD de PSX. Se probó la selección de los 31 perfiles con cabeceras y tamaños simulados a partir de los inventarios PAL. Falta validarla con los archivos ingleses originales. |
| Regresiones | Pasaron las pruebas del registro y de las DEMO de ambos DVD. Se verificaron los tiempos de 1.005 pistas de códec sin VR y 1.006 con VR sobre los datos anteriores. La voz 0354 del helipuerto se mantiene idéntica. |

No se ha compilado ni ejecutado el juego en Windows durante esta revisión. Falta confirmar los disparadores y el encaje final en una partida. Para revisar los cambios, escuchar a Mantis cuando se apaga la pantalla, probar distintos ataques contra el Ninja, dejar a Meryl abrir paso en las minas y rendirse en la tortura en una partida de prueba.

## Edición 10 · Voces STREAM

La comparación se hizo en Linux con las extracciones facilitadas, contenedores de prueba de PSX y DVD PAL reducidos. Los bancos de voces de ambos DVD se montaron con la misma extracción STREAM. Las rutas y longitudes de los archivos se contrastaron con los inventarios de ambos discos. La verificación de las firmas del audio durante la instalación sigue siendo independiente para cada DVD.

| Comprobación | Resultado |
|---|---|
| Cámara de la escalera | Tres órdenes CFE787 de area02a remiten a 0354. Los desplazamientos de guion son 0xBFE1, 0xC71C y 0xC9A1. La toma alternativa 0355 tiene el mismo texto y se cubre sin añadir ningún disparador. |
| Fuente de PSX | CD1, sector 93824 de VOX.DAT, también presente en el CD2 en el sector 79047. La toma de 2,037 s queda en 1,698 s con los márgenes ajustados, a velocidad normal. El original de GameCube dura 1,310 s y su texto unos 1,347 s. |
| Inventario | 134 altas y 2 correcciones. Se conservan 204 asignaciones anteriores con salida idéntica en la misma máquina. Hay 340 identificadores, de los que 15 llevan dos canales. |
| Audio | Se generaron y releyeron hasta 355 DSP por DVD. Se verificaron sus firmas, cabeceras, predictores y muestras. Se decodificaron las 151 salidas distintas de esta revisión y se compararon con el PCM anterior a la compresión. |
| Estéreo | Los archivos se activan por parejas. En ocho parejas se aplican retardos o reverberación a la voz de PSX. Las otras siete usan el ambiente grabado de PSX en los dos canales. El efecto estéreo es una adaptación. |
| Reversión | Con todos los archivos de referencia, el parche de V9 produjo los mismos 710 archivos que la instalación de voces V10. Repetirlo dejó la carpeta intacta. Al revertir, los 412 archivos previos coincidieron byte por byte. |
| Conflictos | Se simularon otros mods, un DVD incorrecto, un archivo alterado, un fallo al instalar el canal derecho y un respaldo dañado. |
| Códec | Se repitió la verificación de 1.005 y 1.006 pistas con y sin variante VR, con las 42 páginas añadidas. La tabla de sincronización conserva la versión interna 9. |

Para repetir la prueba local sin juego usa `python -B src/tests_local.py`. En Windows la instalación completa comprueba los cuatro discos y las DEMO. Las pruebas de esta edición cubren la fase de voces del instalador, la gestión de DEMO con datos de prueba y la integridad del códec anterior. No se ha compilado ni ejecutado el juego de Windows en esta revisión. La prueba de cámara reproduce el archivo local al margen del motor. El fin de cada frase, la prioridad de mods y las rutas opcionales necesitan comprobación en partida.

## Edición 9 · Pruebas heredadas

La comprobación de esta edición se ha realizado en Linux sobre copias de los datos aportados, con y sin la respuesta de entrenamiento VR. Los tiempos se han calculado con el lector PAL a 50 Hz. Quedan pendientes el instalador de Windows, la escucha y la observación de ambos retratos en una partida real.

| Prueba | Sin VR | Con VR |
|---|---:|---:|
| Pistas de voz ajustadas | 1.005 | 1.006 |
| Pistas con varios interlocutores | 275 | 276 |
| Continuaciones largas recuperadas | 9 | 9 |
| Paquetes de audio, texto y control de las pistas ajustadas conservados byte por byte | 18.172 | 18.190 |
| Alteraciones deliberadas de marcas de las 21 pistas adicionales rechazadas | 147 | 147 |

Durante el montaje se valida la estructura inicial. Después de preparar el epílogo y Discovery, el conversor recalcula las firmas de los tramos que comparten los guiones y verifica por separado el bloque de gestos de cada sector. La auditoría final vuelve a leer VOX antes de publicar la instalación. En las dos configuraciones de prueba, el resultado coincide byte por byte con aplicar el ajuste independiente a la misma base de la edición 8. Se probó además la ausencia del apéndice de voz del epílogo.

La secuencia usa las duraciones de las voces españolas y conserva las pausas de los gestos originales. El reloj de los retratos usa divisores sucesivos de 13,5, 13,75 y 13,85 sobre el contador de 300 Hz. Los cambios se producen al superar 6.096 y 17.600 unidades. El lector puede mantener un gesto durante unas décimas al cruzar estos puntos. Los tiempos de los subtítulos se verifican aparte.

| Pista | Último cierre anterior | Último cierre ajustado |
|---|---:|---:|
| Muelle 0004D6 | 40,58 s | 41,48 s |
| Campbell 0006E0 | 53,18 s | 54,68 s |
| Conversación 003552 | 95,06 s | 119,72 s |
| Discovery 00055F, si está activa | 3,30 s | 7,30 s |

Se han comprobado las ocho rutas de prueba del intérprete de comandos, seis inicios simulados con creación del informe, el entorno sin intérprete y los 23 eventos del registro. Se han repetido los ensayos locales de audio y los de las DEMO de los dos DVD con datos de prueba.

### Integración con los guiones y el audio

Se montaron los dos STAGE de PSX y los dos de GameCube a partir de archivos extraídos. Se usaron dos contenedores reducidos con los datos españoles de escenario, radio y voz, además del ejecutable del primer CD, el módulo PAL y los bancos CODEC y VOX de GameCube. Las pruebas usaron la tarjeta manual con VR y el acceso automático sin VR.

En ambos casos se generaron y verificaron los 952 WAV de base. Se comprobaron 41 de 41 llamadas de la selección de historia, las 74 llamadas entrantes y 200 referencias de radio con 214 modalidades. Siguen pendientes dos ramas del análisis de radio que ya constaban en la edición 8. El recuento de archivos y referencias no demuestra que todas las conversaciones se activen en partida.

La comparación directa frente a la edición 8, con tarjeta manual y VR, dio archivos idénticos para los 976 WAV, los dos STAGE instalados, `codec.dat`, `CambiosRadio.bin` y `CRUCE_VOZ.json`. Se ejecutaron las comprobaciones de radio del auditor final en ambos montajes. Las pruebas no incluyen las películas XA originales, mezclas privadas de las DEMO, la compilación del ejecutable de Windows ni una partida de principio a fin.

### Repetir las comprobaciones del códec

`python -B src/prueba_labios.py` comprueba las 987 pistas de base con los datos del paquete. Si se añade como argumento la ruta de una instalación de la edición 9, relee además el VOX final, los tramos adicionales, sus WAV y las 42 páginas. La prueba es de solo lectura.

## Edición 8 · Pruebas heredadas

Se probaron los archivos de los dos CD españoles y ambos DVD PAL, con los datos aportados en contenedores de prueba. Se generó C++ de Twin Snakes Recomp v1.1.3 en Linux x86-64. Las pruebas combinaron funciones reales, entrada de mando simulada, memoria de juego controlada, geometría de prueba y sustitutos de servicios externos. La compilación de Windows, la continuidad de las dos rutas y el comportamiento en los mapas reales quedan sin comprobar.

### Qué se comprobó

Las cifras del código de juego se indican por modalidad de acceso a memoria. Se ensayaron tanto el acceso directo como la tabla de páginas.

| Prueba | Resultado |
|---|---|
| Generación PAL | 18.649 funciones, 96 fuentes de juego, 31 entradas y 34 retornos. Se compilaron las once unidades C++ modificadas y se combinaron sus objetos con enlace parcial. El validador rechazó una dirección de retorno falsa, una entrada de tabla ausente y cambios en las cabeceras de caída y daño. La generación con saltos de línea de Windows produjo el mismo C++ tras normalizar los saltos. |
| Dos DVD | En cada configuración se releyeron 4.282 y 3.606 recursos respectivamente. Se modificaron 60 y 53 en 41 escenarios por DVD. Los dos perfiles de tarjeta se probaron por separado, uno con entrenamiento VR. |
| Parámetros de patrulla | Diez salas, doce copias de guion en los DVD. Hay 183 y 84 instrucciones de creación, incluidas las variantes de dificultad. Se evaluaron 480 combinaciones de dificultad y modo de juego para vida y aturdimiento. |
| Visión y oído | 19.656 comparaciones con las instrucciones de PSX del muelle. De ellas, 6.392 cambian el resultado respecto a PAL. Se conservaron 7.098 controles y se probaron 105 casos de oído. Se simularon la geometría, los obstáculos y operaciones auxiliares. |
| Pérdida de alerta | 200 secuencias. Desde alerta plena se midieron 128, 170 o 256 actualizaciones según sala y 510 con contacto débil continuo. En ambos registros probados, al entrar en evasión sin otra búsqueda se aplicó una sola corrección y se volvió a patrulla en 600 actualizaciones. |
| Resistencia de guardias | 1.458 impactos en distintas partes del cuerpo. Cambió la vida en 1.194. Se mantuvo el resultado de GameCube en 11.853 casos excluidos. |
| Daño a Snake | 1.081 impactos, 1.890 casos de ración manual y automática, 42 temporizadores, 294 disparos del jugador y 9 exclusiones. |
| Contacto y vida combinados | Se encadenaron 52 funciones PAL con 149 llamadas externas simuladas. Se comprobaron 720 balas contra Snake, 1.134 contra guardias y 800 casos de golpe físico con los dos constructores de ataque. |
| Movimiento | En cada perfil se ejecutaron 480 trayectorias con diez configuraciones de equipo, ocho direcciones, tres formas de desplazarse y dos estados de alerta. Se probaron 23.680 actualizaciones, 4.096 ángulos, 65.536 posiciones de stick y 40 exclusiones. |
| Gravedad | 2.452 pruebas por perfil con suelo y techo simulados. Se comprobaron el primer paso, las llegadas a suelo, los cambios de superficie, los impulsos y la recuperación del estado. 32.722 actualizaciones con el perfil PSX y 9.746 con PAL. |
| Controles y barandillas | 222 peticiones estándar encontradas en los guiones de once salas. El banco ejecuta 784 casos de barandilla, 104 de carrera y siete de evasión por perfil. |

### Cómo repetir las pruebas de combate y movimiento

Usa Linux x86-64 con Python 3.10 o posterior y g++ C++20. Desde la raíz del paquete, sustituye los argumentos por las rutas de tus archivos locales. El primer directorio debe contener la salida original de mgsrecomp para GGSPA4 con 96 unidades, antes de aplicar esta conversión. El segundo contiene las fuentes del motor. El banco prepara los cambios en una copia temporal.

```sh
python3 -B conversion/probar_jugabilidad.py build/gen/GGSPA4 src/runtime CD1/STAGE.DIR CD2/STAGE.DIR shared/mgso_pal.rel CD1/MGS1.EXE
```

La instalación normal ejecuta las verificaciones de datos y de código generado. El banco anterior es independiente. Las comprobaciones de voz, vídeo, movimiento y cierre de instalación no equivalen a jugar una campaña. Para estudiar las rutinas se consultó también [mgs_reversing](https://github.com/FoxdieTeam/mgs_reversing). Los valores de aplicación se contrastaron con el material español aportado.

## Edición 7

Se usaron los archivos proporcionados de PSX y GameCube, el código de Twin Snakes Recomp v1.1.3 y GCC en Linux. Se probaron dos configuraciones de campaña. Una exige la tarjeta equipada y la otra usa el lector automático con la marca de entrenamiento VR. Ambas dieron 41 escenarios modificados por DVD. Hay escenarios compartidos entre discos.

| Prueba | Resultado |
|---|---|
| Recompilador | Se ejecutó mgsrecomp con main.dol y mgso_pal.rel de la revisión PAL. Generó 18.649 funciones en 96 fuentes de juego. Se verificaron 20 entradas y 16 direcciones de retorno. El control rechazó una entrada ausente en la tabla, una función sin su llamada de entrada y un retorno de vídeo alterado. |
| Armas | Se evaluaron 2.389 casos en los guiones convertidos. También se verificaron la llamada que desbloquea el PSG1, el descenso, el consumo de la cuerda, el paso al Hind y su reserva de munición. Hay nueve cambios en seis salas. |
| Celda y desenlace | Se probaron 72 combinaciones de la visita a la celda y 11.584 combinaciones de fase, elección y modo de reproducción. En 14 de ellas se recupera una espera interrumpida. Se rechazaron cuatro alteraciones deliberadas. En demo51b se comprobaron cuatro escenas entre ambas rutas, por nombre y por sector. |
| Movimiento y alerta | Se ejecutaron siete funciones de juego generadas, con entradas y funciones externas simuladas. Pasaron 416 casos de carrera y 28 de alerta con los dos perfiles y las dos formas de acceso a memoria. Sin búsqueda activa, la patrulla se reanuda en el ciclo 600. Con búsqueda de 700 ciclos se reanudó en el 706. |
| Voz de radio | El banco ejecutó doce funciones del código generado, incluida la petición del actor del códec. Se reprodujo el fallo que permitía a otro sonido quedarse una frase rechazada. Tras la corrección terminaron 1.010 solicitudes sin entrenamiento y 1.011 con la variante VR. El mezclador procesó 472.449.762 y 472.690.727 muestras de salida respectivamente. Ninguna pista quedó enteramente muda. Las entradas pueden compartir un WAV. |
| Reloj intermedio de la edición 8 | El montaje inicial usaba 441/512 para los tiempos de boca. La edición 9 conserva esta escala para las tablas de páginas y vuelve a calcular los gestos antes de compilar. |
| Voces de escenario | Los 206 archivos de la muestra STREAM aportada coinciden con la referencia usada para los dos DVD. Se generaron y verificaron 206 sustituciones por disco. En una imagen que ya contenga audio modificado puede variar el total instalado. |
| Montaje y guardado | Se reconstruyeron las tablas de archivos con 1.641 y 1.651 rutas del inventario aportado. Al pasar del primer DVD al segundo y volver se contrastaron 930.048.928 bytes de STAGE, VOX y CODEC. Con estados de prueba se comprobaron las dos direcciones y diez rechazos sin sustituir el montaje ni la RAM. |
| Películas | Se ejecutaron cuatro funciones recompiladas de creación, retirada y cierre del actor con reproducción simulada. Se ensayaron los ocho enlaces con éxito, fallo, otro disco, otro sector, otra continuación y otra dirección de retorno. Pasaron 48 casos por modo de memoria. No se reprodujeron los ocho vídeos originales de PSX. |

Se comprobó la sintaxis C++ de las unidades de CPU y mezcla AX de ambas configuraciones con cabeceras de prueba para SDL. La prueba del cierre del instalador usó las fuentes generadas, los guiones y el audio convertidos. Se simularon los binarios de Windows y las firmas de DEMO. No se arrancó el juego completo, no se reprodujo una partida guardada real y no se verificó la sincronía en pantalla.

## Cobertura y pruebas de las ediciones anteriores

Las cifras de escenarios y recursos de la tabla corresponden a la edición 7. El resto de esta sección documenta los ensayos anteriores de los componentes que se conservan.

Se procesaron los dos STAGE.DIR españoles, ambos STAGE.DAT PAL, el REL de PAL, RADIO, VOX y el CODEC de la edición proporcionada. Para probar la entrada por imágenes se crearon contenedores temporales con esos archivos y ocho secuencias audiovisuales sintéticas. La prueba recorrió la lectura de los discos, la conversión de historia, las comprobaciones de voz, el enlace de vídeos y la preparación del código de la recompilación. El entorno de pruebas fue Linux. El instalador de Windows y la reproducción en el juego quedan sin probar.

| Comprobación | Resultado |
|---|---|
| Escenarios y recursos | DVD1 tiene 41 escenarios con 60 recursos modificados. DVD2 tiene 41 escenarios con 53 recursos modificados. Hay 11 guiones con el mismo nombre en los dos discos. |
| Recursos verificados | 4.282 en DVD1 y 3.606 en DVD2. Cada escenario modificado se vuelve a descomprimir y se verifica su contenido. |
| Entrada de mando | Se compilaron fragmentos reales de input.cpp y hle_game.cpp en C++20 con estado de juego y mando simulados. Pasaron correr armado, cambio rápido, pulsación doble, menús, cruceta y gatillos. Con el perfil desactivado se compararon 81.920 muestras con el código original por configuración. |
| Vista y carrera | Se ensayaron 65.536 máscaras y 65.536 secuencias de ocho lecturas en el filtro de primera persona. El filtro de carrera se contrastó con el módulo PAL y estados simulados. La lista de funciones que genera Windows determina si se puede interceptar la consulta de voltereta. |
| Vuelta a patrulla | Se han adaptado 48 valores de reloj en doce guiones de diez zonas. La simulación PAL da 600 ciclos sin oposición. Los buscadores pueden prolongar el intervalo. Ver `conversion/alerta_psx/README.md`. |
| Jefes | Se comprobaron parámetros de Ocelot, el tanque, Wolf II, Raven y REX. Se ajustan valores de los actores y se conservan los patrones de ataque de GC. Ver `conversion/jefes_psx/JEFES.md`. |
| Mantis | Se ejecutaron 324 combinaciones de reintentos, consejos y marcas sobre el nuevo programa de radio. Se comprobaron dos fragmentos consecutivos contra el audio completo de PSX. Las estatuas se probaron en 512 combinaciones de campaña y 3.584 de otros modos, más 24 casos en el umbral de las pistas. |
| Guion del códec | 75 operaciones en 64 bloques. El ascensor cambia otro bloque y añade la pista 4090. El verificador revisa la cadena de cambios, revierte en memoria los cambios de radio y de cuatro pausas, y compara el archivo restaurado con el de partida. |
| Voces añadidas en la edición 5 | 20 pistas recuperadas. Ocho de Campbell, cuatro de Mei Ling, tres de Otacon, dos de Nastasha y tres de Miller. Incluyen pausas. Los datos se extraen de los CD de la instalación. |
| Consejos iniciales | Para cada uno de los dos avisos se contrastan ocho combinaciones de estado, zona y repetición en los dos guiones. Los dos CD contienen la escritura que marca la segunda intervención como ya escuchada. Se comparan las voces con sus sectores. |
| Tarjeta manual | 30 sensores del primer DVD y 14 del segundo, 39 distintos. El instalador comprueba en el bytecode las entradas y salidas del jugador con y sin tarjeta, guardias, cambio de objeto y reinicio del sensor. |
| Patrullas y visión | Diez áreas compartidas por los dos sistemas. Se ajustan 144 valores de alcance contando dificultades y copias. Se contrastaron rangos y la restauración de los guiones. Los cambios de recorrido conservan las alturas PAL. |
| Recogidas | 107 combinaciones distintas de sala, objeto y posición de llegada. No se suman como posiciones diferentes las variantes de dificultad y las dos copias de una sala. |
| Vida y equipo | 3.736 casos de progresión sobre el bytecode emitido. Se probaron cinco recorridos de nueve niveles con conservación del equipo y exclusión de modos especiales. |
| Avisos en el escenario | Se leyeron 54 guiones y 72 recursos HZM por CD. Cambiaron zonas en 18 áreas de DVD1 y 11 de DVD2, 23 distintas. |
| Acceso automático | Se recompilaron los dos DVD sin tarjeta manual. Solo cambiaron los 12 guiones del primer disco y los 8 del segundo donde aparecían esos sensores. Se mantuvieron los destinos de radio y vídeo y el resto de cambios. |
| Informe de partida | Se simularon los tres tipos de orden de radio, la carga de un estado, el inicio de voz y DEMO, una pista errónea y las dos salidas posibles del reproductor en los ocho vídeos. Se reconocieron 23 eventos. Se probó la identificación de una llamada entrante y el rechazo de una frecuencia distinta y de un destino ambiguo. |
| Cierre del instalador | Se comprobó el verificador con los dos STAGE generados, WAV, VOX y CODEC, vídeos de prueba, un plan simulado que conserva las pistas STREAM y una salida de compilador simulada con y sin la función de carrera. Una huella alterada de DVD2 detuvo la instalación de prueba. |
| Selección del códec manual | Se contrastaron cuatro procedimientos comunes en 22 áreas de DVD1 y 26 de DVD2, 38 áreas distintas. El contraste cubre intervalos, huecos y frecuencias. |
| Guiones principales de PSX | Se buscaron las dos llamadas del montacargas en 61 guiones por CD. Su única sala de registro fue s14e. |
| Inicio | 4.427 casos de etapas, modos de reproducción, conductos y avisos. |
| Laboratorio y armería | 3.216 casos de selector y cinco entradas recuperadas. |
| Celdas, torres y finales | 15.300 casos de fase, elección de final y modo de reproducción. |
| Base | 6.432 casos de selección y prioridad de errores de tarjeta. |
| Llave | 448 combinaciones del montacargas y 360 de lectores sin alarma. Se comprobaron los volúmenes de los avisos retirados. |
| Audio de base | 952 WAV y 987 entradas de VOX reconstruidas antes de introducir las pausas, el aviso de ascensor, la variante opcional del helipuerto y el epílogo. Se recuperaron los finales de cuatro WAV del segundo CD, de 136, 56, 48 y 144 ms. |
| Voces de historia | Se contrastaron 41 enlaces concretos de 30 llamadas distintas, incluidas rutas repetidas. Pasaron los controles de archivos y audio definidos para esos enlaces. En 002E95 se comprobaron once fragmentos de la puerta, sin extender el resultado a las ramas posteriores de esa frecuencia. |
| Conductos, Meryl, tanque y camión | 25.073 comprobaciones estáticas. El aviso del almacén nuclear comprueba el interruptor de B2 en ambos juegos. Las 16 combinaciones de estado están incluidas en el total. Se probaron las seis rutas del camión, el rechazo de la caja incorrecta y las dos escenas de Ocelot. |
| Mantis, celda y torres | 12.960 combinaciones de fase y modo en doce selectores. Se verificaron también cuerda, posesión de arma, tarjeta y dos rutas de tortura. |
| Pasarela, montacargas y salida manual | 4.926 combinaciones sobre las expresiones de salida, incluidas las fases anteriores y posteriores a la llamada y el estado de respuesta pendiente. |
| Persecución | Se verificó el cambio de la espera de 60 a 70 en el cargador de ambas ramas. Se cotejaron 18 esperas de radio previas que ya guardaban la proporción 2 a 1. |
| Celda | Se validaron trece intervenciones en la primera llamada y diez en la segunda. Dos voces de pausa de PSX se insertan en cuatro puntos. Se contrastó la huella de partida después de revertir también los cambios posteriores. |
| Helipuerto | Se probó la variante de VR y su desactivación. Se verificaron las voces, la selección en C++ y la inserción del texto del tercer mensaje. Se usó una tarjeta de memoria de prueba. |
| Vídeos | Se detectaron ocho enlaces. Se probó el decodificador con secuencias artificiales de 60 fotogramas, subtítulos de prueba y 153.216 muestras por canal. Se comprobó la ejecución de FFplay con salida de prueba. |
| Recompilación | Se verificaron los puntos de inserción en las fuentes de v1.1.3 y se compiló en C++ el selector de películas aislado con memoria y reproductor simulados. Las pruebas incluyen rechazo por DVD, dirección y retorno incorrectos, fallo del reproductor y doble activación. |

Se comprobó la pausa de la rama del final en los dos RADIO y sus voces de origen. Se conserva el WAV de referencia y se crea un WAV de reproducción de 56.826 ms solo para la rama afectada. La prueba de firmas usó 98 firmas de DVD1 y una firma de prueba de DVD2. Cada instalación valida de nuevo con las firmas de sus dos DVD antes de activar la extensión.

Las cifras de casos son combinaciones de condiciones evaluadas en código. No representan escenas distintas ni partidas jugadas.

En las dos conversiones completas de prueba se compararon las 74 asociaciones entrantes, los ocho enlaces de cine, todos los cambios de guion de radio y el aviso del ascensor. La pista del ascensor coincide byte por byte salvo por el número de serie y la suma de control de cada página Ogg generada localmente. Se reconstruyeron además las 228 páginas Ogg de los veinte temporizadores nuevos. Coinciden los WAV, las cabeceras y los datos de las dos configuraciones al descontar el número de serie y la suma de control de cada página. También se ensayó la detección de dos alteraciones del historial de cambios del códec.

Se probó el verificador de recuperación de la compilación con las fuentes del motor, una configuración de CMake simulada, la variante normal y la de entrenamiento VR. Se comprobó que admite las cabeceras generadas para cada una y rechaza una cabecera alterada. Esta prueba no ejecuta el compilador de Windows.

## Pruebas específicas de la edición 6

| Prueba | Resultado |
|---|---|
| Canales de voz | Se reprodujeron tres fallos de la versión anterior con el mezclador aislado. Se comprobó que la nueva versión espera a que el motor asigne un canal, conserva la voz ante un sonido ajeno y reinicia la misma pista al cambiar de canal. También se ensayaron peticiones simultáneas, fallos de asignación, cancelaciones atrasadas, carga de estado, cambio de DVD y la extensión VR. |
| Rótulos y boca | Se releen los seis canales de marcas del VOX y el registro de movimientos de 42 páginas en 21 pistas. Se alteró una marca de cada pista en pruebas independientes y las 21 alteraciones fueron rechazadas en cada configuración. Se conservaron las muestras de voz, los relojes de audio y los retratos del juego PAL. |
| Mando | Se probaron 27.136 combinaciones de doble toque y 144 para bajar el arma. Se conserva la acción manual. La duración real de la ventana de equipo queda por comprobar con mando físico. |
| Torre de Otacon | 112 combinaciones de fase, Stinger, aviso y repetición en cada configuración. La oferta normal de la cornisa en DVD2 depende de que no tengas el Stinger y de la fase de historia. No se presupone que todas las combinaciones sean alcanzables. |
| DEMO | En contenedores de prueba se sustituyó una toma de 1 segundo por otra de 0,75 segundos y se rechazó una página dañada. Se ensayó la selección de dos tomas con el mismo identificador en discos distintos. Se probó la conservación de las mezclas si falta una carpeta. Falta una instalación real con DVD1 completo modificado. |
| Recuperación | Se reutilizaron 12 WAV válidos y se rechazaron uno truncado y otro de igual tamaño con datos cambiados. Se contrastaron los 952 resultados y se ensayó la reutilización del conjunto completo. |
| Inicio de conversaciones | Se ensayaron los 200 destinos y se rechazaron asociaciones duplicadas, de otro actor, de otro disco o invalidadas al cancelar. El informe no asigna una conversación basándose solo en el sonido. |

Las pruebas del motor se ejecutaron con componentes aislados y datos controlados. La verificación del final del instalador simuló la salida del compilador, los binarios y la decisión de conservar las pistas STREAM. Sigue pendiente compilar y jugar en Windows.

## Alcance del contraste de radio

Las 2.970 órdenes de radio de PSX y las 1.826 de GameCube incluyen repeticiones por sala y por disco. En PSX hay 200 pares distintos de frecuencia y dirección del programa. La comparación de los dos STAGE reconstruidos identifica 200 programas de destino diferentes. Los dos ensayos coinciden en los 200 destinos y en los 214 usos por modalidad.

| Frecuencia | Referencias de PSX con destino PAL |
|---|---:|
| 140.15 | 8 |
| 140.48 | 3 |
| 140.85 | 92 |
| 140.96 | 14 |
| 141.12 | 27 |
| 141.52 | 32 |
| 141.80 | 24 |

Hay 61 referencias exclusivamente entrantes, 51 solo manuales y 74 solo opcionales. Otras 12 son entrantes y opcionales, una es manual y opcional y otra es manual y entrante. En total, 74 referencias pueden provocar una llamada entrante.

### Cómo se distingue una llamada

1. La prueba literal de `CRUCE_VOZ.json` compara la frecuencia y la secuencia completa de muestras. Identifica 55 secuencias lineales y 57 con condiciones. Quedan 88 referencias sin coincidencia única por ese método. Además hay 11 referencias de GC que el lector literal no pudo analizar por completo.
2. La sección `consultas` de ese mismo archivo distingue las respuestas al marcar, las llamadas entrantes y las ofertas. Agrupa alternativas de retrato con voces idénticas. Verifica los cambios del conversor y usa la frecuencia registrada por el escenario en seis casos con otra frecuencia en la cabecera del CD.
3. En dieciséis consultas de cámaras se comprueban sala, sensor, actor, evento y frecuencia. Cuatro consultas de ayuda se distinguen por la sala y dos por la forma de llamar. El instalador comprueba que las 200 referencias tengan destinos diferentes, que se conserve cada forma de uso y que las 74 entrantes coincidan con el análisis independiente de esas llamadas.

El destino es el programa que puede atender una llamada. La prueba no certifica el estado del jugador, el instante de activación, la ruta elegida ni el retorno al juego. Las condiciones de las partes que no se han adaptado se siguen evaluando en GameCube.

### Casos especiales

| Caso | Tratamiento |
|---|---|
| Torre, Otacon | Dos de las 21 intervenciones de la oferta 06B76E son copias de otras dos. Los dos bloques de 391 bytes contienen las mismas voces, textos y escritura de la marca de repetición. Se comprobó la equivalencia entre 140101FE y 1406008E. El campo `ramas_psx_pendientes` conserva las dos posiciones del acceso secundario, ya que no se ha localizado qué activa 14020203 en PSX. |
| Wolf | La consulta 0B515D conserva una intervención de GC fuera de la sala que figura en `ramas_pal_extra`. |
| Discovery | La ampliación de la llegada al helipuerto se instala solo con la marca VR. |
| Guardado | Se conservan las intervenciones comunes y se excluyen cuatro avisos técnicos de avería de tarjeta de memoria. |
| Ascensor | Se usa el consejo que explica cómo cancelar con círculo. |
| Mantis y REX | Se contrastan las tomas completas cuando uno de los juegos reparte una frase entre dos pistas. |
| Epílogo | Se recupera en la pista de reproducción una pausa que estaba en PSX. |

Los detalles están en `conversion/voz/AYUDAS.md`, `MEI.md` y `NASTASHA.md`. En el curso de Campbell se reconstruyen los once temas en diez programas. El del muelle contiene 71 intervenciones contando las alternativas. Los ocho de cámaras contienen 109 cada uno. En ocho pistas recuperadas se traducen el directorio de hablantes, las marcas de boca y los tiempos de 27 páginas usando los datos de PSX.

### Ensayos de audio y de registro

Se compiló en Linux el mezclador C++ generado para cada configuración. Se simularon la ruta de SDL, la memoria del juego, el reloj de mezcla y las solicitudes del motor. Se leyó cada archivo WAV mediante la función de la recompilación y se procesó hasta el final de sus muestras en bloques de 160 muestras, equivalentes a 5 milisegundos a 32 kHz. Terminaron 1.011 entradas con entrenamiento VR y 1.010 sin él. Son entradas del mezclador, algunas comparten WAV. En las veinte pistas añadidas se probaron además pausa, doble mezcla en un mismo ciclo, cancelación por identificador correcto e incorrecto y cambio de disco. No hubo salida a altavoces ni vídeo de una partida.

El lector de registro identificó los 214 usos simulados en cada configuración. También se contrastaron 12 inicios y 11 paradas de una sesión antigua. Nueve paradas correspondieron al fin de las muestras y dos a cancelaciones sin datos de duración restante. La quinta edición anota esa duración al recibir una cancelación. El registro antiguo no contiene las decisiones de esta edición.

## Guiones modificados en la edición 8

DVD 1

`area01a`, `area02a`, `area04a`, `area05a`, `area06a`, `area06b`, `area06c`, `area07a`, `area08a`, `area08b`, `area09a`, `area10a`, `area11a`, `area12a`, `area12b`, `area13a`, `area14a`, `area15a`, `area16a`, `area19a`, `area20a`, `area23a`, `area25a`, `demo01a`, `demo02a`, `demo04a`, `demo05a`, `demo06b`, `demo07a`, `demo08a`, `demo09a`, `demo10a`, `demo11a`, `demo12a`, `demo12b`, `demo13a`, `demo14a`, `demo15a`, `demo16b`, `demo16c`, `demo16d`.

DVD 2

`area01a`, `area06b`, `area08a`, `area08b`, `area12b`, `area13a`, `area15a`, `area17a`, `area17b`, `area17c`, `area17d`, `area17e`, `area18a`, `area18b`, `area19a`, `area20a`, `area21a`, `area22a`, `area22b`, `area22c`, `area22d`, `area23a`, `area23b`, `area24a`, `area24b`, `area25a`, `area27a`, `area27b`, `demo05b`, `demo17b`, `demo18a`, `demo19a`, `demo20a`, `demo20b`, `demo23a`, `demo23b`, `demo24b`, `demo26a`, `demo51a`, `demo51b`, `demo51c`.

## Prueba pendiente en Windows

1. Iniciar una partida nueva. Confirmar llamada del muelle y paso por el ascensor sin repetición. Pedir los once temas a Campbell, guardar, cargar y llamar otra vez. En Ocelot, pedir seis consejos y comprobar que el sexto es uno de los cinco anteriores.
2. Cronometrar la vuelta a patrulla sin búsqueda activa y con detección repetida. Probar la cruceta, correr armado, agacharse y mirar con la SOCOM, abrir una puerta con y sin tarjeta y comparar la detección en Normal. Comprobar la capacidad de munición al derrotar a cada jefe. Volver a los conductos antes y después de DARPA. Comprobar la orientación y la elección de arma en las celdas.
3. Dejar terminar cada vídeo de la armería y del laboratorio. Verificar que aparece la DEMO correcta y que no se escucha a la vez el sonido del vídeo PAL.
4. Pedir ayuda en Mantis, perder y comprobar qué pista ofrece al reintentar y qué sucede al disparar a las estatuas. Verificar el camión antes y después de abrir la ruta de nieve, el aviso nuclear y los dos desenlaces del interrogatorio. Escuchar completas las dos llamadas de la celda. Llegar a las torres, cargar una partida y cambiar al segundo DVD.
5. Comprobar el PSG1 antes y después de la llamada de Wolf, la munición de la escalera, la cuerda y la reserva del Hind. Probar el montacargas en ambos sentidos y los tres estados de la tarjeta, con y sin alarma.
6. Verificar las dos películas del tramo de REX, las dos salidas posibles de la historia y la llamada final sin duplicados.
7. Con una instalación que use VR, probar llegada rápida y tardía al helipuerto, con cero y con una partida completada. Comprobar el rótulo, el final de la voz y que la llamada siguiente no se solape.
