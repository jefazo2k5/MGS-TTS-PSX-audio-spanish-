# Rebuild PAL 12.1 · Reparación de subtítulos de vídeo

El conversor anterior podía dibujar códigos como `[807C]` en la imagen. Esa marca indica un salto de línea. La revisión interpreta los saltos y las indicaciones de formato, mantiene las cifras del diálogo y anota los códigos desconocidos en el índice sin mostrarlos en pantalla.

## Si ya juegas en la V12

1. Cierra el juego. Descomprime el ZIP en una carpeta aparte y ejecuta **REPARAR_SUBTITULOS.cmd**.
2. En la primera ventana elige **JUGAR.cmd** dentro de tu instalación, junto a `INSTALACION_OK.json`. Es el mismo archivo aunque suelas jugar con el mando mixto.
3. Selecciona la imagen de cada CD español de PSX que se solicite. Sirve un BIN de modo 2 con sectores de 2352 bytes o su CUE. Usa las imágenes originales con las que instalaste el juego. Cancelar un selector de CD omite ese disco. Puedes abrir el reparador más tarde para terminar.
4. Espera al mensaje de confirmación. Abre el juego como siempre. También puedes comprobar el vídeo reparado directamente en `Juego\user\psx_video\CD1` o `CD2`.

El programa necesita el Python de la instalación, FFmpeg y FFprobe. No pide los DVD ni compila el motor. Los subtítulos están integrados en los fotogramas, por eso se vuelve a crear el MKV de cada película marcada por el conversor anterior. Deja espacio libre para las copias y los archivos temporales.

## Qué se modifica

Se comprueban las huellas de los MKV, la identidad de cada CD, los fotogramas, la duración y el audio. Si un vídeo marcado ha sido editado a mano o falla la comprobación, el programa se detiene antes de sustituirlo. Se actualizan los índices de los CD elegidos y la lista de vídeos de `HISTORIA.json`. El informe original `RESULTADO.txt` refleja el momento de la instalación.

Se conservan los originales en una carpeta `Copia_subtitulos_...` dentro de la instalación. Si necesitas deshacer los cambios, cierra el juego y copia el contenido de ese respaldo a la raíz del mismo juego, respetando las subcarpetas. Si hiciste varias reparaciones, deshazlas empezando por la última.

Los códigos sin interpretar quedan en el campo `codigos_sin_resolver` de cada `index.json`. Si ves caracteres extraños tras la reparación, anota el nombre del MKV y el minuto. No hace falta enviar vídeos ni discos.

## Instalación nueva

El paquete completo 12.1 ya aplica la corrección durante la instalación. Conserva el motor, la estructura de carpetas y el formato de la edición 12. La herramienta pequeña solo repara una instalación existente.
