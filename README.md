# Metal Gear Solid · The Twin Snakes — Rebuild PAL 12.1

**Doblaje castellano de PSX · GameCube PAL a 50 Hz · Windows 10 y 11 x64**

La **12.1** corrige los subtítulos de los vídeos originales de PlayStation. El conversor interpreta `[807C]` como un salto de línea y deja los códigos desconocidos en el registro, fuera de la imagen.

| Tu caso | Descarga | Qué abrir |
| --- | --- | --- |
| Ya juegas en la V12 y ves códigos en pantalla | [Reparador de subtítulos (ZIP)](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/raw/refs/heads/main/descargas/MGS_Reparar_Subtitulos_PSX_12_1.zip) | `REPARAR_SUBTITULOS.cmd` |
| Vas a instalar el juego desde cero | [Instalador completo 12.1 (ZIP)](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/raw/refs/heads/main/descargas/MGS_Jugabilidad_PSX_PAL_12_1.zip) | `INSTALAR.cmd` |

**Solo necesitas una descarga.** El instalador completo ya incluye la corrección. La carpeta de instalación y la numeración interna del motor siguen siendo las de la V12.

[Guía del reparador](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/SUBTITULOS.md) · [Código](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-v12) · [Guía técnica](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/GUIA.md) · [Controles](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/MANDO_MIXTO.md) · [Recuperar partidas](#recuperar-partidas-de-otra-build-pal)

## Corregir una instalación existente

1. Cierra el juego, extrae el reparador en una carpeta aparte y ejecuta `REPARAR_SUBTITULOS.cmd`.
2. Elige el `JUGAR.cmd` de la carpeta donde juegas, junto a `INSTALACION_OK.json`, aunque uses el mando mixto.
3. Selecciona el BIN o CUE del CD español de PSX que solicite. Si omites un disco, puedes volver a ejecutar el reparador más tarde.
4. Espera la confirmación y vuelve a jugar con tu lanzador habitual. Puedes continuar la partida que tenías.

Los subtítulos ya están grabados en la imagen. El reparador vuelve a generar solo los MKV que el conversor anterior marcó con códigos pendientes. Verifica la duración, el número de fotogramas y el audio antes de sustituirlos. Deja los originales en `Copia_subtitulos_...` y conserva las partidas. No necesitas los DVD de GameCube ni recompilar el motor.

## Qué incluye Rebuild PAL

Rebuild PAL compila *The Twin Snakes* para PC a partir de tus cuatro discos. Mantiene los escenarios, el motor y las cinemáticas en tiempo real de GameCube e incorpora el doblaje castellano, los subtítulos y reglas de *Metal Gear Solid* de PlayStation. El instalador lee las imágenes originales y genera una instalación independiente de Windows.

**¿Ya tienes una partida?** Puedes [recuperar la tarjeta de memoria de otra build PAL](#recuperar-partidas-de-otra-build-pal). Si ya juegas en la edición 9, 10 u 11 y solo quieres los controles nuevos, usa `ACTUALIZAR_MANDO.cmd`.

- **Mando mixto.** Conserva los controles de PSX y elige por separado la voltereta al correr, el salto o agarre en barandillas y el disparo en primera persona con SOCOM, M9 o FA-MAS.
- **Códec y voces de escenario.** Los dos retratos ajustan la boca a las voces castellanas. Se amplían las frases del helipuerto, las huellas en la nieve, el Ninja, Mantis y los guardias. Se mantienen los avisos exclusivos de GameCube que carecen de una toma equivalente y las llamadas a refuerzos.
- **Historia y jugabilidad.** Se adaptan condiciones de llamadas, objetos, puertas, patrullas, daño y progresión de equipo en los tramos compatibles. Por ejemplo, puedes exigir que Snake lleve equipada la tarjeta de nivel al abrir una puerta.
- **Vídeos y cinemáticas.** Se recuperan vídeos de PSX cuando las imágenes de los CD conservan esos datos. Puedes añadir tus propias mezclas de las cinemáticas de **ambos DVD** y actualizarlas sin recompilar.

## Recuperar partidas de otra build PAL

**Puedes volver a usar tu memory card de GameCube PAL.** Los dos DVD y los perfiles de mando de esta instalación comparten `Juego\user\saves\GGSPA4_A.raw`.

1. Guarda la partida con Mei Ling en la versión anterior y cierra el juego. Termina la instalación de la 12.1 y deja ambas versiones cerradas.
2. En la instalación anterior, busca `Juego\user\saves\GGSPA4_A.raw`. Si la estructura de carpetas es distinta, busca `GGSPA4_A.raw` por nombre.
3. Haz una copia de seguridad de la tarjeta antigua y de la nueva si ya existe. **Copiar la tarjeta sustituye todas las partidas del destino. Las dos tarjetas no se fusionan.**
4. Copia el archivo antiguo, sin cambiarle el nombre, a `MGS-Jugabilidad-PSX-12\Juego\user\saves\`.
5. Abre `JUGAR.cmd` o `JUGAR_MIXTO.cmd`, elige cargar partida y comprueba el guardado antes de retirar la instalación anterior.

Usa una partida guardada con Mei Ling. Los **estados rápidos** dependen de la compilación. La opción de tarjeta PSX `.mcr` o `.mcd` del instalador solo consulta el entrenamiento VR para una llamada del helipuerto. Para ver todos los cambios desde el muelle, empieza una partida nueva en otra ranura.

## Cómo instalar

### Si solo quieres añadir el mando mixto a la edición 9, 10 u 11

Guarda con Mei Ling, cierra el juego y extrae el ZIP del instalador completo aparte. Ejecuta `ACTUALIZAR_MANDO.cmd` y selecciona el `JUGAR.cmd` de la instalación que utilizas. El asistente compila un motor alternativo con el DVD 1 y los datos existentes. **Tu tarjeta se conserva en su sitio.** Se mantienen las voces y las cinemáticas de esa instalación. Para incorporar todos los cambios de la 12.1, usa la instalación completa.

### Instalación completa con los cuatro discos

Usa imágenes de tus propios originales. El repositorio no incluye el juego, voces, música, partidas ni mezclas privadas de cinemáticas.

| Orden | Disco | Formato |
| --- | --- | --- |
| 1 | Metal Gear Solid · PSX castellano · CD 1 · SLES-01734 | BIN/CUE o ISO |
| 2 | Metal Gear Solid · PSX castellano · CD 2 · SLES-11734 | BIN/CUE o ISO |
| 3 | The Twin Snakes · GameCube PAL · DVD 1 · GGSPA4 rev. 0 | ISO o GCM sin comprimir |
| 4 | The Twin Snakes · GameCube PAL · DVD 2 · GGSPA4 rev. 0 | ISO o GCM sin comprimir |

Para conservar los vídeos y el audio XA de PSX, selecciona el BIN de modo 2 con sectores de 2352 bytes o su CUE. Una ISO de 2048 bytes por sector pierde esos datos.

> **Recomendación de jefazo2k5.** Puedes aplicar primero el parche independiente **V2** a una copia del DVD 1 PAL y usarla al instalar. Es opcional. También puedes usar los dos DVD originales. Guarda siempre las imágenes limpias.

1. Extrae el ZIP del instalador completo en una carpeta corta, por ejemplo `E:\MGS_instalador`.
2. Abre `INSTALAR.cmd` y selecciona los cuatro discos en el orden de la tabla. Elige cómo quieres abrir las puertas y si quieres comprobar el entrenamiento VR.
3. Si llevas voces modificadas, elige **Sí** para conservarlas. Con ambos DVD originales, **No** permite intentar hasta 28 sustituciones adicionales por DVD.
4. Escoge un destino aparte, por ejemplo `E:\MGS`. Evita la Ñ y las tildes en la ruta de compilación. El asistente necesita Internet y varios GB libres para descargar el motor y las herramientas que falten.
5. Al terminar, entra en `MGS-Jugabilidad-PSX-12` y consulta `RESULTADO.txt`. Conserva las imágenes de GameCube en sus rutas.

Si la compilación se interrumpe con **RC2135** y aparecen caracteres extraños en la ruta, mueve la carpeta temporal completa `rb-XXXXXXXX` a una ruta corta como `E:\MGS`. Ejecuta `REANUDAR.cmd`, selecciona esa carpeta y vuelve a indicar los cuatro discos. El asistente aprovecha los WAV que superan la verificación.

## Elegir controles

| Archivo de la instalación | Función |
| --- | --- |
| `JUGAR_MIXTO.cmd` | Perfil PSX con las tres acciones de GameCube activadas de inicio. |
| `OPCIONES_MANDO.cmd` | Activa o desactiva cada acción y guarda tus preferencias. |
| `JUGAR.cmd` | Perfil clásico de PSX. |
| `MANDO_PAL.cmd` | Control y movimiento de GameCube. |
| `JUGAR_CON_REGISTRO.cmd` | Perfil clásico con registro de diagnóstico. |

Con el mando mixto y la distribución MGS2 predeterminada, corre y pulsa ✕ en PlayStation o A en Xbox para rodar. Pulsa el stick derecho junto a una barandilla compatible para saltarla o agarrarte. Con la SOCOM, mantén △ y □ en PlayStation o Y y X en Xbox, apunta y suelta el botón de disparo. [Ver todos los controles](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/CONTROLES.md).

## Personalizar las cinemáticas

1. Consulta la [plantilla del DVD 1](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/DEMOS/DVD1/plantilla.csv). Para el DVD 2, el instalador genera `Juego\user\demo_audio\DVD2\plantilla_DVD2.csv` a partir de tu imagen.
2. Prepara una mezcla completa con las voces, la música y los efectos sincronizados con la escena. Exporta una sola versión estéreo en WAV u Ogg Vorbis por identificador.
3. Coloca cada archivo en la carpeta del disco al que pertenece, por ejemplo `DEMOS\DVD1\demo_000003.wav` o `DEMOS\DVD2\demo_00A881.ogg`. Un mismo identificador puede corresponder a escenas distintas en cada DVD.
4. Con el juego cerrado, ejecuta `ACTUALIZAR_DEMOS.cmd` junto a `JUGAR.cmd`. Para recuperar el audio del disco, retira la mezcla y repite el paso. Conserva las dos carpetas aunque estén vacías.

El importador completa con silencio las mezclas cortas. Si una mezcla supera la duración de la escena, ajústala en el editor. Los parches de música se obtienen por separado y su compatibilidad depende de los archivos que modifiquen.

## Capturas del proyecto

<img width="1913" height="1078" alt="Captura del proyecto Rebuild PAL" src="https://github.com/user-attachments/assets/b1a4313a-7f99-462c-a6fa-59732dfc2b43" />

<img width="1107" height="779" alt="Segunda captura de Rebuild PAL" src="https://github.com/user-attachments/assets/6ec871ac-fe37-4115-aa45-41207e770b1e" />

## Estado y créditos

**12.1 en pruebas.** El reparador se ha probado con vídeos simulados. Falta comprobarlo con los discos completos en Windows. También queda por validar la campaña completa en Windows, la carga de partidas de distintas builds, el cambio de DVD y los dos finales. Algunas voces siguen en inglés y parte de la lógica y los combates siguen las reglas de GameCube. [Cambios detallados](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/LEEME.md) · [Pruebas realizadas](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/PRUEBAS.md) · [V12 anterior a la corrección](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/archive/3de282a7ef41820f5658d691f6f00f5a46969d4f.zip).

- **rengardev** · autor de [Twin Snakes Recomp v1.1.3](https://github.com/gminustwo/mgs-snakes/tree/v1.1.3). [Licencia MIT del motor](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v12/THIRD_PARTY.md).
- **jefazo2k5** · adaptación PAL, conversión de guiones, integración del doblaje castellano y cinemáticas personalizadas.
- Proyecto no oficial, sin afiliación con los titulares del juego. Los derechos sobre el juego y sus materiales pertenecen a sus respectivos propietarios.
