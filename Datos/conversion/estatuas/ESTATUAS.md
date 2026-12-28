# Las dos estatuas de Psycho Mantis

En la campaña de ambos DVD, al volver a cargar el despacho tras una derrota, las dos estatuas intactas consultan la marca que PSX guarda al alcanzar cinco en el contador de pistas de radio. El cambio se aplica cuando se vuelven a crear los actores. El contador de radio y el de derrotas son distintos.

En los dos guiones de s07b, la rutina 9c2b aumenta los reintentos, comprueba el contador 12000244 y guarda la marca 14040128. La rutina PAL 50e88e ya hace lo mismo con 12000021 y 14010672. Las dos condiciones PAL que creaban las estatuas en fb11f1 dependían de cuatro contadores de derrota y de la fase de historia. Ahora consultan la marca guardada. Los modos especiales conservan esos criterios anteriores.

| Estado | Opción f inicial de PSX | Opción f inicial de GameCube |
|---|---:|---:|
| Entera y habilitada | 1 | 0 |
| Entera y bloqueada | 2 | 2 |
| Ya rota | 3 | 3 |

Se conservan los códigos del actor PAL, sus modelos de estatua entera y rota, las dimensiones, los efectos y las funciones de rotura. El módulo lee las decisiones originales de los dos STAGE.DIR, verifica ambas posiciones y los dos retornos, y cambia únicamente los selectores de las estatuas enteras. La secuencia de consejos de radio se convierte por separado.

## Comprobación

Con las carpetas del convertidor y del código base en PYTHONPATH, se ejecuta desde la carpeta que contiene estatuas. Los dos stage.dat deben preceder a este cambio.

```text
python -B -m estatuas.pruebas STAGE.DIR STAGEcd2.DIR disc1/stage.dat disc2/stage.dat mgso_pal.rel
```

El ensayo en memoria releyó 290 recursos en los dos DVD y contrastó 12 palabras del REL. Se interpretó la condición del reintento en 24 casos, incluidos los valores 4 y 5. Se comprobaron 512 combinaciones de campaña y 3.584 de modos especiales, incluidas las cuatro combinaciones de rotura de las dos estatuas. Se rechazó la segunda aplicación en ambos DVD. Falta comprobar en partida la persistencia tras perder y el efecto de los disparos sobre cada estatua.
