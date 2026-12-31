# Metal Gear Solid · The Twin Snakes — Rebuild PAL 13 UVR2 + Colas + GO

**Doblaje castellano de PlayStation · GameCube PAL a 50 Hz · Windows 10 y 11 x64**

## Recomp 1.2.0 · RC1 Build05

[**Descargar el instalador Build05 para Windows** · ZIP de 11 MB](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/raw/refs/heads/main/descargas/Rebuild_PAL_13_120_RC1_Build05.zip) · [Código y guía de la Build05](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-v13-recomp-1.2.0-rc1)

El instalador sincroniza los subtítulos de **535 pistas del códec**. Verifica 3.431 páginas y ajusta los tiempos de 3.428. Las otras tres ya coincidían. Conserva el texto, las voces y los gestos. El ajuste ya viene integrado y no hace falta aplicar el parche de subtítulos por separado.

Esta revisión también reúne el regreso a las cuevas y la captura tras el primer duelo con Wolf. Mantiene el acceso automático con una tarjeta del nivel adecuado y permite registrar una partida con mando mixto.

**Versión de prueba.** Se ha comprobado el VOX base frente a la edición anterior con el parche de subtítulos. Queda por validar la instalación completa en Windows y la sincronía en partida.

1. Extrae el ZIP en una carpeta nueva. Abre `INSTALAR.cmd`, selecciona los dos CD de PSX en castellano y los dos DVD PAL de GameCube y elige un destino nuevo.
2. Abre `MGS-Jugabilidad-PSX-13-UVR2-Colas-GO-R120/JUGAR_MIXTO.cmd`. Conserva el ejecutable que genera el instalador. Sustituirlo por el oficial puede dejar el códec sin voz.
3. Para continuar una partida anterior, haz una copia de seguridad de la tarjeta y carga un guardado normal de Mei Ling. Los estados rápidos de otras compilaciones son incompatibles.

SHA-256 de `Rebuild_PAL_13_120_RC1_Build05.zip` · `24bb814d608bb5bbcb8613614f13898b885f354e9587dbbd287f13715940ebd7`

## Versión anterior · Recomp 1.1.3

[**Descargar Rebuild PAL 13 UVR2 + Colas + GO para Windows** · ZIP de 10,9 MB](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/raw/refs/heads/main/descargas/MGS_Rebuild_PAL_13_UVR2.zip) · [Código fuente](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-v13)

