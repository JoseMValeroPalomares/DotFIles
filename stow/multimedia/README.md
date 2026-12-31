# Multimedia

PipeWire, mpv y Loupe.

## Micro de voz

Fuente virtual que corrige el micro digital interno del MSI Katana GF66: mezcla mono, filtro paso
alto a 85 Hz, +5 dB a 850 Hz, -8 dB a 11 kHz y +5 dB de ganancia. Se carga dentro de PipeWire, sin
procesos ni paquetes nuevos, y deja el micro suspendido si nadie lo usa.

Las curvas son de este portátil. En otro equipo hay que medir de nuevo o quitar el archivo.

## mpv

Un vídeo abierto solo se repite en bucle; con `L` (mayúscula) se quita, y entonces se cierra al acabar. Varios vídeos
abiertos a la vez se ven seguidos y se cierra al terminar el último. La música no se repite.

## Loupe

Loupe amplía a bloques por encima del 100 % y no tiene ajuste. `loupe-suave.c` (lo compila `scripts/post/multimedia.sh`)
le hace ampliar con suavizado. Se carga con `LD_PRELOAD` en su `.desktop` y en su servicio D-Bus.
