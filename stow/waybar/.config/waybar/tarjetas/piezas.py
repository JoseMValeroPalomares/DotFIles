"""Las piezas de las tarjetas: colores de wallust, estilo (el de outer-mando, el panel de Super+I), controles y dibujos."""
import math
import re
import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

CASA = Path.home()
BARRA = CASA / ".config/waybar"
COLORES = BARRA / "wallust/colors-waybar.css"
AMBAR, ROJO, VERDE = "#F2B25C", "#FF938C", "#9BD8A5"
TEXTO, SUAVE = "#E6EBF2", "#A3AEBD"

CSS = """
.tarjeta, .tarjeta * {{ all: unset; }}
window.tarjetas {{ background: transparent; }}
.tarjeta {{ background: linear-gradient(to bottom, #11141B, #0B0B0E 220px); color: #E6EBF2; border: 1px solid alpha({color13}, 0.75);
  border-radius: 18px; box-shadow: 0 8px 22px rgba(0,0,0,0.50); font-family: "Adwaita Sans", sans-serif; font-size: 14px; }}
.tarjeta label {{ color: inherit; }}
.tarjeta .hoja {{ padding: 16px; }}
.tarjeta .icono, .tarjeta .icono label {{ font-family: "JetBrainsMono Nerd Font Propo", "JetBrainsMono Nerd Font"; font-size: 18px; }}
.tarjeta .icono.chico {{ font-size: 15px; }}
.tarjeta .icono.grande {{ font-size: 46px; }}
.tarjeta .chapa {{ background: mix(#14171E, {color13}, 0.40); color: #FFFFFF; border-radius: 12px; min-width: 38px; min-height: 38px;
  box-shadow: inset 0 0 0 1px alpha({color15}, 0.40), inset 0 1px 0 rgba(255,255,255,0.10); }}
.tarjeta .titulo {{ font-size: 16px; font-weight: 700; }}
.tarjeta .cifra {{ font-size: 28px; font-weight: 700; font-feature-settings: "tnum"; }}
.tarjeta .num {{ font-feature-settings: "tnum"; }}
.tarjeta .fuerte {{ font-weight: 700; }}
.tarjeta .suave {{ color: #A3AEBD; font-size: 13px; }}
.tarjeta .menor {{ font-size: 12px; }}
.tarjeta .seccion {{ font-weight: 700; font-size: 13px; }}
.tarjeta .acento {{ color: {color15}; }}
.tarjeta .ambar {{ color: #F2B25C; }}
.tarjeta .rojo {{ color: #FF938C; }}
.tarjeta .verde {{ color: #9BD8A5; }}
.tarjeta .hecha {{ color: #A3AEBD; text-decoration: line-through; }}

.tarjeta button {{ border-radius: 11px; padding: 8px 12px; background: linear-gradient(to bottom, #232833, #1A1E26);
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.07), inset 0 1px 0 rgba(255,255,255,0.07), 0 1px 3px rgba(0,0,0,0.45);
  transition: background 150ms ease-out, box-shadow 150ms ease-out, color 150ms ease-out; }}
.tarjeta button:hover {{ background: linear-gradient(to bottom, #2D3441, #232833);
  box-shadow: inset 0 0 0 1px alpha({color15}, 0.38), inset 0 1px 0 rgba(255,255,255,0.08), 0 2px 6px rgba(0,0,0,0.5); }}
.tarjeta button:active {{ background: #161920; box-shadow: inset 0 0 0 1px alpha({color15}, 0.38), inset 0 2px 4px rgba(0,0,0,0.5); }}
.tarjeta button:disabled {{ opacity: 0.42; }}
.tarjeta button.principal {{ background: linear-gradient(to bottom, mix({color15}, #FFFFFF, 0.18), {color15}); color: #0B0B0E; font-weight: 700;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.45), 0 1px 4px rgba(0,0,0,0.5); }}
.tarjeta button.principal:hover {{ background: mix({color15}, #FFFFFF, 0.32); }}
.tarjeta button.redondo {{ border-radius: 18px; padding: 0; min-width: 36px; min-height: 36px; }}
.tarjeta button.redondo.gordo {{ border-radius: 23px; min-width: 46px; min-height: 46px; }}
.tarjeta button.fila {{ padding: 8px 10px; background: transparent; box-shadow: none; border-radius: 10px; }}
.tarjeta button.fila:hover {{ background: rgba(255,255,255,0.06); }}
.tarjeta button.fila.puesto {{ background: mix(#14171E, {color13}, 0.46); color: #FFFFFF; box-shadow: inset 0 0 0 1px alpha({color15}, 0.55); }}

.tarjeta .pista {{ background: #07080A; border-radius: 13px; padding: 3px;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06), inset 0 1px 3px rgba(0,0,0,0.7); }}
.tarjeta .pista button {{ background: transparent; box-shadow: none; color: #A3AEBD; border-radius: 10px; padding: 6px 8px; font-size: 13px; }}
.tarjeta .pista button:hover {{ background: rgba(255,255,255,0.06); color: #E6EBF2; }}
.tarjeta .pista button:checked, .tarjeta .pista button:checked:hover {{ color: #FFFFFF;
  background: linear-gradient(to bottom, mix(#1A1E26, {color13}, 0.60), mix(#14171E, {color13}, 0.46));
  box-shadow: inset 0 0 0 1px alpha({color15}, 0.55), inset 0 1px 0 rgba(255,255,255,0.12), 0 1px 4px rgba(0,0,0,0.6); }}

.tarjeta switch {{ background: #07080A; border-radius: 13px; min-width: 46px; min-height: 26px; transition: background 150ms ease-out;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.16), inset 0 1px 3px rgba(0,0,0,0.7); }}
.tarjeta switch:hover {{ box-shadow: inset 0 0 0 1px alpha({color15}, 0.5), inset 0 1px 3px rgba(0,0,0,0.7); }}
.tarjeta switch:checked {{ background: {color13}; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.14), inset 0 1px 2px rgba(0,0,0,0.3); }}
.tarjeta switch slider {{ background: #8A94A3; border-radius: 10px; min-width: 20px; min-height: 20px; margin: 3px; box-shadow: 0 1px 3px rgba(0,0,0,0.6); }}
.tarjeta switch:checked slider {{ background: #FFFFFF; }}
.tarjeta switch image {{ opacity: 0; -gtk-icon-size: 1px; }}
.tarjeta scale {{ min-height: 24px; padding: 4px 10px; }}
.tarjeta scale trough {{ background: #07080A; min-height: 8px; border-radius: 4px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.12); }}
.tarjeta scale highlight {{ background: linear-gradient(to right, {color13}, {color15}); min-height: 8px; border-radius: 4px; }}
.tarjeta scale slider {{ background: linear-gradient(to bottom, #FFFFFF, #D5DCE5); min-width: 20px; min-height: 20px; margin: -6px; border-radius: 10px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.65); }}
.tarjeta .callado scale highlight {{ background: #5B6472; }}

.tarjeta .grupo {{ background: #13161D; border-radius: 14px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06); }}
.tarjeta .grupo > * {{ padding: 9px 12px; border-top: 1px solid rgba(255,255,255,0.06); }}
.tarjeta .grupo > *:first-child {{ border-top-color: transparent; }}
.tarjeta .datos {{ background: #13161D; border-radius: 14px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.06); }}
.tarjeta .datos > * {{ padding: 9px 12px; border-left: 1px solid rgba(255,255,255,0.06); }}
.tarjeta .datos > *:first-child {{ border-left-color: transparent; }}
.tarjeta .caratula {{ border-radius: 12px; background: #1A1E26; box-shadow: 0 2px 8px rgba(0,0,0,0.5); }}
.tarjeta .cielo {{ border-radius: 14px; padding: 14px 16px; color: #FFFFFF; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.10); }}
.tarjeta .dia {{ min-width: 34px; min-height: 28px; border-radius: 9px; font-feature-settings: "tnum"; font-size: 13px; }}
.tarjeta .dia.fuera {{ color: #6F7A89; }}
.tarjeta .dia.finde {{ color: #A3AEBD; }}
.tarjeta .dia.algo {{ color: {color15}; font-weight: 700; }}
.tarjeta .dia.hoy {{ background: linear-gradient(to bottom, mix({color15}, #FFFFFF, 0.18), {color15}); color: #0B0B0E; font-weight: 700; }}
"""


