#!/usr/bin/env python3
"""Prüft auffrischen.py gegen ein nachgebautes Ubuntu-Archiv auf diesem Rechner (kein Netz, nichts am Repo).

  python3 programme/studio1810/pruefen-auffrischen.py

1. Ubuntus Änderungen an sound/usb werden richtig aus dem grossen Diff gelesen (nur die oberste Ebene).
2. --pruefen meldet: aktuell, neu (Ubuntu hat sound/usb geändert) oder kernel (Mint bekommt einen neueren Kernel).
3. Auffrischen baut Grundlage + Ubuntus Änderungen + studio1810.patch und zählt die Versionsnummer weiter; passt
   etwas nicht (Patch, Makefile, Prüfsumme, Signatur), bleibt der Treiber, wie er ist.
"""
import functools
import gzip
import hashlib
import http.server
import io
import os
import shutil
import sys
import tarfile
import tempfile
import threading
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader

HIER = os.path.dirname(os.path.abspath(__file__))
FEHLER = []


def ok(bed, text):
    print(("  ok    " if bed else "  FEHLER ") + text)
    if not bed:
        FEHLER.append(text)


def modul():
    sys.dont_write_bytecode = True
    lader = SourceFileLoader("auffrischen", os.path.join(HIER, "auffrischen.py"))
    m = module_from_spec(spec_from_loader("auffrischen", lader))
    lader.exec_module(m)
    return m


class Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


GRUND = {
    "sound/usb/a.c": "eins\nzwei\ndrei\nvier\nfuenf\n",
    "sound/usb/b.c": "-- ein Strich am Anfang\nalpha\nbeta\ngamma\n",
    "sound/usb/c.h": "kopf\n",
    "sound/usb/Makefile": "snd-usb-audio-y := a.o \\\n\tb.o\nsnd-usb-audio-$(CONFIG_X) += x.o\nobj-m += snd-usb-audio.o\n",
    "sound/usb/unter/x.c": "tief\n",
    "drivers/y.c": "anderswo\n",
}
UNSER_PATCH = """--- a/a.c
+++ b/a.c
@@ -3,3 +3,4 @@
 drei
 vier
 fuenf
+boskoop
"""


def diff_text(a_neu="ZWEI", mit_b=True, reihenfolge=("a", "b")):
    teile = {
        "a": ("--- linux-hwe-7.0-7.0.0.orig/sound/usb/a.c\n+++ linux-hwe-7.0-7.0.0/sound/usb/a.c\n"
              "@@ -1,3 +1,3 @@\n eins\n-zwei\n+%s\n drei\n" % a_neu),
        "b": ("--- linux-hwe-7.0-7.0.0.orig/sound/usb/b.c\n+++ linux-hwe-7.0-7.0.0/sound/usb/b.c\n"
              "@@ -1,3 +1,2 @@\n--- ein Strich am Anfang\n alpha\n beta\n") if mit_b else "",
    }
    return ("--- linux-hwe-7.0-7.0.0.orig/drivers/y.c\n+++ linux-hwe-7.0-7.0.0/drivers/y.c\n"
            "@@ -1 +1 @@\n-anderswo\n+ANDERSWO\n"
            + "".join(teile[k] for k in reihenfolge)
            + "--- linux-hwe-7.0-7.0.0.orig/sound/usb/unter/x.c\n+++ linux-hwe-7.0-7.0.0/sound/usb/unter/x.c\n"
              "@@ -1 +1 @@\n-tief\n+TIEF\n")


