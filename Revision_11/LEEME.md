## Cómo leer las tablas

La revisión de VOX.DAT encontró 1.832 bloques en los dos CD y 1.390 contenidos de audio distintos tras agrupar copias idénticas. De estos, 951 figuran en las recetas base de códec y 193 en las de STREAM de la edición 10. Dos aparecen en ambos grupos. Los 248 restantes se detallan en `Cruce_VOX.csv`. Incluyen pausas, mezclas, otras lenguas, el informe previo a la misión y 21 casos ya gestionados por otras partes de la conversión. El idioma escrito en el subtítulo de PSX puede diferir del grabado.

De esos 248, nueve tomas VOX entran en la actualización normal y 25 en el perfil opcional. En STAGE se añaden otras seis al modo normal y tres al opcional. El guardia y Johnny reutilizan tomas ya conocidas. El número de destinos cuenta archivos seleccionables por el motor. La reproducción depende de la situación y de la ruta que siga el jugador.

- `Castellano_por_revisar.csv` reúne 37 casos de VOX y 7 de STAGE de especial interés. Se excluyen del recuento los efectos y las tomas sin frase identificada. Es una selección para revisión.
- `Bancos_STAGE.csv` recoge la selección de muestras de los bancos de efectos y voces. Las columnas de posición y firma permiten localizar cada toma en ambos CD.
- `Ninja_REL.csv` enlaza cada orden directa identificada en el código PAL con su índice en el parámetro v de area12b, situado en 0x898E. En el sector 77 se pide 5447 y en el 76 se pide 5446. Las dos referencias anteriores repetían la misma frase.
- `Snake_y_Johnny.csv` detalla las reacciones por sala, la terna de la tortura y los índices de la celda. Los intervalos de escucha se refieren al audio fuente. En 5356 se acorta una pausa entre palabras para encajar la frase.
- `Guardias.csv` separa las cuatro variantes recuperadas de los intercambios sin equivalente. El banco AD5E tiene 12 tomas habladas que ya se aprovechaban y 11 muestras sin diálogo articulado.
- `DVD_original_opcional.csv` enumera las 28 pistas que solo se añaden con el perfil opcional y una pista compatible distinta de la copia conocida.

Se contrastaron los textos, los audios y, cuando se localizaron, las instrucciones del código y los guiones de sala. Para varias voces cortas se pudo verificar el sonido y el personaje, pero no una llamada directa. Las tablas distinguen esos casos. No se ha jugado la campaña completa en esta comprobación.
