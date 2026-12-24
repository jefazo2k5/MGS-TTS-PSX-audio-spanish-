# Guía técnica de Rebuild PAL

Esta es la **primera versión pública de Rebuild PAL**. Puedes empezar directamente con los cuatro discos originales. El parche V2 para el DVD 1 es independiente y opcional.

## Cómo instalar

1. Descomprime en una ruta corta, por ejemplo `C:\RB-inst`. No lo ejecutes dentro del ZIP. Mantén el código separado del destino y de tus copias del juego.
2. Abre `INSTALAR.cmd`. Selecciona por orden los dos CD españoles (ISO 2048 o BIN de datos 2352 con CUE opcional) y los dos DVD PAL (ISO o GCM sin comprimir). No se admiten RVZ, CHD ni archivos comprimidos.
3. Elige una carpeta con espacio para descargar herramientas y compilar. El programa creará dentro una carpeta nueva llamada `Rebuild-PAL`. Evita rutas largas, corchetes, carpetas de sistema y directorios sincronizados. La compilación necesita varios GB, con espacio adicional para temporales y tus audios.
4. Revisa las condiciones de las herramientas antes de aceptar. Con conexión a Internet, PowerShell 5.1 y WinGet disponibles, se solicita la instalación de lo que falte. Puede aparecer UAC. Si Windows pide reiniciar, reinicia y vuelve a abrir el instalador. Una versión antigua o incompleta ya presente puede necesitar reparación.
5. Tras la comprobación final, abre `Rebuild-PAL\JUGAR.cmd`. Conserva las dos imágenes GameCube en sus rutas. Las de PSX se usan durante la instalación. No compartas la carpeta resultante.
6. Si hay un error, consulta `rb-XXXXXXXX\instalacion.log` en la carpeta elegida. No publiques registros sin revisar rutas y datos personales. Tras comprobar el juego puedes borrar esa carpeta temporal. Los reintentos crean una carpeta nueva.

## Rendimiento y progreso

La consola muestra cinco fases. El porcentaje de compilación indica cuántas tareas de la tanda en curso se han completado. El 100 % final aparece tras la verificación.

El registro instalacion.log incluye líneas TIEMPO por fase. Compila con hasta 12 tareas según CPU y memoria disponible, procesa audio con hasta 6 y agrupa los silencios VOX en lotes. La variable de entorno RB_JOBS permite fijar de 1 a 12 tareas. Usa 1 para minimizar el paralelismo. La detección automática reserva aproximadamente 3 GiB para el sistema y calcula 2 GiB por tarea, con un mínimo de una tarea. Es una estimación.

Durante la compilación se da prioridad en el PATH del proceso a la carpeta de zlib local. Si falla el arranque, la recuperación comprueba el generador y deja la generación de código a Ninja. La auditoría comprueba los 96 archivos C++ y los nueve enganches PAL.

## ISO con STREAM modificados

Por defecto se conserva cada STREAM que difiera de la referencia. La comparación del archivo completo detecta también diferencias de cabecera y no identifica el idioma. Para sustituir también los archivos diferentes compatibles, abre CMD en la carpeta del instalador, ejecuta `set RB_REPLACE_AUDIO=1` y luego `INSTALAR.cmd` en la misma ventana.

Consulta REVISION_STREAM.json en la carpeta temporal tras la verificación y en Rebuild-PAL tras instalar. INSTALL aplica una voz a una referencia coincidente. KEEP_MOD conserva la pista distinta del DVD. REPLACE aplica la voz aunque el DSP difiera. KEEP_INVALID deja el archivo de la ISO sin cubrir en ambos modos y avisa de un formato no reconocido o posible daño. Puede seguir sonando mal. Si falta una ruta requerida, se detiene la instalación. Siguen vigentes las comprobaciones del motor y de los demás datos PAL.

## Recuperar WAV de un intento fallido

Abre REANUDAR.cmd y elige la carpeta rb-XXXXXXXX del intento interrumpido que contiene local/Juego/user/psx_audio. Vuelve a elegir los cuatro discos. Se crea una instalación nueva junto a esa carpeta. Solo se reutilizan WAV con tamaño y SHA-256 correctos. Las mezclas privadas OGG y WAV de local/DEMOS se importan de nuevo. Evita duplicarlas en el paquete. El motor se descarga de nuevo y se regeneran VOX, STAGE y los demás recursos. Si no tienes esa carpeta usa INSTALAR.cmd.

## Cinemáticas personalizadas

