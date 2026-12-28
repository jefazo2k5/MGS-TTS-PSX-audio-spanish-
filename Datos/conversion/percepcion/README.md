# Visión y oído de los guardias

La visión de las patrullas combina las distancias de los guiones españoles, trasladadas por `sigilo`, con las comparaciones del sensor de PSX. Un ejemplo en Normal ilustra el cambio. En el hangar, con un alcance de 5000, un guardia que mira de frente puede distinguir a un objetivo hasta 5000 y recibir una señal más débil hasta 7000. Antes, esa señal podía llegar hasta 7500. A 499 unidades puede verlo de espaldas si el paso está despejado. A 500 vuelve a comprobar la orientación.

## Qué se ha trasladado

| Condición visual ordinaria | PAL previo | Adaptación de PSX |
|---|---|---|
| Alcance exterior | Radio más la mitad | Radio más 2000, incluido el límite |
| Desnivel | Inclinación de la cabeza y caso de proximidad | Valor absoluto de la diferencia de altura hasta 2000 |
| Contacto cercano sin comprobar orientación | Caja con semiejes 250, 1500 y 250 | Distancia tridimensional inferior a 500 |
| Diferencia angular en una vuelta de 4096 unidades | Hasta 512 inclusive | Inferior a 512 |

El instalador comprueba en ambos CD el constructor de `6e9a`, la referencia al alcance activo y las instrucciones de comparación de las diez salas de patrulla. En el muelle corresponden a los desplazamientos `6E2C–6FF8` de la superposición. La rama de alerta visual devuelve 0 si se pierde el contacto, 1 en la franja exterior y 2 dentro del alcance. En PAL se conservan los estados originales 0 y 1 para ausencia y obstrucción, 2 para la franja exterior y 3 para visión directa.

En cada recompilación, `parchear.py` comprueba y modifica únicamente la función `7F1D093C` en la copia de C++ que se genera en el equipo. Identifica los retornos `7F1F97CC` y `7F35A5E8`, el objetivo principal del guardia en el campo 364, la posición del jugador y la marca 4 del director adaptado por `alerta_psx`. Solo cambia la ruta de semicono 512 sin reducciones especiales del alcance. Quedan intactas las consultas de obstáculos y las restricciones del juego sobre quién puede ser visto. La comprobación final rechaza un parche parcial.

## Reacción al ruido

La opción `-y` del director de PSX controla tanto la distancia de reacción individual como la selección del guardia que investiga un ruido. En el muelle las dos lecturas son `69E8` y `CBD8`. En PAL los dos tipos de guardia pasan su opción `-h` al campo 564. Las funciones `7F215258` y `7F213B60` comparan la distancia desde el guardia hasta el foco de ruido de `80556DD4` con ese campo. La primera puede seleccionar un receptor cercano. La segunda decide si el guardia recibe la señal. El parámetro de duración `-h` del director PAL pertenece a otro actor y se conserva.

| Salas | Muy fácil | Fácil | Normal | Difícil | Extremo |
|---|---:|---:|---:|---:|---:|
| Valor PAL anterior | 5000 | 6000 | 8000 | 8000 | 8000 |
| Hangar y regreso | 6000 | 6000 | 6000 | 8000 | 10000 |
| Alto horno | 5000 | 5000 | 6000 | 7000 | 8000 |
| Base subterránea | 7000 | 7000 | 8000 | 8000 | 8000 |
| Muelle, helipuerto, armería, edificio nuclear, B1 y almacén | 8000 | 8000 | 8000 | 8000 | 8000 |

Muy fácil utiliza la primera rama española, igual que Fácil. Se han verificado 18 cambios de literal en el primer DVD y 9 en el segundo. Afectan a 183 y 84 instrucciones de creación respectivamente, contando las variantes de los guiones. Los valores se leen directamente de ambos CD. Los modificadores especiales de cada clase de ruido siguen a cargo de PAL. Este motor comparte la distancia de oído con algunas consultas de proximidad entre compañeros, que también heredan el cambio. En el caso de receptor único se requiere distancia estrictamente menor. Una de las señales directas acepta la igualdad en PAL.

## Pruebas y límites

En Linux x86-64, con Python y g++ C++20, desde la raíz de la entrega se pueden ejecutar las pruebas con las rutas de compilación locales y los archivos originales. La primera usa como entrada los guiones de la edición 7. La segunda admite C++ generado antes o después del parche. Se pueden omitir los dos últimos argumentos de la segunda prueba para saltar la comparación MIPS.

```text
python -B conversion/percepcion/pruebas/guiones.py CD1/STAGE.DIR CD2/STAGE.DIR DVD1/stage.dat DVD2/stage.dat
python -B conversion/percepcion/pruebas/motor.py build/gen/GGSPA4 src/runtime CD1/STAGE.DIR CD2/STAGE.DIR
```

La primera prueba restaura cada literal, comprueba los 12 guiones, verifica las firmas de radio y rechaza cambios parciales. La segunda ejecuta 11 funciones PAL en memoria directa y por tabla. En cada modalidad se verificaron 19 656 combinaciones de visión. En 6392 cambió el resultado frente a PAL. Otras 7098 combinaciones de control conservaron el comportamiento previo. Las 47 instrucciones de selección visual del muelle de PSX se interpretan con las mismas entradas y coinciden al traducir los estados. También se ensayaron 105 casos de respuesta a ruido por modalidad.

Son pruebas aisladas. Los datos de escena, las consultas de obstáculos y algunas funciones auxiliares, como la arcotangente, se sustituyen por entradas controladas. La posición, las animaciones de cabeza, el redondeo de distancias, la frecuencia de comprobación, los distintos estímulos, la acumulación inicial de alerta y los refuerzos siguen dependiendo de PAL. La pérdida de alerta se detalla en `../persecucion/README.md`. Hace falta medir en una partida el tiempo entre entrar en el cono y la reacción visible, y comprobar el ruido en pasarelas y plantas superpuestas.
