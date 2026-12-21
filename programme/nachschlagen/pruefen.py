#!/usr/bin/python3 -I
"""Prueft Nachschlagen ohne Netz: Bricht die Verbindung mitten im Lesen ab oder kommt eine unerwartete Antwort,
   muss nachschlagen() einen Fehler liefern (Fenster zeigt ihn), statt eine Ausnahme zu werfen (dann drehte das
   Rad fuer immer).   python3 -I programme/nachschlagen/pruefen.py"""
import http.client
import importlib.machinery
import importlib.util
import os
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
os.environ["HOME"] = tempfile.mkdtemp()
os.environ.pop("DISPLAY", None)
lader = importlib.machinery.SourceFileLoader("nachschlagen", os.path.join(H, "boskoop-nachschlagen"))
spec = importlib.util.spec_from_loader("nachschlagen", lader)
n = importlib.util.module_from_spec(spec)
lader.exec_module(n)
FEHLER = 0
for name, fehler in (("Verbindung bricht beim Lesen ab", http.client.IncompleteRead(b"")),
                     ("unerwartete Antwort", AttributeError("'list' object has no attribute 'get'"))):
    n.holen = lambda *_a, f=fehler, **_k: (_ for _ in ()).throw(f)
    try:
        wb, wp, f = n.nachschlagen("Apfel")
        ok = wb is None and wp is None and f is not None
    except Exception as x:  # noqa: BLE001
        ok = False
        name += " (%s)" % type(x).__name__
    print(("  ok      " if ok else "  FEHLER  ") + name + ": Fehler wird angezeigt")
    FEHLER |= not ok
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
