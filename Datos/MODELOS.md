# Separación de las cinemáticas

El instalador descarga [UVR-MDX-NET-Inst_HQ_5.onnx](https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/UVR-MDX-NET-Inst_HQ_5.onnx) desde la [publicación de modelos de Ultimate Vocal Remover](https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models). El archivo queda en `rb-XXXXXXXX/Recetas/Modelo`. La distribución del instalador excluye los pesos. Consulta las condiciones de sus autores en la fuente original antes de utilizarlos o redistribuirlos.

El tamaño verificado es de **59.074.342 bytes** y la huella SHA-256 es `811cb24095d865763752310848b7ec86aeede0626cb05749ab35350e46897000`.

## Cómo se generan las pistas

| Origen | Preparación | Salida que se utiliza |
| --- | --- | --- |
| DVD de GameCube | Audio estéreo a 44.100 Hz con entrada PCM de 16 bits para el modelo | El fondo estimado durante los diálogos. Las zonas ajenas al diálogo conservan la señal del DVD. |
| CD de PSX, tomas de cine | ADPCM estéreo a 33.075 Hz, convertido a 44.100 Hz | La voz que queda tras restar el fondo estimado. |
| CD 1 de PSX, informes 00002 a 00020 | ADPCM mono a 22.050 Hz, convertido a 44.100 Hz y duplicado en dos canales | La misma separación de voz para eliminar el fondo de los informes. |
| Otras tomas de VOX usadas en cinemáticas | Decodificación directa | La voz pasa al montaje sin separación. |

Se aplica la misma configuración de [UVR MDX-Net](https://github.com/Anjok07/ultimatevocalremovergui) a ambas plataformas. Cada ventana contiene 256 tramas de análisis. El salto de análisis es de 1.024 muestras y la FFT tiene 5.120 puntos. El salto entre ventanas es de 256.000 muestras. Se usa el solapamiento predeterminado, con la opción *Denoise* desactivada y una compensación de 1,01 aplicada una sola vez al fondo.

La posición de cada ventana se cuenta desde la primera muestra de la grabación. Así, al procesar solo las intervenciones necesarias, la estimación de la voz dentro de los cortes conserva el mismo contexto que en la toma completa. La conversión de PSX usa un filtro sinc con ventana Kaiser. Los fundidos, la mezcla y el control de picos se calculan en coma flotante.

El código de [lectura y conversión](src/mgs_datos.py), [inferencia](src/uvr_mdx.py) y [selección de pistas](src/dialogos.py) conserva el reloj de las recetas. En `Separacion.json` y `DEMO_AUTOMATICAS.json` se registran las fuentes, los tramos procesados y el dispositivo utilizado.

Los tramos separados se guardan en la carpeta de trabajo `Recetas/UVR_cache` en coma flotante. La reanudación comprueba el contenido del audio, el modelo, la configuración y las muestras guardadas. Si una entrada está incompleta o difiere de lo esperado, se calcula de nuevo.

La aceleración se intenta con DirectML en Windows x64. Si la ejecución falla, el motor repite la ventana en CPU. Para utilizar exclusivamente la CPU abre CMD en la carpeta del instalador, ejecuta `set MGS_UVR_CPU=1` y después `INSTALAR.cmd`.

Los textos, el audio y las mezclas quedan en tu equipo. Conserva en privado las carpetas de trabajo y de salida.
