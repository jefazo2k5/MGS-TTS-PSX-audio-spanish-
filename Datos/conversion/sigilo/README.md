# Alcance visual de las patrullas

El conversor obtiene los tres alcances visuales de los guardias de cada sala de los dos guiones de PSX. Sustituye los números que inicializan las tres distancias en el guion PAL. El módulo de percepción de la edición 8 adapta el cono ordinario y el oído. El motor de GameCube mantiene la selección de estado, las colisiones y el control de refuerzos. El radio por sí solo no garantiza el mismo instante de detección.

## Criterio y correspondencias

En los dos CD españoles se busca el guion `ea54.g` de cada sala, el director `c6d7` con las tres variables de `-l` y los guardias `6e9a` que sus procedimientos de `-n` crean con ruta `-r`. El conversor evalúa las condiciones y asignaciones de dificultad del guion. Comprueba los dos perfiles antes de permitir cambios. En las zonas con otro director de distancias fijas, como el helipuerto y la planta B1, se ha trasladado el perfil por dificultad. No se han creado los directores especiales de PSX en PAL.

Se relacionan los niveles 20, 30, 40 y 50 de PAL con 0, 1, 2 y la última rama de PSX. El nivel 10 de PAL utiliza los radios del 0 de PSX, una elección de adaptación para Muy fácil. No se añade ni cambia ninguna otra rama de dificultad. Las diez salas comparten escala horizontal de distancias aunque su origen espacial pueda variar. Los tres valores se aplican en orden de índice. No está demostrado que todas las transiciones entre índices ocurran ante los mismos estímulos.

| Sala | PSX | PAL | DVD | Radios PSX en Normal |
|---|---|---|---|---|
| Muelle | s00a | area01a | 1 y 2 | 4000, 4000, 4000 |
| Helipuerto | s01a | area02a | 1 | 5000, 6000, 5000 |
| Hangar | s02a | area04a | 1 | 5000, 7000, 6000 |
| Armería | s04a | area06a | 1 | 5000, 6000, 6000 |
| Regreso al hangar | s02c | area07a | 1 | 5000, 7000, 6000 |
| Edificio nuclear | s06a | area09a | 1 | 5000, 7000, 5000 |
| Edificio nuclear B1 | s07a | area10a | 1 | 5000, 6000, 6000 |
| Alto horno | s13a | area21a | 2 | 5000, 7000, 6000 |
| Almacén | s15a | area23a | 1 y 2 | 5000, 7000, 6000 |
| Base subterránea | s16c | area24a | 2 | 5000, 5000, 5000 |

## Comprobaciones en el código suministrado

Las posiciones son desplazamientos de archivo en hexadecimal. Se han contrastado los parámetros por inspección estática, sin modificar esos ejecutables.

* En la superposición `469b.b` del muelle de PSX, el actor `c6d7` tiene una entrada en `78`. En `D92C` y `D93C` solicita la opción de código 108, la letra l, y lee tres valores de 16 bits. En `C8C8`, `C964` y `CA14` selecciona respectivamente los índices 0, 1 y 2 y asigna la distancia activa en `800E3104`. En `1E0C–1E14` carga esta distancia junto al ángulo 512. La opción y se trata por separado y aparece asociada a `COM_NOISEMODE_DIS`.
* En `mgso_pal.rel` del DVD PAL los actores `455f00` y `ab5915` están en `468648` y `468AF0`. La tabla de reubicaciones apunta a `354354` y `1F292C`. En `353998–3539D0` el primero solicita el código 105, la letra i, con valores a partir del campo 576. Si falta un cuarto valor, el ejecutable copia el primero. En `353D8C–353DA4` y `1F2348–1F2360` se pasa la distancia junto con el ángulo al inicializador `1CC86C`. El selector de estado `1CAE08–1CAE18` lee el valor en el campo 576 más cuatro veces el índice y actualiza el campo 560 de distancia activa. Las dos consultas del parámetro de oído de cada guardia se documentan en `../percepcion/README.md`.
* Todas las referencias PAL a las tres variables se comprueban en el guion. Deben corresponder a las cinco ramas de dificultad y al argumento i de esos dos actores. Los radios base comprobados se encuentran entre 4000 y 8000 en PSX y entre 4000 y 12000 en PAL. Se conserva el ajuste individual de 1600 unidades para una variante del almacén. Cada cambio reemplaza únicamente los dos bytes de un entero dentro de una asignación preexistente. Al releer el guion se comprueban los 15 valores de cada sala.

## Resultado de la prueba de archivos

En la salida de la conversión anterior se verificaron 95 sustituciones en el primer DVD y 49 en el segundo. Los perfiles llegan a 183 y 84 instrucciones de creación respectivamente, incluidas variantes por dificultad y copias en ambos discos. No es un recuento de guardias simultáneos. Restaurar los literales registrados devuelve el guion anterior byte por byte. También se verifican la estabilidad de una segunda aplicación, las firmas de radio, los bloques opacos y el rechazo de datos incompatibles.

Desde un entorno cuyo PYTHONPATH incluya los módulos del conversor y el directorio que contiene sigilo se puede ejecutar la prueba con los dos CD españoles y los stage.dat previos a esta conversión.

```text
python -B -m sigilo.pruebas CD1/STAGE.DIR CD2/STAGE.DIR DVD1/stage.dat DVD2/stage.dat
```

Queda pendiente comparar en partida la primera detección de frente, sin obstáculos, al inicio del muelle y en el hangar. Repetir después de provocar una alerta y durante la recuperación permitiría comprobar la asociación de índices de estado.
