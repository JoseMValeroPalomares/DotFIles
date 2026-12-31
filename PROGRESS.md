# Progreso

## 2026-10-26
- Fase 1: auditoría de solo lectura del sistema (en la conversación).
- Fase 2: copia de configs reales a `stow/` (enlazadas) y `seeds/` (copiadas si faltan),
  listas de paquetes por componente en `packages/`, ajustes de sistema en `system/`.
  - Excluidos: credenciales de Spotify, historiales, cachés, tokens, `wallpaper_effects`,
    `@girs` de ags, binario y fuentes de wlogout, copias `.bak`.
  - `.zshenv` ahora solo carga `~/.cargo/env` si existe.
- Fase 3: `install.sh` + `lib/` (common, pkg, backup, stow, ui, hardware, components, load),
  post-instaladores en `scripts/post/` (ejecutables también por separado) y perfiles en `hardware/`.
  - Cada componente corre en un subshell con `set -e`: si falla se apunta y se sigue.
  - Probado en un `$HOME` falso: backup de lo que choca, enlaces, semillas y segunda
    ejecución sin cambios. `shellcheck` limpio. Quitado `swaync/backup/` que se había colado.
- Fase 4: README (modos, flags, componentes, dependencias, añadir componente, restaurar backup,
  Spicetify tras actualizar Spotify) y `check-secrets.sh`.
  - Arreglado en check-secrets: con muchos archivos `xargs` parte en tandas y el código de salida
    ocultaba coincidencias; ahora se mira la salida. Probado con un token falso: lo detecta.
  - Validación: `bash -n` (34 scripts), `shellcheck` sin avisos, `stow -n -v` de los 18
    paquetes, `./install.sh --first-time --dry-run` sin errores y sin tocar `~`.

## Pendiente (Jose)
- Subir los wallpapers a un drive y copiarlos a `~/Pictures/wallpapers` tras reinstalar.
- Añadir el remote y hacer push (comandos en el README / conversación).
- Opcional: `sudo pacman -S gitleaks` para un escaneo extra antes de subir.

## 2026-10-27
- Pensado para un Arch vacío: `bootstrap.sh` (git + clone + install.sh), `pacman -Syu` al empezar,
  `system` justo después de `base` (pacman rápido y mirrors antes de descargar el resto).
- `system` añade autologin en tty1 (plantilla con el usuario), locale en_US + es_ES, teclado us
  y zona Europe/Madrid. Perfil intel: `i915` en MODULES. MSI: parámetro de GRUB por defecto «sí».
- Tema: `gsettings` con `dbus-run-session` si no hay sesión (instalación desde TTY).
- Spicetify: si Spotify nunca se abrió (sin `prefs`), lo deja preparado y avisa.
- Prueba en un Arch vacío (contenedor Docker con usuario y sudo): `--minimal` real con paquetes y
  yay, todas las configs con `--no-packages` (sin errores, 2ª ejecución sin backups) y
  `--first-time --dry-run` (todos los paquetes existen). Arreglados por el camino:
  - `theme`: `gsettings` en bus temporal dejaba procesos (gvfs) con la salida abierta y colgaba
    las tuberías; ahora una sola sesión, sin gvfs y con la salida cerrada.
  - `zsh`: `sudo chsh` (no pide contraseña) y `ZSH` explícito para el instalador de OMZ.
  - `systemd-user`: sin gestor de usuario (chroot/contenedor) avisa en vez de fallar.
- Sin rastro del autor original: quitadas las cabeceras en 246 archivos, referencias a su repo y
  wiki, `v2.3.20` y su actualizador; marca «KooL» renombrada (21 archivos y sus referencias,
  p. ej. `Quick_Settings.sh`, `themes/style-N.rasi`, tags `cheat_sheet`/`settings`).
  Verificado: ninguna referencia rota, `bash -n` (74), `luac -p` (43), JSON y Python.
- README por componente (`stow/<c>/README.md`, `seeds/filemanager/README.md`) con captura;
  stow ignora el README de la raíz del paquete y el instalador también. `scripts/capturas.sh`
  genera `docs/capturas/*.png` en un escritorio vacío.
- Capturas en `docs/capturas/` (14): todas las apps salvo Spotify, que va sin captura a propósito.
  Revisadas una a una; datos visibles aceptados por Jose (IP local, foto y ciudad en el bloqueo).

## 2026-10-30
- swaync: iconos generados con la paleta de wallust (`gen-icons.py`, PNG fuera del repo), servicio
  `notifyd` con avisos del sistema y arreglos para los avisos de Zen (detalle en
  `stow/swaync/.config/swaync/PROGRESS.md`). Paso nuevo `scripts/post/swaync.sh`.
- hyprland: icono propio en los avisos que usaban `ja.png` o ninguno, y `WallustSwww.sh` regenera los iconos.

