# Recogidas desde el helipuerto hasta las torres

El convertidor lee la carga inicial de cada arma de ambos CD. En el guion PAL comprueba la rama que se ejecuta cuando el arma está ausente. Si ya está en el inventario, incluso descargada, sigue utilizando el procedimiento de munición de GameCube con las cantidades ajustadas por el módulo de suelo.

| Lugar | Arma | Carga PAL anterior | Carga del CD |
|---|---|---:|---:|
| Camión del helipuerto y hangar | SOCOM | 13 | 12 |
| Armería | PSG1 | 21 | 5 |
| Armería y edificio nuclear | Nikita | 10 | 4 |
| Cornisa de la torre | Stinger | 10 | 1 |

La SOCOM de las celdas conserva sus 13 balas. La caja separada de la cornisa aporta otros cinco misiles. El pasillo electrificado y el combate contra el Hind mantienen sus reservas locales de GameCube.

- **Armería.** El PSG1 y las dos cajas que hay en el suelo aparecen tras la llamada de la primera emboscada de Wolf. La fase 149 del CD corresponde a la 162 de PAL. El filtro conserva las restricciones anteriores de cada punto de recogida. No se retira el rifle de una partida guardada que ya lo tenga.
- **Escalera.** Se reaprovechan dos cajas de munición M9 para que en cada dificultad haya nueve paquetes de 25 balas de FA-MAS, como en PSX. Se mantienen los pisos y las posiciones de estos dos puntos de GameCube. La cuerda conserva su procedimiento, su estado de recogida y su posición. Siguen existiendo otras fuentes de M9 y PSG1-T en la campaña de GameCube.
- **Cornisa.** Las dos cajas de PSG1 aparecen con diez balas o menos, además de las restricciones de aparición propias de cada caja. Antes se comprobaban dos umbrales distintos.

## Comprobación

Desde la carpeta `conversion`, con los dos guiones de PSX y los dos archivos finales del instalador, se pueden comprobar las ramas de los cinco niveles de dificultad.

```text
python -B -m suministros.pruebas STAGE.DIR STAGEcd2.DIR disc1/stage.dat disc2/stage.dat --compilado
```

Al omitir `--compilado`, la prueba espera los archivos PAL anteriores a esta modificación y los reconstruye en memoria. Comprueba 2.389 casos de selección y aparición. Las pruebas sobre guiones no confirman cuántos disparos hacen falta para vencer a cada jefe en partida.
