# Metal Gear Solid · The Twin Snakes — Rebuild PAL 13

**Doblaje castellano de PlayStation · GameCube PAL a 50 Hz · Windows 10 y 11 x64**

[**Descargar la Build 13** · ZIP de 10,9 MB](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/raw/refs/heads/main/descargas/MGS_Rebuild_PAL_13_GitHub.zip) · [Código fuente](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-v13) · [Descargas de otras ediciones](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/main/descargas)

Rebuild PAL usa tus dos CD de *Metal Gear Solid* y tus dos DVD de *The Twin Snakes* para crear una instalación de PC. Conserva los escenarios y las cinemáticas en tiempo real de GameCube. Del juego de PlayStation toma las voces en castellano, los subtítulos y las reglas de historia que determinan cuándo interviene el códec.

**Solo tienes que indicar cinco rutas.** El instalador extrae los textos, separa las voces del fondo, monta las pistas de los dos DVD y compila el motor en tu equipo.

## 1. Selecciona los cuatro discos y el destino

Extrae el ZIP completo en una ruta corta y abre **INSTALAR.cmd**. Selecciona las imágenes de tus propios discos en este orden y pulsa **Instalar**.

| Campo | Qué seleccionar | Qué aporta |
| --- | --- | --- |
| CD 1 | PSX en castellano, SLES-01734 · BIN, CUE o ISO | Las voces, textos y guiones de la primera parte, el banco de voces de escenario y 2.249 rótulos de referencia para el montaje. |
| CD 2 | PSX en castellano, SLES-11734 · BIN, CUE o ISO | Las voces, textos y guiones de la segunda parte y otros 1.022 rótulos de referencia. |
| DVD 1 | GameCube PAL GGSPA4, revisión 0 · ISO o GCM sin comprimir | Los recursos comunes del juego, el códec de destino y 98 pistas de cinemáticas con 1.851 rótulos. |
| DVD 2 | GameCube PAL GGSPA4, revisión 0 · ISO o GCM sin comprimir | Los escenarios y eventos del segundo disco y 81 pistas de cinemáticas con 1.540 rótulos. |
| Destino | Una carpeta con espacio y permisos de escritura | Dentro se crea `MGS-Jugabilidad-PSX-13`. Si ya existe, elige otro destino para conservar la instalación anterior. |

Para recuperar los vídeos y el audio XA de PSX, elige un BIN de modo 2 con sectores de 2.352 bytes o el CUE que apunta a ese BIN. Una ISO de 2.048 bytes por sector omite esos datos. Conserva las imágenes de GameCube en sus rutas para jugar.

El instalador lee las imágenes sin modificarlas. Comprueba la edición, el orden y el contenido de los discos antes de continuar. Reserva unos **40 GB libres** además de las imágenes, preferiblemente en un SSD. Necesitas Internet para descargar el motor, las herramientas que falten y tres modelos de audio que suman unos 105 MiB. Los textos y las grabaciones se procesan en tu PC.

## 2. Cómo se prepara cada cinemática

### Lectura de las voces y los subtítulos

El programa localiza cada escena por DVD y posición dentro de `DEMO.DAT`. Lee los rótulos ingleses y castellanos de GameCube con sus tiempos de entrada y salida. En los CD busca las tomas de PSX y los textos correspondientes en `DEMO.DAT` y `VOX.DAT`. El programa puede combinar tomas de distintas escenas. En tres montajes utiliza voces de ambos CD.

Las recetas guardan posiciones, cortes y operaciones de edición. Al instalar, el programa comprueba **6.662 rótulos** y vincula **35.862 marcas de palabra** con el texto leído de tus discos. Así recupera qué fragmento de castellano corresponde a cada intervención, dónde empieza y termina, y cuánto tiempo tiene disponible en pantalla.

### Separación de diálogo, ambiente y efectos

