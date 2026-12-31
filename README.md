# Metal Gear Solid · The Twin Snakes

**Rebuild PAL** integra las voces y los subtítulos en castellano de PlayStation en *The Twin Snakes*. La instalación se genera en tu PC con tus cuatro discos. Se conservan los menús de GameCube y el mando mixto de Rebuild, con voltereta, agarre de barandillas y disparo en primera persona.

[**Descargar MGS_Rebuild_PAL_13_6_RC4.zip**](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/releases/download/v13.6-rc4/MGS_Rebuild_PAL_13_6_RC4.zip) · Windows x64 · 10,9 MiB · [Notas de la versión 13.6 RC4](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/releases/tag/v13.6-rc4)

## Cómo jugar

1. Descarga el ZIP del enlace anterior, extráelo en una carpeta nueva y abre **JUGAR.cmd**.
2. Para una instalación nueva, selecciona los cuatro discos en orden, elige una carpeta de destino y pulsa **Instalar**.
3. Al terminar se abrirá el juego. En adelante, usa el mismo **JUGAR.cmd**. Conserva los DVD en la ruta elegida.

| Disco | Edición | Formato |
| --- | --- | --- |
| PlayStation · CD 1 y CD 2 | Castellano · SLES-01734 y SLES-11734 | CUE con BIN, BIN o ISO |
| GameCube · DVD 1 y DVD 2 | Europa · GGSPA4, revisión 0 | ISO o GCM sin comprimir |

Usa Windows 10 u 11 de 64 bits. Reserva unos **40 GB libres** además de los discos. Para conservar el vídeo de PlayStation usa CUE con BIN de 2352 bytes por sector. La primera instalación requiere Internet para descargar el motor, las herramientas de compilación y el modelo de separación de audio. Windows puede pedir permisos de administrador.

### Actualizar una instalación anterior

**Desde la RC3**, cierra el juego, abre el nuevo **JUGAR.cmd** y elige **Sí**. Selecciona los dos CD españoles de PlayStation. El instalador conserva el motor, las voces, las cinemáticas y las partidas. Los dos lanzadores comparten los subtítulos. Si habías aplicado los ajustes de prueba 01 o 02, conserva la carpeta de respaldo.

**Desde la RC2**, conserva también la carpeta de compilación `rb-XXXXXXXX` para actualizar el motor. Si ya actualizaste a RC3, basta con los dos CD. Si falta la carpeta de compilación y sigues en RC2, elige una instalación nueva.

**Si se interrumpió la instalación**, conserva la carpeta del intento anterior. Abre el nuevo **JUGAR.cmd**, pulsa **Reanudar instalación…** y selecciona la carpeta cuyo nombre empieza por `rb-`. Revisa las rutas y pulsa **Continuar**. El instalador recupera el audio compatible y trabaja en una carpeta nueva.

**Antes de cambiar de versión**, guarda una copia de tu tarjeta de memoria. Continúa desde una partida normal guardada con Mei Ling. Los estados rápidos de otras versiones son incompatibles.

## Música opcional

[Classic OST Mod](https://www.youtube.com/watch?v=W5DZPLZx6s4) es un proyecto independiente de **AfroJack X**. El autor enlaza su parche en la descripción del vídeo y explica qué temas comparten varias zonas.

Si ya tienes una copia PAL compatible con la música aplicada, conserva los DVD originales en los campos principales. Pulsa **Música externa** y selecciona una o dos copias musicales. Rebuild compara cada DVD con su original y carga las parejas de canales compatibles desde un mod local. Tus imágenes permanecen intactas. Puedes desactivar **Musica_local** en el menú de mods y reiniciar.

La detección es experimental. Examina las pistas estéreo numeradas del 0000 al 0199 y excluye las voces identificadas. No lee archivos xdelta, bancos de música ni imágenes de otras regiones. Si no encuentra coincidencias, conserva el audio del DVD. La compatibilidad con el paquete de AfroJack X está pendiente de verificación. Ni el parche ni la música se distribuyen aquí.

## Novedades de la versión 13.6 RC4

El instalador lee los subtítulos de los dos CD de PlayStation y ajusta cada frase a los cortes del doblaje en castellano. Esto incluye la conversación de Liquid antes de la tortura y tres intervenciones de Ocelot que carecían de pista de texto en español en el archivo PAL.

La versión reconoce **hasta 390 subtítulos en 213 diálogos de tipo STREAM**. Solo cambia el texto de las voces de PlayStation que puede verificar en tu instalación. Los demás diálogos conservan los subtítulos del DVD. El número instalado aparece al terminar el procesamiento de las voces.

Se mantienen los **60 Hz**, la sincronización de las cinemáticas de la RC3 y los ajustes del códec. La pantalla de fin de partida utiliza el trazado de las letras y las opciones CONTINUE y EXIT del primer CD español de PlayStation. GameCube gestiona la selección y la continuación de la partida.

Es una versión de prueba. Se han verificado la extracción y los tiempos en los archivos. Queda pendiente comprobar los nuevos subtítulos en partida.

## Créditos

- **jefazo2k5** · adaptación al castellano, guiones, jugabilidad y montaje de las cinemáticas.
- **rengardev** · [Twin Snakes Recomp 1.2.0](https://github.com/gminustwo/mgs-snakes/tree/v1.2.0).
- **Rickubik** · [temporización PAL y funcionamiento del fin de partida](https://github.com/Rickubik/Rickubik-TwinSnakes-PC).
- **FoxdieTeam** · [documentación técnica del fin de partida de PlayStation](https://github.com/FoxdieTeam/mgs_reversing/blob/6bc7139fc01dddbfdcf90b64d928dfe5319440e8/source/game/over.c).
- **AfroJack X** · [Classic OST Mod](https://www.youtube.com/watch?v=W5DZPLZx6s4).
- [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) y los autores de MDX-Net · separación de voces.

Proyecto independiente. El paquete contiene las herramientas de instalación. El juego, sus imágenes de disco, las voces y la música proceden de las copias del usuario.

---

[Código fuente](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/tree/rebuild-pal-60) · [Licencias](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/blob/rebuild-pal-60/Datos/THIRD_PARTY.md) · [Versiones anteriores](old/) · [Comunicar un problema](https://github.com/jefazo2k5/MGS-TTS-PSX-audio-spanish-/issues)

<details>
<summary>Verificar la descarga</summary>

SHA-256 de <code>MGS_Rebuild_PAL_13_6_RC4.zip</code>

```text
02c8c5437c314ed4356177c6d194a4833f6fc5a013b960e754bd9358b4f5da15
```

</details>
