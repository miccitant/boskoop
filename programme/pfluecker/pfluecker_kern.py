"""pfluecker_kern: das Hirn des Pflückers (ohne Fenster, zum Testen auch ohne Bildschirm).

Aus einem GitHub-Link wird ein Plan: Was ist das für ein Projekt, und wie kommt es am besten auf diesen Mac?
Reihenfolge der Wege (der erste, den es gibt, wird vorgeschlagen, die anderen stehen unter "Andere Wege"):
  1. Flathub   dasselbe Projekt im Flathub-Katalog (erkannt an der Quelltext-Adresse im Katalog)
  2. apt       dasselbe Projekt in den Mint-/Ubuntu-Paketquellen (erkannt am Feld Homepage)
  3. .deb      aus den GitHub-Releases (für 64-Bit-Intel, Ubuntu 24.04 bevorzugt)
  4. AppImage  aus den GitHub-Releases
  5. Flatpak   .flatpakref oder .flatpak aus den GitHub-Releases
  6. Archiv    .tar.gz/.zip für Linux mit einem fertigen Programm darin
Gibt es nichts davon, sagt der Pflücker ehrlich, warum nicht (nur Quelltext, nur für Mac/Windows, ...).
Aus dem Quelltext bauen tut er nicht: auf alten Macs dauert das ewig und geht oft schief.

Alles, was installiert wird, steht in ~/.local/share/boskoop/pfluecker/programme.json (für Updates und Löschen).
"""
import fcntl
import gzip
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HOME = os.path.expanduser("~")
DATEN = os.path.join(HOME, ".local/share/boskoop/pfluecker")
CACHE = os.path.join(HOME, ".cache/boskoop/pfluecker")
REGISTER = os.path.join(DATEN, "programme.json")
API = os.environ.get("PFLUECKER_API", "https://api.github.com")
AGENT = "boskoop-pfluecker (+https://github.com/miccitant/boskoop)"

FLATHUB_KATALOGE = ([os.environ["PFLUECKER_FLATHUB"]] if os.environ.get("PFLUECKER_FLATHUB") else []) + ["/var/lib/flatpak/appstream/flathub/x86_64/active/appstream.xml.gz",
                    "/var/lib/flatpak/appstream/flathub/x86_64/active/appstream.xml",
                    os.path.join(HOME, ".local/share/flatpak/appstream/flathub/x86_64/active/appstream.xml.gz")]


class Fehler(Exception):
    """Fehler mit einem Satz, den ein Mensch versteht (art: netz, gibts_nicht, grenze, ...)."""

    def __init__(self, art, text=""):
        super().__init__(text or art)
        self.art = art


# ---------------------------------------------------------------- Link verstehen
def link_lesen(text):
    """Text (Link, git-Adresse, 'besitzer/projekt') -> (besitzer, projekt, datei_url oder None) oder None."""
    t = (text or "").strip().strip("<>\"' ")
    if not t:
        return None
    m = re.match(r"^git@github\.com:([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", t)
    if m:
        return m.group(1), m.group(2), None
    if re.match(r"^[\w.-]+/[\w.-]+$", t) and "." not in t.split("/")[0][:1]:
        b, p = t.split("/")
        return b, re.sub(r"\.git$", "", p), None
    if not re.match(r"^[a-z]+://", t):
        t = "https://" + t
    u = urllib.parse.urlparse(t)
    host = (u.hostname or "").lower()
    teile = [x for x in u.path.split("/") if x]
    if host in ("github.com", "www.github.com"):
        if len(teile) < 2 or teile[0] in ("topics", "search", "settings", "orgs", "marketplace", "explore",
                                          "sponsors", "features", "about", "login", "notifications"):
            return None
        b, p = teile[0], re.sub(r"\.git$", "", teile[1])
        datei = t if len(teile) >= 6 and teile[2] == "releases" and teile[3] == "download" else None
        return b, p, datei
    if host == "objects.githubusercontent.com" or host == "codeload.github.com":
        return None
    m = re.match(r"^([\w-]+)\.github\.io$", host)
    if m:
        return m.group(1), (teile[0] if teile else m.group(1)), None
    return None


# ---------------------------------------------------------------- Netz
def _cache_pfad(url):
    return os.path.join(CACHE, re.sub(r"[^\w.-]", "_", url)[-180:] + ".json")


