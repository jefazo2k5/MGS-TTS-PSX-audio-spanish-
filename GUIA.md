# Guía técnica de Rebuild PAL 12.1

[Instalación y partidas](README.md) · [Reparar subtítulos](SUBTITULOS.md) · [Cambios por zona](LEEME.md) · [Mando mixto](MANDO_MIXTO.md) · [Pruebas](PRUEBAS.md)

## Antes de compilar

Usa Windows x64, una carpeta de instalación independiente y espacio para la compilación, los WAV y los vídeos. Evita las tildes y la Ñ en las rutas de trabajo. El instalador comprueba Python x64, Git, CMake 3.25 o posterior, Ninja, LLVM, las herramientas de C++ de Visual Studio y FFmpeg. Pide permiso para instalar los componentes que faltan. Para los vídeos de PSX también necesita FFprobe y FFplay.

El motor utiliza x86-64-v3 de forma predeterminada. En procesadores antiguos puedes probar el perfil alternativo desde una ventana de CMD abierta en la carpeta del instalador. Falta validarlo en Windows.

```bat
set MGS_PSX_CPU=compatible
INSTALAR.cmd
```

El asistente comprueba los cuatro discos antes de compilar. Si falla la comprobación de una imagen, revisa la región, el orden de los discos y los archivos modificados por parches previos. Conserva una copia limpia de cada original.

## Elegir las voces de escenario

| Situación | Respuesta a la pregunta sobre conservar pistas STREAM modificadas |
| --- | --- |
| DVD con el parche de voces o mezclas propias | **Sí**. Conserva las pistas que difieren de la referencia. |
| Dos DVD PAL originales | **No** permite intentar las 28 sustituciones adicionales. |

El perfil normal puede generar hasta 376 archivos por DVD y el opcional hasta 404. Estas cifras incluyen canales estéreo y tomas alternativas. Varias pistas comparten una grabación. El instalador compara datos de los archivos y no identifica el idioma. Revisa [las voces incorporadas](VOCES_11.csv) y [las tomas pendientes](Revision_11/Castellano_por_revisar.csv).

## Después de instalar

- Consulta `RESULTADO.txt` para revisar los ajustes aplicados y `REVISION_STREAM.json` para comprobar cada decisión sobre las voces. Con `COMPROBAR_CAMARA.cmd` puedes escuchar la pista del helipuerto.
- Los perfiles de mando usan la tarjeta PAL de `Juego\user\saves\GGSPA4_A.raw`. Para continuar desde otra instalación sigue [los pasos de copia](README.md#recuperar-partidas-de-otra-build-pal). Copia solo la tarjeta y conserva el resto de la configuración nueva.
- Para cambiar cinemáticas, trabaja sobre las carpetas `DEMOS\DVD1` y `DEMOS\DVD2` que hay junto a `JUGAR.cmd`. Un identificador puede repetirse en ambos discos. Elige la carpeta correcta y conserva las mezclas originales en otro lugar.
- Si necesitas registrar un fallo, abre `JUGAR_CON_REGISTRO.cmd`, reproduce el problema y cierra el juego. Revisa el informe antes de compartir fragmentos y retira las rutas personales.

## Instalaciones interrumpidas

Si aparece **RC2135** en `mgs_snakes.rc` con una ruta ilegible, cierra el asistente y mueve la carpeta temporal `rb-XXXXXXXX` completa a una carpeta corta como `E:\MGS`. Selecciónala con `REANUDAR.cmd`. El asistente crea otro directorio de compilación en la misma carpeta padre y comprueba los WAV existentes. Si todavía no hay audio que reutilizar, ejecuta `INSTALAR.cmd` con el destino nuevo. Conserva la carpeta anterior hasta verificar la instalación.

## Verificar la distribución

Desde la carpeta del código, con Python y FFmpeg disponibles, puedes ejecutar estas comprobaciones sin las imágenes de los discos.

```bat
python -B empaquetar.py --check
python -B conversion/videos/probar.py
python -B src/tests_local.py
python -B src/prueba_labios.py
python -B src/prueba_registro.py
python -B src/prueba_dvd1.py
python -B src/prueba_dvd2.py
```

El primer comando coteja los archivos con `PUBLIC_FILES.json`. Los demás usan tablas del proyecto y datos de prueba. Para generar el ZIP de distribución, ejecuta `python -B empaquetar.py` desde una copia verificada. Comprueba los cambios antes de actualizar la lista de archivos y sus huellas.

Mantén fuera de Git las imágenes de disco, las carpetas de trabajo, la instalación generada, las mezclas y las partidas. Los avisos del motor se encuentran en [THIRD_PARTY.md](THIRD_PARTY.md).
