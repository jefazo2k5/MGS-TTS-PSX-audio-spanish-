# Actualización 12.1 · Subtítulos de vídeos de PSX

La instalación completa ya interpreta los saltos de línea de PSX. Si ya juegas en la V12, ejecuta `REPARAR_SUBTITULOS.cmd` desde esta carpeta. Consulta la [guía del reparador](SUBTITULOS.md).

# MGS · Jugabilidad de PSX en GameCube PAL · Edición 12

Este instalador construye una versión de prueba para PC con Twin Snakes Recomp v1.1.3 PAL a 50 Hz con tus cuatro discos. Incluye la conversión de historia, las voces, el vídeo y las nuevas reglas jugables. Es independiente de tus instalaciones anteriores. El motor y las DEMO en tiempo real siguen siendo de GameCube. La campaña completa sigue sin verificar y conserva reglas PAL.

## Qué abrir

- **Ya juegas en PAL 9, 10 u 11.** Extrae el paquete aparte, cierra el juego y ejecuta **ACTUALIZAR_MANDO.cmd**. Selecciona el JUGAR.cmd de tu instalación. Se compila un segundo motor con tus datos y el DVD 1, conservando el juego anterior. Esta opción mantiene las voces que ya tengas.
- **Instalación nueva.** Ejecuta **INSTALAR.cmd** con los cuatro discos. La edición 12 incorpora el audio de la 11.

Al terminar usa **JUGAR_MIXTO.cmd** para habilitar la voltereta, el salto y agarre en barandillas y el disparo en primera persona. **OPCIONES_MANDO.cmd** permite activar o desactivar cada función por separado. Para recuperar el mando PSX de la edición 11 usa JUGAR.cmd. Consulta `MANDO_MIXTO.md` para ver los botones.

## Instalación nueva

