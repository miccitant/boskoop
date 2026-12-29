"""updateverlauf: Was wurde wann aktualisiert? (Systemeinstellungen > Allgemein > Softwareupdate > Update-Verlauf)

Schreibt nichts mit, sondern liest, was das System ohnehin aufzeichnet:
  /var/log/dpkg.log*                 alle Pakete, egal womit aktualisiert (ein Klick, automatisch, Mint, Terminal);
                                     logrotate hebt sie 12 Monate auf
  journalctl, Meldungen von Flatpak  Programme aus Flathub (systemweit und im eigenen Konto)
  neuigkeiten.json (im Paket)        was in welcher boskoop-Fassung neu war (paket/neuigkeiten.py --alle)
Braucht keine besonderen Rechte und kein GTK.
"""

import glob
import gzip
import json
import os
import re
import subprocess
import time

DPKG_LOG = "/var/log/dpkg.log"
NEUIGKEITEN = "/usr/share/boskoop/neuigkeiten.json"
FLATPAK_MELDUNG = "c7b39b1e006b464599465e105b361485"      # FLATPAK_MESSAGE_ID, seit Jahren gleich
# Kennung hinten an der Version: Mint-Programme mit boskoops eigenen Aenderungen (bewachen-Zeilen in boskoop-wache,
# tuxsitter aus paket/fremd). pruefen-verlauf.py meldet, wenn hier eine fehlt.
ANGEPASST = re.compile(r"\+(langsam|blass|stapel|genie|klick|sofort|tippen|fest|boskoop)\d*$")
# Der Systemkern (nicht linux-firmware, linux-libc-dev ...: die kommen auch ohne neuen Kern)
KERNEL = re.compile(r"^linux-(image|headers|modules|generic|signed|lowlatency|hwe)\b")


def _aus(*cmd, timeout=30):
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace",
                              timeout=timeout, env=dict(os.environ, LC_ALL="C.UTF-8")).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def seit_wann():
    """Wann das System auf diesen Mac kam (Anlegen des Dateisystems). Aelteres in den Protokollen stammt vom Bau
    des Installations-Abbilds und war nie ein Update auf diesem Mac."""
    try:
        return int(_aus("stat", "-c", "%W", "/").strip() or 0)
    except ValueError:
        return 0


def dpkg_lesen(log=DPKG_LOG):
    """[(zeit, paket, alt, neu), ...], aelteste zuerst."""
    aus = []
    for pfad in glob.glob(glob.escape(log) + "*"):
        try:
            with (gzip.open if pfad.endswith(".gz") else open)(pfad, "rt", encoding="utf-8", errors="replace") as f:
                for z in f:
                    if " upgrade " not in z:
                        continue
                    t = z.split()
                    if len(t) != 6 or t[2] != "upgrade" or t[4] == t[5] or t[4] == "<none>":
                        continue
                    try:
                        zeit = int(time.mktime(time.strptime(t[0] + " " + t[1], "%Y-%m-%d %H:%M:%S")))
                    except (ValueError, OverflowError):
                        continue
                    aus.append((zeit, t[3].split(":")[0], t[4], t[5]))
        except (OSError, EOFError):
            continue
    aus.sort(key=lambda e: e[0])        # nur nach Zeit: gleiche Sekunde bleibt in der Reihenfolge der Datei
    return aus


def quellpakete():
    """Paketname -> Quellpaket (libreoffice-core -> libreoffice), damit zusammensteht, was zusammengehoert."""
    aus = {}
    for z in _aus("dpkg-query", "-W", "-f", "${Package}\t${source:Package}\n").splitlines():
        p, _t, q = z.partition("\t")
        if q:
            aus[p] = q
    return aus


def flatpak_lesen(text=None):
    """[(zeit, art, id), ...] der aktualisierten Flatpaks, art = app oder runtime."""
    if text is None:
        text = _aus("journalctl", "--quiet", "--no-pager", "--output=json",
                    "--output-fields=OPERATION,REF,COMMIT,OLD_COMMIT", "MESSAGE_ID=" + FLATPAK_MELDUNG)
    aus = []
    for z in text.splitlines():
        try:
            d = json.loads(z)
            if d.get("OPERATION") != "deploy update" or (d.get("COMMIT") and d.get("COMMIT") == d.get("OLD_COMMIT")):
                continue
            art, name = d["REF"].split("/")[:2]
            zeit = int(d["__REALTIME_TIMESTAMP"]) // 1000000
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if not name.endswith((".Locale", ".Debug")):
            aus.append((zeit, art, name))
    return aus


def flatpak_namen():
    aus = {}
    for z in _aus("flatpak", "list", "--columns=application,name").splitlines():
        i, _t, n = z.partition("\t")
        if n.strip():
            aus[i.strip()] = n.strip()
    return aus


