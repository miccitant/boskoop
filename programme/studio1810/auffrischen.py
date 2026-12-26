#!/usr/bin/env python3
"""Hält den Studio-1810-Treiber auf dem Stand des Ubuntu-Kernels, den Mint 22.3 ausliefert.

Der Treiber in treiber-7.0/ ist snd-usb-audio (sound/usb) aus dem Quelltext von Ubuntus Kernel 7.0 für 24.04
(Quellpaket linux-hwe-7.0) plus studio1810.patch. Ubuntu pflegt diesen Kernel weiter (Fehler- und
Sicherheitskorrekturen); damit der eigene Treiber nicht zurückbleibt, vergleicht dieses Skript ihn mit Ubuntus Stand.

  python3 programme/studio1810/auffrischen.py --pruefen
        Nur nachsehen (lädt rund 9 MB). Gibt eine Zeile aus und endet mit:
          0  "aktuell ..."             Ubuntus sound/usb ist unverändert
          3  "neu VERSION DATEI ..."   Ubuntu hat sound/usb geändert: auffrischen
          4  "kernel X.Y ..."          Mint bekommt einen neueren Kernel als 7.0: der Treiber braucht eine neue Fassung
  python3 programme/studio1810/auffrischen.py [--ordner ARBEITSORDNER]
        Auffrischen (lädt einmal rund 260 MB): holt Ubuntus Quelltext, nimmt sound/usb, legt studio1810.patch
        darauf, schreibt treiber-7.0/, stand.txt und die Versionsnummer. Passt der Patch nicht, bleibt alles, wie
        es ist. Danach: gegen die Kernel-Header bauen (siehe LIESMICH.md), pruefen.sh, PR.

Alles Geladene wird geprüft: die Liste der Quellpakete über Ubuntus Signatur (gpgv, ubuntu-keyring), jede Datei
über ihre Prüfsumme aus dieser Liste. Mit --ungeprueft geht es ohne Signatur (nur für Tests).
"""
import argparse
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
TREIBER = os.path.join(HIER, "treiber-7.0")
STAND = os.path.join(HIER, "stand.txt")
PATCH = os.path.join(HIER, "studio1810.patch")
SKRIPT = os.path.join(HIER, "boskoop-studio1810")
ARCHIV = os.environ.get("STUDIO_ARCHIV", "https://archive.ubuntu.com/ubuntu").rstrip("/")
REIHE = os.environ.get("STUDIO_REIHE", "noble-updates")
SCHLUESSEL = os.environ.get("STUDIO_SCHLUESSEL", "/usr/share/keyrings/ubuntu-archive-keyring.gpg")
SERIE = "7.0"                       # dafür gibt es treiber-7.0
PAKET = "linux-hwe-" + SERIE


class Fehler(Exception):
    pass


def holen(pfad, summe=None, ziel=None, hoechstens=600 << 20):
    """Datei aus dem Archiv laden; mit summe (SHA-256) geprüft. Ohne ziel kommt der Inhalt zurück."""
    url = ARCHIV + "/" + pfad
    h = hashlib.sha256()
    if ziel and summe and os.path.exists(ziel):
        with open(ziel, "rb") as d:
            for stueck in iter(lambda: d.read(1 << 20), b""):
                h.update(stueck)
        if h.hexdigest() == summe:
            return ziel
        h = hashlib.sha256()
    letzter = None
    for _versuch in range(5):       # das Archiv antwortet manchmal kurz mit 403
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "boskoop-studio1810"})
            with urllib.request.urlopen(req, timeout=120) as r:
                teile, n = [], 0
                aus = open(ziel + ".neu", "wb") if ziel else None
                try:
                    for stueck in iter(lambda: r.read(1 << 20), b""):
                        n += len(stueck)
                        if n > hoechstens:
                            raise Fehler("%s ist grösser als erwartet" % pfad)
                        h.update(stueck)
                        if aus:
                            aus.write(stueck)
                        else:
                            teile.append(stueck)
                finally:
                    if aus:
                        aus.close()
            break
        except (OSError, ValueError) as e:
            letzter = e
            h = hashlib.sha256()
    else:
        raise Fehler("%s liess sich nicht laden: %s" % (url, letzter))
    if summe and h.hexdigest() != summe:
        if ziel:
            os.remove(ziel + ".neu")
        raise Fehler("%s: Prüfsumme passt nicht" % pfad)
    if ziel:
        os.replace(ziel + ".neu", ziel)
        return ziel
    return b"".join(teile)


