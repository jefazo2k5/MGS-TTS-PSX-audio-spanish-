# Mando mixto · Voltereta, barandillas y disparo en primera persona

Para usar las tres funciones, abre **JUGAR_MIXTO.cmd** en la carpeta instalada. Las tres están activadas de inicio. El mando, la cruceta, los cambios rápidos de equipo y los ajustes de desplazamiento de PSX se mantienen.

## Instalación independiente para Recomp 1.2.0

Usa **INSTALAR.cmd** con los cuatro discos en una carpeta nueva. El mando mixto está integrado en el mismo ejecutable castellano. Para trasladar partidas usa la tarjeta de memoria después de guardar con Mei Ling. Conserva una copia de ambas instalaciones y sus tarjetas.

La tabla siguiente corresponde a la cámara original. Al activar una cámara alternativa con controles de disparo, Recomp reserva R3 para la vista. En ese modo se usan las asignaciones de Recomp, incluida la acción con △ o Y por defecto. Al volver a la cámara original se recupera el perfil de botones PSX. Las asignaciones explícitas se conservan.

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