En la mayoría de las cinemáticas de GameCube, las voces, la música y los efectos comparten una pista estéreo. Durante las intervenciones, Spleeter calcula una guía de voz y acompañamiento. El separador **MRX-2** estima el diálogo y su posición entre los canales izquierdo y derecho. Con esa información reduce la voz inglesa e intenta conservar la música, el ambiente y los efectos del DVD. Fuera de las zonas de diálogo mantiene la mezcla original.

En PSX, las tomas que ya contienen voz aislada pasan directamente al montaje. Cuando la voz comparte pista con música o efectos, el programa la separa y recupera parte de la señal original si detecta que la voz pierde demasiado nivel. Los gritos, el eco y los sonidos superpuestos pueden dejar restos de voz o afectar al fondo.

### Cortes, pausas y ajuste de duración sin cambiar el tono

El programa recorta cada toma de PSX y la coloca en su posición dentro de la escena. La receta indica qué pausas mover, qué fragmentos conservar y cuáles alargar o acortar. También fija los fundidos y los ajustes de nivel. Las marcas entre idiomas sirven como referencias temporales aproximadas.

| Al abrir el instalador | Cómo encaja las voces |
| --- | --- |
| **INSTALAR.cmd** | Aplica los cortes y el *time stretch* mediante WSOLA. Solapa pequeños fragmentos de la onda para cambiar la duración sin desplazar el tono. El ritmo local del habla puede variar. |
| **INSTALAR_1X.cmd** | Mantiene la voz a su velocidad original y ajusta solo las pausas. Si la frase sigue sin caber, conserva el fondo en ese hueco. |

En ambos modos, el programa mezcla el castellano con el fondo de GameCube, controla los picos y verifica que la pista dure lo que exige la escena. Guarda una copia de escucha en WAV estéreo PCM de 16 bits a **44,1 kHz** y genera directamente la versión del juego a **32 kHz**, sin compresión intermedia con pérdida.

| Disco | Pistas | Con mezcla PSX | Con audio original | Líneas con voz PSX y ajuste | Líneas con voz PSX a 1× |
| --- | ---: | ---: | ---: | ---: | ---: |
| DVD 1 | 98 | 92 | 6 | 1.820 de 1.851 | 1.774 |
| DVD 2 | 81 | 69 | 12 | 1.527 de 1.540 | 1.499 |
| **Total** | **179** | **161** | **18** | **3.347 de 3.391** | **3.273** |

La tabla cuenta las pistas de cada DVD original. Hay 28 compartidas y 151 grabaciones de origen distintas. Con el ajuste habitual, 144 pistas tienen todas sus líneas cubiertas y 17 tienen cobertura parcial. De las 44 líneas sin voz de PSX, 40 conservan solo el fondo y cuatro mantienen el audio original.

## 3. Cómo se integran las llamadas de códec según la historia de PSX

El instalador lee los guiones de campaña de los dos CD, las conversaciones de `RADIO.DAT` y las grabaciones de `VOX.DAT`. Los compara con los eventos y los recursos de radio de ambos DVD. En los tramos adaptados, el guion de PSX determina **qué llamada corresponde, cuándo se activa y qué ocurre al terminarla**.

1. **Identifica la conversación.** Cruza la frecuencia, la escena, el orden de las intervenciones y las voces de cada participante. Distingue las llamadas entrantes, los avisos opcionales y las consultas que haces al marcar una frecuencia.
2. **Comprueba las condiciones de la partida.** Según la conversación, tiene en cuenta la zona, el avance de la historia, el equipo y los intentos anteriores. También distingue una primera llamada de una repetición.
3. **Prepara las voces y los textos.** Genera los archivos de audio de PSX y asocia cada intervención con los subtítulos, las pausas y las respuestas correspondientes. Adapta el movimiento de la boca de los retratos del códec a los tiempos del doblaje castellano.
4. **Enlaza la conversación con el juego.** Integra las órdenes de radio en los eventos de los dos DVD. Cuando el guion lo prevé, programa una devolución de llamada, permite un reintento o da paso al siguiente evento de la historia.