def quellenliste(ungeprueft=False):
    """Liste der Quellpakete (Sources) der Reihe, über Ubuntus Signatur geprüft -> Text."""
    roh = holen("dists/%s/InRelease" % REIHE, hoechstens=8 << 20)
    if ungeprueft:
        text = roh.decode("utf-8", "replace")
    else:
        if not shutil.which("gpgv") or not os.path.exists(SCHLUESSEL):
            raise Fehler("gpgv oder %s fehlt (Pakete gpgv, ubuntu-keyring)" % SCHLUESSEL)
        with tempfile.TemporaryDirectory() as t:
            with open(os.path.join(t, "InRelease"), "wb") as d:
                d.write(roh)
            r = subprocess.run(["gpgv", "--keyring", SCHLUESSEL, "--output", os.path.join(t, "klar"),
                                os.path.join(t, "InRelease")], capture_output=True)
            if r.returncode != 0 or not os.path.exists(os.path.join(t, "klar")):
                raise Fehler("Signatur von dists/%s/InRelease stimmt nicht" % REIHE)
            with open(os.path.join(t, "klar"), encoding="utf-8", errors="replace") as d:
                text = d.read()
    m = re.search(r"^SHA256:\n((?: .*\n)+)", text, re.M)
    summe = None
    for zeile in (m.group(1).splitlines() if m else []):
        f = zeile.split()
        if len(f) == 3 and f[2] == "main/source/Sources.gz":
            summe = f[0]
    if not summe:
        raise Fehler("InRelease nennt main/source/Sources.gz nicht")
    gz = holen("dists/%s/main/source/by-hash/SHA256/%s" % (REIHE, summe), summe, hoechstens=64 << 20)
    return gzip.decompress(gz).decode("utf-8", "replace")


def neuer(a, b):
    """Ist Debian-Version a neuer als b?"""
    return subprocess.run(["dpkg", "--compare-versions", a, "gt", b]).returncode == 0


def pakete(liste):
    """Aus der Quellenliste: ({Serie: neueste Version}, Eintrag des neuesten linux-hwe-7.0 oder None)."""
    serien, eintrag = {}, None
    for absatz in liste.split("\n\n"):
        m = re.search(r"^Package: linux-hwe-(\d+\.\d+)$", absatz, re.M)
        v = re.search(r"^Version: (\S+)$", absatz, re.M)
        if not m or not v:
            continue
        serie, version = m.group(1), v.group(1)
        if serie not in serien or neuer(version, serien[serie]):
            serien[serie] = version
            if serie == SERIE:
                ordner = re.search(r"^Directory: (\S+)$", absatz, re.M)
                dateien = {}
                s = re.search(r"^Checksums-Sha256:\n((?: .*\n?)+)", absatz, re.M)
                for zeile in (s.group(1).splitlines() if s else []):
                    f = zeile.split()
                    if len(f) == 3 and re.fullmatch(r"[0-9a-f]{64}", f[0]) and "/" not in f[2]:
                        dateien[f[2]] = f[0]
                eintrag = {"version": version, "ordner": ordner.group(1) if ordner else "", "dateien": dateien}
    return serien, eintrag


def serie_zahl(s):
    return tuple(int(x) for x in s.split("."))


