#!/usr/bin/env bash
# Waybar: compila el puente de las tarjetas y avisa de dependencias opcionales

post_waybar() {
    local tarjetas="$HOME/.config/waybar/tarjetas"
    if [[ -f $tarjetas/Makefile ]] || ((DRY_RUN)); then
        log_info "Tarjetas de la barra: compilando el puente"
        run make -s -C "$tarjetas" || {
            log_warn "La compilación falló: Waybar funciona igual, con los tooltips normales"
            mark err "waybar: compilación de las tarjetas"
        }
    fi
    [[ -d $HOME/Projects/panel-maestro ]] ||
        log_warn "No está ~/Projects/panel-maestro: los módulos de agenda y captura rápida no harán nada"
    [[ -d $HOME/.config/hypr/scripts ]] ||
        log_warn "Sin el componente hyprland, varios módulos (volumen, wlogout, fondos) no funcionarán"
    return 0
}

if [[ ${BASH_SOURCE[0]} == "$0" && -z ${DOTFILES_LOADED:-} ]]; then
    DOTFILES=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)
    # shellcheck source=lib/load.sh
    source "$DOTFILES/lib/load.sh"
    standalone post_waybar "$@"
fi
