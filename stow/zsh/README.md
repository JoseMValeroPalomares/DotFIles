# Zsh + Oh My Zsh

![Zsh + Oh My Zsh](../../docs/capturas/zsh.png)

Zsh con Oh My Zsh, tema propio `cristal` (Catppuccin Mocha con el acento de Wallust; `estilo` enseña y cambia sus formas) y plugins: fzf-tab, autosuggestions, syntax-highlighting y you-should-use. tmux arranca solo.

## Qué incluye

- `.zshrc` (en `~/.config/zsh/.zshrc`), `.zshenv`, `.zprofile` (arranca Hyprland con uwsm en tty1) y `.tmux.conf`.
- `custom/themes/`: 7 temas (el anterior, `1mitema`, sigue ahí) y `custom/paleta.zsh`, los colores comunes.
- Los plugins se clonan al instalar (ver `scripts/zsh-plugins.txt`).

## Atajos

- Esc Esc: anteponer sudo
- Ctrl+R / Ctrl+T / Alt+C: búsqueda con fzf

## Instalar solo esto

```bash
./install.sh --only zsh
```

[← Volver al README principal](../../README.md)
