"""MPRIS: So steuern die Wiedergabetasten (F7 bis F9) und das Kontrollzentrum das Sofakino wie jeden anderen Player.
Und bevor hier etwas losgeht, werden andere Player angehalten."""
import os

from gi.repository import Gio, GLib

from .text import NAME

BUS = "org.mpris.MediaPlayer2.boskoop_kino"
PFAD = "/org/mpris/MediaPlayer2"
SPIELER = "org.mpris.MediaPlayer2.Player"
XML = """<node><interface name="org.mpris.MediaPlayer2">
<method name="Raise"/><method name="Quit"/>
<property name="CanQuit" type="b" access="read"/><property name="CanRaise" type="b" access="read"/>
<property name="HasTrackList" type="b" access="read"/><property name="Identity" type="s" access="read"/>
<property name="DesktopEntry" type="s" access="read"/>
<property name="SupportedUriSchemes" type="as" access="read"/><property name="SupportedMimeTypes" type="as" access="read"/>
</interface><interface name="org.mpris.MediaPlayer2.Player">
<method name="Next"/><method name="Previous"/><method name="Pause"/><method name="PlayPause"/><method name="Stop"/>
<method name="Play"/><method name="Seek"><arg direction="in" name="Offset" type="x"/></method>
<method name="SetPosition"><arg direction="in" name="TrackId" type="o"/><arg direction="in" name="Position" type="x"/></method>
<property name="PlaybackStatus" type="s" access="read"/><property name="Rate" type="d" access="read"/>
<property name="Metadata" type="a{sv}" access="read"/><property name="Volume" type="d" access="read"/>
<property name="Position" type="x" access="read"/><property name="MinimumRate" type="d" access="read"/>
<property name="MaximumRate" type="d" access="read"/><property name="CanGoNext" type="b" access="read"/>
<property name="CanGoPrevious" type="b" access="read"/><property name="CanPlay" type="b" access="read"/>
<property name="CanPause" type="b" access="read"/><property name="CanSeek" type="b" access="read"/>
<property name="CanControl" type="b" access="read"/>
</interface></node>"""


class Mpris:
    def __init__(self, steuerung):
        """steuerung: Objekt mit mpris_stand() -> dict(status, titel, kuenstler, album, dauer, stelle, bild) und
        mpris_befehl(name, wert)"""
        self.s = steuerung
        self.bus = None
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            knoten = Gio.DBusNodeInfo.new_for_xml(XML)
            for i in knoten.interfaces:
                self.bus.register_object(PFAD, i, self._ruf, self._lesen, None)
            self.name = Gio.bus_own_name_on_connection(self.bus, BUS, Gio.BusNameOwnerFlags.NONE, None, None)
        except GLib.Error:
            self.bus = None

    def _ruf(self, _c, _s, _p, _i, methode, werte, antwort):
        w = werte.unpack()
        self.s.mpris_befehl(methode, w[-1] / 1e6 if w else None)
        antwort.return_value(None)

    def _metadaten(self, st):
        m = {}
        if st["titel"]:
            m["mpris:trackid"] = GLib.Variant("o", "/org/boskoop/kino/titel")
            m["xesam:title"] = GLib.Variant("s", st["titel"])
            if st["dauer"]:
                m["mpris:length"] = GLib.Variant("x", int(st["dauer"] * 1e6))
            if st["kuenstler"]:
                m["xesam:artist"] = GLib.Variant("as", [st["kuenstler"]])
            if st["album"]:
                m["xesam:album"] = GLib.Variant("s", st["album"])
            if st["bild"]:
                m["mpris:artUrl"] = GLib.Variant("s", GLib.filename_to_uri(st["bild"], None))
        return GLib.Variant("a{sv}", m)

    def _wert(self, name):
        st = self.s.mpris_stand()
        spielt = st["status"] != "Stopped"
        fest = {"Identity": ("s", NAME), "DesktopEntry": ("s", "boskoop-kino"), "SupportedUriSchemes": ("as", []),
                "SupportedMimeTypes": ("as", []), "HasTrackList": ("b", False), "CanQuit": ("b", True),
                "CanRaise": ("b", True), "Rate": ("d", 1.0), "MinimumRate": ("d", 1.0), "MaximumRate": ("d", 1.0),
                "Volume": ("d", 1.0), "CanControl": ("b", True), "PlaybackStatus": ("s", st["status"]),
                "Position": ("x", int(st["stelle"] * 1e6))}
        if name == "Metadata":
            return self._metadaten(st)
        if name in fest:
            return GLib.Variant(*fest[name])
        return GLib.Variant("b", spielt)          # CanGoNext, CanPlay, CanPause, CanSeek ...

    def _lesen(self, _c, _s, _p, _i, name):
        return self._wert(name)

    def geaendert(self):
        if self.bus:
            werte = {n: self._wert(n) for n in ("PlaybackStatus", "Metadata", "CanGoNext", "CanGoPrevious", "CanPlay",
                                                "CanPause", "CanSeek")}
            self.bus.emit_signal(None, PFAD, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                                 GLib.Variant("(sa{sv}as)", (SPIELER, werte, [])))

    def andere_anhalten(self):
        """Spotify, Musik, Browser: anhalten, was gerade spielt (Pause tut den anderen nichts)."""
        if not self.bus:
            return

        def namen_da(bus, erg):
            try:
                namen = bus.call_finish(erg).unpack()[0]
            except GLib.Error:
                return
            for n in namen:
                if n.startswith("org.mpris.MediaPlayer2.") and n != BUS:
                    bus.call(n, PFAD, SPIELER, "Pause", None, None, Gio.DBusCallFlags.NO_AUTO_START, 1000, None, None)
        self.bus.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames", None,
                      GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE, 1000, None, namen_da)


class Wach:
    """Solange ein Film oder eine Diashow läuft: kein Bildschirmschoner, kein Einschlafen von selbst. Deckel zu heißt
    weiterhin schlafen, darum nur "idle" und nicht "sleep"."""
    DIENSTE = (("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver", "org.freedesktop.ScreenSaver"),
               ("org.freedesktop.PowerManagement", "/org/freedesktop/PowerManagement/Inhibit",
                "org.freedesktop.PowerManagement.Inhibit"))

    def __init__(self):
        self.an = False
        self.kekse = {}
        self.fd = None

    def _ruf(self, dienst, methode, werte, typ=None):
        return Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            *dienst, methode, werte, typ, Gio.DBusCallFlags.NONE, 1000, None)

    def setzen(self, an, grund=""):
        if an == self.an:
            return
        self.an = an
        if an:
            for d in self.DIENSTE:
                try:
                    self.kekse[d] = self._ruf(d, "Inhibit", GLib.Variant("(ss)", (NAME, grund)),
                                              GLib.VariantType("(u)")).unpack()[0]
                except GLib.Error:
                    pass
            try:
                bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
                _w, fds = bus.call_with_unix_fd_list_sync(
                    "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "Inhibit",
                    GLib.Variant("(ssss)", ("idle", NAME, grund, "block")), GLib.VariantType("(h)"),
                    Gio.DBusCallFlags.NONE, 1000, None, None)
                self.fd = fds.steal_fds()[0]
            except (GLib.Error, IndexError):
                pass
            return
        for d, keks in self.kekse.items():
            try:
                self._ruf(d, "UnInhibit", GLib.Variant("(u)", (keks,)))
            except GLib.Error:
                pass
        self.kekse = {}
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
