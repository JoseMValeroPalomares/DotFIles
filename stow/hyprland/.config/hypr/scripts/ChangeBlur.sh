#!/usr/bin/env bash
# Script for changing blurs on the fly

notif="$HOME/.config/swaync/images"

# «Normal» es el de UserConfigs/UserDecorations.lua (size 8, passes 1): si se cambia allí, cambiarlo también aquí
STATE=$(hyprctl -j getoption decoration:blur:size | jq ".int")

if [ "${STATE}" != "2" ]; then
	hyprctl eval 'hl.config({ decoration = { blur = { size = 2, passes = 1 } } })' >/dev/null
 	notify-send -e -u low -i "$notif/note.png" " Less Blur"
else
	hyprctl eval 'hl.config({ decoration = { blur = { size = 8, passes = 1 } } })' >/dev/null
  	notify-send -e -u low -i "$notif/ja.png" " Normal Blur"
fi
