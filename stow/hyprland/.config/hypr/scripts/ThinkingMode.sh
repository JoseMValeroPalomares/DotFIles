#!/usr/bin/env bash
# «Modo pensando» (SUPER+ALT+C): mientras está activo el portátil se queda como si lo
# estuvieras usando: ni se bloquea, ni se apaga la pantalla, ni se suspende (tampoco al
# cerrar la tapa), para que Claude Code pueda seguir trabajando.
# hypridle respeta los inhibidores «idle» de systemd y deja de contar la inactividad.
# Funciona con un inhibidor de systemd; al volver a pulsar se quita y todo vuelve a lo normal.
# Comprobar a mano: systemd-inhibit --list

notif="$HOME/.config/swaync/images/ja.png"
icon_on="$HOME/.claude/icons/claude-code.png"
icon_off="$HOME/.claude/icons/claude-code-off.png"
tag="modo-pensando"

# Al terminar, avisa a Waybar para que cambie el icono al momento (custom/modo-pensando, señal 10)
trap 'pkill -RTMIN+10 -x waybar' EXIT

# Anclado (^): sin eso coincidía con cualquier proceso que citara este texto, y al desactivar lo mataba
pids=$(pgrep -f "^systemd-inhibit --who=$tag")

if [[ -n "$pids" ]]; then
    kill $pids
    notify-send -u low -i "$icon_off" "Modo pensando" "Desactivado: vuelven el bloqueo, el apagado de pantalla y la suspensión"
else
    setsid -f systemd-inhibit --who="$tag" --what=idle:sleep:handle-lid-switch \
        --why="Claude Code trabajando" --mode=block sleep infinity >/dev/null 2>&1
    sleep 0.3
    if pgrep -f "^systemd-inhibit --who=$tag" >/dev/null; then
        notify-send -u low -i "$icon_on" "Modo pensando" "Activado: sin bloqueo, sin apagar pantalla y sin suspensión"
    else
        notify-send -u normal -i "$notif" "Modo pensando" "No se pudo activar el inhibidor"
        exit 1
    fi
fi
