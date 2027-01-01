#!/usr/bin/env python3
"""Schaut nach, ob es von dem, was boskoop in fester Fassung ausliefert, etwas Neueres gibt.

boskoop liefert ein paar Pakete in genau einer Fassung aus (paket/fremd/liste, Prüfsumme fest) und einen eigenen
Treiber fürs Studio 1810 (programme/studio1810). Die angepassten Pakete baut es in einem Mint-Abbild, das ebenfalls
auf eine Fassung festgelegt ist (paket/angepasst/bild). Nichts davon bekommt Neues von selbst: Jemand muss
nachziehen. Damit das niemand vergisst, sieht der Workflow Paketquelle alle 6 Stunden nach und öffnet ein Issue
(GitHub schickt eine Mail); ist nachgezogen, schliesst es sich von selbst.

  python3 paket/fremd/neuer.py            zeigt, wovon es Neueres gibt (ändert nichts)
  python3 paket/fremd/neuer.py --melden   dazu Issues öffnen und schliessen (Label "fremdpaket"; braucht GH_TOKEN
                                          und GITHUB_REPOSITORY, im Workflow gesetzt)

Wo es nachsieht, je Zeile der Liste:
  - Zeile mit eigener Quelle (5. Spalte, eine PPA): Paketliste dieser Quelle für noble
  - Zeile mit eigener Quelle und "#upstream PAKET github BESITZER/REPO": neuestes Release dort
  - Zeile aus dem Ubuntu-Archiv: der Ordner der Datei im Pool (dort liegen die Fassungen aller Ubuntu-Versionen)
  - eigene Builds (paket/fremd/debs): Zeile "#upstream PAKET github BESITZER/REPO" in der Liste: neuestes Release
  - eigene Builds aus einem Ubuntu-Paket: Zeile "#upstream PAKET pool ORDNER VORLAGE FASSUNG REIHE": neueste Fassung der
    VORLAGE im Pool, die mit REIHE beginnt (nur sie passt zu Mint), verglichen mit der FASSUNG, aus der gebaut wurde
  - Studio 1810: programme/studio1810/auffrischen.py --pruefen
  - Mint-Abbild für den Bau: worauf der Name bei Docker Hub gerade zeigt, verglichen mit paket/angepasst/bild
Lässt sich etwas gerade nicht erreichen, gibt es dafür nur eine Warnung: kein Issue, kein roter Lauf.
"""
import gzip
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

C = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LISTE = os.environ.get("FREMD_LISTE", os.path.join(C, "paket/fremd/liste"))
ARCHIV = os.environ.get("FREMD_ARCHIV", "https://archive.ubuntu.com/ubuntu").rstrip("/")
SERIE = "noble"
STUDIO = os.environ.get("FREMD_STUDIO", os.path.join(C, "programme/studio1810/auffrischen.py"))
BILD = os.environ.get("FREMD_BILD", os.path.join(C, "paket/angepasst/bild"))
REGISTRY = os.environ.get("FREMD_REGISTRY", "https://registry-1.docker.io").rstrip("/")
ANMELDUNG = os.environ.get("FREMD_ANMELDUNG", "https://auth.docker.io/token?service=registry.docker.io")
API = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
LABEL = "fremdpaket"
FUSS = "\n\n---\n_Automatisch vom Workflow Paketquelle_"


def warne(text):
    print("::warning::%s" % text if os.environ.get("GITHUB_ACTIONS") else "Warnung: %s" % text, file=sys.stderr)


def laden(url, kopf=None, hoechstens=64 << 20):
    letzter = None
    for _versuch in range(4):
        try:
            req = urllib.request.Request(url, headers=dict({"User-Agent": "boskoop-neuer"}, **(kopf or {})))
            with urllib.request.urlopen(req, timeout=60) as r:
                daten = r.read(hoechstens + 1)
            if len(daten) > hoechstens:
                raise OSError("zu gross")
            return daten
        except (OSError, ValueError) as e:
            letzter = e
            if isinstance(e, urllib.error.HTTPError) and e.code == 404:
                break
    raise OSError("%s: %s" % (url, letzter))