## 2026-10-31
- hyprland: la ñ se escribe con `send_shortcut` y la distribución propia `usn`, sin `wtype` (detalle en `stow/hyprland/.config/hypr/PROGRESS.md`).
- multimedia: fuente «Micro de voz» con `filter-chain` dentro de PipeWire, para corregir el micro digital interno. Medida con la voz de Jose: la desviación tonal baja de 4,5 a 2,6 dB y la voz sube unos 7 dB. Respuesta real verificada en una instancia temporal de PipeWire.

## 2026-11-28 (revisión tras actualizar)
- gpsd (dependencia de waybar) arrancaba sobre `/dev/ttyUSB0`, el CP2102 del ESP32: su regla udev
  toma cualquier CP210x por un GPS. Anulada con `system/files/etc/udev/rules.d/25-gpsd-usb.rules`;
  `post_system` recarga ahora las reglas udev.
- Fuera del repo (depende de este equipo): en `/etc/fstab`, `/mnt/datos` lleva
  `x-systemd.before=systemd-user-sessions.service`. Con `nofail` no tenía orden respecto a la sesión:
  al apagar el 22-nov se desmontó con panel-maestro abierto y el NTFS quedó sucio.
- nvidia: con Linux 7.3 la NVIDIA no suspendía («Runtime D3 status: Not supported», también con 620.73.04).
  Es NVIDIA open-gpu-kernel-modules#1507: el hilo nv-probe no puede abrir el `config` de sysfs por la
  raíz nullfs de los kthreads. Gancho `install nvidia` en `/etc/modprobe.d/nvidia-rtd3.conf` que re-enlaza
  la GPU antes de cargar nvidia_drm (`hardware/files/nvidia-rtd3-rebind`); no hace nada si RTD3 ya va.

## 2026-12-15
- reflector: el timer semanal (`Persistent=true`) saltó al volver de suspensión, antes de que el Wi-Fi
  reconectara, y falló por DNS; `After=network-online.target` no sirve tras suspender. Drop-in
  `system/files/etc/systemd/system/reflector.service.d/reintentos.conf`: `Restart=on-failure` cada
  minuto, hasta 5 intentos por hora. Lo instala `post_system` con el resto de `system/files`.
- red: el cable (`enp4s0`) tenía IP pero ninguna ruta IPv4 y todo salía por Wi-Fi. Con Wi-Fi y cable en
  la misma red, la Wi-Fi contestaba al ARP de la IP del cable; NetworkManager lo vio como conflicto
  («conflict detected … with host 98:59:7A:E3:22:FE», la MAC de `wlo1`) y quitó las rutas.
  `system/files/etc/sysctl.d/90-arp-multihomed.conf`: `arp_ignore=1`, `arp_announce=2`. Verificado:
  ruta por defecto por `enp4s0` (métrica 100, Wi-Fi 600) y HTTP 200 desde 192.168.1.50.
- DNS: `/etc/hosts` es una lista de bloqueo de 26 MB y cada programa la leía entera en cada consulta (~60 ms de CPU,
  ~100 ms por nombre). Ahora la lee una vez `systemd-resolved` (274 MB de RAM): ~20 ms la primera consulta y < 1 ms
  las repetidas. `precargar-hosts` le da aparte los 225 nombres que descarta por formato (con «_» o guion final) y
  recarga si cambia la lista. Bloqueo comprobado: 3008 de 3008 de la muestra y los 225. Zen usa DNS cifrado y
  respeta el bloqueo por `/etc/hosts`: **no sacar la lista de ahí**. Tailscale en modo `resolvedManager`.
  Deshacer: `sudo bash ~/backups/escritorio-2026-12-22/dns-cache.sh deshacer`. La parte del instalador, sin probar.
- batería: carga limitada al 80 % con UPower (`EnableChargeThreshold`); empieza a cargar por debajo del 70 %. Lo guarda UPower en `/var/lib/upower`, no el repo.

## 2026-12-22 — aplicaciones de terminal

- [x] tmux, kitty y zsh (detalle en `stow/zsh/.config/zsh/PROGRESS.md`), yazi, less, man-db y 7zip.
- [x] mpv por la Intel (`gpu-next`, `vaapi`): CPU 12,2 → 3,8 %, memoria 743 → 241 MB, NVIDIA dormida (antes despierta).
- [x] `btop-discreto`: btop despertaba la NVIDIA el 100 % del tiempo; ahora solo la enseña si ya está encendida.
- [x] Code y Loupe despertaban la NVIDIA al enumerar Vulkan (Code, todo el rato: ~10 W): se abren con `en-intel`.
      Medidos sin problema: Spotify, KiCad, mousepad, xarchiver, swappy, nwg-look, pavucontrol, fastfetch.
      Los `.desktop` son copias con la ruta de `$HOME` escrita (/home/jose): cambiarla si el usuario es otro.
- [x] SUPER+ALT+S graba una zona (wf-recorder, H.264 en la Intel, 5 % de CPU; `-d` necesita la ruta real del renderD, no el
      enlace by-path). SUPER+SHIFT+P cuentagotas (hyprpicker). SUPER+CTRL+S vuelve a ser el selector de ventanas.
