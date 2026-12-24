# Metal Gear Solid · The Twin Snakes — Rebuild PAL

**Doblaje castellano de PSX en PC · PAL 50 Hz · Windows 10/11 x64**

[Descargar el instalador ZIP](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/archive/refs/heads/rebuild-pal.zip) · [Plantilla de cinemáticas](DEMOS/plantilla.csv) · [Guía técnica](GUIA.md)

Este proyecto de **jefazo2k5** es un fork de [Twin Snakes Recomp](https://github.com/gminustwo/mgs-snakes), creado por **rengardev**. Gracias a su trabajo de recompilación estática podemos ejecutar el juego de GameCube en PC. La adaptación se aplica localmente sobre la versión 1.1.3 y configura la edición europea PAL a 50 Hz.

El instalador recupera las voces y conversaciones del CÓDEC de tus discos españoles de PlayStation. También aprovecha las voces de PSX para sustituir hasta 206 pistas de diálogo (STREAM) por DVD, incluidas intervenciones de los guardias. Conserva los demás sonidos de GameCube. Algunas equivalencias son aproximadas y pueden quedar voces en inglés.

## Necesitas tus cuatro discos originales

Crea las imágenes de tus propios originales obtenidos legalmente. El instalador las abre en modo lectura. Este repositorio no incluye el juego, voces, música ni mezclas de cinemáticas.

| Orden | Original requerido | Imagen admitida |
| --- | --- | --- |
| 1 | Metal Gear Solid · PSX PAL castellano · CD 1 · SLES-01734 | ISO o BIN de datos con CUE opcional |
| 2 | Metal Gear Solid · PSX PAL castellano · CD 2 · SLES-11734 | ISO o BIN de datos con CUE opcional |
| 3 | The Twin Snakes · GameCube PAL · DVD 1 · GGSPA4 rev. 0 | ISO o GCM sin comprimir |
| 4 | The Twin Snakes · GameCube PAL · DVD 2 · GGSPA4 rev. 0 | ISO o GCM sin comprimir |

## Instalación

1. Extrae el ZIP en una ruta corta. Abre **INSTALAR.cmd** y selecciona las imágenes en el orden de la tabla.
2. Elige una carpeta fuera del código. Deja varios GB libres. Se necesita Internet para descargar el motor y las herramientas que falten. Windows puede solicitar permisos.
3. Sigue las cinco fases en pantalla. El porcentaje de compilación mide las tareas completadas de la tanda en curso. Puede reiniciarse al reintentar una tanda.
4. Tras la verificación, abre **Rebuild-PAL/JUGAR.cmd**. Conserva las dos imágenes de GameCube en su ubicación.

La instalación se genera en tu PC. Si falla, consulta el registro local indicado en pantalla. Evita compartir registros que contengan rutas personales. Las pistas que difieren de la referencia se conservan automáticamente. Consulta la [guía técnica](GUIA.md) para ajustar esta opción o reanudar la instalación.

## Parche de música opcional

Puedes usar un parche de música compatible con la edición PAL. Aplícalo siguiendo las instrucciones de su autor y guarda las imágenes originales. Si modifica archivos que verifica el instalador, la instalación puede detenerse. En ese caso usa las imágenes limpias. El parche se obtiene por separado. La compatibilidad depende de su versión.

## Pon tu propio audio a las cinemáticas

Puedes asignar una mezcla completa a cada DEMO compatible. Esta versión cubre las **91 entradas de referencia del DVD 1**. Las escenas sin mezcla conservan su audio. La separación de pistas y el ajuste de la sincronía labial son manuales.

1. Busca el identificador y la duración en la [plantilla](DEMOS/plantilla.csv). Usa la escena de GameCube como referencia visual.
2. En tu editor separa los diálogos de la música, el ambiente y los efectos. Silencia la voz que vas a reemplazar y conserva el resto de la escena.
3. Coloca cada frase en castellano sobre los movimientos de boca. Ajusta el inicio, las pausas y el final de cada intervención. Comprueba los planos cortos y los cambios de cámara antes de mezclar.
4. Exporta una sola mezcla estéreo por escena, en WAV u Ogg Vorbis. Para la primera usa `demo_000003.wav` o `demo_000003.ogg`. Si ya tienes la mezcla final, puedes usarla directamente.
5. Con el juego cerrado, guárdala en **Rebuild-PAL/DEMOS** y ejecuta **ACTUALIZAR_DEMOS.cmd** desde la instalación. Para recuperar el sonido anterior, retira la mezcla y ejecuta el mismo comando.

El importador convierte a 32 kHz estéreo y añade silencio al final si falta tiempo. Si sobra, ajusta la duración en el editor. Usa materiales que tengas derecho a utilizar y mantén tus mezclas fuera del repositorio.

## Estado y créditos

RC3 experimental. Falta validar esta revisión completa en Windows y comprobar el cambio de DVD. [Pruebas realizadas](PRUEBAS.md).

- **rengardev** · autor de [Twin Snakes Recomp](https://github.com/gminustwo/mgs-snakes/tree/v1.1.3). [Licencia MIT del motor](THIRD_PARTY.md).
- **jefazo2k5** · adaptación PAL, integración del doblaje castellano y flujo de cinemáticas personalizadas.
- Proyecto no oficial, sin afiliación con los titulares del juego. Los derechos sobre el juego y sus materiales pertenecen a sus respectivos propietarios.
