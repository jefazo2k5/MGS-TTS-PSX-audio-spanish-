# Aviso del almacén nuclear

El aviso de 140.85 en s06a depende de tres condiciones de PSX. Debe estar pendiente, el interruptor de B2 debe seguir intacto y Snake debe estar fuera del camión. Se mantienen el sensor PAL, el temporizador y su retorno de radio. Esta revisión añade el segundo requisito, que faltaba en las versiones anteriores.

En ambos CD, s08a registra la zona r_cleaner para el jugador. Mientras la fase se encuentra entre 52 y 106, la opción de radio 140.15 se procesa cuando falta la marca 14050037 o cuando el jugador sale. En area11a, la misma zona y el mismo canal usan la marca 14050019 en el intervalo equivalente de 61 a 119. La comparación del argumento 3 identifica la salida de la zona en ambos formatos.

La rutina ffd4 de PSX activa la primera marca y guarda el estado al desconectar la corriente. La rutina a8f26c de GameCube hace lo mismo con la segunda. El módulo comprueba tanto esas escrituras como los eventos de radio antes de dar por válida la conversión.

La prueba de tramo1 contrasta las 16 combinaciones del aviso directamente con el predicado PSX y el sensor PAL. La reconstrucción independiente de area09a y area11a ha releído 179 recursos sin desviar referencias de radio. Falta comprobar en partida la vuelta a la planta baja después de desconectar la corriente.
