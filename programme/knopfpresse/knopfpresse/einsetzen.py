"""Eigene Icons im System einsetzen und wieder wegnehmen, ohne ein Symbolthema anzufassen.

Die boskoop-Symbolthemen führen ganz am Ende die Ordnergruppe "boskoop-eigene" (programme/pixel-symbole/einrichten.sh,
programme/feinschliff-symbole/thema-bauen.sh). GTK legt gleichnamige Themen aus dem Konto und aus dem System
übereinander und nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner. Darum reicht es, die Bilder ins Konto zu
legen: ~/.local/share/icons/<Thema>/boskoop-eigene zeigt in jedem Thema auf denselben Ordner. Im System ändert sich
nichts, andere Konten sehen nichts davon, und Zurücksetzen heißt nur: Bild löschen.

  python3 -m knopfpresse.einsetzen --pflegen   Verknüpfungen prüfen (nach einem neuen Symbolthema)
"""
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import time

GRUPPE = "boskoop-eigene"
PIXEL = 16, 22, 24, 32, 44, 48, 64, 96, 128, 192, 256, 512
GRENZE = 6 * 1024 * 1024                    # so groß darf ein einzelnes Bild höchstens sein
KALENDER = "kalender"                       # der Kalender zeigt jeden Tag ein anderes Blatt
# Diese Ordner stehen in index.theme und zeigen auf den Ordner mit der passenden Pixelzahl
VERWEISE = {"scalable": 512, "scalable64": 512, "2x": 512, "2x64": 512, "512@2x": 512, "256@2x": 512, "128@2x": 256,
            "96@2x": 192, "64@2x": 128, "48@2x": 96, "32@2x": 64, "24@2x": 48, "22@2x": 44, "16@2x": 32}
NAME_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}")
GRUPPEN = "satz", "apps"                    # auf einmal eingesetzt, nicht einzeln ausgesucht
AUFFRISCHEN = "boskoop-auffrischen"         # Hilfsthema ohne eigene Bilder, siehe auffrischen()


class Fehler(Exception):
    pass


def _(text):
    """Markiert einen Text für die Übersetzung; übersetzt wird er erst im Fenster (app.py)."""
    return text


def daten():
    return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")


def ordner(*teile):
    return os.path.join(daten(), "boskoop", "knopfpresse", *teile)


def bilder():
    return ordner("eingesetzt")


