# Validación de RC3

Linux, cinco procesos de audio. Los 78 lotes de FFmpeg produjeron 925 combinaciones únicas de frecuencia, canales y duración en 17,96 s. Las 987 entradas pasaron el control de duración y capacidad. En una comparación de las primeras 48 entradas, RC2 tardó 13,75 s y RC3 tardó 2,60 s. Coincidieron las páginas Ogg salvo los campos de número de serie y suma de comprobación, excluidos de la comparación. Ocho pistas sintéticas procesadas con uno y cinco trabajadores produjeron los mismos hashes DSP y recuentos por disco. No se ha medido la instalación completa ni se ha probado RC3 en Windows.

## Antecedentes de RC2

Se han comprobado 206 DSP de referencia y simulado dos DVD con el STREAM 3240 alterado solo en el primero (25.676 muestras y 29.346 nibbles). Se obtuvo una conservación y 411 instalaciones previstas en modo conservar. En modo sustitución se obtuvo un REPLACE y 411 INSTALL. También se ensayó la conservación de todas las pistas sin generar archivos de sustitución. Los cinco tests locales pasaron en Linux. Quedan pendientes el instalador Windows, la recuperación real desde RC1 y la prueba con las imágenes parcheadas.

## Antecedentes de RC1

Comprobaciones realizadas con los archivos del proyecto, fuera del repositorio y sin modificar las instalaciones anteriores.

| Prueba | Resultado |
| --- | --- |
| Reconstrucción del CODEC con datos de PSX y GC | SHA-256 e0ef2e4179c8f6e7c7fe7adc8e77a5c6f15e4dad78666baf5b3bd87c35d22ac9 |
| Lectura de VOX de ambos CD | 952 WAV con SHA-256 correcto |
| Generación del VOX PAL con silencios nuevos | 97 445 888 bytes, 987 estructuras con terminador |
| Dos STAGE PAL | Se generaron y validaron las modificaciones de ambos |
| Conversión de STREAM en Linux | 206 codificaciones, cabeceras y predictores revisados. Inventario de rutas y tamaños de ambos DVD cotejado. Falta validar las cabeceras DSP de los originales directamente desde las ISO |
| Integración con fuentes oficiales | 4 archivos modificados y 11 cabeceras preparadas sobre los archivos de referencia de v1.1.3 |
| DEMOS | Sin pistas, OGG, WAV, duplicado, relleno y restauración probados con señal sintética |

Pendiente de prueba real sobre Windows x64 con WinGet, Visual Studio y los cuatro discos completos. La compilación, el acceso a DEMO.DAT original, la escucha y el funcionamiento dentro del motor no quedan acreditados por las pruebas anteriores.

## Prueba de aceptación recomendada

Instalación limpia sin OGG. Comprobar menú en español, 50 Hz PAL, primera llamada, lengua de guardias y audio GC de escenas originales. Guardar y recargar. Probar una sola mezcla propia, volver atrás retirándola y confirmar que vuelve el original. Revisar DARPA, rebote de diálogos, los dos bloques largos de tortura y el salto al segundo DVD. No adjuntar archivos locales ni volcar partidas a GitHub.
