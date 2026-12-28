# Zonas de radio de PSX

El instalador lee por cada CD 54 guiones y 72 recursos de geometría HZM. Cruza los volúmenes de activación del jugador con los registros de radio de ambos juegos. Usa la correspondencia de salas y los desplazamientos de `jugable/salas.csv`. Genera los límites durante la instalación y conserva los identificadores, las acciones y las condiciones del guion de GameCube ya convertido.

| Cobertura | Áreas examinadas | Áreas modificadas | Grupos modificados | Cajas PSX |
|---|---:|---:|---:|---:|
| DVD 1 | 24 | 18 | 51 | 117 |
| DVD 2 | 29 | 11 | 13 | 27 |
| Sin repetir entre DVD | 41 | 23 | 56 | 126 |

Un grupo es la combinación de una sala y un nombre de zona. Las cajas se cuentan por coordenadas dentro de cada grupo. Se excluyen las copias de una misma caja entre celdas o plantas y las repeticiones entre DVD. Los dos tipos de intervención son los siguientes.

- En 47 grupos se ajustan límites ya presentes. Abarcan 113 cajas e incluyen los charcos y las dos zonas de aviso del muelle, además del conducto de DARPA una vez recuperados sus registros de entrada y salida.
- En 9 grupos el guion PAL ya tenía las órdenes de radio y faltaba el volumen físico. Se restauran 13 cajas en el hangar y su regreso, las celdas, el pasadizo subterráneo y la pasarela de las torres. Se exige que la caja cruce un suelo horizontal de la planta adecuada.

## Límites

El cruce contrasta el filtro del jugador, el evento, las opciones de radio, sus frecuencias y las demás referencias al identificador de GameCube. Se conservan las zonas que también controlan otras acciones del motor, por ejemplo el escondite del muelle y las llamadas de progreso que dependen de la planta de la base subterránea. Las activaciones indirectas, la lógica del ascensor, los tiempos, los daños y las colisiones quedan fuera de este módulo.

Hay cuatro correspondencias inferidas por solapamiento, evento y orden de las frecuencias. Son las dos versiones del suelo ruidoso del hangar, el suelo del edificio nuclear y el tramo con cadáveres del pasillo del laboratorio. También se conserva la tolerancia de altura de las cámaras en la pasarela del hangar y la repetición de frecuencias de la zona `r_wwc` en PAL.

Los informes de cada DVD registran las cajas y posiciones de los comandos leídos antes de las ediciones del guion PAL. La reconstrucción aplica primero las patrullas y comprueba la huella resultante antes de adaptar las cajas. Cuando una tabla de eventos aumenta de tamaño, se almacena al final del mismo HZM y se actualizan su puntero y recuento.

## Comprobación

Con las carpetas del convertidor y del código base en PYTHONPATH, se ejecuta desde la carpeta que contiene `zonas`. Los dos primeros stage.dat deben incluir la corrección DARPA y preceder a los cambios de patrullas y zonas. Los dos últimos son los que ha generado el instalador.

```text
python -B -m zonas.pruebas STAGE.DIR STAGEcd2.DIR base1/stage.dat base2/stage.dat --convertidos disc1/stage.dat disc2/stage.dat
```

Al omitir `--convertidos`, el ensayo reconstruye en memoria únicamente los módulos jugable y zonas. La comprobación de los dos DVD abarca 1.938 celdas, 5.503 entradas ajenas sin cambios, 43 tablas ampliadas y 87 rechazos de entradas alteradas. Se releen la geometría y los registros finales de radio de las 53 apariciones de áreas entre ambos discos.

Son pruebas estáticas. En partida conviene comprobar las llamadas al entrar, salir y regresar de los conductos, las consultas de radio junto a charcos y suelos ruidosos, y la carga de las tablas ampliadas cuando se cambia de planta.