En Windows x64, extrae el ZIP, abre `INSTALAR.cmd` y elige los dos CD españoles de PSX y los dos DVD PAL de GameCube. Para ver los vídeos de PSX se necesitan las pistas BIN de modo 2 con 2.352 bytes por sector, directamente o con su CUE. Puedes poner tus mezclas de las cinemáticas en `DEMOS` antes de instalar. Al terminar, abre `MGS-Jugabilidad-PSX-12/JUGAR_MIXTO.cmd`. Puedes [recuperar una partida anterior](README.md#recuperar-partidas-de-otra-build-pal) o empezar desde el muelle. Más abajo están los requisitos y las opciones de la instalación.

Se han probado guiones de ambos discos y funciones recompiladas en Linux con memoria y dispositivos simulados. Falta jugar la campaña en Windows. Las pruebas y las limitaciones se detallan en `PRUEBAS.md`.

## Voces de la edición 11 incluidas al instalar desde cero

Se han comparado las voces de los dos CD españoles con los avisos que usa el motor PAL. El parche normal aporta **21 destinos de audio por DVD** cuando las pistas de origen coinciden con la copia analizada. En ella había 18 destinos en inglés o con reacciones originales de GameCube y tres frases del Ninja que ya estaban dobladas, pero sonaban en otra situación. Se incorporan 15 grabaciones distintas de PSX que la versión 10 no utilizaba en sus tablas de voz. Otras se aprovechan en más de un aviso.

| Escena | STREAM | Cambio |
|---|---|---|
| Guardias | 3420, 3437, 3552, 3597 | Tres avisos de localización y una pregunta al oír un ruido. Se usan «¡Ahí está!» y «¿Qué ha sido eso?». |
| Mantis y Meryl | 5099, 5100, 5428 | Dos reacciones de Snake al peligro de Meryl y el «¡Apagón!» de Mantis. |
| Campo de minas | 5101 | Meryl toma la delantera y pide a Snake que la siga. |
| Snake | 5353, 5356, 5357, 5358 | Tres reacciones breves y «Has… has vencido…» al rendirse en la tortura. |
| Johnny | 6010 | «¿Eh?» de la misma celda. La toma PSX de esa posición está muda. Se usa solo la primera interjección de la variante 5176. |
| Ninja | 5448, 5449, 5452, 5453, 5464 | Cinco grabaciones cortas del banco AD61 de PSX. |
| Ninja, tres correcciones | 5447, 5456, 5471 | Se recuperan «¡Patético! El viejo Solid Snake…», «¡Dame más fuerte!» y «¡Es inútil!». 5448 y 5471 usan la misma toma porque la frase coincide. |

Los disparadores, los refuerzos, la detección de guardias y la jugabilidad se mantienen. El códec, los labios de los retratos, la cámara del helipuerto y las DEMO conservan el tratamiento de la edición 10. Los sonidos de apoyo, el reloj y los subtítulos siguen a cargo del juego. En 5101 el audio ocupa 2,741 s frente a los 2,234 s de la pista PAL. Se ha conservado la voz a su velocidad natural. Conviene escuchar el final de «sígueme» al pasar por las minas.

## Qué queda en castellano

La tabla `Revision_11/Castellano_por_revisar.csv` recoge **44 casos** en los que se mantuvo el comportamiento del juego. Algunos corresponden a funciones exclusivas de PSX o a frases que pueden estar ya integradas en una escena. La cifra no indica cuántas frases se oirán en inglés durante una partida.

- 17 no tienen una equivalencia segura. Entre ellos están los comentarios de Mantis sobre otros juegos, cuatro palabras del Ninja y tres avisos de Meryl en las minas.
- 10 tienen subtítulo PAL, pero queda por identificar una pista independiente en la misma situación. Nueve son de la secuencia de tortura y una es la alusión a Castlevania.
- 8 son consultas o comentarios de radio cuya condición no está verificada.
- 5 son controles o avisos del hardware de PSX, 3 corresponden a escenas y 1 está mezclado con efectos.

Se conservan los mensajes de patrulla sin equivalente. El aviso 3156 contiene dos órdenes. La grabación «Vuelvan a sus puestos» dejaría fuera la segunda. En 5391 también se conserva la mezcla de GameCube para que el insulto de Mantis, el grito y la respuesta de Snake no pierdan parte del diálogo.

## Perfil opcional para DVD PAL originales

Solo si **los dos DVD están sin parches de voces**, se pueden generar hasta 28 sustituciones más. Son siete de Mantis, 17 del Ninja durante el combate y cuatro intervenciones largas de Campbell, el Ninja y el epílogo. Esas 28 ya estaban en castellano en la extracción facilitada y se conservan cuando coinciden con sus firmas. En los diálogos largos se han distribuido las pausas para ajustar las voces a la escena. El guion de PSX omite algunos detalles del epílogo de GameCube. No se han añadido frases inventadas.

Hay 31 pistas con referencia castellana, las 28 anteriores y las tres correcciones del Ninja. Falta la firma inglesa de esas pistas. El perfil opcional comprueba el identificador, la longitud PAL y el formato DSP mono a 32 kHz. Un archivo personalizado del mismo formato y tamaño puede pasar esa comprobación. En la copia conocida el modo normal ya cubre las tres correcciones y conserva las otras 28.

Al instalar, elige **Sí** para conservar el audio modificado si ya usas un DVD parcheado. Para dos discos originales, **No** permite reemplazar otras pistas compatibles y activa el perfil opcional. Se generan hasta 376 archivos por DVD en modo normal y 404 con el opcional, incluidos 15 pares estéreo. La tabla `VOCES_11.csv` distingue los dos grupos. El instalador crea el audio en tu PC con los datos de tus discos. No hace falta la actualización independiente.

## Mejoras heredadas de la edición 10

El helipuerto usa el archivo STREAM 0354 cuando Snake se acerca a la cámara de la escalera. La grabación de PSX dice «¿Una cámara de vigilancia?». Se mantiene la entonación original. Solo se han retirado márgenes de silencio y se ha nivelado el volumen de esa toma.

La revisión añade 134 identificadores de voz y corrige 2 de los 206 anteriores. En esa edición quedaron cubiertos 340 identificadores. De ellos, 15 tienen dos canales. Por eso en la edición 10 se generaban hasta 355 archivos por DVD. Hay diálogos, frases cortas y tomas alternativas. Varias tomas comparten una misma voz de PSX. Que exista un archivo no implica que se reproduzca en todas las rutas.

Además de la cámara se incluyen las huellas en la nieve, el duelo con Ocelot, el soldado del tanque, las reacciones de Meryl, el campo de minas, la tortura, la celda, Mantis, Raven, el Hind, REX, la huida y la conversación final. En 5079 se oye al soldado que ve al Ninja. En 5336 Otacon anuncia el arranque sin repetir la orden de 5338.

VOCES_10.csv detalla los cambios de esa edición. Los sufijos l y r son canales de una misma toma. En 21 casos marcados «Por situación» se usa la alternativa de PSX que corresponde a la acción, aunque cambie la frase. Por ejemplo, ante varias detecciones de huellas el guardia pregunta de quién son. El aviso por ruido de pisadas es un suceso diferente.

Quedan voces de GameCube en inglés. Entre ellas hay burlas de Liquid que también están en inglés en PSX, líneas exclusivas y avisos sin una toma castellana confirmada. Se mantiene la lógica de detección y de llamadas de patrulla. No cambia la sincronización del códec, la lógica de juego ni la gestión de las DEMO. Los subtítulos de estas voces de escenario mantienen los tiempos de GameCube. Algunas frases de PSX son más largas que su texto en pantalla.

Tras instalar, puedes abrir `COMPROBAR_CAMARA.cmd` junto a `JUGAR.cmd` para verificar la copia de las dos pistas 0354 y oír la del DVD 1. Para probar el aviso en el juego usa una partida en la que todavía no haya saltado. `RESULTADO.txt` indica si se sustituyó esa pista. `REVISION_STREAM.json` detalla cada decisión de instalación.

El instalador completo genera las voces en tu PC con los datos de tus discos. Si tu DVD ya lleva audio modificado, usa la opción recomendada de conservarlo. La elección se aplica por archivo y por DVD. Un canal incompatible impide superponer la pareja completa. En esta edición no hace falta el parche para la 9.

## Mejoras de la edición 9 que se conservan

El ajuste de labios y la corrección del registro forman parte de la instalación. Una vez terminada, abre `JUGAR.cmd` o `JUGAR_CON_REGISTRO.cmd`. Los parches independientes de la edición 8 ya están integrados.

- **Retratos del códec.** El instalador adapta 1.005 pistas de voz a la cadencia PAL. Con la respuesta de entrenamiento VR son 1.006. Respeta las esperas, los cambios de interlocutor y los silencios finales de PSX. Incluye la continuación de nueve conversaciones largas y corrige órdenes finales que podían dejar un retrato con la boca abierta en 37 pistas.
- **Primera llamada del muelle.** En la simulación a 50 Hz el último cierre pasa de 40,58 a 41,48 s. La voz se desvanece hacia 41,46 s. El archivo conserva su silencio final. La reproducción en pantalla está pendiente de comprobación.
- **Registro en Windows.** El lanzador identifica la carpeta del sistema con independencia de las mayúsculas de `SystemRoot`. También admite `WINDIR` y `ComSpec`.
- **Continuidad con la edición 8.** Se mantienen el doblaje, los subtítulos, las mezclas DEMO, la IA, las patrullas, el daño y la física de esa edición. Esta revisión no elimina las voces exclusivas de GameCube.

### Si vienes de la edición 8, 9 o 10

Puedes elegir la misma carpeta padre que usaste para la instalación anterior. La edición 12 se genera aparte. Para usar tus mezclas, copia los WAV u OGG originales a las subcarpetas correspondientes de `DEMOS` del nuevo paquete antes de instalar. Deja las copias anteriores en su sitio.

Si quieres continuar una partida, guarda con Mei Ling y cierra el juego. Tras instalar y antes de arrancar la edición 12, puedes **copiar** `Juego/user/saves/GGSPA4_A.raw` desde la instalación anterior a la misma ruta de la nueva. Conserva una copia independiente y evita sobrescribir una tarjeta con progresos. Los estados rápidos pertenecen a cada compilación. Para revisar la sincronización desde el muelle, empieza una partida nueva.

## Cambios de jugabilidad heredados de la edición 8

- **Patrullas.** Los guardias de diez zonas usan los límites de visión, los radios de oído, la pérdida de alerta y la resistencia obtenidos de los CD de PSX. En el muelle, a un guardia normal con la vida llena le hacen falta tres impactos válidos de SOCOM o FA-MAS. En el hangar bastan dos y en la armería hacen falta cuatro. El PSG1 puede abatirlos de un impacto. Se conserva la reacción inicial de GameCube.
- **Disparos y curación.** En Normal, un disparo común de patrulla quita 38 puntos de la barra PAL a Snake, o 19 con chaleco. Una ración recupera hasta 100. El golpe físico común de patrulla quita 13 puntos incluso con chaleco. Cambian la duración de la invulnerabilidad, el recorrido de los disparos y la velocidad de los proyectiles. Las armas de Snake se ajustan en las diez zonas de patrulla. Las diferencias de redondeo se detallan en `conversion/pruebas_danos/DANOS.md`.
- **Movimiento.** Con `JUGAR.cmd` se usan desplazamientos de PSX para arrancar, correr, frenar al invertir el sentido y arrastrarse en ambas direcciones. En desniveles con suelo confirmado se ajusta la caída. Se evita el agarre voluntario de barandilla al estar de pie o correr en tercera persona. Los mensajes de escena, los pozos y las caídas de cornisa mantienen su tratamiento PAL.
- **Instalación.** Los dos STAGE se vuelven a leer y se prueban las cinco dificultades. El instalador adapta el C++ recién generado antes de compilarlo. Si una función de combate, una dirección o un guion esperado no coincide con la revisión PAL, se detiene. La validación queda en `MOTOR_PAL.json`, `HISTORIA.json` y `RESULTADO.txt`.

### Cómo comprobarlo al empezar

En el muelle, corre en diagonal, cambia al sentido opuesto y pulsa equis en carrera. Snake debe frenar al invertir el sentido y agacharse al pulsar equis. Si te detectan, corta el contacto visual. En el banco de pruebas, desde alerta plena el indicador tarda 128 actualizaciones en agotarse sin contacto. A continuación, la evasión y la breve precaución suman 600 actualizaciones si nadie mantiene la búsqueda. A 50 Hz son 2,56 y 12 segundos respectivamente. Una alarma de guion o un nuevo avistamiento pueden prolongar el intervalo.

Para comparar el desplazamiento, sal del juego y vuelve a entrar con `MANDO_PAL.cmd`. Se mantienen la conversión de los guiones, el daño y las patrullas. Usa una partida guardada con Mei Ling para comparar ambos perfiles.

## Cambios de la edición 7 incluidos

- **Armería y torres.** En campaña, el PSG1 y las dos cajas del suelo esperan al aviso de Wolf. El rifle trae 5 balas. La SOCOM del camión o del hangar trae 12 y la de las celdas conserva 13. El Nikita trae 4 misiles y el Stinger trae 1, con otros 5 en una caja aparte. Dos cajas de la escalera pasan de M9 a FA-MAS. Sigue disponible la reserva del combate del Hind.
- **De la celda al epílogo.** Se conserva la decisión de la tortura hasta las dos últimas escenas de cada ruta. Si se recarga el guion en la espera entre dos escenas, se reanuda la continuación pendiente. El visor y la galería mantienen sus propios selectores.
- **Códec.** Si el motor rechaza una voz, el siguiente sonido que consiga canal ya no puede disparar por error la frase rechazada. Los gestos de 21 pistas añadidas se convierten al reloj de la boca de GameCube. Las 42 páginas mantienen los tiempos de texto de PSX.
- **Cambio de DVD.** Los cambios de mods que programes con F1 se aplican al siguiente arranque. La sesión mantiene el mismo conjunto de mods al cambiar de DVD, incluido el audio en castellano.
- **Instalación.** El verificador comprueba que las llamadas del código recompilado lleguen a las funciones de voz, DEMO, vídeo, movimiento y alerta que usa la conversión. El informe local se guarda en `MOTOR_PAL.json`.

## Partidas y estados rápidos

Guarda con Mei Ling para conservar la partida. La tarjeta virtual de esta instalación es `Juego/user/saves/GGSPA4_A.raw`. Los dos DVD usan esa misma tarjeta. El lanzador ignora las rutas de tarjeta y estados heredadas del entorno para mantener separadas las instalaciones.

Los estados rápidos dependen de la compilación, el DVD y los archivos montados. Usa los de esta instalación. El juego comprueba el disco y las sustituciones antes de restaurar la memoria. Un cambio de fecha o tamaño de los archivos puede invalidar un estado. Si ocurre, usa la partida de tarjeta. Al restaurar un estado durante una frase, esa frase puede quedar en silencio hasta la siguiente intervención.

## Cambios anteriores incluidos

- **Voz durante las llamadas.** El mezclador espera a que el juego confirme que ha reservado el canal. Si se rechaza una petición, el WAV no empieza. Un efecto de otro canal ya no interrumpe la frase y, cuando se vuelve a pedir la misma voz en otro canal, empieza por el principio.
- **Subtítulos y boca.** Se incorporan los tiempos y los datos de movimiento de otras 13 pistas. Junto con las ocho de Campbell, se comprueban 42 páginas en 21 pistas. Las tres páginas del cuarto consejo de visión nocturna usan las marcas de los CD.
- **Torre de Otacon.** Se ha comprobado que la primera respuesta y la repetición ya están en el juego. Hay dos caminos al mismo diálogo. Falta identificar qué activa el segundo en PSX.
- **Mando.** Se recupera el segundo toque de L1 o R1 si la ventana de equipo del primero tarda en cerrarse. La cruceta y la carrera armada se mantienen durante esa apertura breve. Se evitan pulsaciones involuntarias al desequipar el arma y al usar L3 en primera persona.
- **DEMO.** Se admite una mezcla ya inyectada en DVD1 cuando conserva la estructura PAL, el sector y el primer paquete en su sitio y el audio Vorbis supera las comprobaciones. Se conserva la mezcla del DVD si no hay reemplazo externo. Las actualizaciones se detienen si falta una carpeta de origen.
- **Instalación interrumpida.** La opción de reanudar puede reutilizar incluso una parte de los WAV. Cada archivo se comprueba por separado.

## Consultas de radio incluidas

- **Campbell en el muelle.** Al ir pidiendo más consejos puedes recorrer los once temas del entrenamiento. Cuando se acaban, el juego vuelve a sortearlos. Las explicaciones que solo se deben dar una vez tienen sus propias marcas.
- **Ocelot.** Si sigues pidiendo ayuda, Campbell recorre cinco consejos. A partir del sexto intento, los cinco tienen la misma probabilidad. Se retira el consejo adicional de GameCube.
- **Cámaras.** Aunque se repita la grabación, las consultas de Campbell y Nastasha se distinguen por el sensor del escenario. Se han contrastado los dos contactos de ocho cámaras.
- **Nastasha.** Reconoce que ya encontraste a Meryl y vuelve a distinguir las tres cajas del camión. Evita recomendar el Stinger contra las cámaras si no quedan misiles. La indicación de buscar a Liquid vuelve a la base subterránea.
- **Meryl y Otacon.** Se ajustan las consultas sobre el suelo eléctrico y la ruta al norte del campo de nieve. En la torre se comprueba la marca que distingue la primera respuesta de su repetición.
- **Mei Ling.** Se recuperan consejos, pausas, opciones por dificultad y sorteos al guardar. Se siguen usando los guardados de PC.
- **Miller.** Vuelve la cuarta pista sobre las gafas de visión nocturna. También se recuperan el consejo de la llave y una pausa del CD. Se corrigen las probabilidades de las respuestas de la celda y de la misión.
- **Registro de voz.** Con `JUGAR_CON_REGISTRO.cmd`, el informe avisa si GameCube corta una voz, indica cuántos milisegundos quedaban por mezclar y reconoce cuándo termina la pista. Saltarse una conversación también puede dejar un corte.

## Otros cambios incluidos

- **Campbell.** En el muelle y el helipuerto, si vuelves a pedir la ayuda inicial por la misma vía, el juego vuelve a dar el primer consejo. El segundo solo suena la primera vez. En la escalera se elimina una repetición. En el ascensor se recuperan el final de la advertencia y los tres subtítulos de PSX. Se utiliza la explicación que indica Círculo para cancelar, incluso si reasignas el mando.
- **Láser y gas.** El aviso distingue si has desactivado los sensores. Con los láseres activos, el consejo depende de los cigarrillos, de lo que ya te han dicho y del progreso. Se retiran recordatorios ajenos de doce versiones del guion de Campbell.
- **Almacén nuclear.** El aviso de Campbell solo se prepara si aún está pendiente, la corriente del suelo de B2 sigue conectada y estás fuera del camión, dentro del sensor de GameCube. Al volver tras cortar la corriente ya no debe repetirse.
- **Mantis.** Si ya oíste el consejo del mando y perdiste el combate, Campbell puede pasar a la pista de las estatuas. La explicación larga se da una sola vez. Al volver al despacho se consulta la marca de PSX que depende de las pistas y la derrota. Las estatuas rotas permanecen rotas. Hay que comprobar qué se conserva realmente al continuar una partida.
- **Guardias.** En las diez zonas adaptadas, la suma de evasión y precaución se ajusta a 12 segundos teóricos si no te localizan de nuevo y nadie prolonga la búsqueda. El radar puede mostrar precaución un instante. Es necesario que la recompilación exponga la función de evasión. El instalador lo indica en `RESULTADO.txt`.
- **Combates.** Se adapta la vida de Raven, se cambia la distancia base del tanque y se ajustan las posiciones de la segunda pelea con Wolf. La vida de Ocelot y REX usa las proporciones de PSX sobre la escala de GameCube. Se conservan las armas, las animaciones y la inteligencia de los jefes de GameCube. Los valores por dificultad se detallan en `conversion/jefes_psx/JEFES.md`.
- **Mando.** Se independiza la cruceta de la sensibilidad del stick. Se ajustan las granadas y la inclinación manual de la cámara. Consulta `CONTROLES.md` para conocer las excepciones.

## Qué vas a notar desde el muelle

- En las variantes iniciales adaptadas desaparecen la M9, sus balas y una granada aturdidora añadida por GameCube. También se quita la M9 de las recogidas adaptadas del helipuerto. Puedes encontrar equipo exclusivo de GameCube más adelante.
- Cambian los recorridos y hasta dónde ven los guardias en diez zonas. En el muelle, en Normal, los tres alcances PAL de 6.000, 9.000 y 6.000 unidades pasan a los 4.000 del guion de PSX. El cono ordinario excluye el límite de 45 grados de cada lado. A menos de 500 unidades en tres dimensiones puede haber contacto por detrás. Se mantienen los obstáculos de GameCube y sus reglas de reacción inicial.
- Se recolocan 107 puntos de recogida compatibles con el escenario PAL. El conversor lee las cantidades de PSX y ajusta los paquetes correspondientes. Por ejemplo, un paquete de munición de PSG1 ajustado da cinco balas y uno de C4 da dos cargas. Se mantienen los puntos ambiguos o alejados.
- Si activas la tarjeta manual, equípala antes de acercarte a las puertas de nivel adaptadas. Si llegaste sin ella, aléjate del marco y vuelve a entrar con ella. Un guardia puede seguir abriendo la puerta. Se mantienen las restricciones de nivel y alarma de GameCube. Esta opción afecta a 39 sensores distintos en 17 salas. La llave PAL que cambia de temperatura sigue su propia lógica.
- Hay nueve niveles de vida y capacidad de equipo. En Normal empiezas con un máximo de 25 balas de SOCOM y dos raciones. Tras Ocelot, el máximo de la SOCOM sube a 49. La subida no regala munición. La vida usa la escala gráfica de GameCube con las proporciones de PSX. En Muy fácil se usan las raciones y los alcances visuales de Fácil de PSX.

## Cómo se juega con el mando

Arranca con `JUGAR.cmd` y deja la distribución MGS2 por defecto sin reasignaciones. En los menús se mantienen los controles de confirmación de GameCube. Los iconos de pantalla pueden seguir mostrando la disposición PAL.

| Mando tipo PlayStation | Mando tipo Xbox | Perfil clásico de JUGAR.cmd |
|---|---|---|
| Cruceta | Cruceta | Correr en ocho direcciones. El stick conserva el movimiento analógico. |
| Cuadrado | X | Arma. Con SOCOM y FA-MAS, mantenlo y pulsa el botón inferior para correr armado. |
| Equis | A | Agacharse. Se intenta evitar la voltereta cuando el motor confirma que Snake corre y admite la transición de agachado. |
| Círculo | B | Golpear. |
| Triángulo | Y | Mirar en primera persona. Con SOCOM, FA-MAS, M9 y granadas se separan la vista y el uso del arma. Se mantienen las miras de PSG1, Nikita y Stinger. |
| L1 y R1 | LB y RB | Cambio rápido de objeto y arma. |
| L2 y R2 | LT y RT | Abrir los inventarios. |
| R3 | Pulsar stick derecho | Acción adicional del motor PAL. |
| Select | Vista | Códec. |

Con `MANDO_PAL.cmd` recuperas los controles, los desplazamientos, el agarre voluntario y la voltereta de GameCube. Usas la misma instalación y partida con los cambios de objetos, enemigos, accesos e historia. Los remapeos manuales tienen prioridad. El teclado mantiene sus asignaciones. Los filtros de primera persona y de carrera actúan sobre la entrada de juego con el perfil adaptado.

## Cuándo suena el códec

Para convertir una llamada hay que identificar dónde puede sonar, qué debe haber hecho el jugador y qué cambia al colgar. Una grabación idéntica por sí sola solo sirve para reconocer la voz.

- **Muelle.** Al principio, si la historia aún no ha llegado al primer aviso, el guion registra ese avance antes de llamar a Campbell en 140.85. Una vuelta al muelle con ese avance ya registrado no cumple la misma condición.
- **Helipuerto.** Se adaptan las zonas que detectan que estás ante una cámara, la puerta o el conducto. Dos avisos de orientación dejan de ofrecerse cuando ya pasaste el punto correspondiente de la historia.
- **Montacargas.** La dirección del viaje, el estado de la llave y el avance determinan si se activa el aviso. Se quitan dos repeticiones que podían registrarse fuera de la plataforma.

Se han adaptado los límites físicos de activación en 23 áreas. Se conserva el mecanismo que reproduce el códec y devuelve el control a GameCube. Cuatro asociaciones de zonas se han inferido por posición y secuencia de llamadas. Afectan a los suelos ruidosos del hangar y del edificio nuclear y al pasillo del laboratorio. Queda comprobarlas en partida. El informe de coincidencias de audio se genera por separado. Sus cifras no miden el porcentaje de historia terminado.

El instalador lee las órdenes de los dos CD y de los dos DVD. Ha identificado un destino en GameCube para las **200 referencias de radio de PSX**. Cada referencia agrupa todas las veces que se usa una frecuencia con un mismo guion. Por ejemplo, las ocho cámaras pueden usar la misma grabación y responder en momentos distintos.

De esas 200 referencias, 74 se usan para llamadas entrantes, 53 cuando marcas tú y 87 para avisos opcionales. Hay 14 que se usan de dos maneras. Encontrar el destino indica qué guion de GameCube corresponde a cada consulta. Para comprobar cuándo suena, si repite la respuesta adecuada y qué ocurre al colgar hay que recorrer las ramas en partida.

Se tratan aparte cuatro llamadas. El helipuerto distingue si tienes entrenamiento VR, la pista de Mantis está dividida en dos archivos, el epílogo recupera una pausa y el guardado usa el sistema de GameCube en PC. En esta última se dejan fuera los cuatro avisos de error del hardware de tarjetas de PSX.

## Instalar en Windows x64

1. Extrae todo el ZIP en una carpeta nueva. Si tienes mezclas de las DEMO, puedes ponerlas en `DEMOS/DVD1` y `DEMOS/DVD2`. Se aceptan WAV u OGG con nombres como `demo_000003.ogg`. Deja la carpeta vacía si quieres conservar el sonido incluido en el DVD.
2. Ejecuta `INSTALAR.cmd`. Elige primero CD 1 y CD 2 de PSX en castellano, SLES-01734 y SLES-11734. Para conservar vídeos, voces XA y subtítulos, selecciona las pistas BIN de modo 2 con 2352 bytes por sector o sus CUE. Una ISO de PSX de 2048 permite leer el guion pero pierde datos de vídeo.
3. Selecciona DVD 1 y DVD 2 de GameCube PAL, GGSPA4 revisión 0 en ISO o GCM. Se comprueba la revisión de los archivos principales. Elige **Sí** para exigir que lleves la tarjeta equipada en las puertas adaptadas o **No** para abrirlas como en GameCube. La opción de conservar pistas STREAM modificadas protege las mezclas que ya tenga tu imagen. Cuando pregunte por el entrenamiento VR, elige **No** para una partida normal. Elige **Sí** para seleccionar una tarjeta PSX de 128 KiB en formato MCR o MCD. Se lee localmente sin modificarla.
4. Escoge una carpeta de destino fuera del paquete y de las instalaciones anteriores. El instalador solo crea `MGS-Jugabilidad-PSX-12` si la carpeta está libre. Necesita conexión para descargar el código de la recompilación y las herramientas que falten. Te pide permiso antes de hacerlo. La compilación se realiza en tu PC.
5. En la carpeta instalada consulta `RESULTADO.txt` y ejecuta `JUGAR_MIXTO.cmd`. Conserva las imágenes de los DVD en sus rutas. Si quieres ver los eventos iniciales, empieza una partida nueva. También puedes continuar desde tu tarjeta anterior.

El paquete requiere CMake 3.25 o posterior y utiliza el perfil de CPU x86-64-v3 del motor. Para procesadores x64 anteriores, puedes ejecutar `set MGS_PSX_CPU=compatible` desde CMD en la carpeta del instalador antes de `INSTALAR.cmd`. Este perfil de compilación alternativo no se ha probado en Windows.

Si se interrumpe la instalación una vez iniciada la extracción de los WAV, `REANUDAR.cmd` permite seleccionar la carpeta temporal rb-… y reutilizar las pistas que superen la verificación. La carpeta temporal contiene datos extraídos de tus discos. No la publiques.

Para renovar el audio de las DEMO, cierra el juego, cambia tus archivos en la carpeta DEMOS de la instalación y ejecuta `ACTUALIZAR_DEMOS.cmd`. Conserva las subcarpetas DVD1 y DVD2. La actualización reconstruye las mezclas externas con el contenido actual de las dos carpetas. Dejarlas vacías retira las mezclas externas y conserva el sonido de los discos. Se rellena con silencio el final de una mezcla corta. Si se pasa de la duración de la escena, el instalador avisa. Los identificadores de DVD2 salen de la imagen al instalar y quedan en `Juego/user/demo_audio/DVD2/plantilla_DVD2.csv`.

## Qué cambia en la historia

| Tramo | Regla tomada del guion de PSX |
|---|---|
| Muelle y helipuerto | Escritura de progreso antes de la llamada, reentradas en las fases 10 y 12 y rutas de los conductos. Los dos avisos de orientación dejan de registrarse a partir de la fase 24. |
| Transporte en camión | Las tres cajas conectan el helipuerto, el almacén y el campo de nieve. Los tiempos se toman del actor PSX. Desde el almacén la ruta hacia la nieve exige haber llegado a la fase 198 de PSX. |
| Celdas | Elección según SOCOM, aviso de DARPA, registros del códec, espera del aviso de combate y reentrada de dos llamadas entre DEMO. |
| Armería y laboratorio | Intervalos de activación de vídeo y DEMO, reanudación del códec, escritura de progreso antes de dos llamadas del laboratorio. |
| Puerta del hangar, tanque y almacén | Las llamadas manuales de la puerta pueden adelantar la fase. Se revisan la reentrada de Meryl, los dos encuentros del tanque, el aviso nuclear y el paso por el pasillo. |
| Mantis y celda | Espera de los avisos, comprobación del equipo al entrar en el interrogatorio, reentrada tras la elección y condición de la segunda llamada. Dos pausas recuperadas de PSX se usan cuatro veces sin alterar el resto de conversaciones. |
| Torres y trayecto posterior | Uso de la cuerda, posesión de Stinger, aviso de la azotea, reanudación tras la escena del interrogatorio y tiempos de transición. |
| Alto horno y pasarela | La primera oferta de radio depende de la dirección de entrada. El contador de intentos activa el aviso al tercero en las dos salas correspondientes, sin las tres exclusiones de progreso de GC. |
| Montacargas y llave PAL | Se comprueban sentido, progreso y estado de la llave. Se retiran dos repeticiones de las llamadas fuera de la plataforma, se conservan los volúmenes y se corrigen los cambios térmicos directos. |
| Base y REX | Condiciones de los terminales, dos reentradas de radio y retorno a la secuencia. Tras la conversación manual en 141.12 se usa el procedimiento de salida de GC cuando se ha confirmado el paso anterior, en la fase 301 y sin respuesta pendiente. Se omite la película extra de GC antes de la DEMO s25_01b0 mediante su continuación nativa. |
| Desenlace | Espera de salida tras la persecución ajustada de 60 a 70 unidades de GC, elección de la ruta de Meryl u Otacon, llamadas de cada rama, recuperación de la pausa sonora del sector FEB0 y comprobación del orden de los vídeos de cierre. La última pareja de escenas enlaza las fases 292 y 293 de PSX con las fases 355 y 357 de GameCube. |

Los módulos de `conversion` abren los dos STAGE.DIR de PSX durante la instalación. Comprueban las funciones de GC, traducen condiciones en los tramos implementados y reconstruyen el STAGE de cada DVD. Hay correspondencias explícitas de salas, variables, actores y fases de esta revisión. Se usan también los datos del proyecto anterior para materializar WAV, subtítulos, pistas STREAM y mezclas de las DEMO. Las decisiones de historia se leen y cotejan con los guiones de los discos.

## Vídeos y sonido

Las DEMO son las secuencias en tiempo real de GC. Para los ocho disparadores de película se intenta extraer la secuencia correspondiente de ZMOVIE.STR en PSX. FFmpeg y FFprobe comprueban los fotogramas y las muestras XA. Los rótulos que puede leer el conversor se integran en la imagen. Se genera un MKV local por secuencia con el audio del CD. El lanzador necesita FFplay en el PATH de Windows para presentarlas a pantalla completa.

El reproductor es externo. La recompilación espera a que termine el vídeo y usa la continuación del actor PAL. La salida de FFplay con éxito se considera fin del vídeo. Si no se prepara una película, falta FFplay o el proceso falla, se permite la reproducción nativa de GC. Las dos películas insertadas dentro de una DEMO, 97ED y 22B4, requieren especial atención al retorno, al audio y a la sincronía. El instalador mantiene el resto de la escena de GC.

## Límites conocidos

- El entrenamiento recuperado de Campbell utiliza las marcas del guion PAL. Queda comprobar que persisten correctamente al guardar y volver a entrar. Falta comprobar en pantalla el movimiento de los labios y las transiciones de los subtítulos. El reloj del juego puede mantener un gesto unas décimas cerca de los segundos 20,3 y 58,7 de las pistas largas.
- En la torre se conserva la selección del motor para el segundo acceso al diálogo de Otacon. Se conserva un consejo adicional de GameCube al consultar por Wolf fuera de la sala. El informe de pruebas detalla estos casos.

- La campaña sigue parcialmente en GC. Falta validar en partida las rutas enteras, la carga de guardados, el cambio de DVD y los dos finales. La detección inicial, los refuerzos, los ataques y movimientos especiales, las explosiones, los peligros ambientales, las colisiones con el escenario y los patrones de combate de los jefes siguen dependiendo de GameCube. Los alcances y tiempos adaptados se aplican solo cuando el motor reconoce las rutas comprobadas.
- La frase del Discovery en 046DDD exige la marca VR, la respuesta rápida y cero partidas terminadas. En esta versión la selección VR se hace al instalar. Se conserva el umbral de tiempo del motor PAL. La respuesta recupera la frase, el subtítulo y los movimientos del segundo retrato. Ver `conversion/discovery/VR.md`.
- El reintento de Meryl mantiene el tiempo de GC. La primera llamada del interrogatorio conserva el momento en que el montaje de GC devuelve el control.
- La reentrada de S1207A0 se ha asociado al actor S12_06A0 por su posición entre escenas y su continuación. Hay que verificar esta equivalencia al jugar. La salida manual de los terminales está restringida a la fase 301 para que no se abra la puerta antes del retorno anterior.
- El actor de GameCube sigue decidiendo en qué momento se concede la victoria. Los límites de equipo se ajustan en los ascensos identificados. Si ya llevas más unidades que el nuevo máximo, se conserva esa reserva y se revisa el límite en el ascenso siguiente. Los lectores PAL conservan el bloqueo durante la alarma.
- La cifra de llamadas verificadas solo cubre las secuencias comprobadas. Un WAV extraído o una entrada de códec disponible no demuestra que esa conversación vaya a activarse.
- Los vídeos originales completos no estaban disponibles en el banco de pruebas. El retorno se ha probado con reproducción simulada. Hay que comprobar los subtítulos, la sincronía y el regreso al juego con los CD reales.
- No se incluyen imágenes de disco, archivos STAGE de salida, películas, WAV, mezclas privadas ni ejecutable compilado.

## Ver qué ocurrió al jugar

Si quieres leer lo sucedido, usa `JUGAR_CON_REGISTRO.cmd` en la carpeta instalada. Al cerrar el juego tendrás un `PARTIDA.txt` nuevo en `Registro`, dentro de una carpeta con la fecha y hora del PC. Se guarda localmente. La sesión puede generar un registro técnico grande. El arranque normal usa `JUGAR.cmd` y prescinde del informe.

El informe distingue las frecuencias disponibles, los avisos opcionales y las peticiones de llamada entrante. Solo da la referencia de PSX cuando el tipo de uso, la frecuencia y el código de GameCube identifican un único guion. Una llamada ofrecida puede quedar sin contestar.

El informe identifica el inicio del guion si se pueden asociar la selección de la llamada y su ejecución en la misma sesión, actor y DVD. Las voces tienen eventos separados de inicio y fin. Si se detiene una pista se indica si se canceló, si entró la siguiente, si se cambió de disco o si se cargó un estado. El tiempo pendiente se calcula a partir de las muestras que aún no se habían mezclado. El informe también anota las mezclas externas de DEMO y los intentos de sustituir películas. Una película nativa sin sustitución puede no figurar.

## Evidencias de la instalación

`RESULTADO.txt` muestra el total de pistas de códec sincronizadas y si se ha incluido la respuesta VR. La sección `labios` de `HISTORIA.json` e `INSTALACION_OK.json` conserva la huella de VOX, la cifra de pistas con varios interlocutores y varios tiempos de cierre simulados en milisegundos.

`HISTORIA.json` contiene las decisiones leídas, los selectores comunes y el resultado del conversor de vídeo. `STAGE_1.json` y `STAGE_2.json` registran los cambios y las verificaciones de integridad. `VOZ_HISTORIA.json` detalla el contraste de las voces con los sectores de PSX. `CRUCE_VOZ.json` compara las referencias de radio de las dos ediciones por frecuencia, orden y muestras. La sección `consultas` contiene los destinos identificados y sus excepciones. El campo `pendientes` de la raíz conserva las discrepancias de la prueba que usa solo frecuencia y secuencia de muestras. Estos datos se generan tras compilar las decisiones y sirven para encontrar huecos. Una coincidencia de sonido no acredita el momento de activación. Consulta `PRUEBAS.md` para conocer las pruebas realizadas antes de empaquetar.
