# Thunar (gestor de archivos)

![Thunar (gestor de archivos)](../../docs/capturas/filemanager.png)

Thunar con acciones personalizadas, atajos propios, miniaturas (tumbler, ffmpegthumbnailer) y unidades (gvfs).

## Qué incluye

- `Thunar/accels.scm` y `uca.xml` (acciones del menú contextual).
- `xfce4/xfconf/xfce-perchannel-xml/thunar.xml` (preferencias) y `xfce4/helpers.rc`.
- La forma tipo Finder (cápsulas, panel lateral flotante) está en `gtk-3.0/thunar.css`, en el componente `theme`; los botones de la barra, en `thunar.xml`.
- Todo va en semillas porque Thunar reescribe estos archivos al cerrarse.

## Atajos

- Super+E: abrir Thunar
- Ctrl+Alt+N / S / D / T: ordenar por nombre, tamaño, fecha o tipo (repetir invierte el orden)
- Ctrl+Alt+R: invertir el orden

## Instalar solo esto

```bash
./install.sh --only filemanager
```

[← Volver al README principal](../../README.md)