def colores():
    c = dict(color13="#698AAC", color15="#B2C5D7")
    try:
        c.update((k, v) for k, v in re.findall(r"@define-color\s+(\w+)\s+(#[0-9A-Fa-f]{6})", COLORES.read_text()) if k in c)
    except OSError:
        pass
    return c


C = colores()


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def coma(v, decimales=1):
    return f"{v:.{decimales}f}".replace(".", ",")


def tam(b, seg=False):
    """Bytes en la unidad que toca, con coma."""
    for u in ("B", "kB", "MB", "GB"):
        if b < 1000 or u == "GB":
            return f"{coma(b, 0 if u == 'B' or b >= 100 else 1)} {u}{'/s' if seg else ''}"
        b /= 1000


def orden(*args, espera=4):
    """La salida de una orden, o "" si falla."""
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=espera).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def suelto(*args):
    """Lanza algo que sigue por su cuenta (se recoge al acabar, para no dejar zombis)."""
    try:
        p = subprocess.Popen([str(a) for a in args], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print(f"tarjetas: {e}")
        return
    threading.Thread(target=p.wait, daemon=True).start()


# ─── controles ───
def clases(w, texto):
    for c in (texto or "").split():
        w.add_css_class(c)
    return w


def nombrar(w, texto):
    w.update_property([Gtk.AccessibleProperty.LABEL], [texto])
    return w


def etiqueta(texto="", clase=None, corta=False, **kw):
    kw.setdefault("xalign", 0)
    if corta:
        kw.update(ellipsize=Pango.EllipsizeMode.END, max_width_chars=1, hexpand=True)
    return clases(Gtk.Label(label=texto, **kw), clase)


def caja(*hijos, vertical=True, sep=8, clase=None, **kw):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=sep, **kw)
    for h in hijos:
        b.append(h)
    return clases(b, clase)


