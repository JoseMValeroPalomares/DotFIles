#!/usr/bin/env python3
"""Las tarjetas de la barra: al pasar el ratón por un módulo sale la suya encima, con el estilo del panel de Super+I.

  tarjetas                     arrancar (lo hace Waybar por medio de puente.so; si ya hay una en marcha, no hace nada)
  tarjetas --reiniciar         cerrar la que haya y arrancar con el código nuevo
  tarjetas --probar CARPETA    una captura de cada tarjeta, sin coger el ratón ni tocar la que está en marcha

Se puede meter el ratón dentro y usarla; se quita al salir. Los clics de los módulos siguen haciendo lo de siempre.
"""
import sys

sys.dont_write_bytecode = True  # scripts/__pycache__ está en git: que no cambie solo por usar las tarjetas

import fcntl  # noqa: E402
import json
import math
import os
import signal
import socket
import threading
import time
from pathlib import Path

os.environ.pop("LD_PRELOAD", None)  # ya está cargada; que no la hereden las órdenes de los botones

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
import cairo  # noqa: E402
from gi.repository import Gdk, Gio, GLib, GLibUnix, Gtk  # noqa: E402
from gi.repository import Gtk4LayerShell as LS  # noqa: E402

import fichas  # noqa: E402
import piezas  # noqa: E402

CORRE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
BUZON, CERROJO = CORRE / "waybar-tarjetas.sock", CORRE / "waybar-tarjetas.lock"
ABRIR, CAMBIAR, CERRAR = 140, 60, 280  # ms: parado en un módulo, pasar a otro con una abierta, y margen al salir
ALTO, LADO, HUECO = 860, 10, 8         # px: el lienzo, el margen con el borde de la pantalla y con la barra


class Colocar(Gtk.LayoutManager):
    """Pone la tarjeta centrada en `cx`, pegada abajo y sin salirse de la pantalla."""
    __gtype_name__ = "TarjetasColocar"

    def __init__(self, avisar):
        super().__init__()
        self.cx, self.rect, self.avisar = 0.0, None, avisar

    def do_measure(self, _w, _orientacion, _para):
        return 0, 0, -1, -1

    def do_allocate(self, w, ancho, alto, _base):
        hijo = w.get_first_child()
        an = min(hijo.measure(Gtk.Orientation.HORIZONTAL, -1)[1], ancho - 2 * LADO)
        al = min(hijo.measure(Gtk.Orientation.VERTICAL, -1)[1], alto - HUECO)
        r = Gdk.Rectangle()
        r.x = int(max(LADO, min(ancho - LADO - an, self.cx - an / 2)))
        r.y, r.width, r.height = alto - HUECO - al, an, al
        hijo.size_allocate(r, -1)
        nuevo = (r.x, r.y, an, al)
        if nuevo != self.rect:
            self.rect = nuevo
            self.avisar()


