# ------------------------------------------------------------------------------
# TEMA CRISTAL: Catppuccin Mocha con el acento de Wallust, en varias formas.
#
#   usuario IP · carpeta · rama y cambios
#   hora ❯                                      entorno · duración · ✔/✘
#
# Formas: «estilo» las enseña todas y «estilo suave» cambia a una (se guarda en custom/cristal-estilo).
# Colores: custom/paleta.zsh. Para volver al tema anterior: ZSH_THEME="1mitema".
# ------------------------------------------------------------------------------
setopt prompt_subst
zmodload -F zsh/datetime p:EPOCHSECONDS p:EPOCHREALTIME
# El entorno virtual lo enseña el tema (a la derecha), no el script activate
export VIRTUAL_ENV_DISABLE_PROMPT=1

CRISTAL_DURACION_MIN=3      # segundos a partir de los que se enseña lo que ha tardado
typeset -g _CR_IP= _CR_T0= _CR_VENV= _CR_DER=$'\ue0b4' _CR_BARRA=$'\ue0bc' _CR_CONTRA=$'\ue0b8' _CR_FINA='│' _CR_USUARIO=$'\uf007' _CR_RED=$'\U000f0a5f' _CR_HORA=$'\U000f0954'
typeset -g _CR_CARPETA=$'\uf07c' _CR_RAMA=$'\ue0a0' _CR_RELOJ=$'\U000f051b' _CR_PY=$'\ue73c'
typeset -g _CR_L1= _CR_L2= _CR_CIERRE= _CR_SEP=
typeset -gi _CR_IP_TS=0 _CR_FIJO=0 _CR_FIN=0 _CR_LARGO=0

# Función matemática: columnas para la carpeta. Se calcula al dibujar, cuando ya se sabe lo que ocupa git
_cristal_sitio() {
    local -i git=${${_OMZ_ASYNC_OUTPUT[_cristal_git]-}%%:*}
    (( git = COLUMNS - _CR_FIJO - git, git < 8 ? 8 : git ))
}
functions -M _cristal_sitio 0 0
# Lo mismo para los bordes de «marco»: rayas que ocupan los tramos de la carpeta y de git en este momento
_cristal_raya_carpeta() {
    local -i sitio=$(( _cristal_sitio() ))
    (( (_CR_LARGO < sitio ? _CR_LARGO : sitio) + 4 ))      # el texto, el icono y tres espacios
}
_cristal_raya_git() { local -i git=${${_OMZ_ASYNC_OUTPUT[_cristal_git]-}%%:*}; (( git - 3 )) }
functions -M _cristal_raya_carpeta 0 0
functions -M _cristal_raya_git 0 0
# Y para «esquinas»: ancho interior del recuadro, y lo que mide cada esquina (un cuarto, entre 3 y 8)
_cristal_caja() {
    local -i git=${${_OMZ_ASYNC_OUTPUT[_cristal_git]-}%%:*}
    (( _CR_FIJO - 7 + _cristal_raya_carpeta() + (git ? git - _CR_FIN : 0) ))
}
_cristal_esquina() { local -i n=$(( _cristal_caja() / 4 )); (( n < 3 ? 3 : n > 8 ? 8 : n )) }
functions -M _cristal_caja 0 0
functions -M _cristal_esquina 0 0

# IP local, con caché de 15 s para no lanzar ip en cada prompt
_cristal_ip() {
    (( EPOCHSECONDS - _CR_IP_TS >= 15 )) || return 0
    local -a ruta=(${=$(ip -4 route get 1.1.1.1 2>/dev/null)})
    local -i i=${ruta[(i)src]}
    _CR_IP=${ruta[i+1]} _CR_IP_TS=$EPOCHSECONDS
}