def linea(*hijos, sep=10, **kw):
    return caja(*hijos, vertical=False, sep=sep, **kw)


def vaciar(b):
    while (h := b.get_first_child()) is not None:
        b.remove(h)


def boton(texto, f, clase=None, icono=None, ayuda=None, **kw):
    if icono and texto:
        dentro = linea(etiqueta(icono, "icono chico"), etiqueta(texto), sep=7, halign=Gtk.Align.CENTER)
    else:
        dentro = etiqueta(icono or texto, "icono" if icono else None, xalign=0.5)
    b = nombrar(Gtk.Button(child=dentro, **kw), ayuda or texto)
    b.connect("clicked", lambda *_: f())
    return clases(b, clase)


class Segmentos:
    """Una pista con botones, uno puesto. opciones: [(clave, texto)]."""

    def __init__(self, opciones, elegir, nombre):
        self.callado = False
        self.w = nombrar(linea(sep=0, clase="pista", homogeneous=True), nombre)
        self.botones = {}
        for k, t in opciones:
            b = Gtk.ToggleButton(label=t)
            if self.botones:
                b.set_group(next(iter(self.botones.values())))
            b.connect("toggled", lambda b_, k_=k: not self.callado and b_.get_active() and elegir(k_))
            self.botones[k] = b
            self.w.append(b)

    def poner(self, k):
        self.callado = True
        for k_, b in self.botones.items():
            b.set_active(k_ == k)
        self.callado = False


