# Cinco ajustes de combate

El módulo lee los guiones normales `ea54` de los dos STAGE.DIR de PSX. Exige que coincidan los datos de ambos CD, incluidas las variantes de Ocelot, Raven y REX. Identifica el constructor y el retorno de cada jefe PAL antes de editar el procedimiento. La dificultad muy fácil se asigna a la fácil de PSX.

| Combate y procedencia | Muy fácil | Fácil | Normal | Difícil | Extremo |
|---|---:|---:|---:|---:|---:|
| Vida de Ocelot, s04b → area06b | 50 | 50 | 60 | 65 | 70 |
| Distancia base del tanque, s05a → area08a | 12000 | 12000 | 11000 | 10000 | 9000 |
| Umbral efectivo de Wolf II, s12a → area20a | 17000 | 17000 | 17000 | 16000 | 16000 |
| Vida de Raven, s15a → area23a | 600 | 600 | 720 | 780 | 840 |
| Vida por fase de REX, s17a → area25a | 117 | 117 | 140 | 152 | 163 |

- **Ocelot.** Aproximación proporcional. La vida de PSX es 512, 614, 665 y 716. Cada valor se multiplica por 60, el valor original de GameCube, y se divide entre 614, la referencia normal de PSX. Se redondea al entero más próximo. En el REL PAL, la lectura de la opción h en 0x30124–0x30180 alimenta el campo 4092 del actor. Las instrucciones 0x2fb30–0x2fb48 pasan ese dato como vida inicial y máxima a la barra OCELOT.
- **Tanque.** Se traslada el cuarto valor de la opción o. En PAL era 12000 para todas las dificultades. El REL compara el campo 3324 con la distancia calculada en 0x1ba30. También aplica sus propios multiplicadores a otra consulta de esa distancia en 0x1cba0–0x1cd14. Se conservan esos multiplicadores, el ángulo, las armas y la variante de regreso.
- **Wolf II.** Se trasladan las coordenadas horizontales de los 19 puestos. Cambian siete entradas en cinco ubicaciones distintas. Se conserva la altura de GC, que equivale al desplazamiento de −17875 frente a PSX. Se usa el umbral de posición 17000 de PSX en lugar de 14000. El REL lo sustituye por 16000 en difícil y extremo en 0x48958–0x4896c. Se mantiene la resistencia PAL, que ya duplica los cuatro valores de PSX en la misma proporción.
- **Raven.** Se transfieren sin escala las cuatro filas de vida y de las dos parejas de coordenadas p y q. PAL las asignaba a muy fácil, fácil, normal y difícil o superior. La campaña ahora elige la fila PSX por dificultad. La totalidad de las filas coincide en ambos guiones. La opción h se enlaza con la barra RAVEN en 0x52ae8–0x52b00.
- **REX.** Aproximación proporcional. La vida de ambas fases en PSX usa una sola variable que vale 1500, 1800, 1950 o 2100. Se aplica el factor 140/1800 y se redondea al entero más próximo. Los valores PAL de partida eran 100, 120, 140, 160 y 180. La opción d entrega los dos máximos al REL en los índices 0 y 2. Cada fase copia su valor al campo 11960, que alimenta la barra MG-REX en 0x5e8b0–0x5e8c8. Los otros parámetros y la secuencia de cambio de fase se conservan.

## Comprobación

Con las carpetas del convertidor y del código base en PYTHONPATH, se ejecuta desde la carpeta que contiene jefes_psx. Los stage.dat de partida deben incluir la conversión anterior y preceder a este módulo.

```text
python -B -m jefes_psx.pruebas STAGE.DIR STAGEcd2.DIR disc1/stage.dat disc2/stage.dat mgso_pal.rel
```

El ensayo en memoria sobre la versión 3 releyó 618 recursos y comprobó 51 palabras del REL, 25 combinaciones de campaña y 175 de modos especiales. Se rechazó una segunda aplicación en los cinco casos. En el HZM de Wolf se comprobó el suelo y el margen frente a paredes a lo largo de los siete desplazamientos desde los puestos PAL. El ensayo conserva los retornos y coteja todas las demás opciones de cada actor.

Son comprobaciones estáticas. Queda probar en partida la accesibilidad entre puestos, la reacción de los actores y el equilibrio de los daños. Las tablas de IA, las animaciones y los demás jefes siguen en el motor original de GameCube.
