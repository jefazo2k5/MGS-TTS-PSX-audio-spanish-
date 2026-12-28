# Mando mixto · Voltereta, barandillas y disparo en primera persona

Para usar las tres funciones, abre **JUGAR_MIXTO.cmd** en la carpeta instalada. Las tres están activadas de inicio. El mando, la cruceta, los cambios rápidos de equipo y los ajustes de desplazamiento de PSX se mantienen.

## Si ya juegas en la edición 9, 10 u 11 PAL

1. Guarda con Mei Ling y cierra el juego. Extrae este paquete en una carpeta aparte.
2. Ejecuta **ACTUALIZAR_MANDO.cmd** en el paquete. Selecciona el **JUGAR.cmd de la instalación que usas**. El asistente busca el DVD 1 en la configuración de esa instalación. Si la ruta no existe, te pedirá la imagen del primer DVD PAL.
3. Deja que descargue las fuentes de la recompilación v1.1.3 y compile el motor alternativo. Necesita conexión, varios GB temporales y las herramientas de compilación de la instalación anterior. Solo se usa el DVD 1 de GameCube y los datos generados que ya están en tu carpeta. No se repite la conversión de voces, vídeos ni guiones.
4. Abre **JUGAR_MIXTO.cmd** junto al JUGAR.cmd anterior. Carga tu partida de la tarjeta de memoria. Usa un guardado normal de Mei Ling al cambiar de ejecutable. Evita trasladar estados rápidos entre versiones.

El motor alternativo está en `Mando12/motor` y usa `Juego/user` de la instalación existente. Al actualizar solo el mando se mantienen la versión base, las voces actuales y las DEMO. Si el instalador detecta un ejecutable que no coincide con su registro o faltan cabeceras generadas, se detiene antes de publicar el mando.

Para volver a los controles anteriores abre **JUGAR.cmd**. Para retirar el complemento en las versiones 9 a 11, basta con cerrar el juego y apartar `Mando12`, `JUGAR_MIXTO.cmd` y `OPCIONES_MANDO.cmd` de esa instalación. La carpeta temporal `mando-build-XXXXXXXX` se puede quitar una vez verificado el arranque.

## Si partes de cero

Elige **INSTALAR.cmd** con los cuatro discos. La edición 12 incluye el audio de la edición 11 y el mando mixto en el propio motor. Usa directamente **JUGAR_MIXTO.cmd** al terminar.

## Controles

Se usa la distribución MGS2 predeterminada de la recompilación. Si has reasignado un botón, se respeta tu asignación.

| Acción | PlayStation | Xbox |
|---|---|---|
| Rodar | Corre y pulsa ✕ | Corre y pulsa A |
| Saltar la barandilla o agarrarte | Junto a una barandilla válida, pulsa R3 | Pulsa el stick derecho |
| Entrar en primera persona | Mantén △ | Mantén Y |
| Apuntar y disparar con la SOCOM | Mantén △ y □, apunta y suelta □ | Mantén Y y X, apunta y suelta X |
| Bajar el arma sin disparar | L3 con el arma levantada | Pulsa el stick izquierdo con el arma levantada |

La voltereta funciona en carrera. Si mantienes arma y agacharte a la vez en tercera persona, sigue activa la carrera con el arma levantada. Para probar la voltereta, suelta primero el botón del arma. El salto y el agarre dependen de que la barandilla admita la acción de GameCube. No se añade un salto libre.

El disparo en primera persona queda habilitado con SOCOM, M9 y FA-MAS. Las granadas mantienen su filtro de PSX y las armas con mira propia conservan sus controles. Los botones de acción durante los menús, el códec y las escenas siguen a cargo del motor.

## Elegir las funciones de una en una

Cierra el juego y abre **OPCIONES_MANDO.cmd**. Pulsa **1** para alternar la voltereta, **2** para las barandillas o **3** para el disparo en primera persona. El valor **GameCube** habilita la acción. El valor **PSX** recupera el filtro anterior. Cada pulsación queda guardada. Pulsa **J** para iniciar con esos ajustes o **S** para salir. Las opciones se leen al iniciar JUGAR_MIXTO.cmd.

| Acceso | Controles |
|---|---|
| JUGAR_MIXTO.cmd | Mando PSX con las tres funciones seleccionables. |
| JUGAR.cmd | Perfil PSX anterior. |
| JUGAR_CON_REGISTRO.cmd | Perfil PSX anterior con registro. |
| MANDO_PAL.cmd | Controles y movimiento originales de GameCube. Con la distribución MGS2 predeterminada, la vista es R1 o RB y la acción de la barandilla es △ o Y. |

La actualización se ha probado con entradas simuladas. Queda por comprobar la compilación, los lanzadores de Windows y su comportamiento en una partida real.