class Interruptor:
    def __init__(self, nombre, cambiar):
        self.callado = False
        self.w = nombrar(Gtk.Switch(valign=Gtk.Align.CENTER), nombre)
        self.w.connect("notify::active", lambda s, _p: not self.callado and cambiar(s.get_active()))

    def poner(self, v):
        self.callado = True
        self.w.set_active(bool(v))
        self.callado = False


class Deslizador:
    """0…maximo. Mientras lo mueves no se repinta con lo leído; `mover` se llama como mucho cada 60 ms."""

    def __init__(self, nombre, mover, minimo=0, maximo=100, paso=5):
        self.mover, self.tocado, self.pend = mover, 0, 0
        self.w = nombrar(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, minimo, maximo, paso), nombre)
        self.w.set_draw_value(False)
        self.w.set_hexpand(True)
        self.w.connect("change-value", self.cambiado)

    def cambiado(self, _s, _t, _v):
        self.tocado = GLib.get_monotonic_time()
        if not self.pend:
            self.pend = GLib.timeout_add(60, self.soltar)
        return False

    def soltar(self):
        self.pend = 0
        self.mover(self.w.get_value())
        return False

    def poner(self, v):
        if GLib.get_monotonic_time() - self.tocado > 900_000:
            self.w.set_value(v)


def grupo(*filas):
    return caja(*filas, sep=0, clase="grupo")


def fila(titulo, control, que=""):
    textos = caja(etiqueta(titulo), sep=1, hexpand=True, valign=Gtk.Align.CENTER)
    if que:
        textos.append(etiqueta(que, "suave", wrap=True))
    return linea(textos, control, sep=12)


class Datos:
    """Una rejilla de «nombre / valor» en columnas iguales."""

    def __init__(self, *nombres):
        self.w = linea(sep=0, homogeneous=True, clase="datos")
        self.v = {}
        for n in nombres:
            self.v[n] = etiqueta("—", "num fuerte", ellipsize=Pango.EllipsizeMode.END)
            self.w.append(caja(etiqueta(n, "suave menor", ellipsize=Pango.EllipsizeMode.END), self.v[n], sep=1))

    def poner(self, **kw):
        for k, v in kw.items():
            self.v[k.replace("_", " ")].set_label(str(v))


# ─── dibujos ───
class Dibujo(Gtk.DrawingArea):
    def __init__(self, alto, ancho=-1, **kw):
        super().__init__(content_height=alto, hexpand=ancho < 0, accessible_role=Gtk.AccessibleRole.PRESENTATION, **kw)
        if ancho > 0:
            self.set_content_width(ancho)
        self.set_draw_func(lambda _a, cr, w, h: self.dibujar(cr, w, h))

    def dibujar(self, cr, w, h):
        pass