def schreiben(pfad, inhalt):
    """Ganz oder gar nicht: erst daneben schreiben, dann umbenennen."""
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    fd, neu = tempfile.mkstemp(dir=os.path.dirname(pfad), prefix=".neu-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
        os.chmod(neu, 0o644)
        os.replace(neu, pfad)
    except BaseException:
        if os.path.exists(neu):
            os.unlink(neu)
        raise


def lesen(pfad, sonst):
    try:
        with open(pfad, encoding="utf-8") as f:
            w = json.load(f)
        return w if isinstance(w, type(sonst)) else sonst
    except (OSError, ValueError):
        return sonst


# ---------------------------------------------------------------- Themen
def themen():
    """Alle Symbolthemen, die eigene Icons kennen (im Konto oder im System)."""
    da = {}
    for wurzel in [daten()] + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"):
        icons = os.path.join(wurzel, "icons")
        try:
            namen = sorted(os.listdir(icons))
        except OSError:
            continue
        for n in namen:
            if n in da:
                continue
            try:
                with open(os.path.join(icons, n, "index.theme"), encoding="utf-8", errors="replace") as f:
                    da[n] = "\n[" + GRUPPE + "/scalable]" in f.read()
            except OSError:
                pass
    return [n for n, ja in da.items() if ja]


def verknuepfen():
    """Jedes Thema bekommt im Konto den Verweis auf den einen Bilderordner."""
    z = bilder()
    for p in PIXEL:
        os.makedirs(os.path.join(z, str(p)), exist_ok=True)
    for name, p in VERWEISE.items():
        weg = os.path.join(z, name)
        if not os.path.islink(weg):
            os.symlink(str(p), weg)
    for n in themen():
        weg = os.path.join(daten(), "icons", n, GRUPPE)
        if os.path.realpath(weg) == os.path.realpath(z):
            continue
        os.makedirs(os.path.dirname(weg), exist_ok=True)
        if os.path.islink(weg):
            os.unlink(weg)
        elif os.path.exists(weg):           # ein Ordner von irgendwo: nicht löschen, zur Seite legen
            os.rename(weg, weg + "-alt-" + str(int(time.time())))
        os.symlink(z, weg)


def loesen():
    """Die Verweise wieder wegnehmen; leer gewordene Themenordner im Konto auch."""
    icons = os.path.join(daten(), "icons")
    for n in os.listdir(icons) if os.path.isdir(icons) else []:
        weg = os.path.join(icons, n, GRUPPE)
        if os.path.islink(weg):
            os.unlink(weg)
            try:
                os.rmdir(os.path.dirname(weg))
            except OSError:
                pass                        # da liegt noch das Thema selbst


def melden():
    """Den Themen im Konto ansehen lassen, dass sich etwas geändert hat.

    GTK vergleicht die Zeit des Ordners in ganzen Sekunden: zweimal in derselben Sekunde muss sie trotzdem anders sein."""
    icons = os.path.join(daten(), "icons")
    for n in themen():
        t = os.path.join(icons, n)
        if not os.path.isdir(t):
            continue
        zeit, liste = max(time.time(), int(os.stat(t).st_mtime) + 1), os.path.join(t, "icon-theme.cache")
        if os.path.exists(liste) and shutil.which("gtk-update-icon-cache"):
            subprocess.run(["gtk-update-icon-cache", "-f", "-q", t], stderr=subprocess.DEVNULL, check=False)
            os.utime(liste, (zeit, zeit))   # aelter als der Ordner gilt sie nicht
        os.utime(t, (zeit, zeit))


def xfconf(*a):
    try:
        r = subprocess.run(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName", *a], capture_output=True,
                           text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def auffrischen(warte=3.0, weiter=None):
    """Dock, Spürnase und Schreibtisch sofort neu zeichnen lassen.

    Laufende Programme lesen ihre Symbole erst neu, wenn das Symbolthema wechselt. Darum ganz kurz auf ein Thema
    umschalten, das nur aus "Inherits=<dein Thema>" besteht: es sieht genau gleich aus, also flackert nichts.

    Ein Programm, das gerade beschäftigt ist, sieht nur das Ende: wieder dasselbe Thema, und behält seine alten Icons.
    Darum bleibt das Hilfsthema ein paar Sekunden. weiter() kürzt ab, wenn schon das nächste Icon wartet."""
    melden()
    jetzt = xfconf()
    if not jetzt:
        return False
    if jetzt == AUFFRISCHEN:                # beim letzten Mal unterbrochen
        jetzt = lesen(ordner("thema.json"), {}).get("thema") or "WhiteSur"
    schreiben(ordner("thema.json"), json.dumps({"thema": jetzt}))
    schreiben(os.path.join(daten(), "icons", AUFFRISCHEN, "index.theme"),
              f"[Icon Theme]\nName={AUFFRISCHEN}\nHidden=true\nInherits={jetzt}\nDirectories=\n")
    try:
        xfconf("-s", AUFFRISCHEN)
        anfang = time.monotonic()
        while time.monotonic() - anfang < warte and not (weiter and time.monotonic() - anfang > 0.6 and weiter()):
            time.sleep(0.05)
    finally:
        if xfconf() in (AUFFRISCHEN, None):     # inzwischen hat niemand selbst ein anderes Thema gewählt
            xfconf("-s", jetzt)
    return True


def bereit():
    """Kennt das eingestellte Symbolthema eigene Icons?"""
    jetzt = thema()
    return bool(themen()) and (not jetzt or jetzt in themen())


def thema():
    """Das eingestellte Symbolthema, auch während auffrischen() gerade umschaltet."""
    jetzt = xfconf() or ""
    return lesen(ordner("thema.json"), {}).get("thema") or "" if jetzt == AUFFRISCHEN else jetzt


# ---------------------------------------------------------------- Bilder
def png_groesse(b):
    if len(b) < 45 or len(b) > GRENZE or b[:8] != b"\x89PNG\r\n\x1a\n" or b[12:16] != b"IHDR" or b[-8:-4] != b"IEND":
        return None
    w, h = struct.unpack(">II", b[16:24])
    return w if w == h else None


def pruefen(satz):
    """{Pixelzahl: PNG} auf genau das eindampfen, was gebraucht wird."""
    gut = {}
    for p in PIXEL:
        b = satz.get(p)
        if b is None or png_groesse(b) != p:
            raise Fehler(_("Ein Bild fehlt oder ist beschädigt"))
        gut[p] = b
    return gut


def name_pruefen(n):
    if not isinstance(n, str) or not NAME_OK.fullmatch(n) or ".." in n:
        raise Fehler(_("Unbekannter Symbolname"))
    return n


def stand():
    return {n: w for n, w in lesen(ordner("eingesetzt.json"), {}).items() if NAME_OK.fullmatch(n) and isinstance(w, dict)}


def stand_sichern(s):
    schreiben(ordner("eingesetzt.json"), json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True))


def ablegen(namen, satz):
    satz = pruefen(satz)
    for p, b in satz.items():
        erste = None
        for n in namen:
            weg = os.path.join(bilder(), str(p), name_pruefen(n) + ".png")
            if erste:                       # gleiche Bilder unter mehreren Namen belegen den Platz nur einmal
                try:
                    os.link(erste, weg + ".neu")
                    os.replace(weg + ".neu", weg)
                    if os.path.exists(weg + ".neu"):    # rename() auf dieselbe Datei tut nichts
                        os.unlink(weg + ".neu")
                    continue
                except OSError:
                    pass
            schreiben(weg, b)
            erste = erste or weg


def entfernen(namen):
    for n in namen:
        for p in PIXEL:
            try:
                os.unlink(os.path.join(bilder(), str(p), name_pruefen(n) + ".png"))
            except FileNotFoundError:
                pass


def eintrag_umstellen(datei, name):
    """Programme aus dem eigenen Konto (AppImage) nennen oft eine Bilddatei statt eines Namens. Nur in solchen eigenen
    Einträgen den Namen eintragen; was vorher da stand, kommt zurück und wird beim Zurücksetzen wieder eingetragen."""
    apps = os.path.realpath(os.path.join(daten(), "applications"))
    if os.path.islink(datei) or os.path.dirname(os.path.realpath(datei)) != apps or not datei.endswith(".desktop"):
        raise Fehler(_("Dieser Programmeintrag gehört nicht zu deinem Konto"))
    with open(datei, encoding="utf-8") as f:
        zeilen = f.read().split("\n")
    haupt = False
    for i, z in enumerate(zeilen):
        if z.startswith("["):
            haupt = z.strip() == "[Desktop Entry]"
        elif haupt and re.match(r"Icon\s*=", z):
            vorher = z.split("=", 1)[1].strip()
            zeilen[i] = "Icon=" + name
            rechte = os.stat(datei).st_mode & 0o777
            schreiben(datei, "\n".join(zeilen))
            os.chmod(datei, rechte)
            return vorher
    raise Fehler(_("Dieser Programmeintrag nennt kein Icon"))


def eintrag_zurueck(w):
    if w.get("eintrag") and w.get("vorher"):
        try:
            eintrag_umstellen(w["eintrag"], w["vorher"])
        except (Fehler, OSError):
            pass                            # Programm inzwischen gelöscht


def einsetzen(namen, satz, titel="", rezept=None, ziel="", eintrag=None, gruppe=""):
    """Ein Icon unter allen Namen eines Programms einsetzen. Anzeigen lassen danach mit auffrischen().

    gruppe: "satz" (ganzer Satz) oder "apps" (alle Apps umgewandelt); leer heißt einzeln ausgesucht."""
    namen = [name_pruefen(n) for n in dict.fromkeys(namen)][:40]
    if not namen:
        raise Fehler(_("Dieses Programm hat keinen Symbolnamen"))
    if not themen():
        raise Fehler(_("Dein Symbolthema kennt noch keine eigenen Icons"))
    verknuepfen()
    ablegen(namen, satz)
    kalender_namen(weg=namen)
    s = stand()
    for n in namen:
        # ein umgestellter Programmeintrag bleibt vermerkt, auch wenn später ein anderes Icon an seine Stelle kommt
        s[n] = {k: w for k, w in s.get(n, {}).items() if k in ("eintrag", "vorher")}
        s[n].update(titel=str(titel)[:60], ziel=str(ziel)[:80], zeit=int(time.time()))
        if isinstance(rezept, dict):
            s[n]["rezept"] = rezept
        if gruppe in GRUPPEN:
            s[n][gruppe] = 1
    if eintrag and not s[namen[0]].get("vorher"):
        s[namen[0]].update(eintrag=eintrag, vorher=eintrag_umstellen(eintrag, namen[0]))
    stand_sichern(s)


def kalender_einsetzen(namen, blaetter, **mehr):
    """31 Blätter weglegen und das von heute zeigen; boskoop-kalender-heute tauscht es jede Nacht."""
    fertig = {int(t): pruefen(b) for t, b in blaetter.items() if 1 <= int(t) <= 31}
    if len(fertig) != 31:
        raise Fehler(_("Es fehlen Kalenderblätter"))
    einsetzen(namen, fertig[datetime.date.today().day], **mehr)
    shutil.rmtree(ordner(KALENDER), ignore_errors=True)
    for t, satz in fertig.items():
        for p, b in satz.items():
            schreiben(ordner(KALENDER, str(t), "%d.png" % p), b)
    kalender_namen(setzen=namen)


def kalender_namen(weg=(), setzen=None):
    """Unter welchen Namen boskoop-kalender-heute jede Nacht das neue Blatt ablegt."""
    datei = ordner(KALENDER, "namen")
    try:
        with open(datei, encoding="utf-8") as f:
            da = f.read().split()
    except OSError:
        da = []
    neu = [name_pruefen(n) for n in setzen] if setzen is not None else [n for n in da if n not in weg]
    if neu:
        schreiben(datei, "".join(n + "\n" for n in neu))
    else:
        shutil.rmtree(ordner(KALENDER), ignore_errors=True)


def zuruecksetzen(namen=None):
    """Zurück zum Original: die genannten Symbole oder eine der GRUPPEN, ohne Angabe alle."""
    s = stand()
    if namen in GRUPPEN:
        namen = [n for n, w in s.items() if w.get(namen)]
        if not namen:
            return 0
    if namen is None:
        for w in s.values():
            eintrag_zurueck(w)
        shutil.rmtree(bilder(), ignore_errors=True)
        shutil.rmtree(ordner(KALENDER), ignore_errors=True)
        loesen()
        stand_sichern({})
        return len(s)
    weg = [n for n in namen if name_pruefen(n) in s]
    entfernen(weg)
    kalender_namen(weg=weg)
    for n in weg:
        eintrag_zurueck(s.pop(n))
    if s:
        stand_sichern(s)
    else:
        zuruecksetzen()
    return len(weg)


def pflegen():
    """Beim Start: neue Themen verknüpfen, ein unterbrochenes Auffrischen zu Ende bringen."""
    if stand():
        verknuepfen()
    if xfconf() == AUFFRISCHEN:
        xfconf("-s", lesen(ordner("thema.json"), {}).get("thema") or "WhiteSur")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--pflegen"]:
        pflegen()
