# Pruebas de la primera versión pública de Rebuild PAL

## Procesamiento de audio

En Linux, con cinco procesos de audio, FFmpeg preparó 925 combinaciones de frecuencia, canales y duración en 78 lotes. Las 987 entradas superaron los controles de duración y capacidad. Al procesar ocho pistas sintéticas con uno y cinco trabajadores coincidieron los hashes DSP y los recuentos por disco.

## Pistas modificadas

Se simuló la lectura de dos DVD con 206 pistas cada uno. Solo se modificó la pista 3240 del primer DVD. El modo predeterminado conservó esa pista y programó 411 sustituciones. El modo opcional programó las 412. También se comprobó que al conservar todas las pistas no se generan archivos de sustitución.

## Comprobaciones por componente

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
