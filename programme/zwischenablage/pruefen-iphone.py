#!/usr/bin/env python3
"""Prueft den Empfang vom iPhone: python3 programme/zwischenablage/pruefen-iphone.py (braucht xclip, xvfb, systemd)"""
import json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); S = "A" * 32; FEHLER = 0
env = dict(os.environ, HOME=T, XDG_CONFIG_HOME="", DISPLAY=":97", LANGUAGE="de")
os.makedirs(T + "/.config/boskoop")
open(T + "/.config/boskoop/iphone-kopieren.schluessel", "w").write(S + "\n")
x = subprocess.Popen(["Xvfb", ":97"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
d = subprocess.Popen(["systemd-socket-activate", "-l", "127.0.0.1:53399"] + ["-E" + k + "=" + env[k] for k in
                      ("HOME", "DISPLAY", "LANGUAGE", "PATH")] + [sys.executable, "-I", H + "/boskoop-iphone-kopieren", "dienst"],
                     env=env, stderr=subprocess.DEVNULL)
time.sleep(1)


def pruefe(was, ist, soll):
    global FEHLER
    print(("  ok      " if ist == soll else "  FEHLER  ") + was + ("" if ist == soll else ": %r statt %r" % (ist, soll)))
    FEHLER |= ist != soll


def post(daten, s=S, methode="POST"):
    try:
        r = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(
            "http://127.0.0.1:53399/" + s, daten, {"Content-Type": "application/json"}, method=methode), timeout=8)
        return r.status
    except urllib.error.HTTPError as e:
        return e.code


def ablage():
    return subprocess.run(["xclip", "-o", "-selection", "clipboard"], env=env, capture_output=True, text=True, timeout=5).stdout


try:
    pruefe("Text kommt an", (post(json.dumps({"text": "Grüße 🍏\nZeile 2"}).encode()), ablage()), (200, "Grüße 🍏\nZeile 2"))
    for was, a, soll in (("falscher Schluessel", (b'{"text":"x"}', "B" * 32), 404), ("ohne Schluessel", (b'{"text":"x"}', ""), 404),
                         ("kein JSON", (b"x",), 400), ("JSON ohne Text", (b'{"a":1}',), 400), ("Liste", (b"[1]",), 400),
                         ("Text ist Zahl", (b'{"text":1}',), 400), ("halbes Zeichen", (b'{"text":"\\ud800"}',), 400),
                         ("leer", (b'{"text":""}',), 200), ("zu gross", (b"x" * 1048577,), 413)):
        pruefe(was, post(*a), soll)
    pruefe("Auslesen geht nicht", post(None, methode="GET"), 501)
    pruefe("nichts davon hat die Zwischenablage veraendert", ablage(), "Grüße 🍏\nZeile 2")
    haengt = socket.create_connection(("127.0.0.1", 53399)); haengt.sendall(b"POST /")
    t = time.time(); pruefe("wer haengt, blockiert nur kurz", (post(b'{"text":"danach"}'), time.time() - t < 7), (200, True))
    os.unlink(T + "/.config/boskoop/iphone-kopieren.schluessel")
    pruefe("nach dem Abschalten gilt der Schluessel nicht mehr", post(b'{"text":"x"}'), 404)
    try:
        d.wait(14); endet = True
    except subprocess.TimeoutExpired:
        endet = False
    pruefe("Dienst beendet sich von selbst", endet, True)
    pruefe("Text bleibt danach einsetzbar", ablage(), "danach")
finally:
    d.kill(); x.kill(); shutil.rmtree(T, ignore_errors=True)
print("Es gab Fehler." if FEHLER else "Alles in Ordnung.")
sys.exit(FEHLER)
