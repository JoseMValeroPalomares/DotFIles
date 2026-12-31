#!/usr/bin/env bash
# Graba en vídeo una zona de la pantalla con el sonido del sistema (SUPER+ALT+S). La misma tecla para.
# En slurp: arrastra para elegir zona, un clic sobre una ventana la coge entera, Esc cancela.
# Codifica la gráfica Intel (H.264), sin despertar la NVIDIA.

# --- Configuración ---
dir="$(xdg-user-dir VIDEOS 2>/dev/null || echo "$HOME/Videos")/Grabaciones"
FPS=60
SOUND=true      # false = sin sonido
RENDER=$(realpath /dev/dri/by-path/pci-0000:00:02.0-render)   # la Intel; wf-recorder no la reconoce por el enlace
iDIR="$HOME/.config/swaync/icons"
TAG=string:x-canonical-private-synchronous:rec-notify

aviso() { notify-send -u low -h "$TAG" -i "$iDIR/picture.png" "$@"; }

# Ya hay una grabación: pararla (el guion que la empezó guarda y avisa)
if pkill -INT -x wf-recorder; then exit 0; fi
pidof -q slurp && exit 0

# Ventanas a la vista, para poder elegirlas con un clic (por nombre: los escritorios especiales no traen id)
visibles=$(hyprctl -j monitors | jq -c '[.[]|.activeWorkspace.name, .specialWorkspace.name|select(. != "")]')
zona=$(hyprctl -j clients | jq -r --argjson v "$visibles" \
    '.[]|select(.workspace.name as $w|$v|any(. == $w))|"\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"' | slurp) || exit 0
# Medidas pares: el H.264 las necesita y algunos reproductores fallan si no
IFS=', x' read -r x y w h <<<"$zona"
zona="$x,$y $((w / 2 * 2))x$((h / 2 * 2))"

mkdir -p "$dir"
printf -v file '%s/%(%Y-%m-%d_%H-%M-%S)T.mp4' "$dir" -1
audio=()
if [[ "$SOUND" == true ]] && salida=$(pactl get-default-sink 2>/dev/null) && [[ -n "$salida" ]]; then
    audio=(--audio="$salida.monitor")
fi

aviso -t 1200 "Grabando" "SUPER+ALT+S para parar"
sleep 1.5       # que el aviso no salga en el vídeo
LIBVA_DRIVER_NAME=iHD wf-recorder -y -g "$zona" -r "$FPS" -c h264_vaapi -d "$RENDER" "${audio[@]}" -f "$file" >/dev/null 2>&1
if [[ ! -s "$file" ]]; then
    rm -f "$file"
    notify-send -h "$TAG" -i "$HOME/.config/swaync/images/error.png" "Grabación" "No se ha podido grabar"
    exit 1
fi
wl-copy -t text/uri-list "file://$file"   # se puede pegar en Discord, Thunar…
mini="${XDG_RUNTIME_DIR:-/tmp}/grabacion-mini.png"      # un fotograma para el aviso; si falla, sale sin él
rm -f "$mini"
timeout 5 ffmpeg -v error -y -i "$file" -frames:v 1 -vf "scale=550:-2" "$mini" </dev/null 2>/dev/null
case "$(timeout 10 notify-send -t 10000 -h "$TAG" -i "$iDIR/picture.png" -A abrir=Abrir -A borrar=Borrar \
    "Grabación guardada" "$(du -h "$file" | cut -f1) · copiada para pegar<img src=\"$mini\" alt=\"\"/>")" in
    abrir) xdg-open "$file" >/dev/null 2>&1 & ;;
    borrar) rm -f "$file" ;;
esac