class Archiv:
    """Nachgebautes Ubuntu-Archiv in einem Ordner, über einen kleinen Server erreichbar."""

    def __init__(self, t):
        self.w = os.path.join(t, "ubuntu")
        self.pool = os.path.join(self.w, "pool/main/l/linux-hwe-7.0")
        os.makedirs(self.pool)
        puffer = io.BytesIO()
        with tarfile.open(fileobj=puffer, mode="w:gz") as tar:
            for name, inhalt in GRUND.items():
                info = tarfile.TarInfo("linux-7.0/" + name)
                info.size = len(inhalt.encode())
                tar.addfile(info, io.BytesIO(inhalt.encode()))
        self.orig = puffer.getvalue()
        with open(os.path.join(self.pool, "linux-hwe-7.0_7.0.0.orig.tar.gz"), "wb") as d:
            d.write(self.orig)
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Leise, directory=t))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d/ubuntu" % self.server.server_address[1]

    def stand(self, version, diff, weitere=(), falsche_summe=False):
        """Archiv auf einen Stand setzen: linux-hwe-7.0 in VERSION mit diesem Diff (+ weitere Serien)."""
        gz = gzip.compress(diff.encode())
        name = "linux-hwe-7.0_%s.diff.gz" % version
        with open(os.path.join(self.pool, name), "wb") as d:
            d.write(gz)
        summe = hashlib.sha256(gz).hexdigest()
        if falsche_summe:
            summe = "0" * 64
        quellen = ("Package: linux-hwe-7.0\nVersion: 7.0.0-1.1~24.04.1\nDirectory: pool/main/l/linux-hwe-7.0\n"
                   "Checksums-Sha256:\n %s 1 linux-hwe-7.0_7.0.0.orig.tar.gz\n %s 1 alt.diff.gz\n\n"
                   % ("1" * 64, "2" * 64))
        quellen += ("Package: linux-hwe-7.0\nBinary: viele\nVersion: %s\nDirectory: pool/main/l/linux-hwe-7.0\n"
                    "Checksums-Sha256:\n %s %d linux-hwe-7.0_7.0.0.orig.tar.gz\n %s %d %s\n %s 5 x.dsc\n"
                    "Checksums-Sha512:\n ff 1 egal\n\n"
                    % (version, hashlib.sha256(self.orig).hexdigest(), len(self.orig), summe, len(gz), name,
                       "3" * 64))
        for serie, v in weitere:
            quellen += "Package: linux-hwe-%s\nVersion: %s\nDirectory: pool/main/l/x\n\n" % (serie, v)
        quellen += "Package: hello\nVersion: 1\n\n"
        sgz = gzip.compress(quellen.encode())
        s = hashlib.sha256(sgz).hexdigest()
        ort = os.path.join(self.w, "dists/noble-updates/main/source/by-hash/SHA256")
        os.makedirs(ort, exist_ok=True)
        with open(os.path.join(ort, s), "wb") as d:
            d.write(sgz)
        with open(os.path.join(self.w, "dists/noble-updates/InRelease"), "w") as d:
            d.write("Origin: Ubuntu\nSuite: noble-updates\nSHA256:\n %s %d main/binary-amd64/Packages.gz\n"
                    " %s %d main/source/Sources.gz\n" % ("4" * 64, 1, s, len(sgz)))


