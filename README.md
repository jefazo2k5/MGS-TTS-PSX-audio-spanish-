# Metal Gear Solid · The Twin Snakes

**Rebuild PAL** integra las voces y los subtítulos en castellano de PlayStation en *The Twin Snakes*. La instalación se genera en tu PC con tus cuatro discos. Se conservan los menús de GameCube y el mando mixto de Rebuild, con voltereta, agarre de barandillas y disparo en primera persona.

[**Descargar MGS_Rebuild_PAL_13_6_RC5.zip**](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/releases/download/v13.6-rc5/MGS_Rebuild_PAL_13_6_RC5.zip) · Windows x64 · [Notas de la versión 13.6 RC5](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/releases/tag/v13.6-rc5)

## Luces 03.1 ya viene activado

Abre **JUGAR.cmd**. La RC5 incorpora el perfil **Experimental** de Luces 03.1 en el propio motor. Es el único lanzador que encontrarás tanto en el ZIP como en la carpeta de juego.

La iluminación difusa, la oclusión ambiental y las sombras de contacto dan volumen a personajes y escenarios. Se conserva la geometría original y se suavizan los cambios de luz entre caras contiguas para reducir los triángulos oscuros que aparecían en algunas cinemáticas. Se mantienen apagados los reflejos añadidos y el brillo que daba aspecto mojado al suelo.

### Cómo usar F4

Con el juego abierto, edita la sección `[Experimental]` de `Juego/MGS_Graficos.ini`, guarda el archivo, vuelve al juego y pulsa **F4** con el menú cerrado. Los cambios se aplican sin reiniciar. Por ejemplo, para suavizar las sombras puedes bajar `Sombras=0.58` a `Sombras=0.40`. Para recuperar el ajuste inicial, vuelve a escribir `0.58`, guarda y pulsa **F4**.

| Tecla | Durante la partida, con el menú cerrado |
| --- | --- |
| **F4** | Vuelve a leer el perfil guardado y reactiva los efectos, incluso si los habías apagado con F3. |
| **F3** | Apaga o enciende los efectos de iluminación y sombras. |
| **F2** | Compara las dos mitades de la imagen. Pulsa de nuevo para volver a la vista completa. |

Las instalaciones nuevas arrancan en **pantalla completa, 4K, 16:9, filtro anisotrópico 16× y MSAA 4×**. Puedes bajar la resolución desde los ajustes si necesitas más rendimiento. Mantén DLSS desactivado para usar Luces 03.1. Con MSAA activo la iluminación calcula las normales a partir de la profundidad. Las reglas opcionales de `MGS_Materiales.ini` requieren desactivar MSAA y reiniciar el juego.

## Cómo jugar

1. Extrae el ZIP en una carpeta nueva y abre **JUGAR.cmd**.
2. Elige los dos CD españoles de PlayStation y los dos DVD PAL de GameCube en orden. Selecciona una carpeta fuera de cualquier instalación anterior y pulsa **Instalar**.
3. Al terminar se abrirá el juego. A partir de entonces puedes usar el mismo **JUGAR.cmd** o el de la carpeta instalada `MGS_Rebuild_PAL_RC5`. Conserva los DVD en las rutas elegidas.

| Disco | Edición | Formato |
| --- | --- | --- |
| PlayStation · CD 1 y CD 2 | Castellano · SLES-01734 y SLES-11734 | CUE con BIN, BIN o ISO |
| GameCube · DVD 1 y DVD 2 | Europa · GGSPA4, revisión 0 | ISO o GCM sin comprimir |

Usa Windows 10 u 11 de 64 bits. Reserva unos **40 GB libres** además de los discos. Para conservar el vídeo de PlayStation usa CUE con BIN de 2352 bytes por sector. La primera instalación requiere Internet para descargar el motor, las herramientas de compilación y el modelo de separación de audio. Windows puede pedir permisos de administrador.

### Si ya tienes una versión anterior

La RC5 instala una copia independiente y recompila el motor con Luces 03.1. Necesitas los cuatro discos. Si detecta una instalación completa compatible de RC4 o Gráficos 01 a 03, aprovecha el audio que supera las comprobaciones. No traslada automáticamente tus partidas ni tus texturas personalizadas.

