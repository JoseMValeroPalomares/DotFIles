# Desarrollo

Compiladores, Python, Rust, Java, Bun y Arduino (grupos `uucp` y `lock` para el puerto serie).

## Qué incluye

- `.config/pacman/makepkg.conf`: makepkg (yay/AUR) compila con todos los hilos (`-j$(nproc)`) y no
  genera paquetes `-debug`. Se suma a `/etc/makepkg.conf`, que no se toca.

## Instalar solo esto

```bash
./install.sh --only dev
```

[← Volver al README principal](../../README.md)
