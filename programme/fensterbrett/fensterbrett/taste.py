"""Eine Taste öffnet und schließt das Fensterbrett.

Xfce ruft den Befehl eines Tastenkürzels bei gedrückter Taste immer wieder auf (Tastenwiederholung). Ohne Gegenmittel
ginge das Fensterbrett beim Halten auf und zu. Den Schwall fängt schon boskoop-mission-control ab; hier zählt ein
Aufruf nur, wenn die Taste seit dem letzten Mal losgelassen wurde."""
import ctypes
import ctypes.util
import time

from gi.repository import GLib

MODIFIER = set(range(0xffe1, 0xffef)) | {0xff7e, 0xff7f} | set(range(0xfe01, 0xfe14))   # Shift … Hyper, Num, ISO-Ebenen


class Tastatur:
    """Welche Tasten gerade gedrückt sind (ohne ⌥, ⌘ und Co.), als Menge von Tastennummern"""
    def __init__(self):
        self.x = self.d = None
        name = ctypes.util.find_library("X11")
        if not name:
            return
        x = ctypes.CDLL(name)
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XQueryKeymap.argtypes = [ctypes.c_void_p, ctypes.c_char * 32]
        x.XkbKeycodeToKeysym.restype = ctypes.c_ulong
        x.XkbKeycodeToKeysym.argtypes = [ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_uint, ctypes.c_uint]
        self.x, self.d = x, x.XOpenDisplay(None)

    def __call__(self):
        if not self.d:
            return frozenset()
        feld = (ctypes.c_char * 32)()
        self.x.XQueryKeymap(self.d, feld)
        codes = (i * 8 + b for i, byte in enumerate(feld.raw) for b in range(8) if byte >> b & 1)
        return frozenset(c for c in codes if self.x.XkbKeycodeToKeysym(self.d, c, 0, 0) not in MODIFIER)


class Taste:
    def __init__(self, fertig=None, tasten=None, takt=40):
        """fertig(): die Taste ist losgelassen und verspätete Aufrufe sind durch; bis dahin ist wach True und das
        Programm muss laufen, sonst öffnete die Wiederholung nach dem Schließen ein neues Fensterbrett"""
        self.fertig, self.tasten, self.takt = fertig, tasten, takt
        self.wach, self.nachlauf = False, 0
        self.uhr, self.losgelassen = 0, 0

    def neu(self, ms):
        """Aufruf zur Zeit ms (Millisekunden seit 1970): True bei einem neuen Tastendruck, False beim Halten"""
        if self.uhr or ms < self.losgelassen:
            return False
        if self.tasten is None:
            self.tasten = Tastatur()
        unten = self.tasten()
        ende = time.monotonic() + 30

        def schauen():
            if unten and unten <= self.tasten() and time.monotonic() < ende:
                return True
            self.uhr, self.losgelassen = 0, int(time.time() * 1000)
            self.nachlauf = GLib.timeout_add(1500, ruhe)
            return False

        def ruhe():
            self.wach, self.nachlauf = False, 0
            if self.fertig:
                self.fertig()
            return False
        if self.nachlauf:
            GLib.source_remove(self.nachlauf)
            self.nachlauf = 0
        self.wach = True
        if schauen():
            self.uhr = GLib.timeout_add(self.takt, schauen)
        return True
