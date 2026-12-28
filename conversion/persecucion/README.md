# Pérdida de alerta durante la persecución

Cuando un guardia deja de ver al jugador, descienden dos indicadores, el suyo y el del director de la sala. El motor de GameCube utiliza el máximo de los guardias y de otras fuentes de alarma. Al llegar a cero puede comenzar la evasión. Este cambio adapta el descenso en el estado de alerta y conserva la selección del máximo y la transición de GameCube.

| Situación desde alerta plena | Descenso PSX por actualización | Ciclos PAL adaptados | Tiempo a 50 Hz |
|---|---:|---:|---:|
| Director sin guardias que mantengan la alerta | 4 | 128 | 2,56 s |
| Guardia sin contacto en el muelle, hangar, armería, regreso al hangar, B1, almacén o base subterránea | 4 | 128 | 2,56 s |
| Guardia sin contacto en el helipuerto o el alto horno | 3 | 170 | 3,40 s |
| Guardia sin contacto en el edificio nuclear | 2 | 256 | 5,12 s |
| Guardia que sigue viendo al jugador en la franja exterior | 1 | 510 | 10,20 s |

Estos tiempos corresponden al descenso ininterrumpido del indicador desde el máximo. Las señales nuevas, las alarmas forzadas o una persecución activa pueden impedirlo. A este intervalo se suma la evasión, cuya vuelta a patrulla se adapta por separado en `alerta_psx`.

## Procedencia y alcance

En los dos CD españoles se verifican el actor `6e9a` y el director `c6d7` en las diez superposiciones. En el muelle los bloques están en `6D2C–6E28`, `C7F8–C870` y `D988–D9FC`. Con señal visual débil se pierde un punto por actualización. Cuando se corta la visión la opción `-t` de cada director determina el descenso individual. Su ausencia y el valor 0 seleccionan 4. Los valores 1 y 2 seleccionan 3 y 2, respectivamente. El director pierde como máximo 4 por actualización.

El parche cambia los descensos dentro de las funciones PAL `7F1D15B4` y `7F215BDC`. Comprueba los retornos de las llamadas, la marca de los directores adaptados, el estado de alerta 1 y el nombre de la sala en el registro activo del motor. El nombre lo guarda `7F00A978` a partir del byte 48 del registro. Se conservan el aumento por visión directa, las condiciones que suspenden la pérdida y las otras señales del director. Los umbrales de detección inicial, los movimientos y la decisión de pedir refuerzos siguen dependiendo de PAL.

La escala original de PSX es 255 y la de GameCube es 853. Para mantener los umbrales del motor, se calcula la duración completa como el doble del redondeo hacia arriba de 255 dividido por el descenso. Cada vez que PAL va a restar, el parche convierte el valor actual en actualizaciones restantes, descuenta una y vuelve a la escala 853. No guarda contadores externos. Desde valores parciales la duración es aproximada por el redondeo de ambas escalas. El tiempo real depende de la frecuencia de actualización de cada guardia.

## Prueba de integración

En Linux con g++ C++20, sustituir las rutas por las de la compilación local del usuario. La prueba admite el C++ generado antes y después del parche. Se pueden omitir los dos últimos argumentos para ejecutar solo la parte de PAL.

```text
python -B conversion/persecucion/pruebas/medir.py build/gen/GGSPA4 src/runtime CD1/STAGE.DIR CD2/STAGE.DIR
```

La prueba compila cinco funciones locales de PAL, incluidas las que guardan el nombre, actualizan los dos indicadores y seleccionan la transición a evasión. Ejecuta 200 secuencias por modo de memoria entre las diez salas, ambas clases de guardias y los dos registros de escenario. Comprueba también un regreso al contacto, el bloqueo de la pérdida, la alarma forzada y rutas sin cambios. En el control PAL sin guardias el descenso tarda 54 actualizaciones. Con un guardia que empieza perdiendo 4 puntos PAL por actualización tarda 214. Las consultas externas y los datos de escena se simulan. Queda por contrastar el recorrido completo en una partida real.