def holen_json(url, frisch=600):
    """JSON von der GitHub-API, 10 Minuten zwischengespeichert. Fehler: Fehler('netz'|'gibts_nicht'|'grenze')."""
    p = _cache_pfad(url)
    try:
        if time.time() - os.path.getmtime(p) < frisch:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    except (OSError, ValueError):
        pass
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            daten = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise Fehler("gibts_nicht") from e
        if e.code in (403, 429):
            raise Fehler("grenze") from e
        raise Fehler("netz", str(e)) from e
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise Fehler("netz", str(e)) from e
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(daten, f)
    except OSError:
        pass
    return daten


def herunterladen(url, ziel, fortschritt=None, abbruch=None):
    """Datei laden; fortschritt(anteil 0..1 oder None, geladen, gesamt). Schreibt erst nach ziel.teil."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    teil = ziel + ".teil"
    with urllib.request.urlopen(req, timeout=30) as r, open(teil, "wb") as f:
        gesamt = int(r.headers.get("Content-Length") or 0)
        geladen = 0
        while True:
            if abbruch and abbruch():
                raise Fehler("abgebrochen")
            block = r.read(256 * 1024)
            if not block:
                break
            f.write(block)
            geladen += len(block)
            if fortschritt:
                fortschritt(geladen / gesamt if gesamt else None, geladen, gesamt)
    os.replace(teil, ziel)
    return ziel


# ---------------------------------------------------------------- Projekt ansehen
def projekt(besitzer, name):
    """Was GitHub über das Projekt weiß, plus die passenden Releases."""
    r = holen_json("%s/repos/%s/%s" % (API, besitzer, name))
    try:
        rel = holen_json("%s/repos/%s/%s/releases?per_page=8" % (API, r["owner"]["login"], r["name"]))
    except Fehler as e:
        if e.art != "gibts_nicht":
            raise
        rel = []
    return {
        "besitzer": r["owner"]["login"], "name": r["name"], "voll": r["full_name"],
        "beschreibung": r.get("description") or "", "homepage": r.get("homepage") or "",
        "sterne": r.get("stargazers_count", 0), "lizenz": ((r.get("license") or {}).get("spdx_id") or ""),
        "themen": r.get("topics") or [], "sprache": r.get("language") or "", "archiviert": r.get("archived", False),
        "avatar": r["owner"].get("avatar_url", ""), "zweig": r.get("default_branch", "main"),
        "url": r.get("html_url", "https://github.com/%s/%s" % (besitzer, name)),
        "releases": [x for x in rel if not x.get("draft")],
    }


def readme_bilder(p, hoechstens=3):
    """Bildschirmfotos aus der README (keine Abzeichen, keine Logos), als volle Adressen."""
    try:
        d = holen_json("%s/repos/%s/readme" % (API, p["voll"]), frisch=3600)
        import base64
        text = base64.b64decode(d.get("content", "")).decode("utf-8", "replace")
    except (Fehler, ValueError):
        return []
    roh = re.findall(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)", text) + re.findall(r"<img[^>]+src=[\"']([^\"']+)", text, re.I)
    gut = []
    for u in roh:
        kl = u.lower()
        if any(w in kl for w in ("shields.io", "badge", "badgen", "travis", "codecov", "github/workflow",
                                 "/actions/", "logo", "icon", "sponsor", "donate", "ko-fi", "buymeacoffee",
                                 "star-history", "contrib.rocks", ".svg")):
            continue
        if not re.search(r"\.(png|jpe?g|webp|gif)(\?|$)", kl) and "user-attachments" not in kl:
            continue
        if not re.match(r"^https?://", u):
            u = "https://raw.githubusercontent.com/%s/%s/%s" % (p["voll"], p["zweig"], u.lstrip("./"))
        u = re.sub(r"^https://github\.com/([^/]+/[^/]+)/blob/", r"https://raw.githubusercontent.com/\1/", u)
        if u not in gut:
            gut.append(u)
        if len(gut) >= hoechstens:
            break
    return gut


# ---------------------------------------------------------------- Release-Dateien bewerten
FREMD_ARCH = re.compile(r"(arm64|aarch64|armhf|armv\d|armel|\barm\b|i[3-6]86|\bx86\b(?![_-]?64)|\b386\b|ppc64|"
                        r"s390x|riscv|mips|loong|universal2?)", re.I)
UNSER_ARCH = re.compile(r"(x86[_-]?64|amd64|\bx64\b|intel64|linux64)", re.I)
FREMD_OS = re.compile(r"(\bmac\b|macos|darwin|\bosx\b|apple|\bwin(dows|32|64)?\b|\.exe$|\.msi$|\.dmg$|\.pkg$|"
                      r"android|\.apk$|\bios\b|\.ipa$|freebsd|openbsd|netbsd|solaris|\.rpm$|\.snap$|fedora|"
                      r"centos|rhel|opensuse|\barch\b|\.pkg\.tar)", re.I)
NEBENSACHE = re.compile(r"(\.sha\d*(sum)?$|\.md5$|\.sig$|\.asc$|\.sum$|\.txt$|\.json$|\.ya?ml$|\.blockmap$|"
                        r"\.zsync$|\.pem$|\.sbom|\.intoto|checksums?|sha256sums|\.debug$|-dbg|debug|symbols|"
                        r"source|src\b|\.d\.ts)", re.I)
LINUX = re.compile(r"(linux|ubuntu|debian|\bdeb\b|gnu)", re.I)


def datei_art(name):
    n = name.lower()
    if n.endswith(".deb"):
        return "deb"
    if n.endswith(".appimage"):
        return "appimage"
    if n.endswith(".flatpakref"):
        return "flatpakref"
    if n.endswith(".flatpak"):
        return "flatpak-datei"
    if re.search(r"\.(tar\.gz|tgz|tar\.xz|txz|tar\.bz2|tbz2?|tar\.zst|zip)$", n):
        return "archiv"
    return None


def datei_wert(name):
    """Wie gut passt eine Release-Datei auf einen Intel-Mac mit Mint 22 (Ubuntu 24.04)? None = gar nicht."""
    art = datei_art(name)
    if not art or NEBENSACHE.search(name) or FREMD_OS.search(name) or FREMD_ARCH.search(name):
        return None
    w = {"deb": 50, "appimage": 40, "flatpakref": 35, "flatpak-datei": 30, "archiv": 10}[art]
    if UNSER_ARCH.search(name):
        w += 5
    if art == "archiv":
        if not LINUX.search(name):
            return None          # Archiv ohne "linux" im Namen ist meist Quelltext oder für andere Systeme
    n = name.lower()
    if "musl" in n:
        w -= 4      # laeuft, aber die normale (glibc) Fassung passt besser
    if "sciter" in n:
        w -= 3      # RustDesk: alte Oberflaeche
    if re.search(r"(24\.04|noble)", n):
        w += 4
    elif re.search(r"(22\.04|jammy)", n):
        w += 2
    elif re.search(r"(20\.04|focal|18\.04|bionic|debian\d|bookworm|bullseye|trixie)", n):
        w -= 1
    if re.search(r"(headless|server|cli\b|-lite|minimal)", n):
        w -= 3
    return w


def beste_dateien(release):
    """[(wert, art, asset)] einer Release, beste zuerst; je Art nur die beste Datei."""
    liste = []
    for a in release.get("assets", []):
        w = datei_wert(a.get("name", ""))
        if w is not None:
            liste.append((w, datei_art(a["name"]), a))
    liste.sort(key=lambda x: -x[0])
    gesehen, aus = set(), []
    for w, art, a in liste:
        if art not in gesehen:
            gesehen.add(art)
            aus.append((w, art, a))
    return aus


def nur_fremd(release):
    """True, wenn es Dateien gibt, aber nur für Mac, Windows, Android oder andere Prozessoren."""
    namen = [a.get("name", "") for a in release.get("assets", [])]
    echte = [n for n in namen if not NEBENSACHE.search(n)]
    return bool(echte) and not any(datei_wert(n) is not None for n in echte)


# ---------------------------------------------------------------- Flathub und apt
def _norm(url):
    u = (url or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    u = re.sub(r"(\.git)?/*$", "", u)
    m = re.match(r"^github\.com/([^/]+)/([^/#?]+)", u)
    return "github.com/%s/%s" % (m.group(1), m.group(2)) if m else u


def flathub_index():
    """{github.com/besitzer/projekt: (app_id, name, zusammenfassung)} aus dem Flathub-Katalog auf der Platte."""
    quelle = next((k for k in FLATHUB_KATALOGE if os.path.exists(k)), None)
    if not quelle:
        return {}
    merk = os.path.join(CACHE, "flathub-index-2.json")
    try:
        if os.path.getmtime(merk) > os.path.getmtime(quelle):
            with open(merk, encoding="utf-8") as f:
                return json.load(f)
    except (OSError, ValueError):
        pass
    import xml.etree.ElementTree as ET
    idx = {}
    seiten = {}
    oeffner = gzip.open if quelle.endswith(".gz") else open
    try:
        with oeffner(quelle, "rb") as f:
            for _ev, el in ET.iterparse(f):
                if el.tag != "component":
                    continue
                kid = (el.findtext("id") or "").strip()
                name = next((n.text for n in el.findall("name") if not n.attrib), None) or kid
                summ = next((n.text for n in el.findall("summary") if not n.attrib), None) or ""
                for u in el.findall("url"):
                    n = _norm(u.text)
                    if n.startswith("github.com/") and n.count("/") == 2:
                        idx.setdefault(n, [kid, name, summ])
                    elif u.get("type") == "homepage" and n and not n.startswith("github.com"):
                        # eigene Webseite (obsidian.md): nur wenn sie genau ein Programm hat, siehe unten
                        seiten.setdefault(n, []).append([kid, name, summ])
                m = re.match(r"^(io|com)\.github\.([\w-]+)\.([\w-]+)$", kid, re.I)
                if m:
                    idx.setdefault(("github.com/%s/%s" % (m.group(2), m.group(3))).lower(), [kid, name, summ])
                el.clear()
    except (OSError, ET.ParseError, EOFError):
        return {}
    for n, liste in seiten.items():
        if len(liste) == 1:
            idx.setdefault("seite:" + n, liste[0])
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(merk, "w", encoding="utf-8") as f:
            json.dump(idx, f)
    except OSError:
        pass
    return idx


def flathub_treffer(besitzer, name, homepage=""):
    idx = flathub_index()
    schluessel_liste = ["github.com/%s/%s" % (besitzer, name)]
    if homepage:
        schluessel_liste += [_norm(homepage), "seite:" + _norm(homepage)]
    for schluessel in schluessel_liste:
        t = idx.get(schluessel.lower())
        if t:
            return {"art": "flathub", "kennung": t[0], "titel": t[1], "text": t[2]}
    return None


class _Liste(list):
    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def apt_index():
    """{github.com/besitzer/projekt: paket} aus den apt-Listen (Feld Homepage), zwischengespeichert."""
    listen = "/var/lib/apt/lists"
    merk = os.path.join(CACHE, "apt-index-2.json")
    try:
        stand = max(os.path.getmtime(os.path.join(listen, f)) for f in os.listdir(listen) if "_Packages" in f)
    except (OSError, ValueError):
        return {}
    try:
        if os.path.getmtime(merk) > stand:
            with open(merk, encoding="utf-8") as f:
                return json.load(f)
    except (OSError, ValueError):
        pass
    idx = {}
    seiten = {}
    for f in os.listdir(listen):
        if "_Packages" not in f or "i386" in f or f.endswith(".diff_Index"):
            continue
        paket = None
        try:
            if f.endswith("_Packages"):
                d = open(os.path.join(listen, f), encoding="utf-8", errors="replace")
            else:
                # gepackte Listen (Acquire::GzipIndexes): apt packt sie selbst aus
                import subprocess
                d = subprocess.run(["/usr/lib/apt/apt-helper", "cat-file", os.path.join(listen, f)],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                   errors="replace", timeout=60).stdout.splitlines()
            with (d if hasattr(d, "__enter__") else _Liste(d)) as d:
                for z in d:
                    if z.startswith("Package: "):
                        paket = z[9:].strip()
                    elif z.startswith("Homepage: ") and paket:
                        n = _norm(z[10:])
                        if not n.startswith("github.com/") and n and \
                                not re.search(r"(-dev|-doc|-dbg|^lib|-common|-data|-l10n|-locale)", paket):
                            seiten.setdefault(n, set()).add(paket)
                        if n.startswith("github.com/") and not re.search(r"(-dev|-doc|-dbg|^lib|-common|-data)", paket):
                            # das kürzeste Paket gewinnt (meist das Programm selbst, nicht ein Zusatz)
                            if n not in idx or len(paket) < len(idx[n]):
                                idx[n] = paket
        except OSError:
            continue
    for n, pakete in seiten.items():
        if len(pakete) == 1:
            idx.setdefault("seite:" + n, next(iter(pakete)))
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(merk, "w", encoding="utf-8") as f:
            json.dump(idx, f)
    except OSError:
        pass
    return idx


def apt_treffer(besitzer, name, homepage=""):
    idx = apt_index()
    for s in ["github.com/%s/%s" % (besitzer, name)] + (["seite:" + _norm(homepage)] if homepage else []):
        p = idx.get(s.lower())
        if p:
            return {"art": "apt", "kennung": p}
    return None


# ---------------------------------------------------------------- Plan
def plan(p, datei_url=None, flathub=None, apt=None):
    """Wege für dieses Projekt, bester zuerst. Jeder Weg: dict mit art, kennung/asset, version, titel."""
    wege = []
    if flathub:
        wege.append(dict(flathub, version="", hinweis="flathub"))
    if apt:
        wege.append(dict(apt, version="", hinweis="apt"))
    rels = p.get("releases", [])
    stabil = [r for r in rels if not r.get("prerelease")]
    for r in (stabil[:3] or rels[:3]):
        dateien = beste_dateien(r)
        if not dateien:
            continue
        for w, art, a in dateien:
            if datei_url and a.get("browser_download_url") == datei_url:
                w += 1000
            wege.append({"art": art, "asset": a["name"], "url": a["browser_download_url"],
                         "groesse": a.get("size", 0), "version": r.get("tag_name", ""),
                         "datum": (r.get("published_at") or "")[:10], "wert": w, "vorab": r.get("prerelease", False)})
        break       # nur die neueste Release mit passenden Dateien
    # Releases zuerst nach Wert; Flathub und apt bleiben vorne (in dieser Reihenfolge)
    vorne = [x for x in wege if x["art"] in ("flathub", "apt")]
    hinten = sorted([x for x in wege if x["art"] not in ("flathub", "apt")], key=lambda x: -x["wert"])
    if datei_url and hinten and hinten[0]["wert"] >= 1000:
        return hinten + vorne   # wer eine bestimmte Datei verlinkt, bekommt diese
    return vorne + hinten


def warum_nicht(p):
    """Ehrliche Erklärung, wenn es keinen Weg gibt: (art, details)."""
    rels = p.get("releases", [])
    if any(nur_fremd(r) for r in rels[:3]):
        namen = " ".join(a["name"].lower() for r in rels[:3] for a in r.get("assets", []))
        if re.search(r"(arm64|aarch64)", namen) and not re.search(r"(mac|darwin|dmg|win|exe)", namen):
            return "anderer_prozessor", ""
        return "nur_mac_windows", ""
    if not rels:
        return "nur_quelltext", ""
    return "keine_linux_datei", ""


# ---------------------------------------------------------------- Register (was der Pflücker installiert hat)
def register():
    try:
        with open(REGISTER, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def register_setzen(schluessel, eintrag):
    os.makedirs(DATEN, exist_ok=True)
    # Obstkorb und Papierkorb (programme_entfernen._register_weg) schreiben dieselbe Datei, der Pflücker auch aus
    # mehreren Fäden: Lesen-Ändern-Schreiben unter einer Sperre, Zwischendatei mit eigenem Namen. Vorher schrieben
    # zwei gleichzeitig in dieselbe "programme.json.neu": ein Eintrag ging verloren, oder das JSON war kaputt und
    # das Register galt danach als leer.
    with open(REGISTER + ".sperre", "a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        d = register()
        if eintrag is None:
            d.pop(schluessel, None)
        else:
            d[schluessel] = eintrag
        fd, neu = tempfile.mkstemp(dir=DATEN, prefix=".programme-", suffix=".neu")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1, ensure_ascii=False)
            os.replace(neu, REGISTER)
        except BaseException:
            try:
                os.unlink(neu)
            except OSError:
                pass
            raise


def updates_suchen():
    """[(schluessel, eintrag, neue_version, weg)] für Programme aus GitHub-Releases mit neuerer Version."""
    neu = []
    for k, e in register().items():
        if e.get("art") not in ("deb", "appimage", "archiv", "flatpak-datei") or e.get("eigene_quelle"):
            continue
        try:
            b, n = k.split("/", 1)
            p = projekt(b, n)
        except (Fehler, ValueError, KeyError):
            continue
        for w in plan(p):
            if w["art"] == e["art"]:
                if w.get("version") and w["version"] != e.get("version"):
                    neu.append((k, e, w["version"], w))
                break
    return neu
