#!/usr/bin/python3 -I
"""Prueft ohne echten Knopf, was der Ausschaltknopf in Sitzung, Sperre und Hintergrund tut.
   python3 -I programme/ausschaltknopf/pruefen.py"""
import importlib.machinery, importlib.util, os, struct, sys, time
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
FEHLER = 0

def lauf(kombi, hintergrund, sperre):
    lader = importlib.machinery.SourceFileLoader("knopf", os.path.join(H, "ausschaltknopf"))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("knopf", lader))
    lader.exec_module(m)
    getan = []
    r, w = os.pipe()
    os.write(w, struct.pack(m.EVFMT, 0, 0, m.EV_KEY, m.KNOPF, 1))
    def aktion(text, befehl):
        getan.append(befehl[0] + (" " + befehl[1] if len(befehl) > 1 else ""))
    def ruf(*b):
        if b[0] == "loginctl":
            return "no\n" if hintergrund else "yes\n"
        if b[-1].endswith("GetActive"):
            return "(true,)\n" if sperre else "(false,)\n"
        getan.append(b[-1].rsplit(".", 1)[-1]); return "()\n"
    os.environ["XDG_SESSION_ID"] = "c2"
    m.aktion, m.ruf, m.xfconf = aktion, ruf, lambda wert=None: "3"
    m.kombi_gedrueckt = lambda: kombi
    m.knopf_geraete = lambda: {r: "probe"}
    echt, runden = m.select.select, []
    class Auswahl:
        @staticmethod
        def select(*a):
            if runden: raise SystemExit
            runden.append(1); return echt(*a)
    m.select = Auswahl
    m.signal = type("S", (), {"signal": staticmethod(lambda *a: None), "SIGTERM": 0, "SIGHUP": 0, "SIGINT": 0})
    try: m.main()
    except SystemExit: pass
    os.close(w)
    return getan

for name, args, soll in (
    ("Sitzung offen: Abmelde-Fenster", (False, False, False), ["xfce4-session-logout"]),
    ("Sitzung offen, Ctrl+Option+Cmd: herunterfahren", (True, False, False), ["xfce4-session-logout --halt"]),
    ("Gesperrt: Abfrage und Helligkeit", (False, False, True), ["boskoop-hud sichtbar", "SimulateUserActivity"]),
    ("Gesperrt, Ctrl+Option+Cmd: herunterfahren", (True, False, True), ["xfce4-session-logout --halt"]),
    ("Anderes Konto vorne: nichts", (False, True, False), []),
    ("Anderes Konto vorne, Ctrl+Option+Cmd: nichts", (True, True, True), []),
):
    ist = lauf(*args)
    print("  ok     " if ist == soll else "  FEHLER ", name, "" if ist == soll else ist)
    FEHLER |= ist != soll
print("Es gab Fehler." if FEHLER else "Alles in Ordnung.")
sys.exit(FEHLER)
