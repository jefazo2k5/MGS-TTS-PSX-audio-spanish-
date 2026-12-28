# Vuelta a patrulla después de la alerta

El objetivo es recuperar el intervalo de PSX desde la entrada en evasión hasta la vuelta a patrulla. En las diez salas adaptadas, la simulación sin enemigos que prolonguen la búsqueda da **12 segundos** en total. Quedan por probar los tiempos y la presentación del radar en una partida real.

## Duración

| Motor y caso | Recuento de actualizaciones | Duración teórica |
|---|---:|---:|
| PSX ES, evasión y vuelta directa a patrulla | 300 a 25 Hz | 12 s |
| GC PAL, evasión y precaución originales | 1000 + 1 + 2250 + 1 a 50 Hz | 65,04 s |
| GC PAL, evasión y precaución adaptadas | 594 + 1 + 4 + 1 a 50 Hz | 12 s |

El director de GC comprueba el cero antes de descontar, lo que añade una actualización por transición. La precaución puede aparecer brevemente. Se mantienen cuatro ciclos en su contador porque el radar usa la duración como divisor y la IA calcula umbrales de un cuarto. La evasión puede alargarse si continúan activos los buscadores, si hay una alerta forzada o si vuelve a localizarse al jugador. La duración real también depende del ritmo de actualización del juego.

## Comprobaciones al convertir

* Ambos STAGE.DIR deben contener las mismas reglas en las diez superposiciones del director de guardias `c6d7`. En el almacén se consulta `s15c`, la versión con patrulla. Se comprueba el salto a evasión, el contador, su decremento y el retorno a estado 0. En el ejecutable español, `80014A98` selecciona el modo 1 y `800916A0` incorpora el bit PAL. La espera en `8001F5A4` usa el valor 2 de `8009E634` y la referencia avanza dos interrupciones verticales por actualización. Es la cadencia nominal de la partida, que puede variar durante escenas.
* En el REL PAL, `20F254` lee la opción h del director `8f3132` y `20F268–20F290` aplica la conversión entera (5 × h + 1) / 6. Se cambian los literales del GCX de 2700 a 5. Se conservan el director sin patrullas de B1, la opción h propia de los soldados, las rutas y los eventos. Las 12 copias de guion de los DVD contienen 13 inicializaciones de director afectadas, contando las dos alternativas de la armería.
* El observador C++ se limita a la llamada PAL `7F21600C` con retorno `7F216E9C`. Al validar el REL se comprueban las instrucciones del bucle y las reubicaciones del director y sus índices de estado. Solo se escribe la palabra `805A1FFC` cuando corresponde al inicio de una evasión de 1000 ciclos en el perfil con precaución reducida. No modifica el estado ni invoca callbacks. El mecanismo funciona con ambas disposiciones del mando. Se verifica la referencia a los dos registros de estado. La instalación se detiene si falta esa función en la recompilación.
* El selector y la lógica de alarma de `20E00C` mantienen la comprobación de otras causas de búsqueda y el posible regreso a alerta. Las alarmas forzadas y los jefes permanecen bajo el control del juego.

La prueba de archivos compara los guiones anteriores y posteriores, restaura todos los literales y contrasta las firmas de radio. La prueba adicional compila la cabecera con memoria simulada. Rechaza escrituras con punteros y estados ajenos, comprueba los 600 ciclos sin oposición y obtiene 706 si la búsqueda sigue bloqueada hasta el ciclo 700.

```text
python -B -m alerta_psx.pruebas CD1/STAGE.DIR CD2/STAGE.DIR DVD1/stage.dat DVD2/stage.dat CD1.bin mgso_pal.rel src
```

La prueba parte de los stage.dat de la versión anterior. Los tres argumentos finales son opcionales y activan la verificación C++ con g++. Se deben incluir en PYTHONPATH las carpetas de conversión y fuentes del kit.
