"""Ein einziger Zeitgeber für alles: Was sichtbar ist, meldet, wann es wieder dran ist. Ist nichts sichtbar oder steht
nichts an, wacht das Programm gar nicht auf. Das schont alte Prozessoren und den Akku."""
import sys
import time
import traceback

from gi.repository import GLib


class Takt:
    def __init__(self):
        self.plan = {}          # Objekt -> (Unixzeit, Funktion)
        self.uhr = 0
        self.weckzeit = None

    def an(self, wer, zeit, tun):
        """tun() zur Unixzeit; ein neuer Termin ersetzt den alten"""
        self.plan[wer] = (zeit, tun)
        self._stellen()

    def ab(self, wer):
        if self.plan.pop(wer, None):
            self._stellen()

    def _stellen(self):
        if not self.plan:
            naechste = None
        else:
            naechste = min(z for z, _t in self.plan.values())
        if naechste == self.weckzeit and self.uhr:
            return
        if self.uhr:
            GLib.source_remove(self.uhr)
            self.uhr = 0
        self.weckzeit = naechste
        if naechste is not None:
            warten = max(5, min(int((naechste - time.time()) * 1000) + 2, 3_600_000))
            self.uhr = GLib.timeout_add(warten, self._weck)

    def _weck(self):
        self.uhr, self.weckzeit = 0, None
        jetzt = time.time() + .12           # was gleich dran wäre, gleich mitnehmen: weniger Aufwachen
        for wer, (zeit, tun) in list(self.plan.items()):
            if zeit <= jetzt and self.plan.get(wer, (0, None))[1] is tun:
                self.plan.pop(wer, None)
                try:
                    tun()
                except Exception:               # ein Widget darf die anderen nicht mitreißen
                    traceback.print_exc(file=sys.stderr)
        self._stellen()
        return False


TAKT = Takt()