- [x] git con delta (Catppuccin Mocha), zdiff3 e histogram.

## 2026-12-23 — Thunar con forma de Finder

- [x] `gtk-3.0/thunar.css` (solo forma; colores y transparencia siguen en `cristal.css`) y barra reordenada por xfconf:
      atrás/adelante, ruta por carpetas, vistas en cápsula, buscar y menú. Deshacer: `~/backups/thunar-2026-12-23/deshacer.sh`.
- [x] Lista por defecto con fecha y peso, orden recordado por carpeta, nº de elementos en las carpetas y atajos Ctrl+Alt+N/S/D/T/R.
      Descartado un botón «Ordenar» en la barra: las acciones propias se duplican en el menú contextual.

## 2026-12-23 — tarjetas de Waybar

- [x] Tarjetas al pasar el ratón por los módulos, con el estilo del panel de Super+I (`stow/waybar/.config/waybar/tarjetas`).
      `post_waybar` compila el puente y escribe `rutas.json` con el `$HOME` de cada equipo.
- [x] La captura del README no lleva agenda, red ni música: el repo es público.

## 2026-12-23 — menús con el estilo del panel de Super+I

- [x] Rofi: tema común `themes/Panel.rasi` y un archivo corto por menú; `wallust/colors-rofi.rasi` da los degradados ya
      hechos (rofi no admite variables dentro de `linear-gradient`). wlogout no se toca.
- [x] Botón «Atrás» en los submenús (`scripts/rofi_atras.sh`): RofiBeats, Ajustes rápidos y los menús que abre.
- [x] SwayNC con el mismo estilo y más transparente. Super+I abre el panel del fondo animado.
- [x] Las capturas de rofi y swaync son montajes con contenido de ejemplo: el repo es público.

## 2026-12-23 — repaso de estabilidad del escritorio

- [x] Mismos arreglos que en `~/.config`: órdenes de Waybar con sintaxis Lua, sensor de temperatura por nombre y ocho guiones de Hyprland.
- [x] Al día con el sistema: `notifyd.py` (avisos de canción con carátula) y sus tests, `MediaCtrl.sh` y `ThinkingMode.sh`.
- [x] Vista general (Super+A): al cancelar, el foco vuelve a la ventana de antes; se iba a la que hubiera bajo el ratón, o a ninguna.
- [x] Bloqueo sin hypridle, modo avión que sobrevive al reinicio y touchpad que sigue apagado tras una recarga.
- [x] Vista general: elegir (tecla, clic o flechas) el escritorio en el que ya se está solo la cierra; con `workspace_back_and_forth` saltaba al anterior.
- [x] Avisos de Bluetooth en orden tras un corte rápido y carátulas caídas reintentadas cada 10 s en la tarjeta de música.
- [x] Teclas de brillo: vuelven a repetirse al mantenerlas pulsadas (se perdió al convertir `binde` a Lua).
- [x] PipeWire espera a la sesión (3 s como mucho) antes de arrancar: sin ella, polkit le negaba la prioridad de tiempo real en
      todos los arranques. Probado con unidades temporales; falta confirmarlo tras reiniciar con `journalctl -b -u rtkit-daemon`.
- [x] Al día con el sistema: tema `cristal` de zsh y su paleta, transparencia de Spotify y Super+Alt izq.+Alt der.
- [x] Chuleta de atajos corregida y hora completa en el prompt (perdía la primera cifra desde las 10:00).
- [x] Enlaces de tmux (C-a u): los que acaban en paréntesis, como los de Wikipedia, ya no lo pierden.
- [x] RofiBeats avisa si una emisora no se puede reproducir.
- [x] Emisoras de RofiBeats: fuera tres que ya no funcionan y directo actual de Lofi Girl.
- [x] yazi abre los textos con nano si no hay $EDITOR (en C-a e intentaba usar vi, que no está instalado).
- [x] Thunar: las sumas sha1/sha256/md5 vuelven a abrirse (yad no tiene --info) y el nombre del archivo ya no puede ejecutar órdenes.
- [x] Menús más rápidos sin cambios visuales: wlogout (−22 ms), atajos (−10), ajustes rápidos (−8) y buscar (−5), medido alternando antes y después; menos subprocesos en las listas de RofiBeats.

## 2026-12-31 — vídeos en bucle y zoom de imágenes

- [x] mpv: un vídeo solo se repite; con `L` se quita el bucle y se cierra al acabar (antes quedaba la ventana vacía por el
      `idle=yes` de su modo pseudo-gui). Música y varios vídeos a la vez: sin bucle, se cierra al terminar.
- [x] Loupe ampliaba a bloques por encima del 100 %: `loupe-suave.c` (LD_PRELOAD) le pone filtro lineal. Al 100 % o menos,
      capturas idénticas a las de antes; la NVIDIA sigue dormida. Deshacer: `~/backups/video-e-imagenes-2026-12-31/deshacer.sh`.