# --- FORMAS -------------------------------------------------------------------
# Cada una es una función _cr_<estilo> <pieza> <color> <cabeza> <texto> que deja la pieza en REPLY.
# Todas empiezan rectas; el nombre acaba en / y la hora, debajo y con el mismo ancho, en \ ; el final es redondo.
# Piezas: quien (cabeza = nombre, texto = IP) · carpeta · git (cabeza = icono) · hora · cierre (si no hay git)
typeset -ga CRISTAL_ESTILOS=(marco esquinas hueco borde filo limpio suave cadena solido pildoras)
typeset -g  CRISTAL_ESTILO= _CR_ARCHIVO="$ZSH_CUSTOM/cristal-estilo"
[[ -r $_CR_ARCHIVO ]] && read -r CRISTAL_ESTILO < $_CR_ARCHIVO
(( ${CRISTAL_ESTILOS[(Ie)$CRISTAL_ESTILO]} )) || CRISTAL_ESTILO=marco

# esquinas: recuadro abierto (solo las esquinas, con hueco en medio) y un icono por módulo en vez de divisores
_cr_esquinas() {
    case $1 in
        quien)       REPLY="%F{$ACENTO}│ %F{$2}$_CR_USUARIO %B$3%b${4:+   %F{$MOCHA[teal]\}$_CR_RED %F{$MOCHA[subtext0]\}$4}" ;;
        carpeta|git) REPLY="   %F{$2}$3 %F{$MOCHA[text]}$4"
                     [[ $1 == git ]] && REPLY+=" %F{$ACENTO}│" ;;
        hora)        REPLY="%F{$ACENTO}╰ %F{$MOCHA[lavender]}$_CR_HORA %F{$MOCHA[text]}$4" ;;
        cierre)      REPLY=" %F{$ACENTO}│" ;;
    esac
}
# hueco: los módulos, con su icono, en los huecos del propio borde; solo dos líneas
_cr_hueco() {
    case $1 in
        quien)       REPLY="%F{$ACENTO}╭─ %F{$2}$_CR_USUARIO %B$3%b %F{$ACENTO}─${4:+ %F{$MOCHA[teal]\}$_CR_RED %F{$MOCHA[subtext0]\}$4 %F{$ACENTO\}─}" ;;
        carpeta|git) REPLY=" %F{$2}$3 %F{$MOCHA[text]}$4 %F{$ACENTO}─" ;;
        hora)        REPLY="%F{$ACENTO}╰─ %F{$MOCHA[lavender]}$_CR_HORA %F{$MOCHA[text]}$4 %F{$ACENTO}─" ;;
        cierre)      REPLY= ;;
    esac
}
# marco: como borde, con los módulos de arriba dentro de un recuadro del color de acento (lo cierra _cristal_montar)
_cr_marco() {
    local b=" %F{$ACENTO}$_CR_FINA"
    case $1 in
        quien)   REPLY="%F{$ACENTO}│ %F{$2}%B$3%b${4:+$b %F{$MOCHA[subtext0]\}$4}" ;;
        carpeta) REPLY="$b %F{$2}$3 %F{$MOCHA[text]}$4" ;;
        git)     REPLY="$b %F{$2}$3 %F{$MOCHA[text]}$4 %F{$ACENTO}│" ;;
        hora)    REPLY="  %F{$MOCHA[text]}$4 %F{$ACENTO}$_CR_FINA" ;;
        cierre)  REPLY=" %F{$ACENTO}│" ;;
    esac
}
# borde: transparente, solo divisores finos entre módulos, en el color de acento
_cr_borde() {
    local b="%F{$ACENTO}$_CR_FINA"
    case $1 in
        quien)   REPLY="%F{$2}%B$3%b $b${4:+ %F{$MOCHA[subtext0]\}$4 $b}" ;;
        carpeta) REPLY=" %F{$2}$3 %F{$MOCHA[text]}$4 $b" ;;
        git)     REPLY=" %F{$2}$3 %F{$MOCHA[text]}$4 $b" ;;
        hora)    REPLY="%F{$MOCHA[text]}$4 %F{$ACENTO}$_CR_FINA" ;;
        cierre)  REPLY= ;;
    esac
}
# filo: como borde, con una línea del mismo color por debajo de cada módulo
_cr_filo() {
    # color del subrayado aparte del texto (SGR 58); se repite tras %b, que puede reiniciarlo
    local c="%{"$'\e'"[58:2::$(( 16#${ACENTO[2,3]} )):$(( 16#${ACENTO[4,5]} )):$(( 16#${ACENTO[6,7]} ))m%}"
    local b="%u%F{$ACENTO}$_CR_FINA"
    case $1 in
        quien)   REPLY="%U$c%F{$2}%B$3%b%U$c $b${4:+%U$c %F{$MOCHA[subtext0]\}$4 $b}" ;;
        carpeta|git) REPLY="%U$c %F{$2}$3 %F{$MOCHA[text]}$4 $b" ;;
        hora)    REPLY="%U$c%F{$MOCHA[text]}$4 %u%F{$ACENTO}$_CR_FINA" ;;
        cierre)  REPLY= ;;
    esac
}
# limpio: sin cajas, como waybar; solo iconos de color y texto
_cr_limpio() {
    case $1 in
        quien)       REPLY="%F{$2}%B$3%b${4:+ %F{$MOCHA[overlay2]\}$4}" ;;
        carpeta|git) REPLY="  %F{$2}$3 %F{$MOCHA[text]}$4" ;;
        hora)        REPLY="%F{$MOCHA[overlay2]}$4" ;;
        cierre)      REPLY= ;;
    esac
}
# suave: el nombre en color y el resto en una sola cápsula gris, con separadores finos
_cr_suave() {
    local s=$MOCHA[surface0]
    case $1 in
        quien)       REPLY="%K{$2}%F{$MOCHA[crust]} %B$3%b %K{$s}%F{$2}$_CR_BARRA${4:+%F{$MOCHA[subtext0]\} $4}"
                     _CR_SEP=${4:+" %F{$MOCHA[surface2]}│"} ;;
        carpeta)     REPLY="$_CR_SEP %F{$2}$3 %F{$MOCHA[text]}$4" ;;
        git)         REPLY=" %F{$MOCHA[surface2]}│ %F{$2}$3 %F{$MOCHA[text]}$4%k%F{$s}$_CR_DER" ;;
        hora)        REPLY="%K{$MOCHA[surface1]}%F{$MOCHA[text]} $4 %k%F{$MOCHA[surface1]}$_CR_CONTRA" ;;
        cierre)      REPLY="%k%F{$s}$_CR_DER" ;;
    esac
}
# cadena: el nombre en color y grises encadenados de oscuro a claro, como la derecha de la barra de tmux
_cr_cadena() {
    local a=$MOCHA[surface0] b=$MOCHA[surface1] c=$MOCHA[surface2]
    case $1 in
        quien)   REPLY="%K{$2}%F{$MOCHA[crust]} %B$3%b "; _CR_SEP="%F{$2}$_CR_BARRA"
                 [[ -n $4 ]] && REPLY+="%K{$a}$_CR_SEP%F{$MOCHA[subtext0]} $4 " _CR_SEP="%F{$a}$_CR_DER" ;;
        carpeta) REPLY="%K{$b}$_CR_SEP %F{$2}$3 %F{$MOCHA[text]}$4 " ;;
        git)     REPLY="%K{$c}%F{$b}$_CR_DER %F{$2}$3 %F{$MOCHA[text]}$4%k%F{$c}$_CR_DER" ;;
        hora)    REPLY="%K{$b}%F{$MOCHA[text]} $4 %k%F{$b}$_CR_CONTRA" ;;
        cierre)  REPLY="%k%F{$b}$_CR_DER" ;;
    esac
}
# solido: todo a color y encadenado
_cr_solido() {
    local m=$MOCHA[mauve] n=$MOCHA[crust] i=$MOCHA[lavender]
    case $1 in
        quien)   REPLY="%K{$2}%F{$n} %B$3%b "; _CR_SEP="%F{$2}$_CR_BARRA"
                 [[ -n $4 ]] && REPLY+="%K{$i}$_CR_SEP%F{$n} $4 " _CR_SEP="%F{$i}$_CR_DER" ;;
        carpeta) REPLY="%K{$m}$_CR_SEP%F{$n} $3 $4 " ;;
        # sobre color, los contadores van en oscuro
        git)     REPLY="%K{$2}%F{$m}$_CR_DER%F{$n} $3 ${4//\%F\{\#[[:xdigit:]]#\}/}%k%F{$2}$_CR_DER" ;;
        hora)    REPLY="%K{$m}%F{$n} $4 %k%F{$m}$_CR_CONTRA" ;;
        cierre)  REPLY="%k%F{$m}$_CR_DER" ;;
    esac
}
# pildoras: módulos sueltos, con cabeza de color y cuerpo gris, como las ventanas de tmux
_cr_pildoras() {
    local s=$MOCHA[surface0]
    case $1 in
        quien)  REPLY="%K{$2}%F{$MOCHA[crust]} %B$3%b "
                [[ -n $4 ]] && REPLY+="%K{$s}%F{$2}$_CR_BARRA%F{$MOCHA[text]} $4%k%F{$s}$_CR_DER" || REPLY+="%k%F{$2}$_CR_BARRA" ;;
        cierre) REPLY= ;;
        hora)   REPLY="%K{$MOCHA[surface1]}%F{$MOCHA[text]} $4 %k%F{$MOCHA[surface1]}$_CR_CONTRA" ;;
        *)      REPLY=" %K{$2}%F{$MOCHA[crust]} $3 %K{$s}%F{$MOCHA[text]} $4%k%F{$s}$_CR_DER" ;;
    esac
}