Por ejemplo, en el contacto con Meryl se comprueba la fase de la historia antes de iniciar la llamada de vuelta. Durante el combate con Mantis, los consejos dependen de cómo avanza el enfrentamiento y de los reintentos. Por eso una misma frecuencia puede dar respuestas distintas en dos momentos de la partida.

El catálogo de audio del códec contiene **987 entradas**, 700 del primer CD y 287 del segundo. Algunas comparten la misma grabación, por lo que el instalador genera **952 WAV distintos**. Por separado, el instalador comprueba que las **200 referencias de radio de PSX** tengan un destino en GameCube. Entre ellas hay **74 llamadas entrantes**. También revisa las frecuencias manuales en 22 salas del DVD 1 y 26 del DVD 2. Estas cifras miden la integración de los datos. Queda por comprobar en partida la activación de todas las variantes.

## 4. Voces de escenario, vídeos y jugabilidad

- **Voces durante el juego.** El programa compara las pistas de escenario de cada DVD con las voces disponibles en los CD. Incorpora las intervenciones castellanas identificadas y conserva los efectos y los avisos exclusivos de GameCube cuando carecen de equivalente.
- **Vídeos de PSX.** Si los CD conservan los datos necesarios, recupera los vídeos, prepara su audio y presenta los subtítulos en castellano.
- **Historia y jugabilidad.** En las zonas adaptadas, las reglas de PSX intervienen en el acceso a puertas, la progresión del equipo, los suministros, las patrullas y los combates. El juego conserva el motor, los escenarios y el sistema de guardado de GameCube.
- **Compilación.** El instalador prepara los recursos de ambos DVD, compila el motor PAL, comprueba los archivos generados y crea los lanzadores. Las imágenes originales permanecen intactas.

## 5. Jugar y revisar el resultado