def neuigkeiten_lesen(pfad=NEUIGKEITEN):
    """[[bau, deutsch, englisch], ...], neueste zuerst. bau = Zahl hinter dem + der Version."""
    try:
        with open(pfad, encoding="utf-8") as f:
            return [e for e in json.load(f) if len(e) == 3 and isinstance(e[0], int)]
    except (OSError, ValueError, TypeError):
        return []


def bau(version):
    m = re.search(r"\+(\d+)$", version)
    return int(m.group(1)) if m else None


def neu_zwischen(neuigkeiten, alt, neu, deutsch):
    """Was zwischen zwei boskoop-Fassungen dazukam. Ohne Baunummer der alten Fassung: nur die neue selbst."""
    b = bau(neu)
    if b is None:
        return []
    a = bau(alt)
    if a is None or a >= b:
        a = b - 1
    return [(d if deutsch else e) or d for n, d, e in neuigkeiten if a < n <= b]


def kurz(version):
    """Version ohne Epoche (1:2.3 -> 2.3), die sagt niemandem etwas."""
    return re.sub(r"^\d+:", "", version)


def zusammenstellen(dpkg, flatpak, quellen, namen, neuigkeiten, deutsch=True, seit=0):
    """Je Kalendertag ein Eintrag, neuester zuerst:
    {"tag": (jahr, monat, tag), "boskoop": {alt, neu, punkte} oder None,
     "angepasst"/"paket"/"kernel": [{name, alt, neu}], "apps": [Name], "grundlagen": [Name]}
    Mehrere Updates desselben Pakets an einem Tag werden eines (erste alte, letzte neue Version)."""
    tage = {}

    def tag(zeit):
        k = tuple(time.localtime(zeit)[:3])
        return tage.setdefault(k, {"pakete": {}, "app": {}, "runtime": {}})

    for zeit, paket, alt, neu in dpkg:
        if zeit < seit:
            continue
        p = tag(zeit)["pakete"]
        p[paket] = (p[paket][0] if paket in p else alt, neu)
    for zeit, art, i in flatpak:
        if zeit >= seit and art in ("app", "runtime"):
            tag(zeit)[art][namen.get(i) or i.split(".")[-1]] = True

    aus = []
    for k in sorted(tage, reverse=True):
        t = tage[k]
        e = {"tag": k, "boskoop": None, "angepasst": [], "paket": [], "kernel": [],
             "apps": sorted(t["app"], key=str.lower), "grundlagen": sorted(t["runtime"], key=str.lower)}
        gruppen = {}
        for paket, (alt, neu) in t["pakete"].items():
            if alt == neu:
                continue
            if paket == "boskoop":
                e["boskoop"] = {"alt": alt, "neu": neu, "punkte": neu_zwischen(neuigkeiten, alt, neu, deutsch)}
                continue
            art = "angepasst" if ANGEPASST.search(neu) else "kernel" if KERNEL.match(paket) else "paket"
            name = quellen.get(paket, paket)
            if art == "kernel":
                name = "linux"
            elif name.startswith("linux"):      # linux-libc-dev, linux-tools ...: hiesse sonst wie der Systemkern
                name = paket
            gruppen.setdefault((art, name), []).append((paket, kurz(alt), kurz(neu)))
        for (art, name), teile in sorted(gruppen.items()):
            # Welche Version nennt man? Die des Pakets, das wie die Quelle heisst (beim Kern: des Sammelpakets), sonst
            # die haeufigste (libldb2 aus samba hat eine eigene). Ist es nur ein Paket, heisst die Zeile wie dieses.
            haupt = [x for x in teile if x[0] == name or
                     (art == "kernel" and x[0].startswith(("linux-generic", "linux-image-generic")))]
            if not haupt:
                versionen = [x[1:] for x in teile]
                haeufig = max(versionen, key=versionen.count)
                haupt = [x for x in teile if x[1:] == haeufig]
                if len(teile) == 1 and art == "paket":
                    name = teile[0][0]
            e[art].append({"name": name, "alt": haupt[0][1], "neu": haupt[0][2]})
        if e["boskoop"] or gruppen or e["apps"] or e["grundlagen"]:
            aus.append(e)
    return aus


def lesen(deutsch=True):
    probe = os.environ.get("BOSKOOP_SU_VERLAUF")         # nur fuer Pruefbilder: Ordner mit dpkg.log, flatpak.json ...
    if probe:
        def datei(n):
            with open(os.path.join(probe, n), encoding="utf-8") as f:
                return f.read()
        return zusammenstellen(dpkg_lesen(os.path.join(probe, "dpkg.log")), flatpak_lesen(datei("flatpak.json")),
                               json.loads(datei("quellen.json")), json.loads(datei("namen.json")),
                               neuigkeiten_lesen(os.path.join(probe, "neuigkeiten.json")), deutsch)
    flatpak = flatpak_lesen()
    return zusammenstellen(dpkg_lesen(), flatpak, quellpakete(), flatpak_namen() if flatpak else {},
                           neuigkeiten_lesen(), deutsch, seit_wann())
