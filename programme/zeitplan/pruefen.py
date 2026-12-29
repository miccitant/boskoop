#!/usr/bin/python3 -I
"""Prueft den Zeitplan (Aufwachen, Schlafen gehen) ohne Systemrechte:  python3 -I programme/zeitplan/pruefen.py"""
import importlib.machinery
import os
import subprocess
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ.update(BOSKOOP_PROBE="1", BOSKOOP_WURZEL=T, TZ="Europe/Vienna")
time.tzset()
sys.dont_write_bytecode = True
w = importlib.machinery.SourceFileLoader("wecken", os.path.join(H, "boskoop-wecken")).load_module()
s = importlib.machinery.SourceFileLoader("schlafen", os.path.join(H, "boskoop-schlafenszeit")).load_module()
FEHLER = 0


def pruefe(name, ist, soll):
    global FEHLER
    FEHLER |= ist != soll
    print("  %s %s%s" % ("ok     " if ist == soll else "FEHLER ", name, "" if ist == soll else ": %r statt %r" % (ist, soll)))


def um(t):
    return int(time.mktime(time.strptime(t, "%Y-%m-%d %H:%M")))


# Freitag, 25. Dezember 2026
pruefe("heute noch", w.naechster(("07:00", "alle"), um("2026-12-25 06:00")), um("2026-12-25 07:00"))
pruefe("morgen", w.naechster(("07:00", "alle"), um("2026-12-25 08:00")), um("2026-12-26 07:00"))
pruefe("werktags ueber das Wochenende", w.naechster(("07:00", "werktags"), um("2026-12-25 08:00")), um("2026-12-28 07:00"))
pruefe("Wochenende", w.naechster(("09:30", "wochenende"), um("2026-12-27 10:00")), um("2027-01-02 09:30"))
pruefe("Sommerzeit", w.naechster(("07:00", "alle"), um("2027-03-27 20:00")), um("2027-03-28 07:00"))
pruefe("falsche Uhrzeit", w.an("25:00", "alle"), False)
pruefe("falsche Tage", w.an("07:00", "alle; rm"), False)
pruefe("einschalten", w.an("07:15", "werktags"), True)
pruefe("gelesen", w.lesen(), ("07:15", "werktags"))
for z in open(w.PLAN, encoding="utf-8"):
    if z.startswith("OnCalendar="):
        r = subprocess.run(["systemd-analyze", "calendar", z.strip().split("=", 1)[1]], capture_output=True)
        pruefe("systemd versteht den Termin", r.returncode, 0)
w.aus()
pruefe("aus", w.lesen(), None)

nacht = ("23:00", "alle", "ruhe")
pruefe("puenktlich", s.faellig(nacht, um("2026-12-25 23:00") + 3), True)
pruefe("verschlafen, erst am Morgen aufgewacht", s.faellig(nacht, um("2026-12-26 07:30")), False)
pruefe("kurz vor Mitternacht, geprueft danach", s.faellig(("23:58", "alle", "ruhe"), um("2026-12-26 00:02")), True)
pruefe("werktags, Freitag nach Mitternacht", s.faellig(("23:58", "werktags", "ruhe"), um("2026-12-26 00:02")), True)
pruefe("werktags, Samstag", s.faellig(("23:00", "werktags", "ruhe"), um("2026-12-26 23:00") + 1), False)
pruefe("spaeter puenktlich", s.faellig(nacht, 1000, spaeter=1000), True)
pruefe("spaeter verschlafen", s.faellig(nacht, 30000, spaeter=1000), False)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
