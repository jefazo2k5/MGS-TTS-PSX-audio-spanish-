# Separación de diálogo

La primera ejecución descarga tres modelos ONNX de Hugging Face, unos 105 MiB en total. El programa comprueba el tamaño y el SHA-256 de cada archivo antes de abrirlo. Si la revisión fijada no está disponible, prueba la rama principal del mismo repositorio y exige los mismos bytes. Las ejecuciones posteriores pueden reutilizar los archivos verificados.

La separación se ejecuta en la CPU local. Los discos, los textos y el audio se quedan en el equipo. Las máscaras de separación se calculan en la carpeta de trabajo, con un registro de integridad para reanudar el proceso. Conserva esa carpeta para evitar repetir el cálculo. Exclúyela del repositorio y de cualquier archivo de distribución.

## Procedencia

- [Spleeter de Deezer](https://github.com/deezer/spleeter) calcula la guía de voz y acompañamiento. Se usa la [conversión ONNX de dos pistas](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems/tree/7001ba316a615cacddb3f9ef3ec416661a277e26) de csukuangfj para sherpa-onnx. El [código original](https://github.com/deezer/spleeter/blob/master/LICENSE) lleva licencia MIT, © 2019–presente Deezer SA. El repositorio de esa conversión no indica una licencia separada para los pesos.
- [MRX de MERL](https://github.com/merlresearch/cocktail-fork-separation) estima el diálogo de la banda sonora. Darius Petermann, Gordon Wichern, Zhong-Qiu Wang y Jonathan Le Roux describen el modelo en [The Cocktail Fork Problem](https://arxiv.org/abs/2110.09958). Se usa la [conversión ONNX int8 de audiojs](https://huggingface.co/audiojs/mrx/tree/dedc823a0bea2ed085d19e8b7f32589d35169ee8). [Licencia MIT](LICENCIA_MRX.txt), © 2023 Mitsubishi Electric Research Laboratories.

## Descarga manual opcional

Si la red bloquea la descarga automática, coloca los archivos en la carpeta `Modelo` indicada por el instalador. Conserva los nombres de la tabla.

| Archivo | Bytes | SHA-256 |
| --- | ---: | --- |
| [vocals.onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems/resolve/7001ba316a615cacddb3f9ef3ec416661a277e26/vocals.onnx) | 39 318 336 | `bdc16ab6bf6117ddd4842c19e80e40e2be188fc555295064d424616b0224ac97` |
| [accompaniment.onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems/resolve/7001ba316a615cacddb3f9ef3ec416661a277e26/accompaniment.onnx) | 39 318 343 | `671ace17acd3720674a2bc14de32ac6292453dec20d9eb0ba4255d4ad8e3d8c0` |
| [mrx.int8.onnx](https://huggingface.co/audiojs/mrx/resolve/dedc823a0bea2ed085d19e8b7f32589d35169ee8/mrx.int8.onnx) | 31 287 081 | `d876c92d224f5d8cd2207d528b23369da895a6de71fb24132416fcb16f9f8424` |