> Las instrucciones que siguen corresponden a Recomp 1.1.3. Para Recomp 1.2.0 consulta la [guía de la Build05](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-v13-recomp-1.2.0-rc1#readme).

**Esta versión conserva la caída natural de la voz al final de las frases cuando hay espacio y añade 19 pistas de Game Over de PSX.** Para escuchar el nuevo montaje automático, usa los DVD originales y deja vacía la carpeta de pistas personales. Si ya tienes una instalación, elige un destino nuevo.

Rebuild PAL usa tus dos CD de *Metal Gear Solid* y tus dos DVD de *The Twin Snakes* para crear una instalación de PC. Conserva los escenarios y las cinemáticas en tiempo real de GameCube. Del juego de PlayStation toma las voces en castellano, los subtítulos y las reglas de historia que determinan cuándo interviene el códec.

**Extrae el ZIP, abre `INSTALAR.cmd`, selecciona los dos CD, los dos DVD y la carpeta de destino y pulsa Instalar.** El programa descarga el modelo **UVR MDX-Net Inst HQ 5**, extrae los textos de tus discos y genera el audio de las cinemáticas. Aplica los cortes y ajusta la duración de las voces sin cambiar el tono. Después integra el códec y compila el juego en tu equipo.

Cuando termine, abre **`MGS-Jugabilidad-PSX-13-UVR2-Colas-GO/JUGAR_MIXTO.cmd`** en la carpeta de destino. No necesitas instalar la interfaz de Ultimate Vocal Remover.

## 1. Selecciona los cuatro discos y el destino

Extrae todo el ZIP en una ruta corta antes de ejecutar el instalador. Usa las imágenes de tus propios discos en el orden que indica la ventana.

| Campo | Qué seleccionar | Qué aporta |
| --- | --- | --- |
| CD 1 | PSX en castellano, SLES-01734 · BIN, CUE o ISO | Las voces, textos y guiones de la primera parte, el banco de voces de escenario y 2.249 rótulos de referencia para el montaje. |
| CD 2 | PSX en castellano, SLES-11734 · BIN, CUE o ISO | Las voces, textos y guiones de la segunda parte y otros 1.022 rótulos de referencia. |
| DVD 1 | GameCube PAL GGSPA4, revisión 0 · ISO o GCM sin comprimir | Los recursos comunes del juego, el códec de destino y 98 pistas de cinemáticas con 1.851 rótulos. |
| DVD 2 | GameCube PAL GGSPA4, revisión 0 · ISO o GCM sin comprimir | Los escenarios y eventos del segundo disco y 81 pistas de cinemáticas con 1.540 rótulos. |
| Destino | Una carpeta con espacio y permisos de escritura | Dentro se crea `MGS-Jugabilidad-PSX-13-UVR2-Colas-GO`. Si ya existe, elige otro destino para conservar la instalación anterior. |

Para recuperar los vídeos y el audio XA de PSX, elige un BIN de modo 2 con sectores de 2.352 bytes o el CUE que apunta a ese BIN. Una ISO de 2.048 bytes por sector omite esos datos. Conserva las imágenes de GameCube en sus rutas para jugar.

El instalador lee las imágenes sin modificarlas. Comprueba la edición, el orden y el contenido de los discos antes de continuar. Reserva unos **40 GB libres** además de las imágenes, preferiblemente en un SSD. Necesitas Internet para descargar el motor, las herramientas que falten y el modelo de UVR de unos 56 MiB. Los textos y las grabaciones se procesan en tu PC.

## 2. Cómo se prepara cada cinemática

### Lectura de las voces y los subtítulos

El programa localiza cada escena por DVD y posición dentro de `DEMO.DAT`. Lee los rótulos ingleses y castellanos de GameCube con sus tiempos de entrada y salida. En los CD busca las tomas de PSX y los textos correspondientes en `DEMO.DAT` y `VOX.DAT`. El programa puede combinar tomas de distintas escenas. En tres montajes utiliza voces de ambos CD.

Las recetas guardan posiciones, cortes y operaciones de edición. Al instalar, el programa comprueba **6.662 rótulos** y vincula **35.862 marcas de palabra** con el texto leído de tus discos. Así recupera qué fragmento de castellano corresponde a cada intervención, dónde empieza y termina, y cuánto tiempo tiene disponible en pantalla.

### Separación de diálogo, ambiente y efectos

En las cinemáticas de GameCube, las voces, la música y los efectos suelen compartir una pista estéreo. Durante los diálogos, **UVR MDX-Net Inst HQ 5** estima el fondo que se utilizará en la mezcla. El programa analiza los canales izquierdo y derecho y funde el resultado con el audio del DVD en los extremos de cada grupo de intervenciones. Fuera de esas zonas conserva el original. En los informes de misión con voz aislada basta con sustituir la voz.

Para el **castellano de PSX**, el programa decodifica el audio ADPCM del disco y lo convierte a 44.100 Hz. Inst HQ 5 estima el acompañamiento. Al restarlo de la toma se obtiene la pista vocal. El programa aplica esta separación a las 100 tomas de `DEMO.DAT` y a los 19 informes de misión de `VOX.DAT` que contienen ambiente. Las otras 51 tomas de `VOX.DAT` que intervienen en cinemáticas pasan al montaje directamente. La integración de las llamadas del códec se realiza por separado.

Los gritos, las voces superpuestas y las reverberaciones pueden dejar restos de inglés o afectar al timbre y a los efectos. La primera ejecución completa puede tardar, especialmente con CPU.

### Cortes, pausas y ajuste de duración sin cambiar el tono

El programa recorta cada toma de PSX y la coloca en su posición dentro de la escena. La receta indica qué pausas mover, qué fragmentos conservar y cuáles alargar o acortar. También fija los fundidos y los ajustes de nivel. Las marcas entre idiomas sirven como referencias temporales aproximadas.

| Al abrir el instalador | Cómo encaja las voces |
| --- | --- |
| **INSTALAR.cmd** | Aplica los cortes y el *time stretch* mediante WSOLA. Solapa pequeños fragmentos de la onda para cambiar la duración sin desplazar el tono. El ritmo local del habla puede variar. |
| **INSTALAR_1X.cmd** | Mantiene la voz a su velocidad original y ajusta solo las pausas. Si la frase sigue sin caber, conserva el fondo en ese hueco. |

En ambos modos, el programa mezcla el castellano con el fondo de GameCube, controla los picos y verifica que la pista dure lo que exige la escena. Guarda el montaje en WAV estéreo PCM de 16 bits a **44,1 kHz** y genera directamente la versión del juego a **32 kHz**, sin compresión intermedia con pérdida.

| Disco | Pistas | Con mezcla PSX | Con audio original | Líneas con voz PSX y ajuste | Líneas con voz PSX a 1× |
| --- | ---: | ---: | ---: | ---: | ---: |
| DVD 1 | 98 | 92 | 6 | 1.820 de 1.851 | 1.774 |
| DVD 2 | 81 | 69 | 12 | 1.527 de 1.540 | 1.499 |
| **Total** | **179** | **161** | **18** | **3.347 de 3.391** | **3.273** |

La tabla cuenta las pistas de cada DVD original. Hay 28 compartidas y 151 grabaciones de origen distintas. Con el ajuste habitual, 144 pistas tienen todas sus líneas cubiertas y 17 tienen cobertura parcial. De las 44 líneas sin voz de PSX, 40 conservan solo el fondo y cuatro mantienen el audio original.

### Finales de frase y pausas

Al terminar cada bloque, el programa revisa el audio que sigue en la pista de voz de PSX. Comprueba el espacio de la receta, la ventana de origen, las marcas de palabra y la entrada del bloque siguiente. Si la señal decae y hay margen, conserva entre 40 y 240 ms de la toma original a velocidad natural. Desplaza el fundido de salida a esa cola y lo aplica por igual a los dos canales. Los comienzos y la duración de la escena siguen en sus posiciones. No se aplica reverberación artificial.

Si empieza otra palabra, la señal sube, la toma está recortada a mano o el margen resulta insuficiente, puede mantenerse la salida original de 7 ms. La detección es una estimación acústica. Un ruido residual de UVR puede parecer una cola y una reverberación superpuesta a otra palabra puede quedar fuera.

En 1×, al quitar un fragmento interior de una pausa, el programa cruza los dos lados de la toma durante 618 muestras, unos 14 ms, si el interior de la pausa y el nivel lo permiten. Mantiene el número de muestras eliminado por la receta.

En `Revision_DEMO/Colas.csv` figuran los finales evaluados, su duración y la decisión. Cada `Separacion.json` de la escena también guarda los empalmes de 1× y los tiempos exactos en muestras por canal a 44.100 Hz. La versión de la mezcla hace que las salidas anteriores se vuelvan a calcular, aunque se aproveche una separación compatible del mismo modelo.

En ambos modos, el programa mezcla el castellano con el fondo de GameCube, controla los picos y verifica que la pista dure lo que exige la escena. Guarda el montaje en WAV estéreo PCM de 16 bits a **44,1 kHz** y genera directamente la versión del juego a **32 kHz**, sin compresión intermedia con pérdida.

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

### Game Over en castellano

El instalador lee las 19 tomas estéreo de los dos VOX.DAT españoles y comprueba que las copias de ambos CD coincidan. Cada encuentro sigue activando el número de pista que elige GameCube. El conversor comprueba por separado la pareja de canales de cada DVD. Si falta un canal o una huella difiere del original identificado, conserva ambos canales del disco. La pista instrumental `0200` permanece intacta.

| Pista PAL | VOX del CD 1 | VOX del CD 2 | Contenido |
| --- | --- | --- | --- |
| 0201–0212 | 01062–01073 | 00694–00705 | Llamadas a Snake |
| 0213 | 01084 | 00720 | Diálogo con Ocelot |
| 0214 | 01085 | 00721 | Insulto y risa |
| 0215 | 01086 | 00722 | Llamada con mención de Meryl |
| 0216–0218 | 01087–01089 | 00723–00725 | Tres risas |
| 0364 | 01082 | 00718 | Reacción de sorpresa |

El montaje conserva el barrido metálico inicial del DVD, con margen de nivel, y lo apaga antes del primer ataque musical de GameCube. La música, las voces y los avisos que siguen proceden juntos de la grabación de PSX. Se conserva toda la señal de cada toma a 32 kHz. La entrada se ajusta al hueco disponible y el final se completa con silencio. La 0214 tiene una entrada más corta para conservar la réplica española completa. Las salidas usan DSP ADPCM estéreo en dos archivos de la misma longitud que sus originales.

Las parejas se generan en `Juego/user/mods/GameOver_PSX_ES`. Para recuperar solo los Game Over del DVD, desactiva ese mod y reinicia. Una copia instalada por separado del mismo mod resulta innecesaria en esta edición. El registro `GAME_OVER.json` distingue las pistas instaladas y las conservadas. Los datos se han verificado con las extracciones de audio. La activación en partida queda pendiente de prueba en Windows.

## 5. Jugar y revisar el resultado

Abre **JUGAR_MIXTO.cmd** dentro de `MGS-Jugabilidad-PSX-13-UVR2-Colas-GO` para usar los controles de PSX con voltereta, barandillas y disparo en primera persona. Con **OPCIONES_MANDO.cmd** puedes configurar las tres acciones por separado. **JUGAR.cmd** abre el perfil clásico de PSX y **MANDO_PAL.cmd** permite usar el mando de GameCube. Consulta la [guía de controles](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/CONTROLES.md#controles).

| Archivo de la instalación | Qué puedes comprobar |
| --- | --- |
| `Revision_DEMO/Resumen.csv` | Ver qué audio se ha utilizado en cada escena. |
| `Revision_DEMO/DVD1` y `Revision_DEMO/DVD2` | Consultar las recetas locales, los cortes, los tiempos por palabra, los tramos o pausas y la separación aplicada. Los campos que terminan en `_f` cuentan muestras por canal a 44.100 Hz. |
| `Revision_DEMO/Separacion.csv` | Ver qué modelo y dispositivo han procesado el fondo y cada voz, junto con la reducción de picos. |
| `DEMO_AUTOMATICAS.json` | Revisar el modo de montaje, las fuentes, los niveles, la protección de picos y las huellas de los WAV. |
| `CRUCE_VOZ.json` y `VOZ_HISTORIA.json` | Consultar las correspondencias de radio y la verificación de las voces de las llamadas de historia. |
| `GAME_OVER.json` | Revisar las dos huellas, la posición de la voz y la decisión por DVD y pareja. |
| `RESULTADO.txt` | Leer el resumen de la instalación y las incidencias pendientes de revisión. |

**Si se interrumpe la instalación**, abre `REANUDAR.cmd` y selecciona la carpeta temporal `rb-XXXXXXXX` del intento anterior. El instalador recupera las rutas y el modo, verifica el modelo y reutiliza los tramos de UVR verificados y las mezclas completas compatibles. El registro está en `instalacion.log` dentro de esa carpeta. La primera separación puede tardar y la consola indica qué pista está procesando.

### Mezclas propias

Si quieres usar una mezcla personal, coloca el WAV u Ogg Vorbis estéreo en `Datos/DEMOS/DVD1` o `Datos/DEMOS/DVD2` antes de instalar. Usa el nombre de la escena, por ejemplo `demo_000003.wav`. Una mezcla personal tiene prioridad. Si una pista ya es diferente en el DVD, el instalador la conserva.

Para cambiar una pista después de instalar, cierra el juego, guarda una copia de la mezcla actual y sustituye el archivo en la carpeta `DEMOS` de la instalación. Ejecuta `ACTUALIZAR_DEMOS.cmd`. Los informes reflejan el montaje inicial.

### Recuperar partidas de otra build PAL

Guarda con Mei Ling en la instalación anterior y cierra ambas versiones. Haz una copia de seguridad de las dos tarjetas de memoria. Copia `Juego/user/saves/GGSPA4_A.raw` de la versión anterior a la misma ruta dentro de la nueva instalación. **Al sustituir la tarjeta se reemplazan todas las partidas del destino.** Comprueba que puedes cargar la partida antes de retirar la instalación anterior. Los estados rápidos dependen de la compilación.

## Requisitos y componentes

WinGet intenta instalar las herramientas que falten, entre ellas Python x64, Git, CMake, Ninja, LLVM, FFmpeg y Visual Studio Build Tools con C++. Windows puede pedir permisos de administrador o un reinicio. Si falta WinGet, se intenta prepararlo mediante NuGet y PSGallery. El proceso utiliza Python 3.11 a 3.13 y un entorno de audio aislado con NumPy 2.3.5, SciPy 1.17.0 y ONNX Runtime 1.22.0. El separador intenta usar DirectML y recurre a la CPU si falla. Puedes forzar el uso de CPU con `set MGS_UVR_CPU=1` antes de abrir el instalador desde la misma ventana de CMD.

El instalador obtiene [Twin Snakes Recomp v1.1.3](https://github.com/gminustwo/mgs-snakes/tree/v1.1.3) y comprueba la revisión `f8279fa0a6cd63f96a14bbb3ed01b22270a5ba48`. Consulta los [créditos y licencia del motor](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/THIRD_PARTY.md) y la [procedencia y condiciones del modelo](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-v13/Datos/MODELOS.md).

## Qué contiene la distribución

El paquete incluye el código, las instrucciones de edición, las referencias por posición y las huellas de verificación. Quedan fuera las imágenes de disco, las transcripciones de los diálogos, las voces, las mezclas, el modelo de separación y el juego compilado. Usa tus propios discos y conserva en privado la instalación, la carpeta temporal y los informes que se generan a partir de ellos.

SHA-256 de `MGS_Rebuild_PAL_13_UVR2.zip` · `e7264798eb020b26449bea9f0b1037e8f856286f5ca918f142ab7d3c1383937b`

Para verificar el paquete limpio, ejecuta `python -B empaquetar.py --check` en la raíz. Comprueba el inventario de archivos y las recetas de ambos modos sin conexión ni discos. Con `python -B empaquetar.py` también se genera el ZIP en el directorio superior. Si cambias el código, revisa los cambios y actualiza las huellas en `ARCHIVOS.json`.

## Capturas del proyecto

<img width="1913" height="1078" alt="Captura del proyecto Rebuild PAL" src="https://github.com/user-attachments/assets/b1a4313a-7f99-462c-a6fa-59732dfc2b43" />

<img width="1107" height="779" alt="Segunda captura de Rebuild PAL" src="https://github.com/user-attachments/assets/6ec871ac-fe37-4115-aa45-41207e770b1e" />

## Alcance de las pruebas y créditos

Se han verificado la decodificación de las 170 tomas de PSX y los cortes de las 179 pistas en ambos modos. En CPU se han procesado cuatro escenas completas, entre ellas la introducción y el informe «Misión», con material de ambos DVD. Quedan pendientes la instalación completa en Windows, la ejecución con DirectML, la revisión de oído del resto de escenas y la comprobación en partida de la sincronía, el cambio de DVD y las variantes del códec.

- **rengardev** · autor de Twin Snakes Recomp.
- **jefazo2k5** · adaptación PAL, conversión de los guiones, integración del doblaje castellano y montaje de las cinemáticas.
- [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) y los autores de los modelos MDX-Net.

Proyecto independiente, sin afiliación con los titulares del juego. Los derechos sobre el juego y sus materiales pertenecen a sus respectivos propietarios.
