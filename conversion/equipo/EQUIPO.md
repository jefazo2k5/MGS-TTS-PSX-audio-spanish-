# Progresión de vida y equipo

Esta conversión actúa al comenzar la partida y después de ocho victorias. Se leen las dos copias de STAGE.DIR de PSX. Para cada aumento se sigue la llamada del actor 711f hasta el procedimiento que escribe la vida, los máximos por dificultad y la lista de variables guardadas. Se contrasta el resultado con el selector de PSX y las dos variantes finales de Raven. No hace falta una tabla externa de cantidades.

Se conserva la base de 100 puntos de vida de GameCube. Las proporciones entre los nueve niveles son las de PSX. El daño, las animaciones y la presentación de la barra siguen a cargo del motor PAL. La tabla indica la capacidad de reserva, no la munición que se recibe al ganar.

| Hito | PSX | Vida PSX → GC | SOCOM | FAMAS | PSG1 | Raciones fácil / normal / difícil / extremo |
|---|---|---:|---:|---:|---:|---:|
| Muelle | init | 256 → 100 | 25 | — | — | 2 / 2 / 2 / 1 |
| Ocelot | s04b | 320 → 125 | 49 | 101 | — | 2 / 2 / 2 / 1 |
| Tanque | s06a | 384 → 150 | 73 | 151 | — | 3 / 3 / 2 / 1 |
| Ninja | s08b | 448 → 175 | 97 | 201 | — | 3 / 3 / 2 / 1 |
| Mantis | s07b | 512 → 200 | 121 | 251 | 16 | 4 / 4 / 2 / 1 |
| Wolf, primer duelo | s10a | 576 → 225 | 145 | 301 | 21 | 4 / 4 / 2 / 1 |
| Hind D | s11h | 640 → 250 | 168 | 351 | 26 | 5 / 5 / 2 / 1 |
| Wolf, nieve | s12a | 704 → 275 | 192 | 401 | 31 | 5 / 5 / 2 / 1 |
| Raven | s15a, s15c | 768 → 300 | 217 | 451 | 36 | 5 / 5 / 2 / 1 |

La raya indica que ese hito deja intacto el tope de esa arma. También se aplican los máximos de granadas, chaff, aturdidoras, minas Claymore, C4, Nikita, Stinger y diazepam cuando el guion establece un valor positivo. La dificultad muy fácil de GC usa las raciones de fácil. Los objetos exclusivos de GameCube, las tarjetas y la llave PAL conservan sus reglas.

## Decisiones de adaptación

- Se conservan las existencias. Si superan el nuevo tope, ese ajuste se omite para el objeto y se vuelve a evaluar en el siguiente ascenso. El módulo tampoco concede ni elimina armas.
- El máximo de vida actual evita recibir dos veces el mismo ascenso. Se excluyen la galería, los modos especiales y la supervivencia de jefes. Se mantienen los cargadores, las cámaras y las llamadas a códec.
- Se emplean las victorias nativas de GC. Algunas suceden antes de la película que precede a la subida de vida en PSX. En el primer duelo de Wolf se añade la misma recuperación de vida que usan las otras siete victorias. Las demás conservan la recuperación existente.
- La primera partida utiliza todos los escalones. Al abrir una partida anterior el primer ajuste coincide con el próximo ascenso habilitado. El módulo no modifica archivos de guardado directamente.

## Comprobación

Con las rutas del convertidor y del código base en PYTHONPATH, se ejecuta desde la carpeta que contiene equipo.

```text
python -B -m equipo.pruebas STAGE.DIR STAGEcd2.DIR disc1/stage.dat disc2/stage.dat mgso_pal.rel
```

La prueba interpreta los predicados y las asignaciones del bytecode de salida. Se realizaron 3.736 comprobaciones de estados y recorridos de inventario, se verificaron los doce pares de índices con el procedimiento de recuperación del equipo de GC y se contrastaron trece palabras de código y datos de la versión PAL. Al retirar la instrucción añadida se recupera íntegramente el procedimiento anterior. La reconstrucción en memoria sobre los dos archivos de la segunda versión cambió seis guiones en DVD 1 y tres en DVD 2 y releyó 1.115 recursos.

Falta confirmar mediante juego real la presentación de la barra, el equilibrio del daño, la persistencia tras guardar y cargar y la transición entre DVD. Los controles estáticos no ejecutan el motor.