class Tarjetas:
    def __init__(self, probar=None):
        self.probar = probar
        self.win = self.actual = self.monitor = None
        self.hechas, self.pide, self.leyendo = {}, None, set()
        self.t_abrir = self.t_cerrar = self.t_repetir = self.t_mover = 0
        self.dentro = self.visible = False
        self.modulo = None  # (x en la pantalla, ancho) del módulo que se está mirando
        self.sello = None
        self.historia = fichas.Historia()
        self.app = Gtk.Application(application_id="es.jose.tarjetas" + (".prueba" if probar else ""), flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.app.connect("activate", self.activar)

    # ─── ventana ───
    def activar(self, app):
        app.hold()
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        self.estilo()
        win = self.win = Gtk.Window(application=app, title="Tarjetas de la barra")
        win.set_css_classes(["tarjetas"])
        LS.init_for_window(win)
        LS.set_layer(win, LS.Layer.TOP)
        LS.set_namespace(win, "waybar-tarjetas")
        for b in (LS.Edge.LEFT, LS.Edge.RIGHT, LS.Edge.BOTTOM):
            LS.set_anchor(win, b, True)
        LS.set_keyboard_mode(win, LS.KeyboardMode.NONE)
        self.pila = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=170, interpolate_size=True,
                              hhomogeneous=False, vhomogeneous=False, overflow=Gtk.Overflow.HIDDEN)
        self.pila.add_css_class("tarjeta")
        self.sitio = Colocar(self.region)
        lienzo = Gtk.Box(height_request=ALTO)
        lienzo.set_layout_manager(self.sitio)
        lienzo.append(self.pila)
        win.set_child(lienzo)
        win.set_default_size(1, ALTO)
        raton = Gtk.EventControllerMotion()
        raton.connect("enter", lambda *_: self.en_tarjeta(True))
        # Si se ocultó con el ratón dentro (un botón que cierra), GTK no repite el «enter» al reabrirla: vale también el movimiento
        raton.connect("motion", lambda *_: None if self.dentro else self.en_tarjeta(True))
        raton.connect("leave", lambda *_: self.en_tarjeta(False))
        win.add_controller(raton)
        win.connect("map", lambda _w: GLib.idle_add(self.region) and None)
        GLib.timeout_add_seconds(2, self.historia.apuntar)
        if self.probar:
            return GLib.timeout_add(2300, self.recorrer)
        self.buzon = abrir_buzon()
        GLib.io_add_watch(self.buzon.fileno(), GLib.IO_IN, self.llega)

    def estilo(self):
        """El CSS, con los colores de wallust; se rehace si han cambiado."""
        try:
            sello = piezas.COLORES.stat().st_mtime_ns
        except OSError:
            sello = 0
        if sello == self.sello:
            return
        self.sello = sello
        piezas.C.update(piezas.colores())
        cielos = "\n".join(f".tarjeta .c-{k} {{ background: linear-gradient(to bottom, #{a}, #{b}); }}" for k, (a, b) in fichas.Tiempo.CIELO.items())
        self.css.load_from_string(piezas.CSS.format(**piezas.C) + cielos + "\n.tarjeta .datos > .estrecha { padding: 10px 2px; }")

    def region(self):
        """Solo la tarjeta (y el hueco hasta la barra) coge el ratón; el resto del lienzo deja pasar."""
        s = self.win.get_surface() if self.win else None
        if s and self.sitio.rect:
            x, y, an, al = self.sitio.rect
            s.set_input_region(cairo.Region() if self.probar else cairo.Region(cairo.RectangleInt(x, y, an, al + HUECO)))
        return False

    # ─── lo que dice la barra ───
    def llega(self, *_):
        while True:
            try:
                m = self.buzon.recv(512).decode(errors="replace").split("\t")
            except BlockingIOError:
                return True
            try:
                self.mensaje(*m)
            except (TypeError, ValueError) as e:
                print(f"tarjetas: mensaje raro {m}: {e}", file=sys.stderr)

    def mensaje(self, que, nombre, *resto):
        clase = fichas.MODULOS.get(nombre)
        if not clase:
            return
        if que == "entra":
            mx, my, x, ancho = map(int, resto)
            self.quitar("t_cerrar")
            self.quitar("t_abrir")
            f = self.ficha(clase)
            self.modulo = (mx + x, ancho)
            self.leer(f)  # mientras se espera, los datos ya vienen
            self.t_abrir = GLib.timeout_add(CAMBIAR if self.visible else ABRIR, self.abrir, f, (mx, my), x + ancho / 2)
        elif que == "sale":
            self.quitar("t_abrir")
            if not self.dentro:  # al pasar del módulo a la tarjeta, este aviso llega después que el ratón
                self.cerrar_luego()
        elif que == "pulsa" and int(resto[0]) in clase.cierra:
            self.quitar("t_abrir")
            self.cerrar()
        elif self.actual and self.visible:  # rueda o clic que cambia algo: volver a leer cuando se haya hecho
            GLib.timeout_add(180, lambda: self.leer(self.actual) and False)

    def quitar(self, t):
        if getattr(self, t):
            GLib.source_remove(getattr(self, t))
            setattr(self, t, 0)

    def en_tarjeta(self, si):
        self.dentro = si
        if si:
            self.quitar("t_cerrar")
            self.quitar("t_abrir")
        else:
            self.cerrar_luego()

    def cerrar_luego(self):
        self.quitar("t_cerrar")
        if self.visible:
            self.t_cerrar = GLib.timeout_add(CERRAR, self.cerrar)

    # ─── abrir, cambiar y cerrar ───
    def ficha(self, clase):
        if clase not in self.hechas:
            f = self.hechas[clase] = clase(self)
            self.pila.add_child(f.raiz)
        return self.hechas[clase]

    def abrir(self, f, donde, cx):
        self.t_abrir = 0
        if f in self.leyendo and not hasattr(f, "lista"):  # la primera vez, esperar a los datos para no abrirla vacía
            self.t_abrir = GLib.timeout_add(40, self.abrir, f, donde, cx)
            return False
        self.estilo()
        if donde != self.monitor or not self.visible:
            self.win.set_visible(False)
            mon = next((m for m in Gdk.Display.get_default().get_monitors() if (m.get_geometry().x, m.get_geometry().y) == donde), None)
            if mon:
                LS.set_monitor(self.win, mon)
            self.monitor = donde
            self.pila.set_visible_child_full(self.nombre_de(f), Gtk.StackTransitionType.NONE)
            self.sitio.cx = cx
            self.sitio.layout_changed()
            self.visible = True
            self.win.present()
        else:
            self.pila.set_visible_child(f.raiz)
            self.deslizar(cx)
        self.actual = f
        self.quitar("t_repetir")
        self.t_repetir = GLib.timeout_add(1000, self.repetir)
        self.vueltas = 0
        return False

    def nombre_de(self, f):
        p = self.pila.get_page(f.raiz)
        if not p.get_name():
            p.set_name(type(f).__name__)
        return p.get_name()

    def deslizar(self, cx):
        """De un módulo a otro la tarjeta se desliza en vez de saltar (salvo con las animaciones quitadas en GTK)."""
        self.destino = cx
        if not Gtk.Settings.get_default().get_property("gtk-enable-animations"):
            self.sitio.cx = cx
            return self.sitio.layout_changed()
        if self.t_mover:
            return None
        antes = None

        def paso(_w, reloj):
            nonlocal antes
            t = reloj.get_frame_time() / 1e6
            dt, antes = (t - antes if antes else 1 / 60), t
            falta = self.destino - self.sitio.cx
            self.sitio.cx = self.destino if abs(falta) < 0.6 else self.sitio.cx + falta * (1 - math.exp(-dt / 0.045))
            self.sitio.layout_changed()
            if self.sitio.cx == self.destino:
                self.t_mover = 0
                return GLib.SOURCE_REMOVE
            return GLib.SOURCE_CONTINUE
        self.t_mover = self.pila.add_tick_callback(paso)
        return None

    def cerrar(self):
        self.t_cerrar = 0
        self.quitar("t_repetir")
        if self.t_mover:
            self.pila.remove_tick_callback(self.t_mover)
            self.t_mover = 0
        self.visible = self.dentro = False
        self.actual = None
        if self.win:
            self.win.set_visible(False)
        return False

    # ─── datos ───
    def leer(self, f):
        """Lee en otro hilo y pinta en este. Una lectura a la vez por tarjeta."""
        if f in self.leyendo:
            return False
        self.leyendo.add(f)

        def correr():
            try:
                d, bien = f.leer(), True
            except Exception as e:  # noqa: BLE001 (una lectura que falla no puede tirar el programa)
                print(f"tarjetas: {type(f).__name__}: {e!r}", file=sys.stderr)
                d, bien = None, False
            GLib.idle_add(acabar, d, bien)

        def acabar(d, bien):
            self.leyendo.discard(f)
            f.lista = True
            if bien:
                f.pintar(d)
            elif hasattr(f, "sub"):
                f.sub.set_label("No se han podido leer los datos")
            return False
        threading.Thread(target=correr, daemon=True).start()
        return False

    def repetir(self):
        self.vueltas += 1
        if not self.dentro and not self.t_cerrar and self.modulo and not self.sobre_modulo():
            self.cerrar_luego()  # la barra se ha reiniciado o se ha perdido el «sale»
        if self.actual and self.vueltas % self.actual.cada == 0:
            self.leer(self.actual)
        return True

    def sobre_modulo(self):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(0.2)
                s.connect(str(CORRE / "hypr" / os.environ["HYPRLAND_INSTANCE_SIGNATURE"] / ".socket.sock"))
                s.sendall(b"j/cursorpos")
                p = json.loads(s.recv(256))
        except (OSError, KeyError, ValueError):
            return True  # sin respuesta, no se cierra nada
        x, ancho = self.modulo
        return x - 4 <= p["x"] <= x + ancho + 4

    # ─── pruebas ───
    def recorrer(self):
        cosas = list(dict.fromkeys(fichas.MODULOS.values()))
        self.abrir(self.ficha(cosas[0]), (0, 0), 960)

        def ir():
            if not cosas:
                self.app.quit()
                return False
            f = self.ficha(cosas.pop(0))
            self.leer(f)
            self.pila.set_visible_child(f.raiz)
            GLib.timeout_add(120, esperar, f)
            return False

        def esperar(f):
            if f in self.leyendo:
                return True
            GLib.timeout_add(260, guardar, f)
            return False

        def guardar(f):
            p = Gtk.WidgetPaintable(widget=self.pila)
            s = Gtk.Snapshot()
            p.snapshot(s, p.get_intrinsic_width(), p.get_intrinsic_height())
            self.win.get_renderer().render_texture(s.to_node(), None).save_to_png(f"{self.probar}/{type(f).__name__}.png")
            return ir()
        self.modulo = None
        ir()
        return False


def abrir_buzon():
    BUZON.unlink(missing_ok=True)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_NONBLOCK)
    s.bind(str(BUZON))
    return s


def solo_una(reiniciar):
    """El cerrojo, con el PID dentro; None si ya hay otra en marcha."""
    f = open(CERROJO, "a+")
    for _ in range(40 if reiniciar else 1):
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if reiniciar:
                f.seek(0)
                pid = f.read().strip()
                if _ == 0 and pid.isdigit():
                    os.kill(int(pid), signal.SIGTERM)
                time.sleep(0.05)
            continue
        f.truncate(0)
        f.write(str(os.getpid()))
        f.flush()
        return f
    return None


def main(args):
    if args and args[0] in ("-h", "--help", "--ayuda"):
        print(__doc__.strip())
        return 0
    probar = args[1] if len(args) > 1 and args[0] == "--probar" else None
    if not probar:
        cerrojo = solo_una("--reiniciar" in args)  # noqa: F841 (se suelta al acabar)
        if cerrojo is None:
            return 0
    t = Tarjetas(probar)
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: t.app.quit() or False)
    t.app.run([])
    if not probar:
        BUZON.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
