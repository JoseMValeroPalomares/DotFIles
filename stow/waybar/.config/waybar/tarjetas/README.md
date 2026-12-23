# Tarjetas de la barra

Al pasar el ratón por un módulo sale su tarjeta, con el estilo del panel de Super+I (`outer-mando`) y los colores de wallust.
Se puede meter el ratón dentro y usarla. Los clics y la rueda de cada módulo siguen haciendo lo de siempre.

- `puente.c` → `puente.so`: módulo CFFI invisible de Waybar. Avisa por `$XDG_RUNTIME_DIR/waybar-tarjetas.sock` de dónde está el
  ratón, calla el tooltip nativo mientras el programa responde y lo arranca con la barra. Si el programa no está, vuelven los tooltips.
- `tarjetas.py`: la ventana (GTK 4 + layer-shell): abrir, deslizar, cerrar y leer datos en otro hilo.
- `fichas.py`: una clase por tarjeta. `piezas.py`: estilo, controles y dibujos.

## Uso
```sh
make -C ~/.config/waybar/tarjetas                      # compilar puente.so y escribir rutas.json (no van en git); luego, reiniciar Waybar
~/.config/waybar/tarjetas/tarjetas --reiniciar         # tras tocar el código Python
~/.config/waybar/tarjetas/tarjetas --probar CARPETA    # una captura de cada tarjeta
```

## Añadir una
1. Una clase `Ficha` en `fichas.py` (`construir`, `leer`, `pintar`) y su línea en `MODULOS`.
2. El mismo nombre en `"modulos"`, dentro de `"cffi/tarjetas"` en `configs/2`.

## Quitarlas
Borrar `"cffi/tarjetas"` de `modules-right` en `configs/2` y reiniciar Waybar.
