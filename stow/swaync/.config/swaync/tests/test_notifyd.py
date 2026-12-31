"""Tests de la lógica de notifyd. Ejecutar: python3 -m unittest discover -s ~/.config/swaync/tests"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "scripts"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


nd = load("notifyd", "notifyd.py")
gi = load("gen_icons", "gen-icons.py")


class Battery(unittest.TestCase):
    def test_levels(self):
        self.assertIsNone(nd.battery_level(21))
        self.assertEqual(nd.battery_level(20), 20)
        self.assertEqual(nd.battery_level(11), 20)
        self.assertEqual(nd.battery_level(10), 10)
        self.assertEqual(nd.battery_level(1), 5)

    def test_only_alerts_when_crossing_down(self):
        self.assertTrue(nd.should_alert_battery(20, None))
        self.assertFalse(nd.should_alert_battery(20, 20))
        self.assertTrue(nd.should_alert_battery(10, 20))
        self.assertFalse(nd.should_alert_battery(20, 10))
        self.assertFalse(nd.should_alert_battery(None, None))


class Format(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(nd.format_duration(0), "")
        self.assertEqual(nd.format_duration(30), "1 min")
        self.assertEqual(nd.format_duration(600), "10 min")
        self.assertEqual(nd.format_duration(3660), "1 h 1 min")

    def test_size(self):
        self.assertEqual(nd.format_size(512), "512 B")
        self.assertEqual(nd.format_size(4_200_000), "4,0 MB")
        self.assertEqual(nd.format_size(32_000_000_000), "29,8 GB")
        self.assertEqual(nd.format_size(3 * 1024 ** 4), "3,0 TB")


class Updates(unittest.TestCase):
    def test_parse(self):
        text = "linux-zen 7.2.10-1 -> 7.2.11-1\nmesa 1:26 -> 1:27\n\n"
        self.assertEqual(nd.parse_updates(text), ["linux-zen", "mesa"])
        self.assertEqual(nd.parse_updates(""), [])

    def test_body_truncates(self):
        self.assertEqual(nd.updates_body(["a", "b"], ["c"]), "a, b, c")
        self.assertEqual(nd.updates_body(list("abcdefg"), []), "a, b, c, d, e y 2 más")


class Downloads(unittest.TestCase):
    def test_finished(self):
        self.assertTrue(nd.finished_download("foo.zip.part", "foo.zip"))
        self.assertTrue(nd.finished_download("foo.zip.crdownload", "foo.zip"))
        self.assertFalse(nd.finished_download("foo.zip", "bar.zip"))
        self.assertFalse(nd.finished_download("a.part", "b.part"))


class Misc(unittest.TestCase):
    def test_disk_levels(self):
        self.assertIsNone(nd.disk_level(89))
        self.assertEqual(nd.disk_level(90), 90)
        self.assertEqual(nd.disk_level(94), 90)
        self.assertEqual(nd.disk_level(99), 95)

    def test_bluetooth_icon(self):
        self.assertEqual(nd.bluetooth_icon("audio-headset"), "headphones")
        self.assertEqual(nd.bluetooth_icon("input-mouse"), "mouse")
        self.assertEqual(nd.bluetooth_icon("input-gaming"), "game")
        self.assertEqual(nd.bluetooth_icon(""), "bluetooth")
        self.assertEqual(nd.bluetooth_icon(None), "bluetooth")

    def test_failed_units(self):
        out = "foo.service loaded failed failed Foo\nbar.socket loaded failed failed Bar\n"
        self.assertEqual(nd.parse_failed_units(out), ["foo.service", "bar.socket"])
        self.assertEqual(nd.new_items(["a", "b"], ["a"]), ["b"])
        self.assertEqual(nd.new_items(["a"], ["a", "b"]), [])

    def test_state_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "deep/state.json"
            nd.State(path).set("updates", ["linux"])
            self.assertEqual(nd.State(path).get("updates"), ["linux"])
            path.write_text("no es json")
            self.assertIsNone(nd.State(path).get("updates"))


class Fake:
    """Sustituye a proxies y objetos de D-Bus."""

    def __init__(self, path="/", name="", props=None, ifaces=None):
        self.path, self.name, self.props, self.ifaces = path, name, props or {}, ifaces or {}

    def get_object_path(self):
        return self.path

    def get_interface_name(self):
        return self.name

    def get_interface(self, *args):
        return self.ifaces.get(args[-1])

    def get_cached_property(self, name):
        value = self.props.get(name)
        return Fake(props={"v": value}) if value is not None else None

    def unpack(self):
        return self.props["v"]


class Recorder:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *args: self.calls.append((name, *args))


class StorageEvents(unittest.TestCase):
    def setUp(self):
        self.say = Recorder()
        self.storage = nd.Storage.__new__(nd.Storage)
        self.storage.say, self.storage.names = self.say, {}
        props = {"ConnectionBus": "usb", "Vendor": "Kingston ", "Model": "DataTraveler "}
        self.storage.manager = Fake(ifaces={nd.Storage.DRIVE: Fake(props=props)})

    def usb_object(self, label="KINGSTON", drive="/drives/usb"):
        block = Fake(props={"Drive": drive, "IdLabel": label, "Size": 1024,
                            "PreferredDevice": list(b"/dev/sdb1\0")})
        fs = Fake(name=nd.Storage.FS)
        return Fake("/block/sdb1", ifaces={nd.Storage.BLOCK: block, nd.Storage.FS: fs}), fs

    def test_new_object_is_announced_once(self):
        obj, fs = self.usb_object()
        self.storage._object_added(None, obj)
        self.storage._interface_added(None, obj, fs)    # no debe duplicar el aviso
        self.assertEqual([c[:3] for c in self.say.calls], [("usb_inserted", "KINGSTON", 1024)])

    def test_filesystem_added_later_is_announced(self):
        obj, fs = self.usb_object()
        self.storage._interface_added(None, obj, fs)
        self.assertEqual(self.say.calls[0][0], "usb_inserted")

    def test_internal_disk_is_ignored(self):
        self.storage.manager = Fake(ifaces={nd.Storage.DRIVE: Fake(props={"ConnectionBus": ""})})
        obj, _ = self.usb_object()
        self.storage._object_added(None, obj)
        self.assertEqual(self.say.calls, [])

    def test_loop_device_without_drive_is_ignored(self):
        obj, _ = self.usb_object(drive="/")
        self.storage._object_added(None, obj)
        self.assertEqual(self.say.calls, [])

    def test_unlabelled_uses_vendor_and_model(self):
        obj, _ = self.usb_object(label="")
        self.storage._object_added(None, obj)
        self.assertEqual(self.say.calls[0][1], "Kingston DataTraveler")

    def test_removal(self):
        obj, _ = self.usb_object()
        self.storage._object_added(None, obj)
        self.storage._object_removed(None, obj)
        self.assertEqual(self.say.calls[-1], ("usb_removed", "KINGSTON"))
        self.storage._object_removed(None, obj)         # desconocido: sin aviso
        self.assertEqual(len(self.say.calls), 2)


class BluetoothEvents(unittest.TestCase):
    def setUp(self):
        self.say = Recorder()
        self.bt = nd.Bluetooth.__new__(nd.Bluetooth)
        self.bt.say, self.bt.waiting, self.bt.manager = self.say, {}, Fake()
        self.timers, self.real = {}, (nd.GLib.timeout_add_seconds, nd.GLib.source_remove)
        nd.GLib.timeout_add_seconds = lambda _s, f, *args: self.timers.setdefault(len(self.timers) + 1, (f, args)) and len(self.timers)
        nd.GLib.source_remove = self.timers.pop
        self.addCleanup(lambda: (setattr(nd.GLib, "timeout_add_seconds", self.real[0]),
                                 setattr(nd.GLib, "source_remove", self.real[1])))

    def change(self, connected):
        device = Fake("/dev", "org.bluez.Device1", {"Alias": "Cascos", "Icon": "audio-headset"})
        self.bt._changed(None, None, device, Fake(props={"v": {"Connected": connected}}), [])

    def settle(self):
        for f, args in list(self.timers.values()):
            f(*args)

    def test_connection_is_announced(self):
        self.change(True)
        self.settle()
        self.assertEqual(self.say.calls, [("bt_connected", "Cascos", "audio-headset", None)])

    def test_quick_drop_does_not_end_as_connected(self):
        self.change(True)
        self.change(False)
        self.settle()
        self.assertEqual([c[0] for c in self.say.calls], ["bt_disconnected"])

    def test_quick_reconnection_is_announced_once(self):
        for connected in (True, False, True):
            self.change(connected)
        self.settle()
        self.assertEqual([c[0] for c in self.say.calls], ["bt_disconnected", "bt_connected"])


class NetworkEvents(unittest.TestCase):
    def setUp(self):
        self.say = Recorder()
        self.net = nd.Network.__new__(nd.Network)
        self.net.say, self.net.timer, self.net.last = self.say, 0, ("Casa", "802-11-wireless")

    def settle(self, current):
        self.net._current = lambda: current
        self.net._settle()

    def test_same_connection_is_silent(self):
        self.settle(("Casa", "802-11-wireless"))
        self.assertEqual(self.say.calls, [])

    def test_blip_shorter_than_debounce_is_silent(self):
        self.net._current = lambda: ("Casa", "802-11-wireless")     # volvió antes de asentarse
        self.net._settle()
        self.assertEqual(self.say.calls, [])

    def test_loss_and_recovery(self):
        self.settle(None)
        self.settle(("Casa", "802-11-wireless"))
        self.assertEqual([c[0] for c in self.say.calls], ["offline", "online"])

    def test_change_of_network(self):
        self.settle(("Cable", "802-3-ethernet"))
        self.assertEqual(self.say.calls, [("online", "Cable", "802-3-ethernet")])


class StatefulChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = nd.State(Path(self.tmp.name) / "s.json")
        self.say = Recorder()

    def test_updates_only_when_something_new(self):
        updates = nd.Updates.__new__(nd.Updates)
        updates.say, updates.state = self.say, self.state
        updates.report(["linux"], [])
        updates.report(["linux"], [])
        self.assertEqual(len(self.say.calls), 1)
        updates.report(["linux", "mesa"], ["zen"])
        self.assertEqual(len(self.say.calls), 2)
        updates.report([], [])
        updates.report(["linux"], [])                   # tras actualizar, una nueva vuelve a avisar
        self.assertEqual(len(self.say.calls), 3)

    def test_failed_units_notify_once(self):
        health = nd.Health.__new__(nd.Health)
        health.say, health.state = self.say, self.state
        health.report_failed("user", ["a.service"])
        health.report_failed("user", ["a.service"])
        self.assertEqual(self.say.calls, [("service_failed", "a.service", "user")])
        health.report_failed("user", [])
        health.report_failed("user", ["a.service"])
        self.assertEqual(len(self.say.calls), 2)


class Icons(unittest.TestCase):
    def test_every_icon_used_by_notifyd_exists(self):
        source = (ROOT / "notifyd.py").read_text()
        import re
        used = set(re.findall(r'icon="([a-z-]+)"', source)) | {"headphones", "mouse", "keyboard", "game"}
        used |= set(re.findall(r'"([a-z-]+)" (?:if|else) ', source)) & {i.split("/")[1] for i in gi.ICONS}
        known = {name.split("/")[1] for name in gi.ICONS}
        self.assertEqual(used - known, set())

    def test_glyphs_are_legible_on_every_tile(self):
        # La chapa más clara posible es la del tono puro (sistema.aviso, sistema.peligro)
        import re
        css = (ROOT.parent / "style.css").read_text()
        tone = lambda name: re.search(rf"\.notification\.{name}\b[^{{]*\{{ --tono: (#[0-9a-f]{{6}})", css).group(1)
        def light(color):
            channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        tiles = {"ok": tone("bien"), "warn": tone("aviso"), "danger": tone("peligro"), "muted": tone("apagado")}
        for role, tile in tiles.items():
            self.assertGreaterEqual((light(gi.ROLES[role]) + 0.05) / (light(tile) + 0.05), 3, role)

    def test_every_icon_has_a_type(self):
        """Un icono sin línea en tipos.conf saldría con la tarjeta común."""
        from fnmatch import fnmatch
        patterns = []
        for line in (ROOT.parent / "tipos/tipos.conf").read_text().splitlines():
            if ":" in line and not line.startswith("#"):
                filters = dict(f.split("=") for f in line.split(":", 1)[1].split())
                if set(filters) == {"icono"}:
                    patterns += filters["icono"].split(",")
        # Estos los reconoce por la clave o la aplicación
        by_key = ("volume-", "microphone", "brightness-", "music", "headphones")
        for name in gi.ICONS:
            icon = name.split("/")[1]
            if not icon.startswith(by_key):
                self.assertTrue(any(fnmatch(icon, p) for p in patterns), icon)


class FakeBus:
    """Bus falso: guarda la suscripción y devuelve las propiedades que se le den."""
    def __init__(self):
        self.props = None
        self.calls = []

    def signal_subscribe(self, *args):
        self.subscription = args

    def call(self, *args):
        self.calls.append(args)

    def call_finish(self, _result):
        if self.props is None:
            raise nd.GLib.Error("reproductor cerrado")
        return nd.GLib.Variant("(a{sv})", (self.props,))


def player(status, title=None, artists=None):
    metadata = {}
    if title is not None:
        metadata["xesam:title"] = nd.GLib.Variant("s", title)
    if artists is not None:
        metadata["xesam:artist"] = nd.GLib.Variant("as", artists)
    return {"PlaybackStatus": nd.GLib.Variant("s", status), "Metadata": nd.GLib.Variant("a{sv}", metadata)}


class Media(unittest.TestCase):
    def setUp(self):
        self.said = []
        self.covers = []
        say = type("Say", (), {"now_playing": lambda _self, *track, cover=None: (self.said.append(track),
                                                                                  self.covers.append(cover))})()
        self.bus = FakeBus()
        self.media = nd.Media(say, self.bus)

    def read(self, props):
        self.bus.props = props
        self.media._read(self.bus, None)

    def test_track_key(self):
        self.assertEqual(nd.track_key({"xesam:title": " NERVIOSA ", "xesam:artist": ["Mda", " ", "Otro"]}),
                         ("NERVIOSA", "Mda, Otro"))
        self.assertEqual(nd.track_key({"xesam:title": "Solo", "xesam:artist": "Uno"}), ("Solo", "Uno"))
        self.assertEqual(nd.track_key({"xesam:title": "Sin artista"}), ("Sin artista", ""))
        self.assertIsNone(nd.track_key({"xesam:title": ""}))
        self.assertIsNone(nd.track_key({}))

    def test_escape_markup(self):
        self.assertEqual(nd.escape_markup("Rock & <Roll>"), "Rock &amp; &lt;Roll&gt;")

    def test_listens_only_to_mpris_player(self):
        self.assertIn("PropertiesChanged", self.bus.subscription)
        self.assertIn(nd.Media.PLAYER, self.bus.subscription)

    def test_announces_each_new_song_once(self):
        self.read(player("Playing", "A", ["X"]))
        self.read(player("Playing", "A", ["X"]))    # pausa y reanuda, o el eco de playerctld
        self.read(player("Playing", "B", ["Y"]))    # la canción acaba y empieza otra
        self.assertEqual(self.said, [("A", "X"), ("B", "Y")])

    def test_ignores_paused_partial_and_closed_players(self):
        self.read(player("Paused", "A", ["X"]))
        self.read(player("Playing"))                 # metadatos aún sin título
        self.read(None)                              # el reproductor se ha cerrado
        self.assertEqual(self.said, [])
        self.read(player("Playing", "A", ["X"]))    # al darle a play sí avisa
        self.assertEqual(self.said, [("A", "X")])

    def test_cover_source(self):
        self.assertEqual(nd.cover_source("https://i.scdn.co/image/ab67616d0000b273abc"),
                         ("http", "https://i.scdn.co/image/ab67616d00001e02abc"))
        self.assertEqual(nd.cover_source("http://x/y.jpg"), ("http", "http://x/y.jpg"))
        self.assertEqual(nd.cover_source("file:///tmp/con%20espacio.png"), ("file", "/tmp/con espacio.png"))
        for bad in (None, "", "data:image/png;base64,xx", "ftp://x/y", "/tmp/sin-esquema.png"):
            self.assertIsNone(nd.cover_source(bad))

    def test_local_and_cached_covers_need_no_download(self):
        got = []
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp, "cover.png")
            local.write_bytes(b"png")
            self.media.cover(local.as_uri(), got.append, folder=Path(tmp))
            self.media.cover(Path(tmp, "no-existe.png").as_uri(), got.append, folder=Path(tmp))
            url = "https://example.invalid/a.jpg"
            cached = Path(tmp, nd.hashlib.sha1(url.encode()).hexdigest())
            cached.write_bytes(b"jpg")
            self.media.cover(url, got.append, folder=Path(tmp))
        self.assertEqual(got, [str(local), None, cached])

    def test_announces_with_cover_and_drops_stale_downloads(self):
        self.read(player("Playing", "A", ["X"]))
        self.assertEqual(self.covers, [None])                  # sin artUrl: icono de música
        self.media._announce(("Vieja", "Z"), Path("/tmp/c"))   # la carátula llega tarde: ya suena A
        self.assertEqual(self.said, [("A", "X")])
        self.media._announce(("A", "X"), Path("/tmp/c"))
        self.assertEqual(self.covers[-1], Path("/tmp/c"))

    def test_only_asks_the_chosen_players(self):
        self.media._settle()                          # da igual que la señal venga de Zen o de playerctld
        self.assertEqual([call[0] for call in self.bus.calls],
                         [f"org.mpris.MediaPlayer2.{name}" for name in nd.MEDIA_PLAYERS])
        self.assertEqual(nd.MEDIA_PLAYERS, ("spotify",))


if __name__ == "__main__":
    unittest.main()
