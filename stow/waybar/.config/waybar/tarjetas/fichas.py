"""Una tarjeta por módulo de la barra. Cada una: construir() la pinta vacía, leer() coge los datos (en otro hilo) y pintar() los pone."""
import json
import os
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path

from piezas import (AMBAR, BARRA, CASA, ROJO, VERDE, C, Curva, Datos, Deslizador, Gdk, GLib, Gtk, Interruptor, Medidor, Nucleos, Segmentos,
                    Tramo, boton, caja, clases, coma, etiqueta, fila, grupo, linea, orden, suelto, tam, vaciar)

GUIONES = CASA / ".config/hypr/scripts"
PANEL = CASA / "Projects/panel-maestro/scripts/desktop"
sys.path[:0] = [str(BARRA / "scripts"), str(PANEL)]


def leer_archivo(ruta, defecto=""):
    try:
        return Path(ruta).read_text().strip()
    except (OSError, ValueError):
        return defecto


def numero(ruta, defecto=0):
    try:
        return int(leer_archivo(ruta, defecto))
    except ValueError:
        return defecto


def sensores():
    return {leer_archivo(h / "name"): h for h in Path("/sys/class/hwmon").glob("hwmon*")}


def interfaz():
    """La de la ruta por defecto (la de menor métrica)."""
    rutas = [f.split() for f in leer_archivo("/proc/net/route").splitlines()[1:]]
    rutas = [r for r in rutas if len(r) > 6 and r[1] == "00000000"]
    return min(rutas, key=lambda r: int(r[6]))[0] if rutas else None


# ─── historia: unas lecturas baratas de /proc y /sys cada 2 s, para que las curvas salgan ya hechas ───
class Historia:
    N = 90

    def __init__(self):
        self.cpu, self.mem, self.temp, self.baja, self.sube = (deque(maxlen=self.N) for _ in range(5))
        self.nucleos, self.antes, self.red = [], None, None
        s = sensores()
        self.termo = s["acpitz"] / "temp1_input" if "acpitz" in s else Path("/sys/class/thermal/thermal_zone0/temp")
        self.apuntar()

    def apuntar(self):
        ahora = []
        for li in leer_archivo("/proc/stat").splitlines():
            if not li.startswith("cpu"):
                break
            v = [int(x) for x in li.split()[1:9]]
            ahora.append((sum(v), v[3] + v[4]))
        if self.antes and len(self.antes) == len(ahora):
            uso = [100 * (1 - (q - q0) / (t - t0)) if t > t0 else 0 for (t, q), (t0, q0) in zip(ahora, self.antes)]
            self.cpu.append(uso[0])
            self.nucleos = uso[1:]
        self.antes = ahora
        self.memoria = {k: int(v.split()[0]) * 1024 for k, v in (li.split(":") for li in leer_archivo("/proc/meminfo").splitlines())}
        self.mem.append(100 * (1 - self.memoria["MemAvailable"] / self.memoria["MemTotal"]))
        self.temp.append(numero(self.termo) / 1000)
        i, t = interfaz(), time.monotonic()
        if i:
            base = f"/sys/class/net/{i}/statistics/"
            rx, tx = numero(base + "rx_bytes"), numero(base + "tx_bytes")
            if self.red and self.red[0] == i and t > self.red[1]:
                dt = t - self.red[1]
                self.baja.append(max(0, rx - self.red[2]) / dt)
                self.sube.append(max(0, tx - self.red[3]) / dt)
            self.red = (i, t, rx, tx)
        return True


def procesos():
    """{nombre: (tics de CPU, bytes propios)}, sumando los procesos con el mismo nombre."""
    pagina, total = os.sysconf("SC_PAGE_SIZE"), {}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            s = (p / "stat").read_text()
            m = (p / "statm").read_text().split()
        except OSError:
            continue
        nombre, resto = s[s.index("(") + 1:s.rindex(")")], s[s.rindex(")") + 2:].split()
        a, b = total.get(nombre, (0, 0))
        total[nombre] = a + int(resto[11]) + int(resto[12]), b + (int(m[1]) - int(m[2])) * pagina
    return total


class Ficha:
    ancho, cada = 360, 2  # px; segundos entre lecturas mientras se ve
    cierra = ()           # botones del ratón sobre el módulo que abren otra cosa: la tarjeta se quita

    def __init__(self, app):
        self.app = app
        self.raiz = caja(sep=12, clase="hoja", width_request=self.ancho)
        for w in self.construir():
            self.raiz.append(w)

    def cabeza(self, icono, titulo, *derecha):
        self.icono = etiqueta(icono, "icono chapa", xalign=0.5, valign=Gtk.Align.CENTER)
        self.titulo, self.sub = etiqueta(titulo, "titulo", corta=True), etiqueta("", "suave", corta=True)
        return linea(self.icono, caja(self.titulo, self.sub, sep=0, hexpand=True, valign=Gtk.Align.CENTER), *derecha, sep=12)

    def cifra(self):
        self.gran = etiqueta("—", "cifra", valign=Gtk.Align.CENTER)
        return self.gran

    def hacer(self, *args, cerrar=False):
        """Una orden de un botón; al acabar se vuelve a leer."""
        if cerrar:
            suelto(*args)
            return self.app.cerrar()

        def correr():
            orden(*[str(a) for a in args], espera=10)
            GLib.idle_add(lambda: self.app.leer(self) and False)
        threading.Thread(target=correr, daemon=True).start()

    def construir(self):
        return []

    def leer(self):
        return None

    def pintar(self, d):
        pass


