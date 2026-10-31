# Multimedia

PipeWire y reproductores. El único archivo enlazado es `50-micro-voz.conf`.

## Micro de voz

Fuente virtual que corrige el micro digital interno del MSI Katana GF66: mezcla mono, filtro paso
alto a 85 Hz, +5 dB a 850 Hz, -8 dB a 11 kHz y +5 dB de ganancia. Se carga dentro de PipeWire, sin
procesos ni paquetes nuevos, y deja el micro suspendido si nadie lo usa.

Las curvas son de este portátil. En otro equipo hay que medir de nuevo o quitar el archivo.