Antes de cambiar de versión, guarda la partida con Mei Ling y conserva una copia de tu tarjeta de memoria. Usa una partida normal guardada. Los estados rápidos de otras versiones son incompatibles. [Descarga anterior de la RC4](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/releases/tag/v13.6-rc4).

Si se interrumpe el proceso, abre **JUGAR.cmd**, pulsa **Reanudar instalación…** y selecciona la carpeta del intento anterior cuyo nombre empieza por `rb-`. Revisa las rutas y pulsa **Continuar**.

## Doblaje, subtítulos y fin de partida

El instalador lee los subtítulos de los dos CD de PlayStation y ajusta cada frase a los cortes del doblaje en castellano. Esto incluye la conversación de Liquid antes de la tortura y tres intervenciones de Ocelot que carecían de pista de texto en español en el archivo PAL.

La versión reconoce **hasta 390 subtítulos en 213 diálogos de tipo STREAM**. Solo cambia el texto de las voces de PlayStation que puede verificar en tu instalación. Los demás diálogos conservan los subtítulos del DVD. El número instalado aparece al terminar el procesamiento de las voces.

Se mantienen los **60 Hz**, la sincronización de las cinemáticas de la RC3 y los ajustes del códec. La pantalla de fin de partida utiliza el trazado de las letras y las opciones CONTINUE y EXIT del primer CD español de PlayStation. GameCube gestiona la selección y la continuación de la partida.

## Música opcional

[Classic OST Mod](https://www.youtube.com/watch?v=W5DZPLZx6s4) es un proyecto independiente de **AfroJack X**. El autor enlaza su parche en la descripción del vídeo y explica qué temas comparten varias zonas.

Si ya tienes una copia PAL compatible con la música aplicada, conserva los DVD originales en los campos principales. Pulsa **Música externa** y selecciona una o dos copias musicales. Rebuild compara cada DVD con su original y carga las parejas de canales compatibles desde un mod local. Tus imágenes permanecen intactas. Puedes desactivar **Musica_local** en el menú de mods y reiniciar.

La detección es experimental. Examina las pistas estéreo numeradas del 0000 al 0199 y excluye las voces identificadas. No lee archivos xdelta, bancos de música ni imágenes de otras regiones. Si no encuentra coincidencias, conserva el audio del DVD. La compatibilidad con el paquete de AfroJack X está pendiente de verificación. Ni el parche ni la música se distribuyen aquí.

## Créditos

- **jefazo2k5** · adaptación al castellano, guiones, jugabilidad y montaje de las cinemáticas.
- **rengardev** · [Twin Snakes Recomp 1.2.0](https://github.com/gminustwo/mgs-snakes/tree/v1.2.0).
- **Rickubik** · [temporización PAL y funcionamiento del fin de partida](https://github.com/Rickubik/Rickubik-TwinSnakes-PC).
- **FoxdieTeam** · [documentación técnica del fin de partida de PlayStation](https://github.com/FoxdieTeam/mgs_reversing/blob/6bc7139fc01dddbfdcf90b64d928dfe5319440e8/source/game/over.c).
- **AfroJack X** · [Classic OST Mod](https://www.youtube.com/watch?v=W5DZPLZx6s4).
- [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) y los autores de MDX-Net · separación de voces.

Proyecto independiente. El paquete contiene las herramientas de instalación. El juego, sus imágenes de disco, las voces y la música proceden de las copias del usuario.

---

[Código fuente](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-60) · [Licencias](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-60/Datos/THIRD_PARTY.md) · [Versiones anteriores](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/main/old) · [Comunicar un problema](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/issues)

## Generar el instalador desde las fuentes

Con Python 3.11 a 3.13, ejecuta `python -B empaquetar.py` en la raíz de la rama. El ZIP se crea un nivel por encima de esta carpeta. El empaquetador valida `ARCHIVOS.json` y excluye las pruebas externas y la configuración de GitHub. El ZIP distribuible contiene únicamente **JUGAR.cmd**. La compilación del motor se realiza localmente durante la instalación con los discos del usuario.