def abschnitte(diff):
    """Ubuntus .diff (bytes): die Abschnitte für sound/usb/<Datei> der obersten Ebene -> {Datei: Zeilen}.
    Geht Abschnitt für Abschnitt und zählt die Zeilen jedes Stücks, damit eine entfernte Zeile, die selbst mit
    "-- " beginnt, nicht als neuer Dateikopf gilt."""
    aus = {}
    zeilen = diff.split(b"\n")
    i, n = 0, len(zeilen)
    kopf = re.compile(rb"^\+\+\+ [^/\t]+/sound/usb/([A-Za-z0-9_.-]+\.[ch])(?:\t.*)?$")
    stueck = re.compile(rb"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
    while i + 1 < n:
        if not (zeilen[i].startswith(b"--- ") and zeilen[i + 1].startswith(b"+++ ")):
            i += 1
            continue
        m = kopf.match(zeilen[i + 1])
        i += 2
        teil = []
        while i < n:
            s = stueck.match(zeilen[i])
            if not s:
                break
            alt = int(s.group(1)) if s.group(1) is not None else 1
            neu = int(s.group(2)) if s.group(2) is not None else 1
            teil.append(zeilen[i])
            i += 1
            while i < n and (alt > 0 or neu > 0):
                z = zeilen[i]
                if z.startswith(b"\\"):
                    pass
                elif z.startswith(b"-"):
                    alt -= 1
                elif z.startswith(b"+"):
                    neu -= 1
                else:
                    alt -= 1
                    neu -= 1
                teil.append(z)
                i += 1
            if i < n and zeilen[i].startswith(b"\\"):
                teil.append(zeilen[i])
                i += 1
        if m and teil:
            aus[m.group(1).decode()] = teil
    return aus


def fingerabdruck(teile):
    """Eine Zahl für Ubuntus Änderungen an sound/usb: gleich, solange Ubuntu dort nichts ändert."""
    h = hashlib.sha256()
    for name in sorted(teile):
        h.update(name.encode() + b"\0")
        for z in teile[name]:
            h.update(z + b"\n")
        h.update(b"\0")
    return h.hexdigest()


def stand_lesen():
    werte = {}
    try:
        with open(STAND, encoding="utf-8") as d:
            for zeile in d:
                f = zeile.split()
                if len(f) >= 2 and not zeile.startswith("#"):
                    werte[f[0]] = f[1]
    except OSError:
        pass
    return werte


def pruefen(ungeprueft=False):
    """-> (Code, Zeile, Daten). Code wie oben beschrieben."""
    stand = stand_lesen()
    serien, eintrag = pakete(quellenliste(ungeprueft))
    hoechste = max(serien, key=serie_zahl) if serien else None
    if hoechste and serie_zahl(hoechste) > serie_zahl(SERIE):
        return 4, "kernel %s %s" % (hoechste, serien[hoechste]), None
    if not eintrag:
        raise Fehler("%s steht nicht in der Quellenliste von %s" % (PAKET, REIHE))
    daten = {"eintrag": eintrag}
    orig = [n for n in eintrag["dateien"] if n.endswith(".orig.tar.gz")]
    diff = [n for n in eintrag["dateien"] if n.endswith(".diff.gz")]
    if len(orig) != 1 or len(diff) != 1:
        raise Fehler("%s %s: unerwartete Dateien %s" % (PAKET, eintrag["version"], sorted(eintrag["dateien"])))
    daten.update(orig=orig[0], diff=diff[0])
    if eintrag["version"] == stand.get("version") and eintrag["dateien"][orig[0]] == stand.get("orig"):
        return 0, "aktuell %s" % eintrag["version"], daten
    roh = gzip.decompress(holen("%s/%s" % (eintrag["ordner"], diff[0]), eintrag["dateien"][diff[0]],
                                hoechstens=200 << 20))
    teile = abschnitte(roh)
    daten.update(teile=teile, abdruck=fingerabdruck(teile))
    if daten["abdruck"] == stand.get("aenderungen") and eintrag["dateien"][orig[0]] == stand.get("orig"):
        return 0, "aktuell %s (sound/usb wie bei %s)" % (eintrag["version"], stand.get("version")), daten
    return 3, "neu %s %s" % (eintrag["version"], " ".join(sorted(teile))), daten


def objekte(makefile_text):
    """Namen der Objektdateien von snd-usb-audio aus einem Makefile (ohne die an Schalter gebundenen)."""
    text = makefile_text.replace("\\\n", " ")
    namen = set()
    for m in re.finditer(r"^snd-usb-audio-(?:y|objs)\s*[:+]?=\s*(.*)$", text, re.M):
        namen.update(x for x in m.group(1).split() if x.endswith(".o"))
    return namen


def auffrischen(ordner, ungeprueft=False):
    code, zeile, daten = pruefen(ungeprueft)
    if code == 4:
        raise Fehler("Mint bekommt Linux %s: dafür braucht es eine neue Fassung des Treibers (nicht nur auffrischen)"
                     % zeile.split()[1])
    eintrag = daten["eintrag"]
    if "teile" not in daten:        # Stand gleich: trotzdem neu aufbauen können (z. B. nach geändertem Patch)
        roh = gzip.decompress(holen("%s/%s" % (eintrag["ordner"], daten["diff"]), eintrag["dateien"][daten["diff"]],
                                    hoechstens=200 << 20))
        daten["teile"] = abschnitte(roh)
        daten["abdruck"] = fingerabdruck(daten["teile"])
    os.makedirs(ordner, exist_ok=True)
    print("Lade %s (einmal rund 260 MB) ..." % daten["orig"], flush=True)
    orig = holen("%s/%s" % (eintrag["ordner"], daten["orig"]), eintrag["dateien"][daten["orig"]],
                 ziel=os.path.join(ordner, daten["orig"]))
    bau = tempfile.mkdtemp(prefix="studio1810-", dir=ordner)
    try:
        # 1. sound/usb (nur die oberste Ebene) aus Ubuntus Grundlage lesen; nichts anderes wird ausgepackt
        makefile = None
        with tarfile.open(orig, "r:gz") as tar:
            for glied in tar:
                m = re.fullmatch(r"[^/]+/sound/usb/([A-Za-z0-9_.-]+)", glied.name)
                if not m or not glied.isfile():
                    continue
                name = m.group(1)
                inhalt = tar.extractfile(glied).read()
                if name == "Makefile":
                    makefile = inhalt.decode("utf-8", "replace")
                elif name.endswith((".c", ".h")):
                    with open(os.path.join(bau, name), "wb") as d:
                        d.write(inhalt)
        if makefile is None or not os.listdir(bau):
            raise Fehler("sound/usb nicht in %s gefunden" % daten["orig"])
        # 2. Ubuntus Änderungen darauflegen
        with open(os.path.join(bau, ".ubuntu.diff"), "wb") as d:
            for name in sorted(daten["teile"]):
                d.write(b"--- a/" + name.encode() + b"\n+++ b/" + name.encode() + b"\n")
                d.write(b"\n".join(daten["teile"][name]) + b"\n")
        r = subprocess.run(["patch", "-p1", "-s", "--no-backup-if-mismatch", "-i", ".ubuntu.diff"], cwd=bau,
                           capture_output=True, text=True)
        os.remove(os.path.join(bau, ".ubuntu.diff"))
        if r.returncode != 0:
            raise Fehler("Ubuntus Änderungen liessen sich nicht auf die Grundlage legen:\n" + r.stdout + r.stderr)
        # 3. die eigene Anpassung für das Studio 1810
        r = subprocess.run(["patch", "-p1", "-s", "--no-backup-if-mismatch", "-F", "0", "-i", PATCH], cwd=bau,
                           capture_output=True, text=True)
        if r.returncode != 0 or [n for n in os.listdir(bau) if n.endswith((".rej", ".orig"))]:
            raise Fehler("studio1810.patch passt nicht mehr auf Ubuntus Stand. Von Hand anpassen:\n"
                         + r.stdout + r.stderr)
        # 4. baut unser Makefile dieselben Dateien wie Ubuntus?
        with open(os.path.join(TREIBER, "Makefile"), encoding="utf-8") as d:
            eigene = objekte(d.read())
        fremde = objekte(makefile)
        if eigene != fremde:
            raise Fehler("Ubuntus Makefile baut andere Dateien: neu %s, weg %s. treiber-7.0/Makefile von Hand "
                         "nachziehen." % (sorted(fremde - eigene) or "-", sorted(eigene - fremde) or "-"))
        # 5. übernehmen
        for name in os.listdir(TREIBER):
            if name.endswith((".c", ".h")):
                os.remove(os.path.join(TREIBER, name))
        for name in sorted(os.listdir(bau)):
            shutil.copyfile(os.path.join(bau, name), os.path.join(TREIBER, name))
    finally:
        shutil.rmtree(bau, ignore_errors=True)
    version = nummer_setzen(eintrag["version"])
    with open(STAND, "w", encoding="utf-8") as d:
        d.write("# Grundlage des Treibers in treiber-7.0 (schreibt auffrischen.py, liest die Prüfung im Workflow)\n"
                "# quelle: Ubuntus Quellpaket; version: dessen Stand; orig: SHA-256 der Grundlage (orig.tar.gz);\n"
                "# aenderungen: Fingerabdruck von Ubuntus Änderungen an sound/usb gegenüber der Grundlage\n"
                "quelle %s\nversion %s\norig %s\naenderungen %s\n"
                % (PAKET, eintrag["version"], eintrag["dateien"][daten["orig"]], daten["abdruck"]))
    return eintrag["version"], version


def nummer_setzen(ubuntu):
    """Versionsnummer des Treibers: 7.0.0.ABI.N (ABI aus Ubuntus Version, N zählt eigene Fassungen)."""
    m = re.match(r"(\d+\.\d+\.\d+)-(\d+)\.", ubuntu)
    if not m:
        raise Fehler("unerwartete Version %s" % ubuntu)
    vorn = "%s.%s" % (m.group(1), m.group(2))
    with open(SKRIPT, encoding="utf-8") as d:
        skript = d.read()
    alt = re.search(r"^V=(\S+)$", skript, re.M).group(1)
    n = int(alt.rsplit(".", 1)[1]) + 1 if alt.rsplit(".", 1)[0] == vorn else 1
    neu = "%s.%d" % (vorn, n)
    with open(SKRIPT, "w", encoding="utf-8") as d:
        d.write(re.sub(r"^V=\S+$", "V=" + neu, skript, count=1, flags=re.M))
    dkms = os.path.join(TREIBER, "dkms.conf")
    with open(dkms, encoding="utf-8") as d:
        text = d.read()
    with open(dkms, "w", encoding="utf-8") as d:
        d.write(re.sub(r'^PACKAGE_VERSION="[^"]*"$', 'PACKAGE_VERSION="%s"' % neu, text, count=1, flags=re.M))
    return neu


def main():
    p = argparse.ArgumentParser(description="Studio-1810-Treiber auf Ubuntus Stand halten")
    p.add_argument("--pruefen", action="store_true", help="nur nachsehen")
    p.add_argument("--ordner", default=os.path.join(tempfile.gettempdir(), "boskoop-studio1810-quelle"),
                   help="Arbeitsordner für Downloads")
    p.add_argument("--ungeprueft", action="store_true", help="ohne Signaturprüfung (nur für Tests)")
    a = p.parse_args()
    try:
        if a.pruefen:
            code, zeile, _daten = pruefen(a.ungeprueft)
            print(zeile)
            return code
        ubuntu, version = auffrischen(a.ordner, a.ungeprueft)
        print("treiber-7.0 steht jetzt auf Ubuntu %s, Treiber-Version %s." % (ubuntu, version))
        print("Als Nächstes: gegen die Kernel-Header bauen (LIESMICH.md), sh programme/studio1810/pruefen.sh, PR.")
        return 0
    except Fehler as e:
        print("FEHLER: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