def neuer_als(a, b):
    return subprocess.run(["dpkg", "--compare-versions", a, "gt", b]).returncode == 0


def hoechste(versionen):
    beste = None
    for v in versionen:
        if beste is None or neuer_als(v, beste):
            beste = v
    return beste


def liste_lesen():
    """-> (Zeilen [{paket, version, pfad, quelle}], {paket: "BESITZER/REPO" oder (Ordner, Vorlage, Fassung, Reihe)})"""
    zeilen, upstream = [], {}
    with open(LISTE, encoding="utf-8") as d:
        for z in d:
            f = z.split()
            if len(f) == 4 and f[0] == "#upstream" and f[2] == "github" and re.fullmatch(r"[\w.-]+/[\w.-]+", f[3]):
                upstream[f[1]] = f[3]
            elif len(f) == 7 and f[0] == "#upstream" and f[2] == "pool" and re.fullmatch(r"pool(/[\w.+-]+)+", f[3]):
                upstream[f[1]] = tuple(f[3:])
            elif len(f) >= 4 and not z.lstrip().startswith("#"):
                zeilen.append({"paket": f[0], "version": f[1], "pfad": f[3], "quelle": f[4] if len(f) > 4 else ""})
    return zeilen, upstream


_paketlisten = {}


def aus_paketliste(quelle, paket):
    """Neueste Fassung von PAKET in der Paketliste einer Quelle (PPA) für noble."""
    if quelle not in _paketlisten:
        roh = laden("%s/dists/%s/main/binary-amd64/Packages.gz" % (quelle.rstrip("/"), SERIE))
        fassungen = {}
        for absatz in gzip.decompress(roh).decode("utf-8", "replace").split("\n\n"):
            p = re.search(r"^Package: (\S+)$", absatz, re.M)
            v = re.search(r"^Version: (\S+)$", absatz, re.M)
            if p and v:
                fassungen.setdefault(p.group(1), []).append(v.group(1))
        _paketlisten[quelle] = fassungen
    return hoechste(_paketlisten[quelle].get(paket, []))


_ordner = {}


def aus_pool(pfad, paket, reihe=""):
    """Neueste Fassung von PAKET im Ordner der Datei im Ubuntu-Pool (gleiche Architektur wie unsere Datei),
    mit reihe nur Fassungen, die so beginnen."""
    ordner = pfad.rsplit("/", 1)[0]
    endung = pfad.rsplit("_", 1)[-1]                    # all.deb / amd64.deb
    if ordner not in _ordner:
        seite = laden("%s/%s/" % (ARCHIV, ordner)).decode("utf-8", "replace")
        _ordner[ordner] = [urllib.parse.unquote(html.unescape(n)) for n in re.findall(r'href="([^"/?]+\.deb)"', seite)]
    fassungen = []
    for name in _ordner[ordner]:
        teile = name.split("_")
        if len(teile) == 3 and teile[0] == paket and teile[2] == endung and teile[1].startswith(reihe):
            fassungen.append(teile[1])
    return hoechste(fassungen)