def lista(contenedor, filas):
    """Filas «nombre · barra · valor». filas: [(nombre, fracción, valor)]."""
    vaciar(contenedor)
    for nombre, f, valor in filas:
        m = Medidor(6, 90)
        m.poner((f, C["color15"]))
        contenedor.append(linea(etiqueta(nombre, corta=True), m, etiqueta(valor, "suave num", xalign=1, width_chars=8)))


# ─── energía ───
class Energia(Ficha):
    cierra = (3,)
    ESTADO = {"Charging": "Cargando", "Discharging": "Con batería", "Full": "Cargada", "Not charging": "Enchufado, sin cargar"}
    ICONOS = "\U000F008E\U000F007A\U000F007B\U000F007C\U000F007D\U000F007E\U000F007F\U000F0080\U000F0081\U000F0082\U000F0079"

    def construir(self):
        self.nivel = Medidor(12)
        self.datos = Datos("Potencia", "Tiempo", "Salud")
        self.perfil = Segmentos([("power-saver", "Ahorro"), ("balanced", "Equilibrado"), ("performance", "Rendimiento")],
                                lambda k: self.hacer("powerprofilesctl", "set", k), "Perfil de energía")
        return [self.cabeza(self.ICONOS[-1], "Batería", self.cifra()), self.nivel, self.datos.w, etiqueta("Perfil de energía", "seccion"), self.perfil.w]

    def leer(self):
        b = next(Path("/sys/class/power_supply").glob("BAT*"), None)
        d = dict(li.split("=", 1) for li in leer_archivo(b / "uevent").splitlines()) if b else {}
        return {k.removeprefix("POWER_SUPPLY_"): v for k, v in d.items()}, orden("powerprofilesctl", "get")

    def pintar(self, d):
        b, perfil = d
        self.perfil.poner(perfil)
        if not b:
            return self.sub.set_label("Sin batería")
        pct, estado = int(b.get("CAPACITY", 0)), b.get("STATUS", "")
        n = lambda *ks: next((int(b[k]) for k in ks if k in b), 0)  # noqa: E731
        ahora, llena, diseno = n("CHARGE_NOW", "ENERGY_NOW"), n("CHARGE_FULL", "ENERGY_FULL"), n("CHARGE_FULL_DESIGN", "ENERGY_FULL_DESIGN")
        ritmo = abs(n("CURRENT_NOW", "POWER_NOW"))
        vatios = ritmo * n("VOLTAGE_NOW") / 1e12 if "CURRENT_NOW" in b else ritmo / 1e6
        falta = llena - ahora if estado == "Charging" else ahora if estado == "Discharging" else 0
        horas = falta / ritmo if ritmo and falta > 0 else 0
        self.gran.set_label(f"{pct} %")
        self.icono.set_label("\U000F0084" if estado == "Charging" else "\U000F06A5" if estado != "Discharging" else self.ICONOS[pct // 10])
        self.sub.set_label(self.ESTADO.get(estado, estado))
        self.nivel.poner((pct / 100, ROJO if pct <= 15 else AMBAR if pct <= 30 else C["color15"]))
        self.datos.poner(Potencia=f"{coma(vatios)} W" if vatios else "—", Tiempo=f"{int(horas)} h {int(horas % 1 * 60):02d}" if horas else "—",
                         Salud=f"{100 * llena // diseno} %" if diseno else "—")


# ─── sistema ───
class Cpu(Ficha):
    def construir(self):
        self.curva, self.nucleos = Curva(60, maximo=100), Nucleos()
        self.datos = Datos("Frecuencia", "Carga", "Núcleos")
        self.top = caja(sep=6)
        self.previo = None
        return [self.cabeza("\U000F0EE0", "Procesador", self.cifra()), self.curva, self.nucleos, self.datos.w, etiqueta("Lo que más usa", "seccion"),
                self.top, boton("Abrir btop", lambda: self.hacer(GUIONES / "WaybarScripts.sh", "--btop", cerrar=True), icono="\U000F04C5")]

    def leer(self):
        if not self.previo or time.monotonic() - self.previo[0] > 8:
            self.previo = time.monotonic(), procesos()
            time.sleep(0.25)
        t0, p0 = self.previo
        t, p = self.previo = time.monotonic(), procesos()
        hz = os.sysconf("SC_CLK_TCK") * (t - t0) * os.cpu_count()
        top = sorted(((100 * max(0, v[0] - p0.get(k, v)[0]) / hz, k) for k, v in p.items()), reverse=True)[:4]
        mhz = [numero(f) for f in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")]
        return top, max(mhz, default=0) / 1e6, os.getloadavg()[0]

    def pintar(self, d):
        top, ghz, carga = d
        h = self.app.historia
        self.gran.set_label(f"{round(h.cpu[-1])} %" if h.cpu else "—")
        self.sub.set_label("Últimos 3 minutos")
        self.curva.poner((h.cpu, C["color15"]))
        self.nucleos.poner(h.nucleos)
        self.datos.poner(Frecuencia=f"{coma(ghz)} GHz", Carga=coma(carga), Núcleos=os.cpu_count())
        lista(self.top, [(k, v / max(top[0][0], 1), f"{coma(v)} %") for v, k in top])


class Memoria(Ficha):
    def construir(self):
        self.curva, self.reparto = Curva(56, maximo=100), Medidor(12)
        self.datos = Datos("En uso", "Caché", "Libre", "Swap")
        self.top = caja(sep=6)
        return [self.cabeza("\U000F035B", "Memoria", self.cifra()), self.curva, self.reparto, self.datos.w, etiqueta("Lo que más ocupa", "seccion"),
                self.top, boton("Abrir btop", lambda: self.hacer(GUIONES / "WaybarScripts.sh", "--btop", cerrar=True), icono="\U000F04C5")]

    def leer(self):
        return sorted(((v[1], k) for k, v in procesos().items()), reverse=True)[:4]

    def pintar(self, top):
        h, m = self.app.historia, self.app.historia.memoria
        gib = lambda b: coma(b / 2**30)  # noqa: E731
        total, uso, libre = m["MemTotal"], m["MemTotal"] - m["MemAvailable"], m["MemFree"]
        cache = max(0, total - uso - libre)
        self.gran.set_label(f"{round(100 * uso / total)} %")
        self.sub.set_label(f"{gib(uso)} de {gib(total)} GiB")
        self.curva.poner((h.mem, C["color15"]))
        self.reparto.poner((uso / total, C["color15"]), (cache / total, "#3A4454"))
        self.datos.poner(En_uso=gib(uso), Caché=gib(cache), Libre=gib(libre), Swap=gib(m["SwapTotal"] - m["SwapFree"]))
        lista(self.top, [(k, v / top[0][0], f"{gib(v)} GiB") for v, k in top])


class Temperatura(Ficha):
    CRITICA = 82  # la misma que critical-threshold en Modules

    def construir(self):
        self.curva, self.barra = Curva(60, minimo=30, maximo=100), Medidor(12)
        self.datos = Datos("Procesador", "Disco", "Wi-Fi")
        self.aire = etiqueta("", "suave")
        return [self.cabeza("\U000F050F", "Temperatura", self.cifra()), self.curva, self.barra, self.datos.w, self.aire,
                boton("Abrir nvtop", lambda: self.hacer(GUIONES / "WaybarScripts.sh", "--nvtop", cerrar=True), icono="\U000F08AE")]

    def leer(self):
        s = sensores()
        g = lambda n: numero(s[n] / "temp1_input") // 1000 if n in s else None  # noqa: E731
        aire = [numero(f) for f in sorted(s["msi_wmi_platform"].glob("fan*_input"))] if "msi_wmi_platform" in s else []
        return g("coretemp"), g("nvme"), g("iwlwifi_1"), aire

    def pintar(self, d):
        cpu, disco, wifi, aire = d
        t = self.app.historia.temp[-1]
        color = ROJO if t >= self.CRITICA else AMBAR if t >= self.CRITICA - 10 else C["color15"]
        self.gran.set_label(f"{round(t)}°")
        self.sub.set_label("Muy alta" if t >= self.CRITICA else "Alta" if t >= self.CRITICA - 10 else "Normal")
        self.curva.poner((self.app.historia.temp, color))
        self.barra.poner((t / 100, color), marca=self.CRITICA / 100)
        self.datos.poner(**{k: f"{v}°" if v else "—" for k, v in (("Procesador", cpu), ("Disco", disco), ("Wi-Fi", wifi))})
        giran = [v for v in aire if v]
        self.aire.set_label(f"Ventiladores: {' y '.join(map(str, giran))} rpm" if giran else "Ventiladores parados")


# ─── música ───
class Musica(Ficha):
    cada = 1
    CAMPOS = "{{playerName}}\t{{status}}\t{{position}}\t{{mpris:length}}\t{{mpris:artUrl}}\t{{title}}\t{{artist}}\t{{album}}"

    def construir(self):
        self.url, self.fallo = None, ("", 0)
        # La imagen va superpuesta a una caja de 92 px: así su tamaño original no cuenta y se recorta al centro
        self.imagen = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        self.foto = clases(Gtk.Overlay(child=Gtk.Box(width_request=92, height_request=92), overflow=Gtk.Overflow.HIDDEN,
                                       valign=Gtk.Align.CENTER), "caratula")
        self.foto.add_overlay(self.imagen)
        self.titulo, self.sub = etiqueta("Nada sonando", "titulo", corta=True), etiqueta("", "suave", corta=True)
        self.donde = etiqueta("", "suave menor", corta=True)
        self.pos = Deslizador("Posición", lambda v: self.hacer("playerctl", "position", str(int(v))), maximo=1, paso=1)
        self.va, self.dura = etiqueta("0:00", "suave menor num"), etiqueta("0:00", "suave menor num", xalign=1, hexpand=True)
        self.b_play = boton("", lambda: self.hacer("playerctl", "play-pause"), "redondo gordo principal", "\U000F040A", "Reproducir o pausar")
        mandos = linea(boton("", lambda: self.hacer("playerctl", "previous"), "redondo", "\U000F04AE", "Anterior", valign=Gtk.Align.CENTER), self.b_play,
                       boton("", lambda: self.hacer("playerctl", "next"), "redondo", "\U000F04AD", "Siguiente", valign=Gtk.Align.CENTER),
                       sep=14, halign=Gtk.Align.CENTER)
        return [linea(self.foto, caja(self.titulo, self.sub, self.donde, sep=2, hexpand=True, valign=Gtk.Align.CENTER), sep=14),
                caja(self.pos.w, linea(self.va, self.dura), sep=0), mandos]

    def leer(self):
        d = orden("playerctl", "metadata", "--format", self.CAMPOS).split("\t")
        if len(d) < 2:
            return None, None
        d += [""] * (8 - len(d))  # (los campos vacíos del final se pierden al recortar)
        foto = None
        # Una carátula de Internet que falla se reintenta cada 10 s, no cada segundo: la espera frenaba el tiempo de la canción
        if d[4] and d[4] != self.url and not (d[4] == self.fallo[0] and time.monotonic() - self.fallo[1] < 10):
            try:  # solo la dirección que da el propio reproductor
                if d[4].startswith(("file://", "https://")):
                    with urllib.request.urlopen(d[4], timeout=3) as r:
                        foto = Gdk.Texture.new_from_bytes(GLib.Bytes.new(r.read(8_000_000)))
            except (OSError, ValueError, GLib.Error):
                pass
            if not foto and d[4].startswith("https://"):
                self.fallo = d[4], time.monotonic()
        return d, foto

    def pintar(self, datos):
        d, foto = datos
        self.b_play.set_sensitive(bool(d))
        if not d:
            self.titulo.set_label("Nada sonando")
            self.sub.set_label("Abre algo que suene y sale aquí")
            self.donde.set_label("")
            self.foto.set_visible(False)
            self.pos.w.set_sensitive(False)
            return None
        quien, estado, pos, dura, url, titulo, artista, album = d[:8]
        if url != self.url or not url:
            self.imagen.set_paintable(foto)
            self.foto.set_visible(foto is not None)
            self.url = url if foto else None
        s = lambda v: int(v or 0) // 1_000_000  # noqa: E731
        reloj = lambda t: f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"  # noqa: E731
        self.titulo.set_label(titulo or "Sin título")
        self.sub.set_label(" · ".join(x for x in (artista, album) if x))
        self.donde.set_label(quien.capitalize())
        self.pos.w.set_range(0, max(1, s(dura)))
        self.pos.poner(s(pos))
        self.pos.w.set_sensitive(bool(s(dura)))
        self.va.set_label(reloj(s(pos)))
        self.dura.set_label(reloj(s(dura)) if s(dura) else "En directo")
        self.b_play.get_child().set_label("\U000F03E4" if estado == "Playing" else "\U000F040A")


# ─── red ───
class Red(Ficha):
    def construir(self):
        self.curva = Curva(64)
        self.baja, self.sube = etiqueta("—", "num fuerte acento"), etiqueta("—", "num fuerte ambar", xalign=1, hexpand=True)
        self.datos = Datos("Dirección", "Enlace", "Señal")
        self.tail = etiqueta("", "suave")
        return [self.cabeza("\U000F0317", "Red"), self.curva, linea(self.baja, self.sube), self.datos.w, self.tail,
                boton("Cambiar de red", lambda: self.hacer(GUIONES / "WaybarScripts.sh", "--nmtui", cerrar=True), icono="\U000F0493")]

    def leer(self):
        i = interfaz()
        if not i:
            return None
        g = orden("nmcli", "-g", "GENERAL.TYPE,GENERAL.CONNECTION,IP4.ADDRESS", "device", "show", i).splitlines() + [""] * 3
        wifi = next((li.split(":") for li in orden("nmcli", "-t", "-f", "IN-USE,SIGNAL,RATE", "device", "wifi", "list", "ifname", i, "--rescan", "no")
                     .splitlines() if li.startswith("*")), None) if g[0] == "wifi" else None
        return i, g, wifi, numero(f"/sys/class/net/{i}/speed"), Path("/sys/class/net/tailscale0").exists()

    def pintar(self, d):
        if not d:
            self.icono.set_label("\U000F0319")
            self.titulo.set_label("Sin conexión")
            return self.sub.set_label("")
        i, g, wifi, mbit, tail = d
        h = self.app.historia
        cable = g[0] != "wifi"
        self.icono.set_label("\U000F0200" if cable else "\U000F05A9")
        self.titulo.set_label("Cable" if cable else g[1])
        self.sub.set_label(f"{'Ethernet' if cable else 'Wi-Fi'} · {i}")
        self.curva.poner((h.baja, C["color15"]), (h.sube, AMBAR))
        self.baja.set_label(f"↓ {tam(h.baja[-1], True)}" if h.baja else "↓ —")
        self.sube.set_label(f"↑ {tam(h.sube[-1], True)}" if h.sube else "↑ —")
        self.datos.v["Señal"].get_parent().set_visible(not cable)
        self.datos.poner(Dirección=g[2].split("/")[0].split(" ")[0] or "—", Enlace=wifi[2] if wifi else f"{mbit} Mbit/s" if mbit > 0 else "—",
                         Señal=f"{wifi[1]} %" if wifi else "—")
        self.tail.set_label("Tailscale activo" if tail else "")
        self.tail.set_visible(tail)


# ─── sonido, brillo, suspensión ───
class Sonido(Ficha):
    cierra = (3,)

    def construir(self):
        self.vol = Deslizador("Volumen", lambda v: self.hacer("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{int(v)}%"))
        self.mic = Deslizador("Micrófono", lambda v: self.hacer("wpctl", "set-volume", "@DEFAULT_AUDIO_SOURCE@", f"{int(v)}%"))
        self.b_vol = boton("", lambda: self.hacer("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"), "redondo", "\U000F057E", "Silenciar")
        self.b_mic = boton("", lambda: self.hacer("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"), "redondo", "\U000F036C", "Silenciar el micrófono")
        self.n_mic = etiqueta("—", "suave num", xalign=1, width_chars=5)
        self.f_vol, self.f_mic = linea(self.b_vol, self.vol.w), linea(self.b_mic, self.mic.w, self.n_mic)
        self.salidas = caja(sep=2)
        return [self.cabeza("\U000F057E", "Sonido", self.cifra()), self.f_vol, etiqueta("Salida", "seccion"), self.salidas,
                etiqueta("Micrófono", "seccion"), self.f_mic,
                linea(boton("Altavoz o auriculares", lambda: self.hacer(BARRA / "scripts/perfil_audio.sh"), icono="\U000F04E1", hexpand=True),
                      boton("Mezclador", lambda: self.hacer("pavucontrol", "-t", "3", cerrar=True), icono="\U000F062E"), sep=8)]

    @staticmethod
    def nombre(s):
        n = s["name"]
        if "Speaker" in n:
            return "Altavoz del portátil"
        if "Headphones" in n:
            return "Auriculares"
        d = s.get("description") or n
        if "HDMI" in n:
            return f"Monitor {d[d.index('[') + 1:d.index(']')]}" if "[" in d and "]" in d else "Monitor HDMI"
        return d

    def leer(self):
        def uno(que):  # «Volume: 0.59 [MUTED]»
            t = orden("wpctl", "get-volume", que).split()
            return (round(float(t[1]) * 100), "[MUTED]" in t) if len(t) > 1 else (0, True)
        try:
            sinks = json.loads(orden("pactl", "-f", "json", "list", "sinks") or "[]")
        except ValueError:
            sinks = []
        puesto = orden("pactl", "get-default-sink")
        salidas = [(s["name"], self.nombre(s), s["name"] == puesto) for s in sinks
                   if s["name"] == puesto or not s.get("ports") or any(p.get("availability") != "not available" for p in s["ports"])]
        return uno("@DEFAULT_AUDIO_SINK@"), uno("@DEFAULT_AUDIO_SOURCE@"), salidas

    def pintar(self, d):
        (v, mudo), (m, mic_mudo), salidas = d
        self.gran.set_label(f"{v} %")
        self.sub.set_label("Silenciado" if mudo else next((n for _, n, p in salidas if p), ""))
        self.vol.poner(min(v, 100))
        self.mic.poner(min(m, 100))
        self.n_mic.set_label(f"{m} %")
        self.b_vol.get_child().set_label("\U000F0581" if mudo else "\U000F057E")
        self.b_mic.get_child().set_label("\U000F036D" if mic_mudo else "\U000F036C")
        for f, callado in ((self.f_vol, mudo), (self.f_mic, mic_mudo)):
            (f.add_css_class if callado else f.remove_css_class)("callado")
        if salidas and salidas != getattr(self, "visto", None):  # al cambiar de perfil no hay ninguna un instante: que la tarjeta no encoja y crezca
            self.visto = salidas
            vaciar(self.salidas)
            for nombre, texto, puesto in salidas:
                b = Gtk.Button(child=linea(etiqueta("\U000F0134" if puesto else "\U000F0130", "icono chico"), etiqueta(texto, corta=True)))
                b.connect("clicked", lambda _b, n=nombre: self.hacer("pactl", "set-default-sink", n))
                self.salidas.append(clases(b, "fila puesto" if puesto else "fila"))


class Brillo(Ficha):
    ancho = 320

    def construir(self):
        self.luz = Deslizador("Brillo", lambda v: self.hacer("brightnessctl", "set", f"{int(v)}%"), minimo=5)
        self.noche = Interruptor("Luz nocturna", lambda _v: self.hacer(GUIONES / "Hyprsunset.sh", "toggle"))
        return [self.cabeza("\U000F00E0", "Brillo", self.cifra()), self.luz.w, grupo(fila("Luz nocturna", self.noche.w, "Colores más cálidos"))]

    def leer(self):
        return orden("brightnessctl", "-m").split(","), '"class":"on"' in orden(str(GUIONES / "Hyprsunset.sh"), "status")

    def pintar(self, d):
        b, noche = d
        pct = int(b[3].rstrip("%")) if len(b) > 3 else 0
        self.gran.set_label(f"{pct} %")
        self.sub.set_label("Pantalla del portátil")
        self.luz.poner(pct)
        self.noche.poner(noche)


class Pensando(Ficha):
    ancho = 330

    def construir(self):
        self.s = Interruptor("Modo pensando", lambda _v: self.hacer(GUIONES / "ThinkingMode.sh"))
        self.texto = etiqueta("", "suave", wrap=True, max_width_chars=36)
        return [self.cabeza("\U000F0904", "Modo pensando", self.s.w), self.texto]

    def leer(self):
        return '"activo"' in orden(str(BARRA / "scripts/modo_pensando.sh"))

    def pintar(self, activo):
        self.s.poner(activo)
        self.icono.set_label("\U000F0176" if activo else "\U000F0904")
        self.sub.set_label("Activado" if activo else "Desactivado")
        self.texto.set_label("El portátil no se bloquea, no apaga la pantalla y no se suspende, ni al cerrar la tapa." if activo else
                             "Bloqueo a los 5 minutos y suspensión a los 15. Actívalo para dejar algo trabajando.")


# ─── tiempo ───
class Tiempo(Ficha):
    ancho, cada = 450, 60
    CIELO = dict(despejado=("1F4E9E", "3D73BD"), nubes=("3C5778", "5B6F83"), lluvia=("2A3A4E", "3F566E"), tormenta=("1E1B33", "45406A"),
                 nieve=("4F617A", "66758A"), niebla=("55595F", "6C6E71"), noche=("0E1330", "2B315C"))

    def construir(self):
        self.puesto = None
        self.g_icono, self.g_temp = etiqueta("", "icono grande"), etiqueta("—", "cifra")
        self.g_desc, self.g_mas, self.g_sol = etiqueta("", "fuerte"), etiqueta("", "menor"), etiqueta("", "menor")
        self.cielo = linea(self.g_icono, caja(self.g_temp, self.g_desc, sep=0, hexpand=True, valign=Gtk.Align.CENTER),
                           caja(self.g_mas, self.g_sol, sep=4, valign=Gtk.Align.CENTER), sep=16, clase="cielo")
        self.vista = Segmentos([("horas", "Próximas horas"), ("dias", "Próximos días")], self.elegir, "Previsión")
        self.prevision = caja(sep=0)
        self.pie = etiqueta("", "suave menor", corta=True)
        # Las pestañas, debajo: la tarjeta crece hacia arriba y así no se mueven de debajo del ratón al cambiar de vista
        return [self.cielo, self.prevision, self.vista.w,
                linea(self.pie, boton("Actualizar", lambda: self.hacer(BARRA / "scripts/clima.py", "--forzar"), icono="\U000F0450"),
                      boton("AEMET", lambda: self.hacer("xdg-open", "https://www.aemet.es/es/eltiempo/prediccion/municipios/jaen-id23050", cerrar=True)))]

    def elegir(self, k):
        self.hacer(BARRA / "scripts/clima.py", "--vista", k)

    def leer(self):
        import clima
        d, sin_red = clima.obtener(False)
        return clima, d, sin_red, leer_archivo(clima.VISTA, "horas")

    def pintar(self, datos):
        clima, d, sin_red, vista = datos
        if not d:
            self.g_desc.set_label("Sin datos del tiempo")
            return self.pie.set_label("Pulsa Actualizar para reintentar")
        a, dd = d["current"], d["daily"]
        desc, cat, icono = clima.tiempo(a["weather_code"], a["is_day"])
        clave = cat if a["is_day"] or cat in ("lluvia", "tormenta") else "noche"
        if clave != self.puesto:
            if self.puesto:
                self.cielo.remove_css_class("c-" + self.puesto)
            self.cielo.add_css_class("c-" + clave)
            self.puesto = clave
        self.g_icono.set_label(icono)
        self.g_temp.set_label(f"{round(a['temperature_2m'])}°")
        self.g_desc.set_label(desc)
        self.g_mas.set_label(f"Sensación {round(a['apparent_temperature'])}°\nHumedad {a['relative_humidity_2m']} %\n"
                             f"Viento {round(a['wind_speed_10m'])} km/h {clima.RUMBOS[round(a['wind_direction_10m'] / 45) % 8]}")
        self.g_sol.set_label(f"Sol {dd['sunrise'][0][11:]} a {dd['sunset'][0][11:]}")
        hora = datetime.fromtimestamp(d["obtenido"]).strftime("%H:%M")
        self.pie.set_label(f"{clima.LUGAR} · {'sin conexión, de las' if sin_red else 'actualizado a las'} {hora}")
        self.vista.poner("dias" if vista == "dias" else "horas")
        vaciar(self.prevision)
        self.prevision.append(self.dias(clima, dd) if vista == "dias" else self.horas(clima, d))

    @staticmethod
    def agua(p, **kw):
        return etiqueta(f"{p or 0} %", "num menor " + ("acento fuerte" if (p or 0) >= 30 else "suave"), **kw)

    def horas(self, clima, d):
        h, ahora = d["hourly"], d["current"]["time"][:13]
        i0 = next((i for i, t in enumerate(h["time"]) if t[:13] > ahora), 0)
        f = linea(sep=0, homogeneous=True, clase="datos")
        for i in range(i0, min(i0 + 8, len(h["time"]))):
            _, _, icono = clima.tiempo(h["weather_code"][i], h["is_day"][i])
            f.append(caja(etiqueta(h["time"][i][11:13] + " h", "suave menor num", xalign=0.5), etiqueta(icono, "icono", xalign=0.5),
                          etiqueta(f"{round(h['temperature_2m'][i])}°", "num fuerte", xalign=0.5),
                          self.agua(h["precipitation_probability"][i], xalign=0.5), sep=6, clase="estrecha"))
        return f

    def dias(self, clima, dd):
        lo, hi = min(dd["temperature_2m_min"]), max(dd["temperature_2m_max"])
        g = grupo()
        for i, f in enumerate(dd["time"]):
            desc, _, icono = clima.tiempo(dd["weather_code"][i])
            a, b = dd["temperature_2m_min"][i], dd["temperature_2m_max"][i]
            g.append(linea(etiqueta("Hoy" if i == 0 else clima.DIAS_SEMANA[date.fromisoformat(f).weekday()], "fuerte", width_chars=4),
                           etiqueta(icono, "icono chico", xalign=0.5, width_request=20), etiqueta(desc, "suave", corta=True), self.agua(dd["precipitation_probability_max"][i], xalign=1),
                           etiqueta(f"{round(a)}°", "suave num", xalign=1, width_chars=3), Tramo(a, b, lo, hi),
                           etiqueta(f"{round(b)}°", "num fuerte", xalign=1, width_chars=3)))
        return g


# ─── agenda y contador (Panel) ───
class Agenda(Ficha):
    ancho, cada = 400, 10
    cierra = (1, 3)
    GUION = PANEL / "panel_agenda.py"

    def construir(self):
        self.hecho = None
        self.mes = etiqueta("", "fuerte", xalign=0.5, hexpand=True)
        mover = lambda n: lambda: self.hacer(self.GUION, "--mes", n)  # noqa: E731
        self.b_hoy = boton("Hoy", mover("0"))
        self.rejilla = Gtk.Grid(column_homogeneous=True, row_spacing=2, column_spacing=2)
        self.listas = caja(sep=6)
        return [self.cabeza("\U000F0E17", "", self.b_hoy),
                linea(boton("", mover("-1"), "redondo", "\U000F0141", "Mes anterior"), self.mes, boton("", mover("+1"), "redondo", "\U000F0142", "Mes siguiente")),
                self.rejilla, self.listas,
                linea(boton("Centro de mando", lambda: self.hacer(self.GUION, "--menu", cerrar=True), "principal", hexpand=True),
                      boton("Evento rápido", lambda: self.hacer(PANEL / "quick_capture.sh", "--evento", cerrar=True), icono="\U000F0415"))]

    def leer(self):
        import panel_agenda as pa
        try:  # la caché que el propio módulo renueva cada 15 s: aquí no se pregunta al Panel
            d = json.loads(pa.AGENDA.read_text())
        except (OSError, ValueError):
            d = {}
        return pa, d, numero(pa.MONTH)

    def pintar(self, datos):
        pa, d, salto = datos
        hoy = date.today()
        self.titulo.set_label(f"{pa.DIAS[hoy.weekday()].capitalize()}, {hoy.day} de {pa.MESES[hoy.month - 1]}")
        vieja = time.time() - d.get("saved_at", 0) > 120
        self.sub.set_label("Sin conexión con el Panel" if vieja else f"Semana {hoy.isocalendar().week}")
        clave = hoy, salto, json.dumps(d.get("entries")), len(d.get("overdue") or [])
        if clave == self.hecho:
            return
        self.hecho = clave
        self.b_hoy.set_visible(salto != 0)
        m = hoy.month - 1 + salto
        ref = date(hoy.year + m // 12, m % 12 + 1, 1)
        self.mes.set_label(f"{pa.MESES[ref.month - 1].capitalize()} {ref.year}")
        entradas = d.get("entries") or []
        marcados = {e["start"][:10] for e in entradas}
        vaciar(self.rejilla)
        for c, letra in enumerate("LMXJVSD"):
            self.rejilla.attach(etiqueta(letra, "suave menor", xalign=0.5), c, 0, 1, 1)
        lunes = ref - timedelta(days=ref.weekday())
        for f in range(1, 7):  # siempre seis semanas: las flechas del mes no se mueven
            for c in range(7):
                dia = lunes + timedelta(days=7 * (f - 1) + c)
                clase = "hoy" if dia == hoy else "fuera" if dia.month != ref.month else "algo" if dia.isoformat() in marcados else "finde" if c > 4 else ""
                self.rejilla.attach(etiqueta(str(dia.day), "dia " + clase, xalign=0.5), c, f, 1, 1)
        vaciar(self.listas)
        for dia, nombre, tope in ((hoy, "Hoy", 6), (hoy + timedelta(days=1), "Mañana", 3)):
            suyas = sorted((e for e in entradas if pa.on_day(e, dia)), key=lambda e: (not e["all_day"], e["start"]))
            pend = [e for e in suyas if e["kind"] != "event"]
            self.listas.append(linea(etiqueta(nombre, "seccion", hexpand=True),
                                     etiqueta(f"{sum(bool(e.get('done')) for e in pend)} de {len(pend)} hechas" if pend else "", "suave menor")))
            filas = [self.entrada(pa, e) for e in suyas[:tope]] or [etiqueta("Nada", "suave")]
            if len(suyas) > tope:
                filas.append(etiqueta(f"y {len(suyas) - tope} más", "suave menor"))
            self.listas.append(caja(*filas, sep=5))
        if d.get("overdue"):
            self.listas.append(etiqueta(f"Atrasadas: {len(d['overdue'])}", "rojo fuerte"))

    @staticmethod
    def entrada(pa, e):
        tipo, hecha = pa.kind_of(e), e.get("done")
        color = pa.CAT.get(e.get("color") or "") or pa.KIND_COLOR.get(tipo, C["color15"])
        punto = etiqueta("", "icono chico", xalign=0.5, width_request=18)
        punto.set_markup(f"<span color='{color}'>{pa.I_DONE if hecha else pa.ICON.get(tipo, pa.ICON['evento'])}</span>")
        pasos = e.get("steps") or []
        return linea(punto, etiqueta("" if e["all_day"] else e["start"][11:16], "suave num", width_chars=5),
                     etiqueta(e["title"], "hecha" if hecha else None, corta=True),
                     etiqueta(f"{sum(bool(s.get('done')) for s in pasos)}/{len(pasos)}" if pasos else "", "suave menor num"))


class Contador(Ficha):
    ancho, cada = 330, 1
    cierra = (3,)
    GUION = PANEL / "panel_contador.py"

    def construir(self):
        self.estado, self.pedido = None, 0
        self.barra = Medidor(10)
        self.b = boton("Pausar", self.cambiar, "principal", hexpand=True)
        return [self.cabeza("\U000F13AB", "Contador", self.cifra()), self.barra,
                linea(self.b, boton("Más", lambda: self.hacer(self.GUION, "--menu", cerrar=True), icono="\U000F01D8"))]

    def cambiar(self):
        self.pedido = 0
        self.hacer(self.GUION, "--toggle")

    def leer(self):
        import panel_contador as pc
        if time.monotonic() - self.pedido > 10:
            self.estado, self.pedido = pc.fetch(False), time.monotonic()
        return pc, *self.estado

    def pintar(self, d):
        pc, estado, desfase = d
        a = (estado or {}).get("activa")
        self.b.set_sensitive(bool(a))
        if not a:
            self.gran.set_label("—")
            return self.sub.set_label("Nada en marcha" if estado is not None else "Panel sin conexión")
        s, marcha = pc.elapsed(a, desfase), a["estado"] == "marcha"
        self.titulo.set_label(a["titulo"])
        if a.get("pomodoro"):
            f = pc.fase(a["pomodoro"], s)
            dura = a["pomodoro"][f["fase"]] * 60
            self.gran.set_label(pc.clock(f["queda"]))
            self.sub.set_label(f"{f['fase'].capitalize()} · vuelta {f['vuelta']}")
            self.barra.poner((1 - f["queda"] / dura, C["color15"] if f["fase"] == "trabajo" else VERDE))
        else:
            prev = (a.get("prevista_min") or 0) * 60
            self.gran.set_label(pc.clock(s))
            self.sub.set_label(f"{a['prevista_min']} min previstos" if prev else "Sin tiempo previsto")
            self.barra.poner((s / prev, AMBAR if s > prev else C["color15"]) if prev else (0, C["color15"]))
        if not marcha:
            self.sub.set_label("En pausa")
        self.b.get_child().set_label("Pausar" if marcha else "Seguir")


# ─── avisos y apagado ───
class Avisos(Ficha):
    ancho = 330
    cierra = (1,)

    def construir(self):
        self.s = Interruptor("No molestar", lambda _v: self.hacer("swaync-client", "-d", "-sw"))
        self.b_quitar = boton("Borrar todos", lambda: self.hacer("swaync-client", "-C", "-sw"), icono="\U000F0A7A")
        return [self.cabeza("\U000F009A", "Avisos", self.cifra()), grupo(fila("No molestar", self.s.w, "Llegan sin sonar ni salir en pantalla")),
                linea(boton("Abrir el centro", lambda: self.hacer("swaync-client", "-op", "-sw", cerrar=True), "principal", hexpand=True), self.b_quitar)]

    def leer(self):
        return orden("swaync-client", "-c", "-sw"), orden("swaync-client", "-D", "-sw") == "true"

    def pintar(self, d):
        n, callado = int(d[0]) if d[0].isdigit() else 0, d[1]
        self.gran.set_label(str(n))
        self.sub.set_label("No hay ninguno" if not n else "Silenciados" if callado else "En el centro de avisos")
        self.icono.set_label("\U000F009B" if callado else "\U000F009A")
        self.s.poner(callado)
        self.b_quitar.set_sensitive(n > 0)


class Apagar(Ficha):
    ancho, cada = 330, 30
    cierra = (1, 3)

    def construir(self):
        # Reiniciar y apagar siguen en el menú de siempre: aquí se llega solo con pasar el ratón
        return [self.cabeza("\U000F0425", "Sesión"),
                linea(boton("Bloquear", lambda: self.hacer(GUIONES / "LockScreen.sh", cerrar=True), icono="\U000F033E"),
                      boton("Suspender", lambda: self.hacer("systemctl", "suspend", cerrar=True), icono="\U000F04B2"), sep=8, homogeneous=True),
                boton("Reiniciar, apagar o salir", lambda: self.hacer(GUIONES / "Wlogout.sh", cerrar=True), "principal")]

    def leer(self):
        return float(leer_archivo("/proc/uptime", "0").split()[0])

    def pintar(self, s):
        d, h, m = int(s // 86400), int(s // 3600 % 24), int(s // 60 % 60)
        self.sub.set_label("Encendido desde hace " + (f"{d} d {h} h" if d else f"{h} h {m:02d} min" if h else f"{m} min"))


# Nombre del módulo en la barra (el id de su CSS) → tarjeta. La misma lista va en «modulos», en configs/2.
MODULOS = {"power-profiles-daemon": Energia, "battery": Energia, "temperature": Temperatura, "cpu": Cpu, "memory": Memoria, "mpris": Musica,
           "custom-swaync": Avisos, "custom-weather": Tiempo, "custom-panel-agenda": Agenda, "custom-panel-contador": Contador, "network": Red,
           "custom-modo-pensando": Pensando, "backlight": Brillo, "pulseaudio": Sonido, "custom-power": Apagar}
