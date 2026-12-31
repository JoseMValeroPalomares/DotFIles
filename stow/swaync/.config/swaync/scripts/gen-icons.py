#!/usr/bin/python3
"""Genera los iconos de las notificaciones.

Cada icono es un glifo de Material Design (Nerd Font), los mismos que usan Waybar y el
panel de swaync, sin fondo: la chapa la dibuja style.css según el tipo de aviso. Los PNG se generan aquí y no se
versionan. Los nombres de images/ e icons/ se mantienen
para que los scripts de Hyprland no tengan que saber nada de esto.

Uso: gen-icons.py [--force] [--out DIR]
"""
import argparse
import hashlib
import os
import subprocess
from pathlib import Path

BASE = Path.home() / ".config/swaync"
FONT = "JetBrainsMono Nerd Font Propo"    # Propo: el ancho del glifo es el suyo, así queda centrado
SIZE = 128

# Casi blancos: van sobre la chapa, que pone el color. El matiz deja claro qué es un error
# aunque style.css no sepa el tipo del aviso.
ROLES = {"accent": "#f2f4f7", "muted": "#c3c9d2", "ok": "#d3f5da", "warn": "#ffe3b0", "danger": "#ffd9d5"}

# nombre: (glifo, papel)
ICONS = {
    # images/ (nombres heredados que usan los scripts de Hyprland)
    "images/ja": (0xF05E1, "accent"),         # confirmación genérica
    "images/error": (0xF015A, "danger"),
    "images/note": (0xF02FD, "accent"),
    "images/bell": (0xF009E, "accent"),
    # icons/ heredados
    "icons/volume-high": (0xF057E, "accent"),
    "icons/volume-mid": (0xF0580, "accent"),
    "icons/volume-low": (0xF057F, "accent"),
    "icons/volume-mute": (0xF075F, "muted"),
    "icons/microphone": (0xF036C, "accent"),
    "icons/microphone-mute": (0xF036D, "muted"),
    "icons/brightness-20": (0xF00DC, "accent"),
    "icons/brightness-40": (0xF00DD, "accent"),
    "icons/brightness-60": (0xF00DE, "accent"),
    "icons/brightness-80": (0xF00DF, "accent"),
    "icons/brightness-100": (0xF00E0, "accent"),
    "icons/music": (0xF075A, "accent"),
    "icons/palette": (0xF03D8, "accent"),
    "icons/picture": (0xF02E9, "accent"),
    "icons/timer": (0xF051B, "accent"),
    "icons/dropper": (0xF020A, "accent"),
    "icons/vpn": (0xF0BC4, "accent"),
    "icons/backup": (0xF006F, "accent"),
    "icons/uptime": (0xF0150, "accent"),
    "icons/battery-status": (0xF0083, "danger"),
    # Scripts de Hyprland que antes usaban ja.png o ninguno
    "icons/game": (0xF0297, "accent"),
    "icons/turbo": (0xF04C5, "accent"),
    "icons/touchpad": (0xF037D, "accent"),
    "icons/airplane": (0xF001D, "accent"),
    "icons/keyboard": (0xF030C, "accent"),
    "icons/night": (0xF0594, "accent"),
    "icons/emoji": (0xF01F5, "accent"),
    "icons/layout": (0xF0758, "accent"),
    "icons/monitor": (0xF037A, "accent"),
    "icons/camera": (0xF0100, "accent"),
    "icons/shield": (0xF099D, "warn"),
    # notifyd
    "icons/battery-low": (0xF007B, "warn"),
    "icons/battery-critical": (0xF0083, "danger"),
    "icons/battery-charging": (0xF0084, "ok"),
    "icons/battery-full": (0xF17E2, "ok"),
    "icons/plug": (0xF06A5, "accent"),
    "icons/plug-off": (0xF06A6, "muted"),
    "icons/bluetooth": (0xF00B1, "accent"),
    "icons/bluetooth-off": (0xF00B2, "muted"),
    "icons/headphones": (0xF02CB, "accent"),
    "icons/mouse": (0xF037D, "accent"),
    "icons/usb": (0xF129E, "accent"),
    "icons/wifi": (0xF05A9, "ok"),
    "icons/wifi-off": (0xF05AA, "warn"),
    "icons/ethernet": (0xF0200, "ok"),
    "icons/download": (0xF1464, "ok"),
    "icons/update": (0xF03D5, "accent"),
    "icons/restart": (0xF0709, "warn"),
    "icons/disk": (0xF02CA, "warn"),
    "icons/temperature": (0xF0E01, "danger"),
    "icons/service": (0xF13CE, "danger"),
}


def svg(glyph, color):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 128 128">
<text x="64" y="103" font-family="{FONT}" font-size="106" text-anchor="middle" fill="{color}">{chr(glyph)}</text>
</svg>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="regenera aunque no haya cambiado nada")
    parser.add_argument("--out", type=Path, default=BASE)
    args = parser.parse_args()

    source = repr(sorted(ICONS.items()) + sorted(ROLES.items())) + svg(0x20, "") + FONT
    stamp = hashlib.sha256(source.encode()).hexdigest()
    stamp_file = args.out / "icons/.palette"
    if not args.force and stamp_file.is_file() and stamp_file.read_text() == stamp:
        return

    jobs = []
    for name, (glyph, role) in ICONS.items():
        target = args.out / f"{name}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp.png")
        proc = subprocess.Popen(["rsvg-convert", "-o", str(tmp)], stdin=subprocess.PIPE)
        proc.stdin.write(svg(glyph, ROLES[role]).encode())
        proc.stdin.close()
        jobs.append((proc, tmp, target))
    for proc, tmp, target in jobs:
        if proc.wait() == 0:
            os.replace(tmp, target)    # atómico: una notificación nunca ve un PNG a medias
    stamp_file.write_text(stamp)


if __name__ == "__main__":
    main()
