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

# 7. Mac-Platten liest der Helfer ueber eine eigene, nur lesbare Sicht (ohne root und ohne echte Platte geprueft:
#    lsblk und mount sind hier nachgestellt)
import json


def suche(platten, eingehaengt_geht, nur_lesbar=(), zweimal=False):
    """platten = lsblk-Zeilen; eingehaengt_geht(geraet, optionen) -> Kennung des Dateisystems oder None.
    Gibt (Quellen, Hinweise, eigene Einhaengepunkte) zurueck. zweimal = der Mensch klickt noch einmal auf Suchen."""
    with tempfile.TemporaryDirectory() as T:
        du.MOUNTBASIS = T + "/eigene"
        kennung, wo_geraet = {}, {}
        gemeldet = []
        h = object.__new__(du.Helfer)
        h.root, h.uid, h.ziel, h.melde = True, os.getuid(), None, gemeldet.append
        h.abbruch, h.wurzeln, h.mounts = threading.Event(), [], []
        for z in platten:
            for m in z.get("mountpoints") or []:
                if m:
                    os.makedirs(T + m + "/Users/anna/Library")
                    os.makedirs(T + m + "/Users/anna/Documents")
                    kennung[T + m] = z["path"] + "@" + m
            z["mountpoints"] = [T + m if m else None for m in z.get("mountpoints") or [None]]

        class Antwort:
            def __init__(self, code, aus=""):
                self.returncode, self.stdout, self.stderr = code, aus, ""

        def run(*cmd):
            if cmd[0] == "lsblk":
                return Antwort(0, json.dumps({"blockdevices": [
                    dict(z, mountpoints=z["mountpoints"] + [w for w, g in wo_geraet.items() if g == z["path"]])
                    for z in platten]}))
            if cmd[0] == "mount":
                wo, geraet, optionen = cmd[-1], cmd[-2], cmd[cmd.index("-o") + 1]
                k = eingehaengt_geht(geraet, optionen)
                if k is None:
                    return Antwort(32)
                os.makedirs(wo + "/Users/anna/Library")
                os.makedirs(wo + "/Users/anna/Documents")
                kennung[wo] = k
                wo_geraet[wo] = geraet
                return Antwort(0)
            return Antwort(0)
        h.run = run
        h._dateisystem = lambda pfad: kennung.get(pfad)
        h._nur_lesbar = lambda pfad: pfad[len(T):] in nur_lesbar
        h.suchen()
        if zweimal:
            h.suchen()
        q = [m for m in gemeldet if m.get("typ") == "quellen"][-1]
        pfade = [b["pfad"][len(T):] for e in q["liste"] for b in e["benutzer"]]
        return pfade, q["hinweise"], [m[len(T):] for m in h.mounts]


HFS = {"path": "/dev/sdb2", "fstype": "hfsplus", "label": "Macintosh HD", "size": "500G", "type": "part"}
# nicht eingehaengt: wie bisher selbst einhaengen
pfade, hinweise, eigene = suche([dict(HFS)], lambda g, o: "a")
pruefe(pfade == ["/eigene/1/Users/anna"] and not hinweise, "Mac-Platte: wird selbst nur lesbar eingehaengt")
# im Dateimanager schon (nur lesbar) eingehaengt: trotzdem ueber die eigene Sicht lesen, nicht doppelt zeigen
pfade, hinweise, eigene = suche([dict(HFS, mountpoints=["/media/anna/Macintosh HD"])],
                                lambda g, o: "/dev/sdb2@/media/anna/Macintosh HD", ["/media/anna/Macintosh HD"])
pruefe(pfade == ["/eigene/1/Users/anna"] and not hinweise, "schon eingehaengte Platte: gelesen wird ueber die eigene Sicht")
# laesst sich kein zweites Mal einhaengen, ist aber nur lesbar: dort lesen wie bisher
pfade, hinweise, eigene = suche([dict(HFS, mountpoints=["/media/anna/Macintosh HD"])], lambda g, o: None,
                                ["/media/anna/Macintosh HD"])
pruefe(pfade == ["/media/anna/Macintosh HD/Users/anna"] and not hinweise and not eigene,
       "nur lesbar eingehaengt, zweite Sicht geht nicht: wie bisher dort lesen")
# beschreibbar eingehaengt: nicht lesen, sondern sagen, was zu tun ist
pfade, hinweise, eigene = suche([dict(HFS, mountpoints=["/media/anna/Macintosh HD"])], lambda g, o: None)
pruefe(pfade == [] and len(hinweise) == 1 and "Macintosh HD" in hinweise[0] and not eigene,
       "beschreibbar eingehaengte Platte wird nicht gelesen, es gibt einen Hinweis")
# immer nur lesbar
optionen = []
suche([dict(HFS), dict(HFS, path="/dev/sdc2", fstype="apfs", label="Daten")],
      lambda g, o: (optionen.append(o), g + o)[1])
pruefe(len(optionen) == 9 and all(o.split(",")[0] == "ro" for o in optionen), "eingehaengt wird immer nur lesbar")
# APFS: ein Volume hat der Dateimanager schon, die anderen werden trotzdem gefunden
pfade, hinweise, eigene = suche([dict(HFS, path="/dev/sdc2", fstype="apfs", label="Daten", mountpoints=["/media/anna/Daten"])],
                                lambda g, o: "/dev/sdc2@/media/anna/Daten" if o == "ro,vol=1" else ("v0" if o == "ro,vol=0" else None),
                                ["/media/anna/Daten"])
pruefe(sorted(pfade) == ["/eigene/1/Users/anna", "/eigene/2/Users/anna"] and not hinweise,
       "APFS: alle Volumes ueber die eigene Sicht, keines doppelt")
# noch einmal suchen: dieselbe eigene Sicht, nichts wird ein zweites Mal eingehaengt
pfade, hinweise, eigene = suche([dict(HFS, mountpoints=["/media/anna/Macintosh HD"])],
                                lambda g, o: "/dev/sdb2@/media/anna/Macintosh HD", ["/media/anna/Macintosh HD"], zweimal=True)
pruefe(pfade == ["/eigene/1/Users/anna"] and eigene == ["/eigene/1"] and not hinweise, "zweite Suche haengt nichts doppelt ein")
# APFS verschluesselt und nirgends eingehaengt: Hinweis wie bisher
pfade, hinweise, eigene = suche([dict(HFS, path="/dev/sdc2", fstype="apfs", label="Daten")], lambda g, o: None)
pruefe(pfade == [] and len(hinweise) == 1 and "FileVault" in hinweise[0], "APFS laesst sich nicht oeffnen: Hinweis auf FileVault")

print("Alles in Ordnung." if not fehler else "Es gab Fehler.")
sys.exit(1 if fehler else 0)