Abre **JUGAR_MIXTO.cmd** dentro de `MGS-Jugabilidad-PSX-13` para usar los controles de PSX con voltereta, barandillas y disparo en primera persona. Con **OPCIONES_MANDO.cmd** puedes configurar las tres acciones por separado. **JUGAR.cmd** abre el perfil clásico de PSX y **MANDO_PAL.cmd** permite usar el mando de GameCube. Consulta la [guía de controles](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/CONTROLES.md#controles).

| Archivo de la instalación | Qué puedes comprobar |
| --- | --- |
| `Escuchar.html` | Escuchar las cinemáticas de ambos DVD y seguir las intervenciones y las palabras sin conexión. |
| `Revision_DEMO/Resumen.csv` | Ver qué audio se ha utilizado en cada escena. |
| `Revision_DEMO/DVD1` y `Revision_DEMO/DVD2` | Consultar las recetas locales, los cortes, los tiempos por palabra, los tramos o pausas y la separación aplicada. Los campos que terminan en `_f` cuentan muestras por canal a 44.100 Hz. |
| `DEMO_AUTOMATICAS.json` | Revisar el modo de montaje, las fuentes, los niveles, la protección de picos y las huellas de los WAV. |
| `CRUCE_VOZ.json` y `VOZ_HISTORIA.json` | Consultar las correspondencias de radio y la verificación de las voces de las llamadas de historia. |
| `RESULTADO.txt` | Leer el resumen de la instalación y las incidencias pendientes de revisión. |

**Si se interrumpe la instalación**, abre `REANUDAR.cmd` y selecciona la carpeta temporal `rb-XXXXXXXX` del intento anterior. El instalador recupera las rutas y el modo, verifica los modelos y reutiliza las máscaras y las mezclas completas compatibles. El registro está en `instalacion.log` dentro de esa carpeta. La primera separación puede tardar y la consola indica qué pista está procesando.

### Mezclas propias

Si quieres usar una mezcla personal, coloca el WAV u Ogg Vorbis estéreo en `Datos/DEMOS/DVD1` o `Datos/DEMOS/DVD2` antes de instalar. Usa el nombre de la escena, por ejemplo `demo_000003.wav`. Una mezcla personal tiene prioridad. Si una pista ya es diferente en el DVD, el instalador la conserva.

Para cambiar una pista después de instalar, cierra el juego, guarda una copia de la mezcla actual y sustituye el archivo en la carpeta `DEMOS` de la instalación. Ejecuta `ACTUALIZAR_DEMOS.cmd`. El visor y los informes reflejan el montaje inicial.

### Recuperar partidas de otra build PAL

Guarda con Mei Ling en la instalación anterior y cierra ambas versiones. Haz una copia de seguridad de las dos tarjetas de memoria. Copia `Juego/user/saves/GGSPA4_A.raw` de la versión anterior a la misma ruta dentro de la nueva instalación. **Al sustituir la tarjeta se reemplazan todas las partidas del destino.** Comprueba que puedes cargar la partida antes de retirar la instalación anterior. Los estados rápidos dependen de la compilación.

## Requisitos y componentes

WinGet intenta instalar las herramientas que falten, entre ellas Python x64, Git, CMake, Ninja, LLVM, FFmpeg y Visual Studio Build Tools con C++. Windows puede pedir permisos de administrador o un reinicio. Si falta WinGet, se intenta prepararlo mediante NuGet y PSGallery. El proceso utiliza Python 3.11 a 3.13 y un entorno de audio aislado con NumPy 2.3.5, SciPy 1.17.0 y ONNX Runtime 1.22.0 en CPU.

El instalador obtiene [Twin Snakes Recomp v1.1.3](https://github.com/gminustwo/mgs-snakes/tree/v1.1.3) y comprueba la revisión `f8279fa0a6cd63f96a14bbb3ed01b22270a5ba48`. Consulta los [créditos y licencia del motor](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/THIRD_PARTY.md) y la [procedencia y condiciones de los modelos](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/MODELOS.md). Los pesos de la conversión ONNX de Spleeter se descargan del proveedor, que no especifica una licencia separada para ellos.

## Qué contiene la distribución

El paquete incluye el código, las instrucciones de edición, las referencias por posición y las huellas de verificación. Quedan fuera las imágenes de disco, las transcripciones de los diálogos, las voces, las mezclas, las máscaras, los modelos y el juego compilado. Usa tus propios discos y conserva en privado la instalación, la carpeta temporal y los informes que se generan a partir de ellos.

SHA-256 del ZIP de la Build 13 · `fd18d871104f6799353c6478f9be653ad0537e95facce55a9c254057cb666e95`

Para verificar el paquete limpio, ejecuta `python -B empaquetar.py --check` en la raíz. Comprueba el inventario de archivos y las recetas de ambos modos sin conexión ni discos. Con `python -B empaquetar.py` también se genera el ZIP en el directorio superior. Si cambias el código, revisa los cambios y actualiza las huellas en `ARCHIVOS.json`.

## Capturas del proyecto

<img width="1913" height="1078" alt="Captura del proyecto Rebuild PAL" src="https://github.com/user-attachments/assets/b1a4313a-7f99-462c-a6fa-59732dfc2b43" />

<img width="1107" height="779" alt="Segunda captura de Rebuild PAL" src="https://github.com/user-attachments/assets/6ec871ac-fe37-4115-aa45-41207e770b1e" />

## Alcance de las pruebas y créditos

**Build 13 en pruebas.** Con imágenes parciales de ensayo se comprobaron los textos, tiempos y cortes de las 179 pistas en los dos modos. En ocho escenas de ambos DVD, los WAV coincidieron byte a byte con la mezcla de referencia de la Build 13. Quedan pendientes la instalación completa en Windows, la sincronía visual durante la campaña, el cambio de DVD y la comprobación en partida de todas las variantes del códec. Algunas voces siguen en inglés.

- **rengardev** · autor de Twin Snakes Recomp.
- **jefazo2k5** · adaptación PAL, conversión de los guiones, integración del doblaje castellano y montaje de las cinemáticas.

Proyecto independiente, sin afiliación con los titulares del juego. Los derechos sobre el juego y sus materiales pertenecen a sus respectivos propietarios.
