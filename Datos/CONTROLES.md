# Mando mixto · Voltereta, barandillas y disparo en primera persona

Para usar las tres funciones, abre **JUGAR.cmd** en la carpeta instalada. Las tres están activadas de inicio. El mando, la cruceta, los cambios rápidos de equipo y los ajustes de desplazamiento de PSX se mantienen.

## Instalación independiente para Recomp 1.2.0

Usa **JUGAR.cmd** con los cuatro discos en una carpeta nueva. El mando mixto está integrado en el mismo ejecutable castellano. Para trasladar partidas usa la tarjeta de memoria después de guardar con Mei Ling. Conserva una copia de ambas instalaciones y sus tarjetas.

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

## Preferencias del mando

Con el juego cerrado, abre `herramientas/OPCIONES_MANDO.cmd` dentro de la instalación. Pulsa **1** para alternar la voltereta, **2** para las barandillas o **3** para el disparo en primera persona. El valor **GameCube** habilita la acción. El valor **PSX** recupera el filtro anterior. Pulsa **S** para salir. Los cambios se guardan al pulsar cada número y se aplican al volver a abrir **JUGAR.cmd**.

## Cambio de equipo mientras corres

- Al hacer doble toque en L1 o R1 hay que soltar el botón entre ambos toques. Si el primer cambio aún está mostrando la ventana breve del equipo, se guarda un segundo toque hasta que termine esa apertura. Mantener el botón pulsado produce un único cambio.
- Durante la apertura breve provocada por el propio cambio se conservan la dirección de la cruceta y la combinación para correr armado. Si te quedas sin arma, el juego deja de recibir la orden de golpe que se usaba para permitir la carrera. Puedes soltar equis y volver a pulsarla para agacharte.
- La espera del segundo toque caduca a las 32 lecturas de mando desde la primera. Se cancela si abres el inventario completo, pulsas un gatillo físico, pasas a la pausa o entras en una vista distinta. L2 y R2 siguen reservados para las ventanas del inventario.
- Cuando el perfil bloquea el disparo en primera persona, pulsar L3 para bajar el arma ya no genera una pulsación de acción. El botón de acción deliberado y la bajada de arma en tercera persona se mantienen.
