# Rofi

![Rofi](../../docs/capturas/rofi.png)

Lanzador y todos los menús del escritorio (calculadora, emojis, portapapeles, fondos, temas de kitty…).

## Qué incluye

- `themes/Panel.rasi`: el tema común de todos los menús, con los colores de wallust. Cambia aquí el aspecto general.
- `config.rasi`: el lanzador; `config-*.rasi`: un archivo corto por menú, solo con lo que tiene de distinto.
- Los submenús llevan botón «Atrás» (también Esc y Alt+←): `scripts/rofi_atras.sh`, en el componente `hyprland`.
- `themes/`: además, los temas anteriores; `online_music.list`: emisoras del menú de música.

## Atajos

- Super+D: aplicaciones
- Super+Alt+E: emojis
- Super+V: portapapeles
- Super+U: fondos
- Super+C: calculadora
- Super+Ctrl+S: ventanas abiertas

## Instalar solo esto

```bash
./install.sh --only rofi
```

Funciona mejor junto a: wallust. Sin ellos no falla nada, solo deja de responder lo que dependa de ellos.

[← Volver al README principal](../../README.md)
