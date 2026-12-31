# Software externo

El instalador obtiene Twin Snakes Recomp v1.2.0 de https://github.com/gminustwo/mgs-snakes/tree/v1.2.0. Este aviso corresponde al motor y a los fragmentos de contexto de integración. No otorga permisos sobre el juego, voces, imágenes de disco, marcas, código generado ni el resto de este proyecto. Los submódulos y herramientas conservan sus propias licencias.

MIT License

Copyright (c) 2026 rengardev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


## Rickubik

El reloj de las cinemáticas, la tabla de temporización PAL y los puntos de intervención se adaptaron de [Rickubik-TwinSnakes-PC](https://github.com/Rickubik/Rickubik-TwinSnakes-PC/tree/0f8976d2992c7db4db4b2b4003564fbd15738da7/game). La nueva pantalla vectorial usa los estados del juego identificados en ese proyecto. La sincronización de las DEMO PAL se basa en el control de avance del reproductor y los temporizadores descritos en [hle_controls.cpp](https://github.com/Rickubik/Rickubik-TwinSnakes-PC/blob/0f8976d2992c7db4db4b2b4003564fbd15738da7/game/src/runtime/hle_controls.cpp). Se conserva el aviso MIT en Datos/src/pal60/LICENSE.txt.

## FoxdieTeam

La documentación de [mgs_reversing · over.c](https://github.com/FoxdieTeam/mgs_reversing/blob/6bc7139fc01dddbfdcf90b64d928dfe5319440e8/source/game/over.c) sirvió de referencia técnica para estudiar el fin de partida. El instalador genera los datos gráficos en el equipo del jugador a partir de su CD español.
