#!/usr/bin/env bash
# Alterna la salida del portátil entre altavoz y auriculares (clic central del módulo pulseaudio).
# En el UCM de sof-hda-dsp son dos perfiles exclusivos de la misma tarjeta, no dos puertos:
# hay que cambiar el perfil y después fijar el sink por defecto, porque si no WirePlumber
# puede elegir el HDMI del monitor. Al pasar al altavoz desactiva «Auto-Mute Mode» (automute_off.py).

iDIR="$HOME/.config/swaync/icons"

notify() {
    notify-send -e -u low -h string:x-canonical-private-synchronous:volume_notif \
        -h boolean:SWAYNC_BYPASS_DND:true -i "$1" "$2" "$3"
}

# Tarjeta que tenga los dos perfiles HiFi (Speaker y Headphones)
read -r card perfil_altavoz perfil_auris activo auris_disp < <(
    pactl -f json list cards | jq -r '
        .[] | select(.profiles | keys | any(test("Speaker")) and any(test("Headphones")))
        | [ .name,
            (.profiles | keys[] | select(test("^HiFi.*Speaker"))),
            (.profiles | keys[] | select(test("^HiFi.*Headphones"))),
            .active_profile,
            (.ports["[Out] Headphones"].availability // "") ]
        | map(@base64) | join(" ")' | head -n1
)
[[ -n "$card" ]] || { notify "$iDIR/volume-mute.png" "Salida de audio" "No encuentro la tarjeta del portátil"; exit 1; }
dec() { base64 -d <<<"$1"; }
card=$(dec "$card"); perfil_altavoz=$(dec "$perfil_altavoz"); perfil_auris=$(dec "$perfil_auris")
activo=$(dec "$activo"); auris_disp=$(dec "$auris_disp")

if [[ "$activo" == "$perfil_auris" ]]; then
    destino="$perfil_altavoz"; patron="__Speaker__sink"
    icono="$iDIR/volume-high.png"; texto="Altavoz del portátil"
else
    if [[ "$auris_disp" == "not available" ]]; then
        notify "$iDIR/headphones.png" "Salida de audio" "No hay auriculares conectados"
        exit 0
    fi
    destino="$perfil_auris"; patron="__Headphones__sink"
    icono="$iDIR/headphones.png"; texto="Auriculares (jack)"
fi

# Sin esto el altavoz sigue mudo con el jack puesto si el ajuste no se guardó con alsactl
[[ "$destino" == "$perfil_altavoz" ]] && python3 -I "$HOME/.config/waybar/scripts/automute_off.py"

pactl set-card-profile "$card" "$destino" || exit 1

# El sink nuevo tarda unos milisegundos en aparecer
for _ in {1..20}; do
    sink=$(pactl list sinks short | awk -v p="$patron" '$2 ~ p {print $2; exit}')
    [[ -n "$sink" ]] && break
    sleep 0.05
done
[[ -n "$sink" ]] && pactl set-default-sink "$sink"

notify "$icono" "Salida de audio" "$texto"
