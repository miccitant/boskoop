"""Die Verbindung zu BlueFerry (github.com/erikwb/blueferry): D-Bus für Nachrichten, die Befehle für die Einrichtung.

BlueFerry läuft als eigener Dienst im Konto und hält die Bluetooth-Verbindung zum iPhone. Hier wird nur gefragt, nie
gewartet: jeder Aufruf kehrt sofort zurück, die Antwort kommt später in der Hauptschleife an."""
import json
import os
import shutil
import subprocess
import threading

from gi.repository import Gio, GLib

NAME = "io.weirdware.BlueFerry"
PFAD = "/io/weirdware/BlueFerry"
NACHRICHTEN = NAME + ".Messages1"
EREIGNISSE = NAME + ".Events1"
FASSUNG = 2         # Stand der Schnittstelle, den dieses Programm kennt (GetStatus: api_version)


def befehl():
    return shutil.which("blueferry")


def im_hintergrund(tun, fertig):
    """tun() in einem Faden, fertig(Ergebnis) in der Hauptschleife; bei einem Fehler ist das Ergebnis die Ausnahme"""
    def lauf():
        try:
            e = tun()
        except Exception as f:      # noqa: BLE001  (alles soll beim Aufrufer ankommen)
            e = f
        GLib.idle_add(lambda: fertig(e) and False)
    threading.Thread(target=lauf, daemon=True).start()


def json_befehl(*args, timeout=60):
    """blueferry ... gibt eine Zeile JSON aus"""
    r = subprocess.run([befehl() or "blueferry", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=timeout, text=True)
    zeilen = [z for z in r.stdout.splitlines() if z.strip()]
    return json.loads(zeilen[-1]) if zeilen else None


def eingerichtet():
    """Ist schon ein iPhone gekoppelt? Dieselbe Datei prüft auch der Dienst vor dem Start."""
    ort = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.exists(os.path.join(ort, "blueferry", "local.env"))


def bluetooth_kann(antwort):
    """antwort("ja" | "aus" | "alt" | "keins"): reicht das Bluetooth dieses Macs? (4.0 mit Werbung über LE nötig)"""
    def da(bus, erg):
        try:
            dinge = bus.call_finish(erg).unpack()[0]
        except GLib.Error:
            return antwort("keins")
        geraete = [d for d in dinge.values() if "org.bluez.Adapter1" in d]
        if not geraete:
            return antwort("keins")
        if any("org.bluez.LEAdvertisingManager1" in d for d in geraete):
            return antwort("ja" if any(d["org.bluez.Adapter1"].get("Powered") for d in geraete) else "aus")
        return antwort("alt")

    def bus_da(_q, erg):
        try:
            bus = Gio.bus_get_finish(erg)
        except GLib.Error:
            return antwort("keins")
        bus.call("org.bluez", "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None,
                 GLib.VariantType("(a{oa{sa{sv}}})"), Gio.DBusCallFlags.NONE, 8000, None, da)
    Gio.bus_get(Gio.BusType.SYSTEM, None, bus_da)


class Fehler(Exception):
    """art: letzter Teil des D-Bus-Fehlernamens (NotReady, SendOutcomeUnknown, …)"""

    def __init__(self, art, text):
        super().__init__(text)
        self.art = art


class Dienst:
    """geaendert(): es gibt Neues; stand(): Verbindung hat sich geändert; weg(): der Dienst ist beendet"""

    def __init__(self, geaendert, stand, weg):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self._abos = [
            self.bus.signal_subscribe(NAME, EREIGNISSE, "HistoryChanged", PFAD, None, 0, lambda *_a: geaendert()),
            self.bus.signal_subscribe(NAME, EREIGNISSE, "StatusChanged", PFAD, None, 0, lambda *_a: stand())]

        def besitzer(_b, _s, _p, _i, _n, werte):
            if werte.unpack()[2]:
                stand()
                geaendert()
            else:
                weg()
        self._abos.append(self.bus.signal_subscribe(
            "org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged", "/org/freedesktop/DBus", NAME, 0, besitzer))

    def zu(self):
        for a in self._abos:
            self.bus.signal_unsubscribe(a)
        self._abos = []

    def ruf(self, methode, werte=None, antwort=None, sekunden=20):
        """antwort(Ergebnis, Fehler oder None); genau eines der beiden ist gesetzt"""
        def da(bus, erg):
            try:
                e = bus.call_finish(erg).unpack()
            except GLib.Error as f:
                name = Gio.DBusError.get_remote_error(f) or ""
                Gio.DBusError.strip_remote_error(f)
                if antwort:
                    antwort(None, Fehler(name.rsplit(".", 1)[-1] or "Failed", f.message))
                return
            if antwort:
                antwort(e[0] if e else True, None)
        self.bus.call(NAME, PFAD, NACHRICHTEN, methode, werte, None, Gio.DBusCallFlags.NONE, sekunden * 1000, None, da)

    def ruf_json(self, methode, werte, antwort, sekunden=20):
        def da(text, fehler):
            if fehler is None:
                try:
                    return antwort(json.loads(text), None)
                except ValueError as f:
                    fehler = Fehler("Failed", str(f))
            antwort(None, fehler)
        self.ruf(methode, werte, da, sekunden)