def redondeado(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class Curva(Dibujo):
    """Los últimos minutos, con relleno que se apaga hacia abajo. series: [(valores, color)]."""

    def __init__(self, alto=56, minimo=0, maximo=None):
        super().__init__(alto)
        self.series, self.minimo, self.maximo, self.cabe = [], minimo, maximo, 90

    def poner(self, *series):
        self.series = [(list(v), c) for v, c in series]
        self.queue_draw()

    def dibujar(self, cr, w, h):
        import cairo
        redondeado(cr, 0, 0, w, h, 10)
        cr.set_source_rgb(*rgb("#07080A"))
        cr.fill_preserve()
        cr.clip()
        cr.set_line_width(1)
        cr.set_source_rgba(1, 1, 1, 0.05)
        for i in (1, 2, 3):
            cr.move_to(0, round(h * i / 4) + 0.5)
            cr.line_to(w, round(h * i / 4) + 0.5)
        cr.stroke()
        tope = self.maximo or max([max(v, default=0) for v, _ in self.series] + [1]) * 1.15
        for valores, color in self.series:
            if len(valores) < 2:
                continue
            paso = w / (self.cabe - 1)
            x0 = w - paso * (len(valores) - 1)
            y = [h - 3 - (h - 8) * min(1, max(0, (v - self.minimo) / (tope - self.minimo))) for v in valores]
            cr.move_to(x0, y[0])
            for i in range(1, len(y)):
                xa, xb = x0 + paso * (i - 1), x0 + paso * i
                cr.curve_to((xa + xb) / 2, y[i - 1], (xa + xb) / 2, y[i], xb, y[i])
            trazo = cr.copy_path()
            cr.line_to(w, h)
            cr.line_to(x0, h)
            cr.close_path()
            g = cairo.LinearGradient(0, min(y), 0, h)
            g.add_color_stop_rgba(0, *rgb(color), 0.38)
            g.add_color_stop_rgba(1, *rgb(color), 0.02)
            cr.set_source(g)
            cr.fill()
            cr.append_path(trazo)
            cr.set_source_rgb(*rgb(color))
            cr.set_line_width(1.8)
            cr.stroke()


class Medidor(Dibujo):
    """Una barra con tramos. partes: [(fracción, color)]; marca: una raya en esa fracción."""

    def __init__(self, alto=10, ancho=-1):
        super().__init__(alto, ancho, valign=Gtk.Align.CENTER)
        self.partes, self.marca = [], None

    def poner(self, *partes, marca=None):
        self.partes, self.marca = partes, marca
        self.queue_draw()

    def dibujar(self, cr, w, h):
        import cairo
        redondeado(cr, 0, 0, w, h, h / 2)
        cr.set_source_rgb(*rgb("#07080A"))
        cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.12)
        cr.set_line_width(1)
        cr.stroke_preserve()
        cr.clip()
        x = 0
        for i, (f, color) in enumerate(self.partes):
            a = w * min(1, max(0, f))
            if a <= 0:
                continue
            g = cairo.LinearGradient(0, 0, max(1, a), 0)
            g.add_color_stop_rgb(0, *(rgb(C["color13"]) if i == 0 and color == C["color15"] else rgb(color)))
            g.add_color_stop_rgb(1, *rgb(color))
            cr.set_source(g)
            redondeado(cr, x, 0, a, h, h / 2 if len(self.partes) == 1 else 0)
            cr.fill()
            x += a
        if self.marca is not None:
            cr.set_source_rgb(*rgb(AMBAR))
            cr.rectangle(w * self.marca - 1, 0, 2, h)
            cr.fill()


class Nucleos(Dibujo):
    """Una columna por núcleo."""

    def __init__(self, alto=34):
        super().__init__(alto)
        self.v = []

    def poner(self, v):
        self.v = v
        self.queue_draw()

    def dibujar(self, cr, w, h):
        n = len(self.v)
        if not n:
            return
        a = (w - 3 * (n - 1)) / n
        for i, v in enumerate(self.v):
            x = i * (a + 3)
            redondeado(cr, x, 0, a, h, 3)
            cr.set_source_rgb(*rgb("#1A1E26"))
            cr.fill()
            alto = max(3, h * v / 100)
            redondeado(cr, x, h - alto, a, alto, 3)
            cr.set_source_rgb(*rgb(AMBAR if v >= 90 else C["color15"] if v >= 40 else C["color13"]))
            cr.fill()


class Tramo(Dibujo):
    """La mínima y la máxima de un día dentro de las de la semana."""

    def __init__(self, a, b, minimo, maximo):
        super().__init__(6, 64, valign=Gtk.Align.CENTER)
        self.t = a, b, minimo, maximo

    def dibujar(self, cr, w, h):
        import cairo
        a, b, lo, hi = self.t
        redondeado(cr, 0, 0, w, h, 3)
        cr.set_source_rgb(*rgb("#1A1E26"))
        cr.fill()
        esc = w / max(1, hi - lo)
        x, an = (a - lo) * esc, max(6, (b - a) * esc)
        g = cairo.LinearGradient(0, 0, w, 0)
        g.add_color_stop_rgb(0, *rgb("#74A9E8"))
        g.add_color_stop_rgb(1, *rgb(AMBAR))
        cr.set_source(g)
        redondeado(cr, min(x, w - an), 0, an, h, 3)
        cr.fill()