def aus_github(repo):
    """Neuestes Release (Tag ohne führendes v)."""
    kopf = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        kopf["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    tag = json.loads(laden("%s/repos/%s/releases/latest" % (API, repo), kopf)).get("tag_name") or ""
    tag = tag[1:] if tag[:1] in "vV" else tag
    return tag if re.fullmatch(r"[0-9][0-9A-Za-z.+~:-]*", tag) else None


MANIFESTE = ("application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.index.v1+json, "
             "application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json")


def bild_lesen():
    """-> (Name, festgelegte Prüfsumme "sha256:...") aus paket/angepasst/bild, oder None."""
    try:
        with open(BILD, encoding="utf-8") as d:
            for z in d:
                m = re.fullmatch(r"([a-z0-9][a-z0-9._/-]*)@(sha256:[0-9a-f]{64})", z.strip())
                if m:
                    return m.group(1), m.group(2)
    except OSError:
        pass
    return None


def bild_jetzt(name):
    """Prüfsumme des Abbilds, auf das NAME (latest) bei Docker Hub gerade zeigt: dieselbe, die docker pull nennt."""
    marke = json.loads(laden("%s&scope=repository:%s:pull" % (ANMELDUNG, name), hoechstens=1 << 20)).get("token")
    if not isinstance(marke, str) or not marke:
        raise OSError("keine Anmeldung bei der Registry")
    roh = laden("%s/v2/%s/manifests/latest" % (REGISTRY, name),
                {"Authorization": "Bearer " + marke, "Accept": MANIFESTE}, hoechstens=4 << 20)
    json.loads(roh)                      # eine Fehlerseite ist kein Manifest
    return "sha256:" + hashlib.sha256(roh).hexdigest()


def nachsehen():
    """-> ({Schlüssel: Befund}, [Schlüssel, die sich gerade nicht prüfen liessen]).
    Befund None = nichts Neueres; sonst {"titel": ..., "text": ...}."""
    zeilen, upstream = liste_lesen()
    gruppen = {}
    for z in zeilen:
        if "/" in z["pfad"]:
            schluessel = z["pfad"].rsplit("/", 2)[-2]          # Ordner im Pool = Name des Quellpakets
        else:
            schluessel = z["paket"]
        gruppen.setdefault(schluessel, []).append(z)
    befunde, offen = {}, []
    for schluessel, glieder in sorted(gruppen.items()):
        neue, woher = [], ""
        try:
            for z in glieder:
                if z["quelle"] and isinstance(upstream.get(z["paket"]), str):
                    neu = aus_github(upstream[z["paket"]])          # fertiges Paket aus einem Release bei GitHub
                    woher = "https://github.com/%s/releases" % upstream[z["paket"]]
                    if neu and neu == z["version"].rsplit("-", 1)[0]:
                        neu = z["version"]                          # 0.9.1-1 ist das Paket zu Release 0.9.1
                elif z["quelle"]:
                    neu, woher = aus_paketliste(z["quelle"], z["paket"]), z["quelle"]
                elif "/" in z["pfad"]:
                    neu, woher = aus_pool(z["pfad"], z["paket"]), "%s/%s/" % (ARCHIV, z["pfad"].rsplit("/", 1)[0])
                elif isinstance(upstream.get(z["paket"]), tuple):
                    ordner, vorlage, z["version"], reihe = upstream[z["paket"]]     # verglichen wird die Vorlage
                    z["paket"] = vorlage
                    neu, woher = aus_pool("%s/%s_0_amd64.deb" % (ordner, vorlage), vorlage, reihe), "%s/%s/" % (ARCHIV, ordner)
                elif z["paket"] in upstream:
                    neu = aus_github(upstream[z["paket"]])
                    woher = "https://github.com/%s/releases" % upstream[z["paket"]]
                else:
                    warne("%s: eigener Build ohne Zeile #upstream in der Liste, wird nicht geprüft" % z["paket"])
                    raise LookupError
                if neu is None:
                    warne("%s: bei %s nicht gefunden" % (z["paket"], woher))
                    raise LookupError
                if neuer_als(neu, z["version"]):
                    neue.append((z["paket"], z["version"], neu))
        except LookupError:
            offen.append(schluessel)
            continue
        except OSError as e:
            warne("%s liess sich nicht prüfen: %s" % (schluessel, e))
            offen.append(schluessel)
            continue
        if not neue:
            befunde[schluessel] = None
            continue
        tabelle = "\n".join("| `%s` | %s | **%s** |" % n for n in neue)
        befunde[schluessel] = {
            "titel": "%s %s" % (schluessel, hoechste(n[2] for n in neue)),
            "zeile": ", ".join("%s %s (boskoop: %s)" % (n[0], n[2], n[1]) for n in neue),
            "text": ("Von `%s` gibt es etwas Neueres, als boskoop ausliefert:\n\n| Paket | boskoop | neu |\n|---|---|---|\n"
                     "%s\n\nQuelle: %s\n\n**Was das für Nutzer heisst:** Sie bleiben auf der Fassung aus der "
                     "boskoop-Paketquelle, bis `paket/fremd/liste` nachgezogen ist (die Paketquelle hat Vorrang). "
                     "Bringt die neue Fassung **Sicherheitskorrekturen**, bald nachziehen.\n\n**Nachziehen:** in "
                     "`paket/fremd/liste` bei diesen Zeilen Version, Prüfsumme (`sha256sum` der geladenen Datei) und "
                     "Pfad ersetzen, bei eigenen Builds neu bauen (Hinweise stehen in der Liste), PR. Nach dem Merge "
                     "schliesst sich dieses Issue beim nächsten Lauf von selbst." % (schluessel, tabelle, woher)),
        }
    # Studio 1810: eigener Treiber gegen Ubuntus Kernel
    try:
        r = subprocess.run([sys.executable, STUDIO, "--pruefen"], capture_output=True, text=True, timeout=600)
        zeile = (r.stdout.strip().splitlines() or [""])[-1]
        f = zeile.split()
        if r.returncode == 0:
            befunde["studio1810"] = None
        elif r.returncode == 3 and len(f) >= 2:
            befunde["studio1810"] = {
                "titel": "studio1810 (Ubuntu-Kernel %s)" % f[1],
                "zeile": "Ubuntu-Kernel %s ändert sound/usb" % f[1],
                "text": ("Ubuntu hat im Kernel %s den USB-Ton-Treiber (`sound/usb`) geändert, auf dem boskoops Treiber "
                         "fürs PreSonus Studio 1810 aufbaut. Betroffene Dateien: %s.\n\n**Was das für Nutzer heisst:** "
                         "Auf Macs, an denen ein Studio 1810 eingerichtet ist, läuft für allen USB-Ton boskoops Fassung "
                         "des Treibers. Ihr fehlen diese Änderungen, bis sie nachgezogen ist. Sind es "
                         "**Sicherheitskorrekturen**, bald nachziehen.\n\n**Nachziehen:** "
                         "`python3 programme/studio1810/auffrischen.py`, gegen die Kernel-Header bauen "
                         "(`programme/studio1810/LIESMICH.md`), `sh programme/studio1810/pruefen.sh`, PR. Nach dem Merge "
                         "schliesst sich dieses Issue von selbst."
                         % (f[1], ", ".join("`%s`" % n for n in f[2:]) or "?")),
            }
        elif r.returncode == 4 and len(f) >= 2:
            befunde["studio1810"] = {
                "titel": "studio1810 (Linux %s)" % f[1],
                "zeile": "Mint bekommt Linux %s, den Treiber gibt es nur für 7.0" % f[1],
                "text": ("Ubuntu 24.04 (und damit Mint 22.3) bekommt den Kernel %s. boskoops Treiber fürs PreSonus "
                         "Studio 1810 gibt es nur für Linux 7.0.\n\n**Was das für Nutzer heisst:** Mit dem neuen "
                         "Kernel läuft wieder der normale Treiber; das Studio 1810 kracht dann und hängt sich bei "
                         "44,1/48 kHz auf, bis es eine Fassung für den neuen Kernel gibt.\n\n**Beheben:** "
                         "`sound/usb` des neuen Kernels als `programme/studio1810/treiber-%s/` anlegen (wie "
                         "`treiber-7.0`, mit `studio1810.patch`), `boskoop-studio1810`, die Dienst-Bedingung und "
                         "`auffrischen.py` auf die neue Serie erweitern." % (f[1], f[1])),
            }
        else:
            warne("Studio 1810 liess sich nicht prüfen: %s" % (r.stderr.strip() or zeile)[-300:])
            offen.append("studio1810")
    except (OSError, subprocess.SubprocessError) as e:
        warne("Studio 1810 liess sich nicht prüfen: %s" % e)
        offen.append("studio1810")
    # Mint-Abbild, in dem die angepassten Pakete gebaut werden
    fest = bild_lesen()
    if fest is None:
        warne("paket/angepasst/bild nennt kein Abbild mit Prüfsumme, wird nicht geprüft")
        offen.append("bauabbild")
    else:
        try:
            jetzt = bild_jetzt(fest[0])
            if jetzt == fest[1]:
                befunde["bauabbild"] = None
            else:
                befunde["bauabbild"] = {
                    "titel": "bauabbild (%s)" % jetzt[7:19],
                    "zeile": "%s zeigt jetzt auf %s" % (fest[0], jetzt[:19]),
                    "text": ("Das Mint-System, in dem boskoop seine angepassten Pakete baut (`%s` bei Docker Hub), gibt "
                             "es in einer neueren Fassung. boskoop baut mit einer festgelegten Fassung "
                             "(`paket/angepasst/bild`).\n\n| | Prüfsumme |\n|---|---|\n| boskoop baut mit | `%s` |\n"
                             "| neu | `%s` |\n\n**Was das für Nutzer heisst:** nichts Dringendes. Die Pakete im "
                             "Abbild frischt der Bau ohnehin auf (`apt-get update`); das Abbild ist nur der Unterbau."
                             "\n\n**Nachziehen:** in `paket/angepasst/bild` die Zeile durch `%s@%s` ersetzen, PR. Der "
                             "PR baut alle angepassten Pakete zur Probe mit dem neuen Abbild; sind die Läufe grün, "
                             "mergen. Danach schliesst sich dieses Issue von selbst."
                             % (fest[0], fest[1], jetzt, fest[0], jetzt)),
                }
        except (OSError, ValueError) as e:
            warne("Mint-Abbild liess sich nicht prüfen: %s" % e)
            offen.append("bauabbild")
    return befunde, offen


def gh(methode, pfad, daten=None):
    req = urllib.request.Request(
        "%s/repos/%s%s" % (API, os.environ["GITHUB_REPOSITORY"], pfad), method=methode,
        data=json.dumps(daten).encode() if daten is not None else None,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "boskoop-neuer",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("utf-8", "replace")
    return json.loads(text) if text.strip() else None


def melden(befunde):
    try:
        gh("POST", "/labels", {"name": LABEL, "color": "D93F0B",
                               "description": "Festes Paket oder eigener Treiber: es gibt Neueres"})
    except urllib.error.HTTPError as e:
        if e.code != 422:                 # 422 = gibt es schon
            raise
    offene = {}
    for issue in gh("GET", "/issues?state=open&labels=%s&per_page=100" % LABEL) or []:
        m = re.match(r"Neuere Fassung: (\S+)", issue.get("title", ""))
        if m and "pull_request" not in issue:
            offene.setdefault(m.group(1), issue)
    lauf = os.environ.get("LAUF", "")
    for schluessel, befund in sorted(befunde.items()):
        da = offene.get(schluessel)
        if befund is None:
            if da:
                gh("POST", "/issues/%d/comments" % da["number"],
                   {"body": "Nachgezogen: boskoop liefert jetzt die neueste Fassung aus.%s%s"
                            % (" (%s)" % lauf if lauf else "", FUSS)})
                gh("PATCH", "/issues/%d" % da["number"], {"state": "closed"})
                print("%s: Issue #%d geschlossen" % (schluessel, da["number"]))
            continue
        titel = "Neuere Fassung: " + befund["titel"]
        if da:
            if da.get("title") != titel:          # inzwischen gibt es noch Neueres: Titel und Text nachführen
                gh("PATCH", "/issues/%d" % da["number"], {"title": titel, "body": befund["text"] + FUSS})
                print("%s: Issue #%d nachgeführt" % (schluessel, da["number"]))
            else:
                print("%s: Issue #%d ist schon offen" % (schluessel, da["number"]))
            continue
        neu = gh("POST", "/issues", {"title": titel, "body": befund["text"] + FUSS, "labels": [LABEL]})
        print("%s: Issue #%s geöffnet" % (schluessel, (neu or {}).get("number", "?")))


def main(a):
    if a and a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    befunde, offen = nachsehen()
    for schluessel, befund in sorted(befunde.items()):
        print("%-14s %s" % (schluessel, "aktuell" if befund is None else "NEUER: " + befund["zeile"]))
    for schluessel in offen:
        print("%-14s nicht geprüft" % schluessel)
    if "--melden" in a:
        if not os.environ.get("GH_TOKEN") or not os.environ.get("GITHUB_REPOSITORY"):
            print("FEHLER: --melden braucht GH_TOKEN und GITHUB_REPOSITORY", file=sys.stderr)
            return 2
        melden(befunde)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
