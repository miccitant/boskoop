#!/usr/bin/python3 -I
# -*- coding: utf-8 -*-
"""boskoop-anmelde-bildschirme: der Anmeldeschirm steht gleich in der richtigen Anordnung.

Vor der Anmeldung kennt niemand die Bildschirm-Profile von Xfce. Haengt ein zweiter Bildschirm dran, waehlt der X-Server
dann oft fuer beide eine kleine gemeinsame Aufloesung (gesehen: 1024 x 768 auf Retina-Display und 4K-Bildschirm): das
Bild ist beschnitten und verzerrt, und nach dem Passwort stellt Xfce alles noch einmal um.

  merken    als root beim Abmelden: die Anordnung dieser Bildschirme aufheben (boskoop-anmeldebild-merken ruft es auf)
  anwenden  als root vor dem Anmeldeschirm (lightdm display-setup-script): die gemerkte Anordnung herstellen, fuer
            unbekannte Bildschirme den erweiterten Schreibtisch, den auch die Sitzung anlegen wuerde

Gelesen wird nur der X-Server, nie eine Datei aus einem Benutzerkonto. Aufgerufen wird es ueber boskoop-anmelde-bildschirme
(ein kleines sh-Skript): scheitert hier etwas, muss der Anmeldeschirm trotzdem kommen.
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import time

ABLAGE = os.environ.get("BOSKOOP_ABLAGE") or "/var/lib/boskoop/anmelde-bildschirme.json"
MODUL = os.environ.get("BOSKOOP_MODUL") or "/usr/local/bin/boskoop-bildschirme"
PROTOKOLL = ABLAGE[:-5] + ".log"      # was am Anmeldeschirm zuletzt entschieden wurde (nur Anschluesse und Groessen)
HOECHSTENS = 12          # so viele Kombinationen von Bildschirmen aufheben
WERTE = ("b", "h", "rate", "x", "y", "skala", "drehung", "haupt")


def modul():
    sys.dont_write_bytecode = True
    lader = importlib.machinery.SourceFileLoader("boskoop_bildschirme", MODUL)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("boskoop_bildschirme", lader))
    lader.exec_module(m)
    return m


def kombination(schirme):
    return " ".join(sorted("%s=%s" % (s.name, s.pruefsumme or "?") for s in schirme))


def anordnung(schirme):
    return {s.name: dict(zip(WERTE, (s.modus.b, s.modus.h, round(s.modus.rate, 2), s.x, s.y, round(s.skala, 5),
                                     s.drehung, s.haupt))) for s in schirme}


def lesen():
    try:
        with open(ABLAGE, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def merken(schirme):
    # Ein Bildschirm war aus (zum Beispiel Deckel zu): nicht merken, sonst bliebe er am Anmeldeschirm dunkel
    if not schirme or not all(s.aktiv for s in schirme):
        return
    alles, k, neu = lesen(), kombination(schirme), anordnung(schirme)
    if alles.get(k) == neu:
        return
    alles.pop(k, None)
    alles[k] = neu
    alles = dict(list(alles.items())[-HOECHSTENS:])
    os.makedirs(os.path.dirname(ABLAGE), exist_ok=True)
    with open(ABLAGE + ".neu", "w", encoding="utf-8") as f:
        json.dump(alles, f, indent=1)
    os.replace(ABLAGE + ".neu", ABLAGE)


def passt(soll, schirme):
    """Kann jeder Bildschirm noch, was gemerkt ist?"""
    return isinstance(soll, dict) and set(soll) == {s.name for s in schirme} and all(
        isinstance(soll[s.name], dict) and set(soll[s.name]) == set(WERTE) and
        any((m.b, m.h) == (soll[s.name]["b"], soll[s.name]["h"]) for m in s.modi) for s in schirme)


def gemerkt(schirme):
    """Gemerkte Anordnung dieser Bildschirme und woher sie kommt. Kurz nach dem Einschalten kann sich ein Bildschirm noch
    anders ausweisen als spaeter in der Sitzung: dann gilt die zuletzt gemerkte fuer dieselben Anschluesse, wenn jeder
    Bildschirm sie kann. Sonst stuende der Anmeldeschirm anders als die Sitzung, und Xfce muesste gleich umstellen."""
    alles = lesen()
    soll = alles.get(kombination(schirme))
    if passt(soll, schirme):
        return soll, "genau"
    for alt in reversed(list(alles.values())):
        if passt(alt, schirme):
            return alt, "gleiche Anschluesse"
    return None, "nichts Passendes gemerkt"


def protokoll(schirme, grund):
    """Fuer die Fehlersuche: lightdms eigene Protokolle darf nur root lesen."""
    try:
        with open(PROTOKOLL, "w", encoding="utf-8") as f:
            f.write("%s %s\njetzt:   %s\n" % (time.strftime("%F %T"), grund, kombination(schirme)))
            for k in lesen():
                f.write("gemerkt: %s\n" % k)
            for s in schirme:
                f.write("%s kann: %s\n" % (s.name, " ".join(sorted({"%dx%d" % (m.b, m.h) for m in s.modi}))))
        os.chmod(PROTOKOLL, 0o644)
    except OSError:
        pass


def anwenden(B, schirme, grenze):
    soll, grund = gemerkt(schirme)
    protokoll(schirme, grund)
    if soll is None:
        if len(schirme) < 2:
            return                       # ein Bildschirm: da waehlt der X-Server schon die volle Aufloesung
        # wie Xfce rechnen: neben einem Retina-Display gilt alles doppelt
        gdk = 2 if any(s.eingebaut and s.nativ and s.nativ.b >= 2304 for s in schirme) else 1
        B.erweitern(schirme, gdk, grenze)
        if not all(s.aktiv for s in schirme):
            return
        soll = anordnung(schirme)
    else:
        if all(s.aktiv for s in schirme) and anordnung(schirme) == soll:
            return
    drehung = {v: k for k, v in B.DREHUNGEN.items()}
    befehl = ["xrandr"]
    for name, w in soll.items():
        befehl += ["--output", name, "--mode", "%dx%d" % (w["b"], w["h"]), "--rate", "%.2f" % w["rate"],
                   "--pos", "%dx%d" % (w["x"], w["y"]), "--scale", "%.5f" % w["skala"], "--rotate", drehung[w["drehung"]]]
        if w["haupt"]:
            befehl.append("--primary")
    subprocess.run(befehl, stdout=subprocess.DEVNULL, timeout=6, check=True)


def main():
    was = sys.argv[1] if len(sys.argv) > 1 else ""
    if was not in ("merken", "anwenden"):
        print(__doc__)
        return 2
    B = modul()
    schirme, grenze = B.schirme_lesen()
    if was == "anwenden" and any(not s.pruefsumme for s in schirme):
        # Gleich nach dem Einschalten kennt der X-Server die Bildschirme noch nicht richtig (gesehen: eingebauter ohne
        # Kennung, der externe fehlte ganz). Ohne --current sieht xrandr noch einmal selbst nach.
        schirme, grenze = B.xrandr_lesen(B.run("xrandr", "--verbose"))
    if was == "merken":
        merken(schirme)
    elif schirme:
        anwenden(B, schirme, grenze)
    return 0


if __name__ == "__main__":
    sys.exit(main())
