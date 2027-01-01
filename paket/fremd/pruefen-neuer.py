#!/usr/bin/env python3
"""Prüft paket/fremd/neuer.py gegen nachgebaute Quellen auf diesem Rechner (kein Netz, kein echtes Issue).

  python3 paket/fremd/pruefen-neuer.py

Ein kleiner Server spielt PPA, Ubuntu-Pool, Docker Hub und die GitHub-Schnittstelle. Geprüft wird: Neueres wird erkannt (und
nur Neueres), ein Issue je Quellpaket geöffnet, nachgeführt und wieder geschlossen; was sich nicht erreichen lässt,
gibt nur eine Warnung.
"""
import gzip
import hashlib
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

HIER = os.path.dirname(os.path.abspath(__file__))
FEHLER = []


def ok(bed, text):
    print(("  ok    " if bed else "  FEHLER ") + text)
    if not bed:
        FEHLER.append(text)


class Welt:
    """Was die nachgebauten Quellen gerade anbieten, und was bei GitHub ankommt."""
    ppa = {"flatpak": ["1.18.6-1~flatpak1~24.04.1"], "libflatpak0": ["1.18.6-1~flatpak1~24.04.1"],
           "bubblewrap": ["0.12.0-1~flatpak1~24.04.1"]}
    pool = ["apfs-dkms_0.3.2-1_all.deb", "apfs-dkms_0.3.21-1ubuntu1_all.deb", "apfs-dkms_0.4.0-1_amd64.deb",
            "anderes_9.9_all.deb"]
    release = "v0.4.4"
    abbild = b'{"schemaVersion": 2, "layers": ["eins"]}'      # das Manifest, auf das "latest" gerade zeigt
    hub_da = True
    ppa_da = True
    issues = []           # {number, title, body, state, labels}
    anfragen = []


