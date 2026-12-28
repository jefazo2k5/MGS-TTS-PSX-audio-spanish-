# Aviso del ascensor en 140.85

La entrada 0x103430 de RADIO contiene cuatro eventos de voz. La configuración de PSX elige uno de los dos mensajes sobre los botones. Se emiten tres grabaciones por llamada.

| Papel | Sector PSX del CD1 | Sector PAL |
|---|---:|---|
| Introducción | 41903 | 0x4038 |
| Cancelar con X | 41954 | Variante sin activar |
| Cancelar con O | 42043 | 0x4064 |
| Advertencia de alerta y evasión | 42010 | 0x4090 |

El perfil de mando por defecto mantiene la variante O. El botón este se convierte en B, que cancela en el menú según la implementación de entrada. La selección de la grabación no sigue reasignaciones personales ni lee la configuración de una partida PSX. Justo en esa selección, PSX usa X cuando `(11800004 & 7) != 1` y O en el otro caso. Falta probar en una partida el panel del ascensor y el aspecto de las tres páginas del texto.

Los dos CD contienen el mismo texto y estructura en esta llamada. Solo el primer CD indica sectores para las cuatro voces. La grabación errónea se identifica por sus muestras en el sector 42764 del CD2, referenciado por la llamada 0x0BE6F7, de la misma frecuencia.

En CODEC, el nuevo destino de voz se introduce solo en el procedimiento español 05ee2986 de 0x01029C1C. Los procedimientos castellanos de elección de piso y de aviso usan en exclusiva los textos 23, 24 y 25 del bloque. Se aprovecha el espacio original y se adelanta el comienzo del texto 24 para dar cabida a la segunda página. Se conservan las demás cadenas y los demás idiomas. El programa de la llamada, los retratos y las salidas siguen siendo los originales de GameCube.

VOX conserva la longitud y la entrada 0x4084. La nueva pista requiere relleno libre antes de 0x40A8. Su reloj es silencio mono de 44 100 Hz y dura 5279 ms. La advertencia tiene una marca de subtítulo que cubre los 1583 pasos completos de 1/300 s. El mezclador reproduce las 116 396 muestras mono de 22 050 Hz del disco original. Se conserva la animación labial de PAL sin resincronización fonética.

La prueba local usa los dos discos aportados y una instalación temporal. Comprueba el WAV muestra a muestra, el contenido de VOX fuera del intervalo y la restauración completa de CODEC. También verifica la entrada del mezclador preparada junto a las modificaciones de las pausas, el final y Discovery.
