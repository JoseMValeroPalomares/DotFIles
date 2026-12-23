# ------------------------------------------------------------------------------
# PALETA COMÚN: Catppuccin Mocha (como tmux, bat y waybar) + acento de Wallust
# La usan el tema cristal, ls/lsd, el resaltado de sintaxis, las sugerencias y fzf.
# oh-my-zsh lo carga solo (custom/*.zsh), antes del tema.
# ------------------------------------------------------------------------------
typeset -gA MOCHA=(
    crust    '#11111b'   surface0 '#313244'   surface1 '#45475a'   surface2 '#585b70'
    overlay1 '#7f849c'   overlay2 '#9399b2'   subtext0 '#a6adc8'   text     '#cdd6f4'
    red      '#f38ba8'   maroon   '#eba0ac'   peach    '#fab387'   yellow   '#f9e2af'
    green    '#a6e3a1'   teal     '#94e2d5'   sky      '#89dceb'   blue     '#89b4fa'
    lavender '#b4befe'   mauve    '#cba6f7'   pink     '#f5c2e7'   rosewater '#f5e0dc'
)

# --- Acento: el mismo que kitty saca de Wallust (cursor_trail_color) ----------
# Se relee solo si el archivo cambia: al cambiar de fondo, las terminales abiertas
# lo cogen en el siguiente prompt. Sin Wallust, azul de Mocha.
zmodload -F zsh/stat b:zstat
typeset -g  ACENTO=$MOCHA[blue] FZF_COLORES=
typeset -g  _ACENTO_ARCHIVO="$HOME/.config/kitty/wallust-accents.conf" _ACENTO_FECHA=