# Deja en REPLY las columnas que ocupa una pieza ya montada
_cristal_ancho() {
    local t=${1//\%\%/x}
    t=${t//\%\{[^\}]#\%\}/}                     # secuencias %{…%}
    t=${t//\%([FK]\{[^\}]#\}|[kfbBuU])/}; REPLY=$#t
}

# _cristal_montar <color> <nombre> <ip> <hora>: deja en _CR_L1 los módulos y en _CR_L2 la línea de escribir.
# La carpeta (recortada por la izquierda para que todo quepa) y git se resuelven al dibujar.
_cristal_montar() {
    local REPLY forma=$CRISTAL_ESTILO; local -i fijo=1
    [[ $forma == (marco|esquinas) ]] && (( COLUMNS < 50 )) && forma=borde      # no hay sitio para el recuadro
    _cr_$forma quien $1 $2 $3; _CR_L1=$REPLY
    _cristal_ancho $REPLY; (( fijo += REPLY ))
    _cr_$forma carpeta $MOCHA[mauve] $_CR_CARPETA x; _cristal_ancho $REPLY; (( fijo += REPLY - 1 ))
    _cr_$forma carpeta $MOCHA[mauve] $_CR_CARPETA '%$(( _cristal_sitio() ))<…<%~%<<'; _CR_L1+=$REPLY
    _cr_$forma cierre; _CR_CIERRE=$REPLY; _cristal_ancho "$REPLY"; _CR_FIN=$REPLY; (( fijo += REPLY ))
    _CR_L1+='${${_OMZ_ASYNC_OUTPUT[_cristal_git]#*:}:-$_CR_CIERRE}%k%f'; _CR_FIJO=$fijo
    local carpeta=${(%):-%~}; _CR_LARGO=${(m)#carpeta}
    if [[ $forma == esquinas ]]; then
        local e='${(l:$(( _cristal_esquina() ))::─:):-}' h='${(l:$(( _cristal_caja() - 2 * _cristal_esquina() )):):-}'
        _CR_L1="%F{$ACENTO}╭$e$h$e╮"$'\n'"$_CR_L1"$'\n'"%F{$ACENTO}├$e$h$e╯%f"
    elif [[ $forma == marco ]]; then
        # Los divisores nacen del borde (┬ ┴); el del nombre lo atraviesa (┼) y baja hasta la hora
        local n=${(l:$#2+2::─:):-} ip=${3:+${(l:$#3+2::─:):-}} c='${(l:$(( _cristal_raya_carpeta() ))::─:):-}'
        local g='${${_OMZ_ASYNC_OUTPUT[_cristal_git]-}:+@${(l:$(( _cristal_raya_git() ))::─:):-}}'
        _CR_L1="%F{$ACENTO}┌$n┬${ip:+$ip┬}$c${g/@/┬}┐"$'\n'"$_CR_L1"$'\n'"%F{$ACENTO}└$n┼${ip:+$ip┴}$c${g/@/┴}┘%f"
    fi
    # La hora ocupa lo mismo que el nombre, para que las dos líneas casen. Si es más larga («16:19» con un nombre de 4),
    # no se recorta: gasta un espacio de delante, si lo hay
    local -i ancho=$(( $#2 > $#4 ? $#2 : $#4 ))
    _cr_$forma hora '' '' ${(l:$ancho:)4}
    (( $#4 > $#2 )) && REPLY=${REPLY# }; _CR_L2="$REPLY%f"
}

# estilo: enseña las formas · estilo <nombre>: la cambia aquí y en las terminales nuevas
estilo() {
    emulate -L zsh -o extended_glob -o prompt_subst
    if [[ -n $1 ]]; then
        (( ${CRISTAL_ESTILOS[(Ie)$1]} )) || { print -ru2 -- "No existe «$1». Hay: $CRISTAL_ESTILOS"; return 1 }
        CRISTAL_ESTILO=$1; print -r -- $1 >| $_CR_ARCHIVO
        _OMZ_ASYNC_OUTPUT[_cristal_git]=
        return
    fi
    local puesto=$CRISTAL_ESTILO CRISTAL_ESTILO REPLY pieza _CR_L1 _CR_L2 _CR_CIERRE _CR_SEP
    local -i _CR_FIJO _CR_FIN _CR_LARGO; local -A _OMZ_ASYNC_OUTPUT
    for CRISTAL_ESTILO in $CRISTAL_ESTILOS; do
        _cr_$CRISTAL_ESTILO quien $ACENTO x
        _cr_$CRISTAL_ESTILO git $MOCHA[peach] $_CR_RAMA "main %F{$MOCHA[green]}+1 %F{$MOCHA[peach]}~2 %F{$MOCHA[sky]}⇡1"
        pieza=$REPLY; _cristal_ancho $pieza; _OMZ_ASYNC_OUTPUT[_cristal_git]="$REPLY:$pieza"
        _cristal_montar $ACENTO ${(%):-%n} "$_CR_IP" ${(%):-%T}
        print; print -P -- "%F{$MOCHA[overlay2]}estilo %B$CRISTAL_ESTILO%b${${(M)CRISTAL_ESTILO:#$puesto}:+   (el de ahora)}%f"
        print -P -- "$_CR_L1"; print -P -- "$_CR_L2 %F{$MOCHA[mauve]}❯%f"
    done
    print
}
(( $+functions[compdef] )) && compdef "_arguments '1:estilo:($CRISTAL_ESTILOS)'" estilo

# Git, en segundo plano (nunca frena el prompt) y con una sola llamada:
#   verde: limpio · melocotón: con cambios · rojo: conflictos
#   +preparados ~modificados ✖conflictos ⇡por subir ⇣por bajar ≡guardados (stash)
# Los archivos sin seguimiento no se miran (DISABLE_UNTRACKED_FILES_DIRTY).
# Escribe «ancho:pieza»: con el ancho, el prompt sabe cuánto le queda a la carpeta.
_cristal_git() {
    emulate -L zsh -o extended_glob
    local -a op=(); [[ $DISABLE_UNTRACKED_FILES_DIRTY == true ]] && op=(-uno)
    local linea rama oid REPLY color extra
    local -i mas=0 mod=0 con=0 nue=0 sube=0 baja=0 pila=0 max
    while IFS= read -r linea; do
        case $linea in
            '# branch.oid '*)  oid=${${linea#\# branch.oid }[1,7]} ;;
            '# branch.head '*) rama=${linea#\# branch.head } ;;
            '# branch.ab '*)   sube=${${linea#*+}%% *} baja=${linea##*-} ;;
            '# stash '*)       pila=${linea#\# stash } ;;
            [12]' '*)          [[ $linea[3] != . ]] && (( mas++ )); [[ $linea[4] != . ]] && (( mod++ )) ;;
            'u '*)             (( con++ )) ;;
            '? '*)             (( nue++ )) ;;
        esac
    done < <(GIT_OPTIONAL_LOCKS=0 command git status --porcelain=v2 --branch --show-stash $op 2>/dev/null)
    [[ -n $rama ]] || return 0
    [[ $rama == '(detached)' ]] && rama=$oid
    (( max = COLUMNS / 4, max = max > 32 ? 32 : max < 10 ? 10 : max ))
    (( $#rama > max )) && rama="${rama[1,max-1]}…"

    color=$MOCHA[green]
    (( mas + mod + nue )) && color=$MOCHA[peach]
    (( con )) && color=$MOCHA[red]
    (( mas ))  && extra+=" %F{$MOCHA[green]}+$mas"
    (( mod ))  && extra+=" %F{$MOCHA[peach]}~$mod"
    (( nue ))  && extra+=" %F{$MOCHA[sky]}?$nue"
    (( con ))  && extra+=" %F{$MOCHA[red]}✖$con"
    (( sube )) && extra+=" %F{$MOCHA[sky]}⇡$sube"
    (( baja )) && extra+=" %F{$MOCHA[sky]}⇣$baja"
    (( pila )) && extra+=" %F{$MOCHA[subtext0]}≡$pila"
    local forma=$CRISTAL_ESTILO; [[ $forma == (marco|esquinas) ]] && (( COLUMNS < 50 )) && forma=borde
    _cr_$forma git $color $_CR_RAMA "${rama//\%/%%}$extra"
    local pieza=$REPLY; _cristal_ancho $pieza
    print -rn -- "$REPLY:$pieza"
}
_omz_register_handler _cristal_git
# Al cambiar de carpeta, fuera la rama de la anterior
_cristal_chpwd() { [[ -n ${_OMZ_ASYNC_OUTPUT[_cristal_git]-} ]] && _OMZ_ASYNC_OUTPUT[_cristal_git]= }

_cristal_preexec() { _CR_T0=$EPOCHREALTIME }

_cristal_precmd() {
    local -i codigo=$?
    emulate -L zsh -o extended_glob
    local REPLY derecha= quien=${(%):-%n} hora=${(%):-%T} color
    _acento_cargar
    _cristal_ip

    # --- Derecha: entorno virtual, duración y resultado de la última orden
    _CR_VENV=${${VIRTUAL_ENV:-$CONDA_PREFIX}:t}
    [[ $_CR_VENV == (.venv|venv|env) ]] && _CR_VENV=${${VIRTUAL_ENV:-$CONDA_PREFIX}:h:t}
    _CR_VENV=${_CR_VENV//\%/%%}
    [[ -n $_CR_VENV ]] && derecha+=" %F{$MOCHA[yellow]}$_CR_PY "'${_CR_VENV}'
    if [[ -n $_CR_T0 ]]; then
        local -i s=$(( EPOCHREALTIME - _CR_T0 ))
        if (( s >= CRISTAL_DURACION_MIN )); then
            derecha+=" %F{$MOCHA[overlay2]}$_CR_RELOJ "
            (( s >= 3600 )) && derecha+="$(( s / 3600 ))h "
            (( s >= 60 ))   && derecha+="$(( s / 60 % 60 ))m "
            derecha+="$(( s % 60 ))s"
        fi
        (( codigo )) && derecha+=" %F{$MOCHA[red]}✘ $codigo" || derecha+=" %F{$MOCHA[green]}✔"
    fi
    _CR_T0=
    RPROMPT="${derecha# }%f"

    # --- Izquierda. Por SSH, el nombre lleva la máquina y va en melocotón; root, en rojo
    color=$ACENTO
    [[ -n $SSH_CONNECTION ]] && { color=$MOCHA[peach]; quien+="@${(%):-%m}" }
    (( EUID )) || color=$MOCHA[red]
    # La IP se quita si la ventana es estrecha
    local ip=$_CR_IP; (( COLUMNS < 80 )) && ip=
    _cristal_montar $color $quien "$ip" $hora
    # Marca OSC 133 de inicio de orden para tmux (C-a k/j y C-a y)
    local marca=; [[ -n $TMUX ]] && marca=$'%{\e]133;A\e\\%}'
    PROMPT="
$marca$_CR_L1
$_CR_L2 %(?.%F{$MOCHA[mauve]}.%F{$MOCHA[red]})❯%f "
}

autoload -Uz add-zsh-hook
add-zsh-hook precmd  _cristal_precmd
add-zsh-hook preexec _cristal_preexec
add-zsh-hook chpwd   _cristal_chpwd
