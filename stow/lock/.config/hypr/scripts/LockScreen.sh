#!/usr/bin/env bash
# For Hyprlock
#pidof hyprlock || hyprlock -q

# Bloquear primero; el tiempo (Waybar/hyprlock) se refresca después en segundo plano
if pgrep -x hypridle >/dev/null; then
    loginctl lock-session
elif ! pidof hyprlock >/dev/null; then
    # Quien atiende a loginctl es hypridle: si no está en marcha, se bloquea directamente (mismo lock_cmd)
    "$HOME/.config/hypr/scripts/HyprlockMonitor.sh"
    setsid -f hyprlock >/dev/null 2>&1
fi

setsid -f "$HOME/.config/waybar/scripts/clima.py" --forzar >/dev/null 2>&1
