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

# Detalles del perfil clásico de JUGAR.cmd

El perfil se activa con `MGS_PSX_PLAY=1` y la distribución de mando predeterminada de la recompilación (`buttonLayout=0`). Para recuperar los controles de GameCube basta con iniciar el programa sin la variable. Se lee una vez por proceso. Los dos cambios de movimiento se aplican al primer mando físico. La exclusión de disparo y vista usa el estado combinado que recibe el puerto 1.

## Filtros del perfil clásico

* **Cruceta.** De pie o corriendo en tercera persona, cada dirección pide el mismo desplazamiento que la tecla WASD correspondiente. La diagonal se normaliza. La zona muerta, la sensibilidad y la curva del stick ya no frenan la cruceta en esos estados. El stick conserva el recorrido analógico para caminar. La opción de la recompilación para correr en diagonal sigue siendo necesaria para alcanzar la carrera en esas direcciones. Viene activada por defecto.
* **Granadas.** Los índices 10, 11 y 17 de la tabla PAL corresponden a chaff, aturdidora y granada. Comparten la exclusión entre arma y vista del M9, SOCOM y FAMAS. Si se está preparando un lanzamiento, se conserva la pulsación de arma hasta soltarla y se descarta la de vista durante ese intervalo. Si se estaba mirando, hay que soltar arma y volver a pulsar para lanzar. Las granadas quedan fuera de la combinación de correr apuntando. Las minas, el C4, los lanzadores y los rifles con mira mantienen sus controles.
* **Inclinación.** En la vista voluntaria de pie, una nueva pulsación del gatillo izquierdo, derecho o ambos deja de inclinar la cámara cuando no hay objeto equipado y las manos están vacías o llevan M9, SOCOM o FAMAS. Un gatillo que el juego ya había recibido conserva su efecto. Se espera a soltar el gatillo filtrado para evitar que abra el inventario al salir de la vista. Una transición hacia menús, pared, arma especial, otra postura o cámara forzada cede el control al juego. No se suprime el movimiento de la vista con el stick.

## Cambio de equipo mientras corres

- Al hacer doble toque en L1 o R1 hay que soltar el botón entre ambos toques. Si el primer cambio aún está mostrando la ventana breve del equipo, se guarda un segundo toque hasta que termine esa apertura. Mantener el botón pulsado produce un único cambio.
- Durante la apertura breve provocada por el propio cambio se conservan la dirección de la cruceta y la combinación para correr armado. Si te quedas sin arma, el juego deja de recibir la orden de golpe que se usaba para permitir la carrera. Puedes soltar equis y volver a pulsarla para agacharte.
- La espera del segundo toque caduca a las 32 lecturas de mando desde la primera. Se cancela si abres el inventario completo, pulsas un gatillo físico, pasas a la pausa o entras en una vista distinta. L2 y R2 siguen reservados para las ventanas del inventario.
- Cuando el perfil bloquea el disparo en primera persona, pulsar L3 para bajar el arma ya no genera una pulsación de acción. El botón de acción deliberado y la bajada de arma en tercera persona se mantienen.

Estas pruebas combinan código real de entrada de la recompilación con estados simulados de mando, cámara y ventanas. Se comprobaron 27.136 combinaciones de doble toque y 144 para bajar el arma. Queda por observar la duración de la apertura del inventario en una partida real.

## Alcance y comprobaciones

La cruceta y el stick en carrera usan el avance de las animaciones de PSX. El desplazamiento se reparte entre dos actualizaciones PAL. Al invertir la dirección se frena sin imponer un giro nuevo al motor. La marcha analógica suave sigue en GameCube. Se conservan las fuerzas externas y las colisiones del escenario.

En carrera, equis lleva a la ruta de agacharse. Se evita el agarre voluntario de barandilla de pie y corriendo en tercera persona con la distribución predeterminada. Se respetan los mensajes especiales, las escenas y las caídas de cornisa. En descenso con dirección mantenida y suelo confirmado, el ajuste de gravedad se limita a desniveles de más de 115,2 y hasta 2.000 unidades. Se mantiene la respuesta original al perder el apoyo previsto, interrumpir el movimiento o recibir un impulso.

Con `MANDO_PAL.cmd` se recuperan los controles y desplazamientos nativos. Los guiones, las reglas de alerta, la vida y los proyectiles siguen adaptados.

El código comprueba el módulo PAL por sus símbolos, las referencias al actor, el control y el modelo, la postura, el indicador de pared, la cámara y las ventanas. Los dos cambios de movimiento solo se aplican a posturas concretas del actor. El estado de pie aparece como destino de la transición de carrera en `0x3C7890` del REL y la entrada de carrera se asocia a `StandRun` en `0x3C7514`. No se escribe en la memoria del juego.

La prueba local `prueba_movimiento.py` requiere los materiales de trabajo del proyecto. Verifica las referencias del REL del usuario, prepara una copia de los parches de v1.1.3 y compila con C++20 las funciones de entrada originales y parcheadas. Simula el mando, el estado del juego y las ventanas. Las pruebas incluyen 81 920 muestras por cada configuración inactiva, pulsación y liberación de los gatillos, selección de objetos, combinaciones de armas, cámara forzada, puntería, menús y direcciones a distintas sensibilidades. Este ensayo no ejecuta una partida ni comprueba el comportamiento visual de cada secuencia.
