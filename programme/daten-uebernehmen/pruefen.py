#!/usr/bin/python3 -I
"""Prueft daten-uebernehmen ohne Fenster, ohne root, nur in einem Wegwerf-Ordner (falscher Mac, falsches HOME):
Es darf nie still etwas fehlen - nicht nach einem Abbruch, nicht bei gleichen Namen, nicht bei unlesbaren Ordnern."""
import glob
import importlib.machinery
import importlib.util
import os
import sqlite3
import sys
import tempfile
import threading

sys.dont_write_bytecode = True
os.environ["LANGUAGE"] = os.environ["LANG"] = "de_DE.UTF-8"
HIER = os.path.dirname(os.path.abspath(__file__))
lader = importlib.machinery.SourceFileLoader("du", HIER + "/daten-uebernehmen")
du = importlib.util.module_from_spec(importlib.util.spec_from_loader("du", lader))
lader.exec_module(du)
fehler = 0


def pruefe(ok, text):
    global fehler
    print(("  ok      " if ok else "  FEHLER  ") + text)
    fehler += not ok


def postfach(H, konto, name, texte):
    d = f"{H}/Library/Mail/V2/{konto}/{name}.mbox/Messages"
    os.makedirs(d)
    for i, t in enumerate(texte):
        m = f"From: a@b\nSubject: {t}\n\n{t}\n".encode()
        with open(f"{d}/{i}.emlx", "wb") as f:
            f.write(b"%d\n" % len(m) + m)


def kopierer(H, home, abbruch=None):
    return du.Kopierer(os.getuid(), home, lambda _o: None, abbruch or threading.Event(), [H])


def alles(ordner):
    return b"".join(open(p, "rb").read() for p in glob.glob(ordner + "/**", recursive=True) if os.path.isfile(p))


class NachZehn(threading.Event):
    """Abbruch nach zehn Nachfragen, wie ein Klick auf Abbrechen mittendrin"""
    n = 0

    def is_set(self):
        self.n += 1
        return self.n > 10


with tempfile.TemporaryDirectory() as T:
    T = os.path.realpath(T)
    # 1. Mails: abbrechen, dann noch einmal
    H, home = T + "/mac1", T + "/h1"
    os.makedirs(home)
    postfach(H, "IMAP-a@b", "INBOX", ["Nr%03d-" % i for i in range(50)])
    try:
        du.mails_kopieren(kopierer(H, home, NachZehn()), H)
    except du.Abbruch:
        pass
    du.mails_kopieren(kopierer(H, home), H)
    a = alles(home)
    pruefe(all(b"Subject: Nr%03d-" % i in a for i in range(50)), "Mails nach Abbruch und zweitem Lauf vollstaendig")
    du.mails_kopieren(kopierer(H, home), H)
    pruefe(alles(home).count(b"Subject: Nr007-") == 1, "dritter Lauf legt nichts doppelt an")

    # 2. zwei Postfaecher, die beide "Gesendet" heissen
    H, home = T + "/mac2", T + "/h2"
    os.makedirs(home)
    postfach(H, "IMAP-a@b", "Sent", ["AusSent"])
    postfach(H, "IMAP-a@b", "Sent Messages", ["AusSentMessages"])
    du.mails_kopieren(kopierer(H, home), H)
    a = alles(home)
    pruefe(b"Subject: AusSent\n" in a and b"Subject: AusSentMessages" in a, "beide Gesendet-Postfaecher sind da")

    # 3. Kontakte einer zweiten Person ueberschreiben die der ersten nicht
    home = T + "/h3"
    os.makedirs(home)
    du.kontakte_lesen = lambda H: [{"ZFIRSTNAME": H, "ZLASTNAME": "X"}]
    du.vcard = lambda p: "FN:%s\n" % p["ZFIRSTNAME"]
    for wer in ("Anna", "Ben", "Ben"):
        du.kontakte_kopieren(kopierer(T, home), wer)
    a = alles(home)
    pruefe(b"FN:Anna" in a and a.count(b"FN:Ben") == 1, "Kontakte beider Personen sind da, keine doppelt")

    # 4. Firefox-Profil: Abbruch, dann noch einmal
    H, home = T + "/mac4", T + "/h4"
    P = H + "/Library/Application Support/Firefox/Profiles/xy.default"
    os.makedirs(P)
    os.makedirs(home + "/.mozilla/firefox")
    for i in range(20):
        open(f"{P}/d{i:02d}", "w").write("inhalt%d" % i)
    sqlite3.connect(P + "/places.sqlite").execute("create table t(a)").connection.close()
    du.firefox_profile = lambda _H: [P]
    try:
        du.lesezeichen_kopieren(kopierer(H, home, NachZehn()), H)
    except du.Abbruch:
        pass
    du.lesezeichen_kopieren(kopierer(H, home), H)
    Z = home + "/.mozilla/firefox/"
    ini = open(Z + "profiles.ini").read() if os.path.exists(Z + "profiles.ini") else ""
    pruefe(os.path.exists(Z + "vom-mac-xy.default/d19") and ini.count("Path=vom-mac-xy.default") == 1,
           "Firefox-Profil nach Abbruch und zweitem Lauf vollstaendig und eingetragen")

    # 5. unlesbarer Ordner steht im Bericht (als root nicht pruefbar)
    if os.getuid():
        H, home = T + "/mac5", T + "/h5"
        os.makedirs(H + "/Dokumente/Wichtig")
        os.makedirs(home)
        os.chmod(H + "/Dokumente/Wichtig", 0)
        k = kopierer(H, home)
        k.baum(H + "/Dokumente", home + "/Dokumente")
        os.chmod(H + "/Dokumente/Wichtig", 0o700)
        pruefe(any("Wichtig" in f for f in k.fehler), "unlesbarer Ordner wird gemeldet")

# 6. Stick ohne Mac-Aufbau: "Alles aus diesem Ordner" allein, nicht noch einmal ueber die anderen Punkte
if hasattr(du, "auswahl_vorgabe"):
    pruefe([k[0] for k in du.auswahl_vorgabe(True) if k[4]] == ["lose"], "Stick: nichts ist doppelt angehakt")
    pruefe(sum(k[4] for k in du.auswahl_vorgabe(False)) > 3, "Mac: Vorgaben wie bisher")

print("Alles in Ordnung." if not fehler else "Es gab Fehler.")
sys.exit(1 if fehler else 0)
