# Lectura de guiones desde los CD de PSX

El instalador lee las pistas de datos en modo de solo lectura y aprovecha los lectores de CUE e ISO de RC3. Acepta ISO de 2048 bytes por sector y BIN de 2352 en Mode 1 o Mode 2 Form 1. Para un CUE se sigue la primera pista de datos que señala el instalador. Si la ruta del CUE no es compatible, selecciona el BIN de datos directamente.

Se admite STAGE.DIR o STAGE.DAT en la raíz o dentro de una carpeta. También se busca DAT en una carpeta llamada STAGE.DIR o STAGE. Se identifica cada archivo por su tamaño y SHA-256, incluido el orden de los CD. Si no hay una coincidencia inequívoca o el segundo archivo falla, se retira la extracción temporal de ambos. El instalador de audio comprueba VOX por separado.

Las pruebas usan directorios ISO9660 temporales generados localmente. La opción --psx incorpora los dos STAGE.DIR reales a esos contenedores, compara la extracción byte a byte y vuelve a comprobar los guiones. Los contenedores son sintéticos y no sustituyen una prueba de instalación con las cuatro imágenes completas.

```text
python -B cd_psx/probar.py -v --psx CD1/STAGE.DIR CD2/STAGE.DIR
```