No hace falta aportar ningún audio. Las escenas sin sustitución conservan el sonido del juego. En la instalación terminada coloca tus propias mezclas en `Rebuild-PAL\DEMOS`. Cierra el juego y ejecuta `ACTUALIZAR_DEMOS.cmd` dentro de esa misma instalación. No hace falta recompilar. También se admite colocar archivos en DEMOS antes de instalar, siempre en una copia privada separada del repositorio.

Consulta `DEMOS/plantilla.csv` para los 91 nombres y duraciones de referencia del DVD1. Usa Ogg Vorbis o WAV. El nombre tiene la forma `demo_000003.ogg`. Solo se permite una mezcla por identificador. Se buscan también subcarpetas. Cada archivo sustituye la pista completa de la escena, así que incluye los efectos y la música que quieras conservar y tengas derecho a usar.

La importación convierte localmente a PCM de 16 bits, estéreo y 32 kHz. Completa con silencio al final. Rechaza los audios que sobrepasen el límite en más de una muestra, las firmas ambiguas y los nombres desconocidos. Si falla la conversión conserva la carpeta WAV anterior. Para restaurar el sonido de una escena retira su archivo y actualiza. La carpeta vacía restaura todas. No edites directamente la carpeta WAV generada. El sistema de sustitución directa solo cubre el DVD1.

## Alcance técnico y límites

- Motor externo de [Twin Snakes Recomp v1.1.3](https://github.com/gminustwo/mgs-snakes/tree/v1.1.3), revisión fijada a `f8279fa0a6cd63f96a14bbb3ed01b22270a5ba48`. Compilación local de PAL a 50 Hz. Los submódulos se descargan después de validar la revisión. El instalador no realiza telemetría ni sube discos o mezclas. WinGet, Git y los sistemas de compilación contactan con los proveedores de paquetes.
- Python x64 3.10+ (instala 3.12 si hace falta), Git, CMake 3.25+, Ninja, FFmpeg con libvorbis, Visual Studio con C++ y SDK de Windows, LLVM clang-cl. WinGet usa las versiones disponibles de las herramientas. No es una compilación reproducible bit a bit. Si falta WinGet se intenta registrarlo o instalarlo para el usuario mediante NuGet y Microsoft.WinGet.Client de PSGallery. Si falla, actualiza Instalador de aplicaciones desde Microsoft Store. Desinstalar el proyecto no desinstala las herramientas compartidas.
- 987 entradas de CODEC con 952 WAV únicos verificados. El parche diferencial de CODEC usa como bases el CODEC PAL, RADIO español y metadatos de los dos VOX de PSX. Incluye diferencias numéricas de edición, referencias y datos de sincronización. Se comprueba el SHA-256 final. La cabecera de comprobación de recursos se crea en privado.
- VOX se genera con audio de silencio nuevo para las entradas activas y reproducción PCM externa. Conserva los demás bloques del DVD1. Los tiempos y movimientos de labios proceden de las tablas del proyecto. Se mantiene la lógica nativa del motor. No se garantiza equivalencia narrativa completa con PSX.
- Dos modificaciones de STAGE generadas desde los DVD y hasta 206 STREAM por disco. Son 116 equivalencias de voz, 88 de guardias y los dos bloques completos de Ocelot (5121 y 5122). Algunas son aproximadas. 5122 incluye el cierre adicional español. Ambas son más largas que en GameCube y podrían cortarse. No se han añadido 3197, 3258 ni 3261 por falta de confirmación auditiva. Se conservan las demás pistas de GC. No se incluyen partidas ni texturas privadas.

## Publicación

Usa únicamente este árbol limpio. Para construir un ZIP de distribución desde una copia verificada ejecuta `python empaquetar.py`. El script usa una lista con hashes y nunca recorre carpetas de usuario para añadir archivos. Si editas el código debes revisar manualmente el inventario y los hashes antes de publicar. No hagas un ZIP de tu instalación ni de una carpeta de trabajo. El .gitignore no protege archivos que ya estén en el historial ni subidas manuales al navegador.

Antes de publicar revisa los derechos y condiciones aplicables a tu código, cambios diferenciales, tablas, herramientas y nombres. El aviso MIT en THIRD_PARTY.md cubre el código del motor correspondiente. No se ha asignado una licencia general a tus aportaciones. Esta herramienta no está afiliada ni respaldada por los titulares del juego. Usa únicamente copias y recursos cuyo uso tengas autorizado.

## Comprobaciones

Con Python y FFmpeg disponibles, ejecuta `python -B src/tests_local.py`. Las pruebas usan audio sintético temporal. Consulta PRUEBAS.md.
