#!/usr/bin/env bash
# Un aviso de cada tipo, con los mismos campos que mandan los programas de verdad.
# Uso: test-notify.sh            todos
#      test-notify.sh nivel musica  solo esos grupos (nivel musica mensaje energia conexion archivo agenda sistema ajuste otro)
C="$HOME/.config/swaync"; ico="$C/icons"; img="$C/images"
sinc() { printf 'string:x-canonical-private-synchronous:%s' "$1"; }
n() { notify-send "$@" & sleep 0.15; }

nivel() {
    n -e -u low -h "$(sinc prueba-vol)" -c nivel -h int:value:65 -i "$ico/volume-high.png" "Volumen" "65 %"
    n -e -u low -h "$(sinc brightness_notif)" -h int:value:40 -i "$ico/brightness-40.png" "Brillo" "40 %"
    n -e -u low -h "$(sinc volume_notif)" -i "$ico/microphone-mute.png" "Micrófono" "Silenciado"
}
musica() {
    local cover; cover=$(ls -t "$HOME"/.cache/notifyd/covers/* 2>/dev/null | grep -v part | head -n1)
    n -e -u low -a Música -h "$(sinc media)" -i "${cover:-$ico/music.png}" "Una canción con un título bastante largo" "Artista, Otro artista"
    n -e -u low -h "$(sinc rofibeats)" -i "$ico/music.png" "Reproduciendo" "Lofi Girl"
}
mensaje() {
    n -a Zen -h string:desktop-entry:zen -i "${AVATAR:-avatar-default}" "Ana (#general)" "¿Quedamos mañana a las 10 para revisar el proyecto? Te paso ahora el enlace del documento."
    n -a Discord -i discord "Luis" "Vale, sin problema"
}
energia() {
    n -a Batería -i "$ico/battery-critical.png" -u critical -h "$(sinc b1)" -h int:value:5 "Batería al 5 %" "Quedan unos 10 min"
    n -a Batería -i "$ico/battery-low.png" -h "$(sinc b2)" -h int:value:19 "Batería al 19 %" "Quedan unos 1 h 15 min"
    n -a Batería -i "$ico/battery-charging.png" -u low -h "$(sinc b3)" -h int:value:72 "Cargando" "72 % · lleno en 45 min"
    n -a Batería -i "$ico/plug-off.png" -u low -h "$(sinc b4)" -h int:value:72 "Cargador desconectado" "72 % · quedan 3 h 3 min"
}
conexion() {
    n -a Bluetooth -i "$ico/headphones.png" -u low "WH-1000XM4" "Conectado · batería 80 %"
    n -a Red -i "$ico/wifi.png" -u low "Conectado" "Casa_5G"
    n -a Red -i "$ico/wifi-off.png" "Sin conexión" "Se ha perdido la red"
}
archivo() {
    n -h "$(sinc shot-notify)" -i "$ico/picture.png" -A a=Abrir -A b=Borrar "Captura guardada" "Pantalla completa${CAPTURA:+<img src=\"$CAPTURA\" alt=\"\"/>}"
    n -a Descargas -i "$ico/download.png" -A default=Abrir -A o=Abrir -A c="Ver carpeta" "Descarga completada" "informe-final-con-un-nombre-largo.pdf · 4,0 MB"
    n -a Almacenamiento -i "$ico/usb.png" -A o=Abrir -A c=Expulsar "KINGSTON" "Unidad USB · 29,8 GB"
}
agenda() {
    n -a Panel -i appointment-soon "Clase de Redes" "A las 16:00 · Aula 12"
    n -a Panel -i appointment-missed -A c=Completar -A m=Mañana -A h="Hoy no" -A b=Borrar "Entregar la práctica 3" "Atrasada desde ayer"
    n -a Panel -i chronometer -h "$(sinc panel-contador)" "Descanso" "Has completado 25 min de trabajo"
}
sistema() {
    n -a Actualizaciones -i "$ico/update.png" -A u=Actualizar "7 actualizaciones" "linux-zen, mesa, hyprland, pipewire, firefox y 2 más"
    n -a Sistema -i "$ico/restart.png" "Reinicio pendiente" "El kernel 7.3.11 ya no está instalado: algunos módulos pueden fallar"
    n -a Sistema -i "$ico/disk.png" -h int:value:91 -A o=Abrir "Disco al 91 %" "/ · quedan 28,9 GB"
    n -a Sistema -i "$ico/temperature.png" "CPU a 99 °C" "Revisa la ventilación o cierra lo que esté cargando el procesador"
    n -a Sistema -i "$ico/service.png" -A l="Ver registro" "Servicio caído" "panel-maestro.service"
}
ajuste() {
    n -u low -i "$ico/touchpad.png" "Touchpad" "Desactivado"
    n -e -u low -i "$ico/game.png" "Modo juego" "144 Hz · perfil performance"
    n -e -u low -i "$img/ja.png" "Tema" "Colores de montaña.png. El fondo no cambia."
    n -u low -i "$img/error.png" "Terminar proceso" "No hay ninguna ventana activa"
}
otro() {
    n -a Thunar -i folder "Copia terminada" "12 archivos copiados"
    n -a Prueba "Sin icono" "Un aviso cualquiera de una aplicación"
}
for t in "${@:-}"; do [[ -n $t ]] && "$t"; done
(( $# )) || for t in nivel musica mensaje energia conexion archivo agenda sistema ajuste otro; do "$t"; done
