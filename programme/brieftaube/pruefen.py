#!/usr/bin/env python3
"""Prüft den Empfang vom iPhone: Bricht die Verbindung ab oder wird das Fenster geschlossen, darf nichts hängen und
keine halbe Datei liegen bleiben.
  python3 programme/brieftaube/pruefen.py [PROGRAMM]
Nur der Webserver des Programms, nur auf 127.0.0.1, Zielordner im Wegwerfordner."""
import importlib.machinery
import importlib.util
import os
import socket
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HIER, "boskoop-brieftaube-iphone")
os.environ["BOSKOOP_BRIEFTAUBE_PORT"] = "0"
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("taube", PROG)
taube = importlib.util.module_from_spec(importlib.util.spec_from_loader("taube", lader))
lader.exec_module(taube)
taube.EMPFANG_WARTEN = 1.5
echt = taube.ThreadingHTTPServer
taube.ThreadingHTTPServer = lambda ort, h: echt(("127.0.0.1", ort[1]), h)
schlecht = []


def pruefe(was, ok, dazu=""):
    print(("gut:    " if ok else "FEHLER: ") + was + ("" if ok else "  (%s)" % (dazu,)), flush=True)
    if not ok:
        schlecht.append(was)


def schicken(s, menge, gesamt):
    v = socket.create_connection(s.server.server_address, timeout=5)
    v.sendall(b"POST /%s/bringen/hoch?name=bild.jpg HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n"
              % (s.schluessel.encode(), gesamt) + b"x" * menge)
    return v


with tempfile.TemporaryDirectory() as t:
    s = taube.Taubenschlag("Mac", t)
    s.empfangen_an = True
    stand = []
    s.bei_fortschritt = lambda name, fertig, gesamt: stand.append(fertig)
    s.starten()

    v = schicken(s, 5000, 5000)
    pruefe("Datei kommt ganz an", b"200" in v.recv(100) and os.listdir(t) == ["bild.jpg"], os.listdir(t))
    v.close()
    os.remove(t + "/bild.jpg")

    v = schicken(s, 1000, 5000)         # das iPhone verschwindet, ohne sich abzumelden
    time.sleep(3)
    pruefe("iPhone weg: Abbruch wird gemeldet", stand[-1] == -1, stand)
    pruefe("iPhone weg: keine halbe Datei", not os.listdir(t), os.listdir(t))
    v.close()
    time.sleep(0.3)

    taube.EMPFANG_WARTEN = 60
    v = schicken(s, 1000, 5000)
    time.sleep(0.5)
    s.stoppen()                         # Fenster zu, danach endet das Programm sofort
    pruefe("Fenster zu: keine halbe Datei", not os.listdir(t), os.listdir(t))
    v.close()
    time.sleep(0.3)
print("%d Fehler" % len(schlecht))
sys.exit(1 if schlecht else 0)