def main():
    with tempfile.TemporaryDirectory() as t:
        m = modul()
        archiv = Archiv(t)
        m.ARCHIV = archiv.url
        os.environ["no_proxy"] = os.environ["NO_PROXY"] = "127.0.0.1"
        repo = os.path.join(t, "repo")
        os.makedirs(os.path.join(repo, "treiber-7.0"))
        m.TREIBER, m.STAND = os.path.join(repo, "treiber-7.0"), os.path.join(repo, "stand.txt")
        m.PATCH, m.SKRIPT = os.path.join(repo, "studio1810.patch"), os.path.join(repo, "boskoop-studio1810")
        for name, inhalt in (("treiber-7.0/Makefile", "snd-usb-audio-y := a.o b.o\nobj-m += snd-usb-audio.o\n"),
                             ("treiber-7.0/dkms.conf", 'PACKAGE_NAME="x"\nPACKAGE_VERSION="7.0.14.2"\n'),
                             ("treiber-7.0/a.c", "alt\n"), ("treiber-7.0/weg.c", "gibt es bei Ubuntu nicht mehr\n"),
                             ("studio1810.patch", UNSER_PATCH), ("boskoop-studio1810", "#!/bin/sh\nV=7.0.14.2\nN=x\n")):
            with open(os.path.join(repo, name), "w") as d:
                d.write(inhalt)

        def lies(name):
            with open(os.path.join(repo, name)) as d:
                return d.read()

        print("Ubuntus Diff lesen:")
        teile = m.abschnitte(diff_text().encode())
        ok(sorted(teile) == ["a.c", "b.c"], "nur sound/usb der obersten Ebene (%s)" % ", ".join(sorted(teile)))
        ok(b"--- ein Strich am Anfang" in teile["b.c"] and len(teile["b.c"]) == 4,
           "entfernte Zeile, die mit „-- “ beginnt, gilt nicht als neue Datei")
        ok(m.fingerabdruck(teile) == m.fingerabdruck(m.abschnitte(diff_text(reihenfolge=("b", "a")).encode())),
           "Fingerabdruck hängt nicht von der Reihenfolge ab")
        ok(m.fingerabdruck(teile) != m.fingerabdruck(m.abschnitte(diff_text(a_neu="zwo").encode())),
           "Fingerabdruck ändert sich mit Ubuntus Änderung")
        ok(m.objekte(GRUND["sound/usb/Makefile"]) == {"a.o", "b.o"}, "Objektliste aus dem Makefile")

        print("Nachsehen und auffrischen:")
        archiv.stand("7.0.0-60.60~24.04.1", diff_text())
        code, zeile, _d = m.pruefen(ungeprueft=True)
        ok(code == 3 and zeile == "neu 7.0.0-60.60~24.04.1 a.c b.c", "ohne Stand: %s" % zeile)
        try:
            m.pruefen()
            ok(False, "Liste ohne Ubuntus Signatur wird abgelehnt")
        except m.Fehler as e:
            ok("Signatur" in str(e) or "gpgv" in str(e), "Liste ohne Ubuntus Signatur wird abgelehnt")
        ubuntu, version = m.auffrischen(os.path.join(t, "arbeit"), ungeprueft=True)
        ok(lies("treiber-7.0/a.c") == "eins\nZWEI\ndrei\nvier\nfuenf\nboskoop\n",
           "a.c = Grundlage + Ubuntus Änderung + eigener Patch")
        ok(lies("treiber-7.0/b.c") == "alpha\nbeta\ngamma\n" and lies("treiber-7.0/c.h") == "kopf\n",
           "übrige Dateien = Ubuntus Stand")
        ok(sorted(os.listdir(m.TREIBER)) == ["Makefile", "a.c", "b.c", "c.h", "dkms.conf"],
           "nichts aus Unterordnern, Datei von früher ist weg")
        ok(version == "7.0.0.60.1" and "V=7.0.0.60.1\n" in lies("boskoop-studio1810")
           and 'PACKAGE_VERSION="7.0.0.60.1"' in lies("treiber-7.0/dkms.conf"), "Versionsnummer %s überall" % version)
        code, zeile, _d = m.pruefen(ungeprueft=True)
        ok(code == 0 and zeile.startswith("aktuell 7.0.0-60"), "danach: %s" % zeile)
        _u, version = m.auffrischen(os.path.join(t, "arbeit"), ungeprueft=True)
        ok(version == "7.0.0.60.2", "nochmal auf demselben Stand (z. B. Patch geändert): %s" % version)

        archiv.stand("7.0.0-61.61~24.04.1", diff_text(reihenfolge=("b", "a")))
        code, zeile, _d = m.pruefen(ungeprueft=True)
        ok(code == 0 and "sound/usb wie bei 7.0.0-60" in zeile, "neuer Kernel, sound/usb gleich: %s" % zeile)
        archiv.stand("7.0.0-62.62~24.04.1", diff_text(a_neu="zwo"))
        code, zeile, _d = m.pruefen(ungeprueft=True)
        ok(code == 3 and zeile.startswith("neu 7.0.0-62"), "Ubuntu ändert sound/usb: %s" % zeile)
        archiv.stand("7.0.0-62.62~24.04.1", diff_text(a_neu="zwo"), weitere=[("6.17", "6.17.0-9.9"), ("7.2", "7.2.0-5.5")])
        code, zeile, _d = m.pruefen(ungeprueft=True)
        ok(code == 4 and zeile == "kernel 7.2 7.2.0-5.5", "Mint bekommt einen neueren Kernel: %s" % zeile)

        print("Wenn etwas nicht passt, bleibt der Treiber, wie er ist:")
        vorher = {n: lies("treiber-7.0/" + n) for n in os.listdir(m.TREIBER)}
        stand = lies("stand.txt")

        def unveraendert():
            return ({n: lies("treiber-7.0/" + n) for n in os.listdir(m.TREIBER)} == vorher and lies("stand.txt") == stand
                    and "V=7.0.0.60.2\n" in lies("boskoop-studio1810"))

        def scheitert(woran, text):
            try:
                m.auffrischen(os.path.join(t, "arbeit"), ungeprueft=True)
                ok(False, text)
            except m.Fehler as e:
                ok(woran in str(e) and unveraendert(), text)

        archiv.stand("7.0.0-63.63~24.04.1", diff_text(a_neu="zwo").replace(" drei\n", " drei\n", 1)
                     .replace("@@ -1,3 +1,3 @@\n eins\n-zwei\n+zwo\n drei\n",
                              "@@ -1,5 +1,3 @@\n eins\n-zwei\n+zwo\n drei\n-vier\n-fuenf\n"))
        scheitert("studio1810.patch passt nicht", "eigener Patch passt nicht mehr auf Ubuntus Stand")
        with open(os.path.join(repo, "treiber-7.0/Makefile"), "w") as d:
            d.write("snd-usb-audio-y := a.o\nobj-m += snd-usb-audio.o\n")
        vorher["Makefile"] = lies("treiber-7.0/Makefile")
        archiv.stand("7.0.0-64.64~24.04.1", diff_text(a_neu="zwo"))
        scheitert("Makefile", "Ubuntus Makefile baut andere Dateien als unseres")
        archiv.stand("7.0.0-65.65~24.04.1", diff_text(a_neu="zwo"), falsche_summe=True)
        scheitert("Prüfsumme", "Prüfsumme des Diffs passt nicht")
        archiv.server.shutdown()

        print("Stand im Repo:")
        echt = modul()
        werte = echt.stand_lesen()
        ok(werte.get("quelle") == "linux-hwe-7.0" and len(werte.get("orig", "")) == 64
           and len(werte.get("aenderungen", "")) == 64, "stand.txt vollständig (Ubuntu %s)" % werte.get("version"))
        with open(echt.SKRIPT) as d:
            v = [z[2:].strip() for z in d if z.startswith("V=")][0]
        with open(os.path.join(echt.TREIBER, "dkms.conf")) as d:
            ok('PACKAGE_VERSION="%s"' % v in d.read(), "Versionsnummer in Skript und dkms.conf gleich (%s)" % v)
        abi = werte.get("version", "").split("-")[-1].split(".")[0]
        ok(v.startswith("7.0.0.%s." % abi), "Versionsnummer gehört zu Ubuntus Stand")
        with open(os.path.join(echt.TREIBER, "Makefile")) as d:
            namen = echt.objekte(d.read())
        ok(namen and all(os.path.exists(os.path.join(echt.TREIBER, n[:-2] + ".c")) for n in namen),
           "zu jedem Objekt im Makefile gibt es die Quelldatei")
        if shutil.which("patch"):
            import subprocess
            r = subprocess.run(["patch", "-p1", "-R", "--dry-run", "-s", "-F", "0", "-i", echt.PATCH], cwd=echt.TREIBER,
                               capture_output=True, text=True)
            ok(r.returncode == 0, "studio1810.patch steckt genau so im Treiber (lässt sich sauber zurücknehmen)")
    print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
