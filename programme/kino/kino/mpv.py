"""Schmale Anbindung an libmpv (die Bibliothek ist wegen Celluloid schon da): ein Spieler für Filme und Musik.

Der Film läuft in einem Fenster, das wir vorgeben (wid). mpv nimmt von selbst die Grafikkarte zum Dekodieren, wenn sie
es kann, und sonst den Prozessor."""
import ctypes
import ctypes.util
import locale

from gi.repository import GLib

ENDE_DATEI, DATEI_GELADEN, HERUNTERGEFAHREN, KEINS = 7, 8, 1, 0
GRUND = {0: "ende", 2: "stopp", 3: "quit", 4: "fehler", 5: "weiter"}


class _Ereignis(ctypes.Structure):
    _fields_ = [("event_id", ctypes.c_int), ("error", ctypes.c_int), ("reply_userdata", ctypes.c_uint64),
                ("data", ctypes.c_void_p)]


class _Ende(ctypes.Structure):
    _fields_ = [("reason", ctypes.c_int), ("error", ctypes.c_int)]


_WECKER = ctypes.CFUNCTYPE(None, ctypes.c_void_p)


class MpvFehlt(Exception):
    pass


def _laden():
    for name in ("libmpv.so.2", "libmpv.so.1", ctypes.util.find_library("mpv")):
        if not name:
            continue
        try:
            lib = ctypes.CDLL(name)
        except OSError:
            continue
        lib.mpv_create.restype = ctypes.c_void_p
        lib.mpv_initialize.argtypes = [ctypes.c_void_p]
        lib.mpv_terminate_destroy.argtypes = [ctypes.c_void_p]
        lib.mpv_set_option_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.mpv_set_property_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.mpv_get_property_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.mpv_get_property_string.restype = ctypes.c_void_p
        lib.mpv_free.argtypes = [ctypes.c_void_p]
        lib.mpv_command.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]
        lib.mpv_wait_event.argtypes = [ctypes.c_void_p, ctypes.c_double]
        lib.mpv_wait_event.restype = ctypes.POINTER(_Ereignis)
        lib.mpv_set_wakeup_callback.argtypes = [ctypes.c_void_p, _WECKER, ctypes.c_void_p]
        return lib
    raise MpvFehlt("libmpv2")


class Mpv:
    def __init__(self, bei_ereignis, **optionen):
        """bei_ereignis(art, grund): art "geladen" oder "ende"; kommt immer im GTK-Hauptfaden an."""
        self.lib = _laden()
        locale.setlocale(locale.LC_NUMERIC, "C")          # verlangt libmpv; GTK stellt es auf die Systemsprache
        self.h = self.lib.mpv_create()
        if not self.h:
            raise MpvFehlt("mpv_create")
        self.bei_ereignis = bei_ereignis
        for k, v in optionen.items():
            self.lib.mpv_set_option_string(self.h, k.replace("_", "-").encode(), str(v).encode())
        if self.lib.mpv_initialize(self.h) < 0:
            self.lib.mpv_terminate_destroy(self.h)
            self.h = None
            raise MpvFehlt("mpv_initialize")
        self._geplant = False
        self._wecker = _WECKER(self._wecken)              # Referenz behalten, sonst räumt Python sie weg
        self.lib.mpv_set_wakeup_callback(self.h, self._wecker, None)

    def _wecken(self, _daten):
        if not self._geplant:
            self._geplant = True
            GLib.idle_add(self._ereignisse)

    def _ereignisse(self):
        self._geplant = False
        while self.h:
            e = self.lib.mpv_wait_event(self.h, 0).contents
            if e.event_id == KEINS:
                break
            if e.event_id == DATEI_GELADEN:
                self.bei_ereignis("geladen", None)
            elif e.event_id == ENDE_DATEI:
                grund = ctypes.cast(e.data, ctypes.POINTER(_Ende)).contents.reason if e.data else 0
                self.bei_ereignis("ende", GRUND.get(grund, "ende"))
        return False

    def befehl(self, *teile):
        if not self.h:
            return False
        feld = (ctypes.c_char_p * (len(teile) + 1))(*[_bytes(t) for t in teile], None)
        return self.lib.mpv_command(self.h, feld) >= 0

    def setzen(self, name, wert):
        if self.h:
            if isinstance(wert, bool):
                wert = "yes" if wert else "no"
            return self.lib.mpv_set_property_string(self.h, name.encode(), _bytes(wert)) >= 0
        return False

    def holen(self, name, vorgabe=None):
        if not self.h:
            return vorgabe
        p = self.lib.mpv_get_property_string(self.h, name.encode())
        if not p:
            return vorgabe
        try:
            return ctypes.string_at(p).decode("utf-8", "replace")
        finally:
            self.lib.mpv_free(p)

    def zahl(self, name, vorgabe=0.0):
        try:
            return float(self.holen(name))
        except (TypeError, ValueError):
            return vorgabe

    def ende(self):
        h, self.h = self.h, None
        if h:
            self.lib.mpv_set_wakeup_callback(h, _WECKER(0), None)
            self.lib.mpv_terminate_destroy(h)


def _bytes(t):
    """Dateinamen mit kaputter Kodierung (alte Macs, USB-Sticks) müssen unverändert durch."""
    return t if isinstance(t, bytes) else str(t).encode("utf-8", "surrogateescape")