class Dienst(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _aus(self, code, daten, art="application/json"):
        roh = daten if isinstance(daten, bytes) else json.dumps(daten).encode()
        self.send_response(code)
        self.send_header("Content-Type", art)
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def do_GET(self):
        p = self.path
        if p == "/ppa/dists/noble/main/binary-amd64/Packages.gz":
            if not Welt.ppa_da:
                return self._aus(503, b"weg", "text/plain")
            text = "".join("Package: %s\nVersion: %s\nFilename: pool/x.deb\n\n" % (n, v)
                           for n, vs in Welt.ppa.items() for v in vs)
            return self._aus(200, gzip.compress(text.encode()), "application/gzip")
        if p == "/ubuntu/pool/universe/l/linux-apfs-rw/":
            seite = "<html>" + "".join('<a href="%s">%s</a>\n' % (n.replace("+", "%2B").replace("~", "%7E"), n)
                                         for n in Welt.pool) + '<a href="../">hoch</a></html>'
            return self._aus(200, seite.encode(), "text/html")
        if p == "/hub/token?service=x&scope=repository:mint/bau:pull":
            return self._aus(200, {"token": "marke"}) if Welt.hub_da else self._aus(503, b"weg", "text/plain")
        if p == "/hub/v2/mint/bau/manifests/latest":
            if self.headers.get("Authorization") != "Bearer marke":
                return self._aus(401, {"errors": []})
            return self._aus(200, Welt.abbild, "application/vnd.docker.distribution.manifest.v2+json")
        if p == "/api/repos/chpusch/tuxsitter/releases/latest":
            return self._aus(200, {"tag_name": Welt.release})
        if p.startswith("/api/repos/ich/boskoop/issues?"):
            return self._aus(200, [i for i in Welt.issues if i["state"] == "open"])
        self._aus(404, {"message": "Not Found"})

    def _daten(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")

    def do_POST(self):
        d = self._daten()
        Welt.anfragen.append(("POST", self.path, self.headers.get("Authorization")))
        if self.path == "/api/repos/ich/boskoop/labels":
            return self._aus(422, {"message": "already_exists"})
        if self.path == "/api/repos/ich/boskoop/issues":
            i = {"number": len(Welt.issues) + 1, "title": d["title"], "body": d["body"], "state": "open",
                 "labels": d.get("labels")}
            Welt.issues.append(i)
            return self._aus(201, i)
        if self.path.endswith("/comments"):
            nr = int(self.path.split("/")[-2])
            Welt.issues[nr - 1].setdefault("kommentare", []).append(d["body"])
            return self._aus(201, {})
        self._aus(404, {})

    def do_PATCH(self):
        d = self._daten()
        Welt.anfragen.append(("PATCH", self.path, self.headers.get("Authorization")))
        nr = int(self.path.split("/")[-1])
        Welt.issues[nr - 1].update(d)
        self._aus(200, Welt.issues[nr - 1])


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Dienst)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    basis = "http://127.0.0.1:%d" % server.server_address[1]
    with tempfile.TemporaryDirectory() as t:
        liste = os.path.join(t, "liste")
        with open(liste, "w") as d:
            d.write("# Kommentar\n"
                    "apfs-dkms 0.3.21-1ubuntu1 %(s)s pool/universe/l/linux-apfs-rw/apfs-dkms_0.3.21-1ubuntu1_all.deb\n"
                    "bubblewrap 0.12.0-1~flatpak1~24.04.1 %(s)s pool/main/b/bubblewrap/bubblewrap_0.12.0-1~flatpak1~24.04.1_amd64.deb %(b)s/ppa\n"
                    "libflatpak0 1.18.6-1~flatpak1~24.04.1 %(s)s pool/main/f/flatpak/libflatpak0_1.18.6-1~flatpak1~24.04.1_amd64.deb %(b)s/ppa\n"
                    "flatpak 1.18.6-1~flatpak1~24.04.1 %(s)s pool/main/f/flatpak/flatpak_1.18.6-1~flatpak1~24.04.1_amd64.deb %(b)s/ppa\n"
                    "#upstream tuxsitter github chpusch/tuxsitter\n"
                    "tuxsitter 0.4.4+boskoop1 %(s)s tuxsitter_0.4.4+boskoop1_all.deb\n" % {"s": "0" * 64, "b": basis})
        studio = os.path.join(t, "studio.py")
        zustand = os.path.join(t, "studio-zustand")

        def studio_sagt(code, zeile):
            with open(zustand, "w") as d:
                d.write("%d\n%s\n" % (code, zeile))

        with open(studio, "w") as d:
            d.write("import sys\nc, z = open(%r).read().splitlines()\nprint(z)\nsys.exit(int(c))\n" % zustand)
        studio_sagt(0, "aktuell 7.0.0-56.56~24.04.1")
        bild = os.path.join(t, "bild")

        def bild_fest(manifest):
            with open(bild, "w") as d:
                d.write("# Kommentar\nmint/bau@sha256:%s\n" % hashlib.sha256(manifest).hexdigest())

        bild_fest(Welt.abbild)

        def lauf(*args):
            env = dict(os.environ, FREMD_LISTE=liste, FREMD_ARCHIV=basis + "/ubuntu", FREMD_STUDIO=studio,
                       FREMD_BILD=bild, FREMD_REGISTRY=basis + "/hub", FREMD_ANMELDUNG=basis + "/hub/token?service=x",
                       GITHUB_API_URL=basis + "/api", GITHUB_REPOSITORY="ich/boskoop", GH_TOKEN="geheim",
                       LAUF="https://beispiel/lauf/1", no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
            env.pop("GITHUB_ACTIONS", None)
            return subprocess.run([sys.executable, os.path.join(HIER, "neuer.py")] + list(args), capture_output=True,
                                  text=True, env=env, timeout=120)

        def offene():
            return sorted(i["title"] for i in Welt.issues if i["state"] == "open")

        print("Nachsehen:")
        r = lauf()
        zeilen = dict(z.split(None, 1) for z in r.stdout.splitlines())
        ok(r.returncode == 0 and set(zeilen.values()) == {"aktuell"} and len(zeilen) == 6,
           "alles auf dem neuesten Stand: sechs Gruppen, alle aktuell (ältere und andere Architektur zählen nicht)")
        ok(not Welt.anfragen, "ohne --melden geht nichts an GitHub")
        r = lauf("--melden")
        ok(r.returncode == 0 and not Welt.issues, "nichts Neueres: kein Issue")

        # eigener Build aus einem Ubuntu-Paket: nur Fassungen seiner Reihe zählen
        with open(liste) as d:
            vorher = d.read()
        with open(liste, "a") as d:
            d.write("#upstream eigenes pool pool/universe/l/linux-apfs-rw vorlage 3.52.0-1build1 3.52.\n"
                    "eigenes 3.52.0+boskoop1 %s eigenes_3.52.0+boskoop1_amd64.deb\n" % ("0" * 64))
        Welt.pool += ["vorlage_3.52.0-1build1_amd64.deb", "vorlage_3.62.2-1_amd64.deb"]
        gleich = [z for z in lauf().stdout.splitlines() if z.startswith("eigenes")]
        Welt.pool.append("vorlage_3.52.4-0ubuntu1_amd64.deb")
        neuer = [z for z in lauf().stdout.splitlines() if z.startswith("eigenes")]
        ok(gleich and "aktuell" in gleich[0] and neuer and "3.52.4-0ubuntu1" in neuer[0],
           "eigener Build aus einem Ubuntu-Paket: 3.62 zählt nicht, 3.52.4 schon")
        with open(liste, "w") as d:
            d.write(vorher)

        # fertiges Paket aus einem GitHub-Release (eigene Quelle und #upstream): 0.4.4-1 gehört zu v0.4.4
        with open(liste, "a") as d:
            d.write("#upstream fertig github chpusch/tuxsitter\n"
                    "fertig 0.4.4-1 %s fertig_0.4.4-1_all.deb %s/nirgends\n" % ("0" * 64, basis))
        gleich = [z for z in lauf().stdout.splitlines() if z.startswith("fertig")]
        Welt.release = "v0.4.10"
        neuer = [z for z in lauf().stdout.splitlines() if z.startswith("fertig")]
        Welt.release = "v0.4.4"
        ok(gleich and "aktuell" in gleich[0] and neuer and "0.4.10" in neuer[0],
           "fertiges Paket aus einem Release: dieselbe Fassung ist aktuell, eine neuere fällt auf")
        with open(liste, "w") as d:
            d.write(vorher)

        print("Neueres erscheint:")
        Welt.ppa["flatpak"].append("1.18.7-1~flatpak1~24.04.1")
        Welt.ppa["libflatpak0"].append("1.18.7-1~flatpak1~24.04.1")
        Welt.pool.append("apfs-dkms_0.3.22-1_all.deb")
        Welt.release = "v0.4.5"
        studio_sagt(3, "neu 7.0.0-60.60~24.04.1 pcm.c midi2.c")
        r = lauf("--melden")
        ok(offene() == ["Neuere Fassung: flatpak 1.18.7-1~flatpak1~24.04.1",
                        "Neuere Fassung: linux-apfs-rw 0.3.22-1",
                        "Neuere Fassung: studio1810 (Ubuntu-Kernel 7.0.0-60.60~24.04.1)",
                        "Neuere Fassung: tuxsitter 0.4.5"],
           "je Quellpaket ein Issue (flatpak und libflatpak0 zusammen, bubblewrap keins): %d offen" % len(offene()))
        flatpak = [i for i in Welt.issues if "flatpak" in i["title"]][0]
        ok("`libflatpak0`" in flatpak["body"] and "`flatpak`" in flatpak["body"] and "1.18.6" in flatpak["body"]
           and flatpak["labels"] == ["fremdpaket"] and flatpak["body"].rstrip().endswith("Paketquelle_"),
           "Issue nennt beide Pakete, alte und neue Fassung, Label und Fusszeile")
        studio_issue = [i for i in Welt.issues if "studio1810" in i["title"]][0]
        ok("`pcm.c`" in studio_issue["body"] and "auffrischen.py" in studio_issue["body"],
           "Studio-1810-Issue nennt die Dateien und den Weg zum Nachziehen")
        ok(all(a[2] == "Bearer geheim" for a in Welt.anfragen), "Anfragen an GitHub tragen den Schlüssel des Laufs")
        n = len(Welt.issues)
        r = lauf("--melden")
        ok(len(Welt.issues) == n and "ist schon offen" in r.stdout, "zweiter Lauf: kein doppeltes Issue")
        Welt.ppa["flatpak"].append("1.18.8-1~flatpak1~24.04.1")
        r = lauf("--melden")
        ok(len(Welt.issues) == n and "Neuere Fassung: flatpak 1.18.8-1~flatpak1~24.04.1" in offene(),
           "noch Neueres: dasselbe Issue wird nachgeführt")

        print("Quelle nicht erreichbar:")
        Welt.ppa_da = False
        r = lauf("--melden")
        ok(r.returncode == 0 and "Warnung" in r.stderr and "flatpak        nicht geprüft" in r.stdout
           and len(offene()) == 4, "PPA weg: Warnung, kein roter Lauf, Issues bleiben, wie sie sind")
        studio_sagt(1, "")
        r = lauf("--melden")
        ok(r.returncode == 0 and "studio1810     nicht geprüft" in r.stdout and len(offene()) == 4,
           "Studio-Prüfung scheitert: Warnung, Issue bleibt")
        Welt.ppa_da = True

        print("Mint-Abbild für den Bau:")
        altes = Welt.abbild
        Welt.abbild = b'{"schemaVersion": 2, "layers": ["zwei"]}'
        neu = hashlib.sha256(Welt.abbild).hexdigest()
        r = lauf("--melden")
        abbild_issue = [i for i in Welt.issues if "bauabbild" in i["title"]]
        ok(len(abbild_issue) == 1 and abbild_issue[0]["title"] == "Neuere Fassung: bauabbild (%s)" % neu[:12]
           and "mint/bau@sha256:%s" % neu in abbild_issue[0]["body"]
           and hashlib.sha256(altes).hexdigest() in abbild_issue[0]["body"],
           "latest zeigt auf ein anderes Abbild: Issue nennt die alte Prüfsumme und die fertige neue Zeile")
        Welt.hub_da = False
        r = lauf("--melden")
        ok(r.returncode == 0 and "bauabbild      nicht geprüft" in r.stdout and abbild_issue[0]["state"] == "open",
           "Docker Hub weg: Warnung, kein roter Lauf, Issue bleibt")
        Welt.hub_da = True
        with open(bild, "w") as d:
            d.write("mint/bau\n")
        r = lauf("--melden")
        ok(r.returncode == 0 and "bauabbild      nicht geprüft" in r.stdout and "Warnung" in r.stderr,
           "Datei ohne Prüfsumme: Warnung statt eines falschen Befunds")
        bild_fest(Welt.abbild)
        r = lauf("--melden")
        ok(abbild_issue[0]["state"] == "closed" and len(offene()) == 4,
           "neue Prüfsumme eingetragen: das Issue schliesst sich, die anderen bleiben")

        print("Nachgezogen:")
        with open(liste) as d:
            text = d.read()
        with open(liste, "w") as d:
            d.write(text.replace("1.18.6-1~flatpak1", "1.18.8-1~flatpak1").replace("0.3.21-1ubuntu1", "0.3.22-1")
                    .replace("0.4.4+boskoop1", "0.4.5+boskoop1"))
        studio_sagt(0, "aktuell 7.0.0-60.60~24.04.1")
        r = lauf("--melden")
        ok(not offene() and all("Nachgezogen" in i["kommentare"][0] for i in Welt.issues),
           "Liste und Treiber nachgezogen: alle Issues mit Kommentar geschlossen")
        studio_sagt(4, "kernel 7.2 7.2.0-5.5")
        r = lauf("--melden")
        ok(offene() == ["Neuere Fassung: studio1810 (Linux 7.2)"], "Mint bekommt einen neueren Kernel: eigenes Issue")
        r = lauf()
        ok("0.4.5+boskoop1" not in r.stdout and "tuxsitter      aktuell" in r.stdout,
           "eigener Build 0.4.5+boskoop1 gilt gegenüber dem offiziellen 0.4.5 als aktuell")
    server.shutdown()
    print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
