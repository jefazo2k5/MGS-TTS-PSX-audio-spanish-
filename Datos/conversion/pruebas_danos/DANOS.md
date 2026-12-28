# Disparos, vida e invulnerabilidad

La instalación contrasta el ejecutable español y 15 actores de guardia en cada CD. Valida las firmas de 12 funciones de la recompilación GGSPA4 antes de insertar los ajustes. El parche se puede repetir. Las condiciones de campaña excluyen los modos de supervivencia, galería y visor. Se conservan las ramas originales ante una dificultad desconocida, punteros incoherentes o un máximo de vida fuera de los nueve escalones convertidos.

## Vida de Snake

El juego de PSX empieza con 256 puntos y llega a 768. Los nueve máximos se representan exactamente entre 100 y 300 en GameCube. Las dos dificultades fáciles de GameCube comparten el nivel Fácil de PSX. Se redondea el daño por impacto al entero más próximo tras aplicar el chaleco. Coincide la cantidad de disparos iguales para agotar una barra completa en los nueve máximos, aunque el redondeo puede variar la vida restante entre impactos.

| Dificultad PAL | Bala de guardia PSX | Bala en PAL | Con chaleco en PAL | Ración en PAL |
|---|---:|---:|---:|---:|
| Muy fácil y fácil | 64 | 25 | 13 | 150 |
| Normal | 96 | 38 | 19 | 100 |
| Difícil y extrema | 128 | 50 | 25 | 100 |

La potencia del disparo común se aplica al recibir el impacto en Snake. La función original resta la vida, actualiza el daño acumulado y devuelve a la bala su potencia inicial. El ajuste exige que coincidan el tipo de proyectil, sus banderas, el bando, el propietario y la función de colisión. Se dejan fuera los ataques pesados, las variantes de jefes y los modificadores especiales de potencia.

El golpe físico común del guardia quita 32 puntos en PSX. Corresponde a 13 en la escala PAL. El chaleco solo protege ante la clase de impacto 1 y el golpe emplea la 2. El instalador comprueba 17 copias de la rutina de contacto en 15 salas por CD. El ajuste requiere la máscara física ordinaria de PAL, la estructura de ataque del guardia y su perfil de resistencia en una de las diez salas con contacto homólogo. En el almacén, la variante con patrulla `s15c` contiene la rutina de contacto. Se contrasta su perfil de vida y aturdimiento con el de `s15a` en los dos CD. Los golpes especiales, las otras armas y el daño ambiental conservan sus cálculos de GameCube.

Las raciones del menú y las automáticas tienen el mismo límite de recuperación. Las rutinas PAL siguen controlando el inventario, la congelación, el objeto equipado, el consumo y el tope de vida. La protección temporal de las reacciones comunes dura 64 pasos PAL y la de levantarse, 48. Equivalen a 32 y 24 pasos del ejecutable español a 25 Hz. La duración de la animación que precede a la protección sigue siendo la de GameCube.

## Proyectiles

| Tipo | Alcance nominal | Avance PSX a 25 Hz | Avance PAL a 50 Hz |
|---|---:|---:|---:|
| Guardia común | 10 000 | 750 | 375 |
| SOCOM y FA-MAS | 10 000 | 5 000 | 2 500 |
| Últimas tres balas de FA-MAS | 10 000 | 750 | 375 |
| PSG1 | 100 000 | 5 000 | 2 500 |

El constructor PAL multiplica la velocidad por seis y aplica división entera entre cinco. Las entradas 313 y 2 084 producen los avances de la tabla. Para las armas de Snake se exige el director de patrulla y los valores locales de las zonas con resistencia convertida. Se comprueba también el arma equipada y el origen de la llamada, incluso con silenciador. Se conservan la geometría, los radios de colisión, la animación, la dispersión y el cálculo de obstáculos de GameCube.

## Prueba reproducible

En Linux x86-64, con Python 3, g++ con C++20 y la salida local de mgsrecomp.

```sh
python -B probar.py ruta/gen/GGSPA4 ruta/src/runtime ruta_kit/conversion
```

El banco compila en una carpeta temporal 36 funciones PAL, con 104 llamadas externas simuladas. El disparo de guardia se ejecuta desde la selección del proyectil. Los disparos de Snake entran en el constructor con los argumentos de los tres puntos de llamada. Se comprueban alcance, velocidad, contador de vuelo y radios con una trayectoria libre, sin simular una sala completa. Las pruebas de daño invocan la recepción de un impacto ya detectado. Las de ración ejecutan el menú, el consumo de inventario, la recuperación automática y la actualización de la barra. Se prueban las siete ramas de protección y su cuenta atrás.

Por cada ruta de memoria, directa y por TLB, pasan 1 081 impactos, 1 890 casos de ración, 42 temporizadores, 294 disparos de Snake y nueve exclusiones de daño. También se comprueban finales de línea de Windows, la segunda aplicación del parche, el rechazo de una función alterada y la detección de una cabecera truncada. Queda por comprobar en una partida real la interacción con la geometría y los eventos de cada sala.

El banco de integración requiere el C++ ya ajustado por el instalador.

```sh
python -B auditar.py ruta/gen/GGSPA4 ruta/src/runtime ruta_kit/conversion
```

Ejecuta 52 funciones PAL con 149 llamadas externas simuladas. El contacto invoca la rutina real `7F00F1F8` para propagar la máscara de la bala. En Snake también se ejecutan la inicialización de su blanco, las funciones de respuesta al contacto y la actualización de vida. En los guardias se comprueban las tres rutas de resistencia y hasta 13 zonas de impacto. Por vía de memoria pasan 720 balas contra Snake, 1 134 contra guardias y 800 pruebas de cuerpo a cuerpo. Estas últimas incluyen los dos constructores de golpe, las diez salas, ambas ranuras, con y sin chaleco, y nueve motivos para conservar los valores de GameCube.
