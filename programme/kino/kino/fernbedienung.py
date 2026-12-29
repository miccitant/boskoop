"""Die Apple-Fernbedienung (2005 bis 2016, weiß oder aus Aluminium) am eingebauten Infrarot-Empfänger alter Macs.

Der Linux-Kern bringt den Treiber mit (hid-appleir). boskoops udev-Regel erlaubt dem angemeldeten Konto, genau dieses
Gerät zu lesen. Solange das Sofakino vorne ist, bekommt es die Tasten allein (EVIOCGRAB): So blättern + und - in der
Liste, statt überall die Lautstärke zu ändern. Sonst gehen die Tasten ganz normal ans System."""
import fcntl
import glob
import os
import struct

from gi.repository import GLib

APPLE = "05ac"
EMPFAENGER = ("8240", "1440", "8241", "8242", "8243")      # wie in drivers/hid/hid-appleir.c
EVIOCGRAB = 0x40044590
AUS = os.path.expanduser("~/.config/boskoop/fernbedienung-aus")
FORMAT = "llHHi"
LAENGE = struct.calcsize(FORMAT)
TASTEN = {139: "menue", 28: "ok", 164: "spielen", 115: "hoch", 114: "runter",
          163: "rechts", 159: "rechts", 165: "links", 158: "links"}


def _lies(pfad):
    try:
        with open(pfad) as d:
            return d.read().strip()
    except OSError:
        return ""


def suchen(sys="/sys/class/input", dev="/dev/input"):
    """Pfad des Empfängers (/dev/input/eventN) oder None."""
    for e in sorted(glob.glob(os.path.join(sys, "event*"))):
        if _lies(e + "/device/id/vendor") == APPLE and _lies(e + "/device/id/product") in EMPFAENGER:
            return os.path.join(dev, os.path.basename(e))
    return None


class Fernbedienung:
    def __init__(self, bei_taste):
        """bei_taste(name, zustand): zustand 1 = gedrückt, 2 = gehalten, 0 = losgelassen"""
        self.bei_taste = bei_taste
        self.fd = None
        self.quelle = None
        self.versuch = None

    def an(self):
        if self.fd is not None or os.path.exists(AUS):
            return self.fd is not None
        pfad = suchen()
        if not pfad:
            return False
        try:
            self.fd = os.open(pfad, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError:          # keine Rechte (Regel noch nicht aktiv): dann kommen die Tasten übers System
            return False
        try:
            fcntl.ioctl(self.fd, EVIOCGRAB, 1)
        except OSError:
            pass
        self.quelle = GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, self.fd,
                                            GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, self._lesen)
        return True

    def aus(self):
        if self.versuch:
            GLib.source_remove(self.versuch)
            self.versuch = None
        if self.quelle:
            GLib.source_remove(self.quelle)
            self.quelle = None
        if self.fd is not None:
            os.close(self.fd)      # gibt das Gerät auch wieder frei
            self.fd = None

    def _lesen(self, fd, bedingung):
        try:
            daten = os.read(fd, LAENGE * 32)
        except BlockingIOError:
            return True
        except OSError:
            daten = b""
        if not daten:              # Empfänger weg (Ruhezustand): später noch einmal suchen
            self.quelle = None
            self.aus()
            self.versuch = GLib.timeout_add_seconds(3, self._wieder)
            return False
        self.verarbeiten(daten)
        return self.fd is not None

    def _wieder(self):
        if self.an():
            self.versuch = None
            return False
        return True

    def verarbeiten(self, daten):
        for i in range(0, len(daten) - LAENGE + 1, LAENGE):
            _s, _u, art, code, wert = struct.unpack_from(FORMAT, daten, i)
            if art == 1 and code in TASTEN:
                self.bei_taste(TASTEN[code], wert)
