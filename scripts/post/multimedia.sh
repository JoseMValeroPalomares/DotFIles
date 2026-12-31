#!/usr/bin/env bash
# Multimedia: PipeWire como servidor de audio del usuario y zoom suave de Loupe

post_multimedia() {
    local u
    for u in pipewire.socket pipewire-pulse.socket wireplumber.service; do
        enable_service --user "$u"
    done
    # Sin el .so Loupe abre igual, con el zoom a bloques de siempre
    local d="$HOME/.local/share/loupe-suave"
    run gcc -shared -fPIC -O2 "$d/loupe-suave.c" -o "$d/loupe-suave.so" || {
        log_warn "No se pudo compilar loupe-suave: Loupe ampliará sin suavizar"
        mark err "loupe: compilación de loupe-suave"
    }
}

if [[ ${BASH_SOURCE[0]} == "$0" && -z ${DOTFILES_LOADED:-} ]]; then
    DOTFILES=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)
    # shellcheck source=lib/load.sh
    source "$DOTFILES/lib/load.sh"
    standalone post_multimedia "$@"
fi