# Deja en REPLY el color, aclarado lo justo para leer texto oscuro encima (contraste ≥ 5:1)
_acento_legible() {
    emulate -L zsh
    local -i r=$(( 16#${1[2,3]} )) g=$(( 16#${1[4,5]} )) b=$(( 16#${1[6,7]} ))
    # luminancia relativa con gamma 2; el texto (#11111b) ronda 0,006
    while (( (0.2126*r*r + 0.7152*g*g + 0.0722*b*b) / 65025.0 < 0.26 )); do
        (( r += (255 - r) / 10 + 1, g += (255 - g) / 10 + 1, b += (255 - b) / 10 + 1 ))
    done
    printf -v REPLY '#%02x%02x%02x' $r $g $b
}

_acento_cargar() {
    emulate -L zsh -o extended_glob
    local -a fecha; local linea REPLY antes=$FZF_COLORES
    zstat -A fecha +mtime -- $_ACENTO_ARCHIVO 2>/dev/null || fecha=(0)
    [[ $fecha[1] == $_ACENTO_FECHA ]] && return
    _ACENTO_FECHA=$fecha[1]
    if (( fecha[1] )); then
        while read -r linea; do
            [[ $linea == cursor_trail_color[[:space:]]##(#b)(\#[[:xdigit:]](#c6))* ]] || continue
            _acento_legible $match[1]; ACENTO=$REPLY; break
        done < $_ACENTO_ARCHIVO
    fi
    FZF_COLORES="--color=fg:$MOCHA[text],fg+:$MOCHA[text],bg+:$MOCHA[surface0],hl:$MOCHA[mauve],hl+:$MOCHA[mauve],query:$MOCHA[text] \
--color=info:$MOCHA[overlay2],prompt:$MOCHA[mauve],pointer:$ACENTO,marker:$MOCHA[green],spinner:$MOCHA[mauve] \
--color=header:$MOCHA[subtext0],border:$ACENTO,separator:$MOCHA[surface1],scrollbar:$ACENTO,gutter:-1"
    [[ -n $antes && -n $FZF_DEFAULT_OPTS ]] && FZF_DEFAULT_OPTS=${FZF_DEFAULT_OPTS/"$antes"/$FZF_COLORES}
    return 0
}
_acento_cargar

# --- ls / lsd / menú de Tab ---------------------------------------------------
() {
    emulate -L zsh
    local REPLY k e; local -A sgr
    for k in ${(k)MOCHA}; do
        sgr[$k]="38;2;$(( 16#${MOCHA[$k][2,3]} ));$(( 16#${MOCHA[$k][4,5]} ));$(( 16#${MOCHA[$k][6,7]} ))"
    done
    local -a c=(
        "rs=0" "di=1;$sgr[blue]" "ln=$sgr[teal]" "or=$sgr[red]" "mi=$sgr[red]" "ex=1;$sgr[green]"
        "pi=$sgr[yellow]" "so=$sgr[pink]" "do=$sgr[pink]" "bd=$sgr[peach]" "cd=$sgr[peach]"
        "su=1;$sgr[red]" "sg=1;$sgr[red]" "tw=1;$sgr[sky]" "ow=1;$sgr[sky]" "st=1;$sgr[sky]"
    )
    for e in 7z bz2 deb gz jar rar rpm tar tgz xz zip zst iso;            do c+=("*.$e=$sgr[maroon]"); done
    for e in avif bmp gif ico jpeg jpg png svg webp xcf;                  do c+=("*.$e=$sgr[pink]"); done
    for e in avi mkv mov mp4 webm flac m4a mp3 ogg opus wav;              do c+=("*.$e=$sgr[mauve]"); done
    for e in doc docx epub md odt pdf ppt pptx tex txt xls xlsx;          do c+=("*.$e=$sgr[rosewater]"); done
    for e in conf css env ini json jsonc lock rasi toml yaml yml;         do c+=("*.$e=$sgr[yellow]"); done
    for e in bak log old orig pacnew pacsave part swp tmp;                do c+=("*.$e=$sgr[overlay1]"); done
    export LS_COLORS="${(j.:.)c}"
}

# --- Mientras escribes: sugerencias y resaltado de sintaxis -------------------
ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE="fg=$MOCHA[overlay1]"
typeset -gA ZSH_HIGHLIGHT_STYLES
ZSH_HIGHLIGHT_STYLES+=(
    unknown-token                 "fg=$MOCHA[red]"
    command                       "fg=$MOCHA[green]"
    builtin                       "fg=$MOCHA[green]"
    function                      "fg=$MOCHA[green]"
    alias                         "fg=$MOCHA[green]"
    suffix-alias                  "fg=$MOCHA[green]"
    global-alias                  "fg=$MOCHA[teal]"
    hashed-command                "fg=$MOCHA[green]"
    arg0                          "fg=$MOCHA[green]"
    precommand                    "fg=$MOCHA[peach],bold"
    reserved-word                 "fg=$MOCHA[mauve]"
    commandseparator              "fg=$MOCHA[mauve]"
    redirection                   "fg=$MOCHA[mauve]"
    autodirectory                 "fg=$MOCHA[blue],underline"
    path                          "fg=$MOCHA[blue]"
    path_prefix                   "fg=$MOCHA[blue]"
    globbing                      "fg=$MOCHA[peach]"
    history-expansion             "fg=$MOCHA[peach]"
    single-hyphen-option          "fg=$MOCHA[lavender]"
    double-hyphen-option          "fg=$MOCHA[lavender]"
    single-quoted-argument        "fg=$MOCHA[yellow]"
    double-quoted-argument        "fg=$MOCHA[yellow]"
    dollar-quoted-argument        "fg=$MOCHA[yellow]"
    dollar-double-quoted-argument "fg=$MOCHA[pink]"
    back-double-quoted-argument   "fg=$MOCHA[pink]"
    back-dollar-quoted-argument   "fg=$MOCHA[pink]"
    back-quoted-argument-delimiter "fg=$MOCHA[mauve]"
    command-substitution-delimiter "fg=$MOCHA[mauve]"
    process-substitution-delimiter "fg=$MOCHA[mauve]"
    assign                        "fg=$MOCHA[text]"
    comment                       "fg=$MOCHA[overlay2]"
)
