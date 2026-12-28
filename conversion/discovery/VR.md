# Helipuerto y partida VR

La llamada de PSX en RADIO.DAT 0x46DDD empieza con el sector 2158, continúa con 216C si se llega pronto o 2184 si se tarda y cierra con 21AE. La frase del Discovery pertenece al sector 228D y sólo va detrás de 216C. El verificador contrasta la condición de ambas ramas, el orden y los guiones de ambos CD y las muestras decodificadas del CD1 con la instalación del mezclador. Los cuatro fragmentos normales proceden del CD1 y el quinto también se recupera del CD1 si se activa la opción.

La marca VR se puede comunicar al instalador mediante la variable de entorno MGS_PSX_VR.

- Vacía o con valor `0` conserva la respuesta normal y no crea una voz adicional.
- Con una ruta a una tarjeta PSX sin cabecera de 128 KiB se leen las entradas activas. Se admiten dos rutas separadas por punto y coma. Sólo se reconocen nombres que empiezan por BESLES-01734V. La tarjeta queda intacta y no se copia al juego.
- Con valor `1` se declara expresamente que la partida tiene la marca de entrenamiento VR. El resto de condiciones sigue siendo obligatorio.

El overlay del título de la edición española busca la letra V tras el prefijo de doce caracteres. En el actor CF79 ese resultado pasa del campo 2812 al segundo argumento de los procedimientos de título, que lo guardan en la variable 14010387. El juego original puede conservar esa marca en una partida. Aquí la selección se hace al instalar y se mantiene para ese ejecutable.

En PSX se exige que 118000B6 sea menor que 1 y 118000B8 menor que 600. El código PAL conserva su propia rama rápida, que exige 19800164 menor que 36000. Al activarse la respuesta rápida, el mezclador sólo elige la ampliación si lee cero en el contador de partidas completadas 11800000. La partida nueva inicializa ese contador y el final lo incrementa. Si no se puede leer o no existe el WAV adicional, se conserva la respuesta normal.

La pista alternativa combina las 82.460 muestras de la respuesta inicial y las 83.580 de la frase adicional, en mono a 22.050 Hz. Ocupa espacio comprobado de relleno en el sector 055F de la copia local de VOX. Las entradas mantienen sus sectores originales. Se comprueba que la nueva firma no coincide con las de DEMO en ninguno de los dos DVD. El temporizador del juego se amplía con un flujo Vorbis silencioso para que la mezcla AX reproduzca el WAV.

Con marca VR se reservan 160 bytes de memoria emulada al arrancar. Se prepara el bloque con los dos mensajes PAL y la frase en castellano de RADIO.DAT. El tercer rótulo se programa en el punto de unión de los audios y utiliza los ajustes de subtítulos del juego. El bloque se utiliza únicamente si coinciden el actor, el llamante, el estado, el guion inicial y la pista ampliada. Las otras rutas de esta llamada se mantienen. Tras preparar la rama, la edición 9 integra la secuencia de gestos del segundo interlocutor en el sector 055F y verifica el cierre de ambos retratos. La prueba aislada de C++ confirma la selección del rótulo. Queda por comprobar su presentación y sincronía en una partida.
