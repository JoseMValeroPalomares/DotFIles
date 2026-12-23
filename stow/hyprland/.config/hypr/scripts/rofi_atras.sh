#!/usr/bin/env bash
# Botón «Atrás» de los menús de rofi con segundo nivel. Se carga con `source` y se añade a la llamada:
#   rofi "${ATRAS[@]}" …                 con buscador: el botón va a su izquierda
#   rofi "${ATRAS_SIN_BUSCADOR[@]}" …    sin buscador: a la izquierda del título
# El botón, Esc y Alt+← salen con el código $ATRAS_COD. Repetir el atajo del menú o pinchar fuera, no: eso cierra todo.
# El aspecto del botón está en ~/.config/rofi/themes/Panel.rasi (button-atras).
ATRAS_COD=28   # kb-custom-19

_atras=(-kb-cancel "Control+g,Control+bracketleft" -kb-custom-19 "Escape,Alt+Left")
ATRAS=("${_atras[@]}" -theme-str 'inputbar { children: [ "button-atras", "textbox-prompt-colon", "entry" ]; }')
ATRAS_SIN_BUSCADOR=("${_atras[@]}" -theme-str 'mainbox { children: [ "cabecera", "listview" ]; } message { expand: true; } button-atras { margin: 0; }')
unset _atras

# Menús que también se abren solos (con su atajo): el botón, únicamente si vienen de otro menú
atras_solo_si_hay_menu_antes() { [[ -n "$ROFI_ATRAS" ]] || ATRAS=() ATRAS_SIN_BUSCADOR=(); }
