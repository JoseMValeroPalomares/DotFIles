#!/usr/bin/env bash
# Teclas multimedia con playerctl: --nxt | --prv | --pause | --stop

music_icon="$HOME/.config/swaync/icons/music.png"

# Todas las notificaciones de música se sustituyen entre sí (no se apilan)
notify() { notify-send -e -u low -h string:x-canonical-private-synchronous:media -i "$music_icon" "$@"; }

# swaync interpreta marcado en el cuerpo: escapar & < > del artista (el título va tal cual)
escape() { local s=${1//&/\&amp;}; s=${s//</\&lt;}; printf '%s' "${s//>/\&gt;}"; }  # \& : en bash 5.2 un & suelto = texto encontrado

# Estado, título, artista y carátula en una sola llamada a playerctl
show_music_notification() {
    local status title artist art cover
    IFS=$'\x1f' read -r status title artist art < <(
        playerctl metadata --format $'{{status}}\x1f{{title}}\x1f{{artist}}\x1f{{mpris:artUrl}}' 2>/dev/null
    )
    # La carátula, si notifyd ya la bajó al empezar la canción (misma dirección y mismo nombre de archivo)
    if [[ "$art" == http* ]]; then
        art=${art/\/image\/ab67616d0000b273/\/image\/ab67616d00001e02}
        cover="${XDG_CACHE_HOME:-$HOME/.cache}/notifyd/covers/$(printf '%s' "$art" | sha1sum | cut -d' ' -f1)"
        [[ -f "$cover" ]] && music_icon="$cover"
    fi
    artist=$(escape "$artist")
    case "$status" in
        Playing) notify -- "${title:-Reproduciendo}" "${artist:-Reproduciendo}" ;;
        Paused)  notify -- "${title:-En pausa}" "En pausa${artist:+ · $artist}" ;;
    esac
}

# notifyd ya avisa de cada canción nueva, con su carátula: aquí solo hace falta si no está corriendo
track_changed() {
    systemctl --user --quiet is-active notifyd.service && return
    sleep 0.2  # el reproductor tarda un momento en publicar la pista nueva
    show_music_notification
}

case "$1" in
    --nxt)
        playerctl next
        track_changed
        ;;
    --prv)
        playerctl previous
        track_changed
        ;;
    --pause)
        playerctl play-pause
        sleep 0.1
        show_music_notification
        ;;
    --stop)
        playerctl stop
        notify "Reproducción detenida"
        ;;
    *)
        echo "Uso: $0 --nxt | --prv | --pause | --stop"
        exit 1
        ;;
esac
