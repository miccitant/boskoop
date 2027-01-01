#!/usr/bin/env python3
"""Vorab-Kanal der boskoop-Paketquelle: jedes Update geht zuerst nur an die Vorab-Macs (z. B. das MintBook
des Projektbetreuers) und erst nach ein paar Tagen von selbst an alle. Was wann freigegeben wird, steht in
paket/freigabe (anhalten, auslassen, sofort, Tage).

Die Quelle hat zwei Suites im selben Pool:
  boskoop        an alle: was mindestens TAGE im Vorab-Kanal war (oder mit "sofort" freigegeben ist)
  boskoop-vorab  das Neueste von main, sofort nach jedem Bau (dazu alles aus "boskoop")

Wann eine Fassung im Vorab-Kanal ankam, merkt sich die veroeffentlichte Datei apt/freigabe.json. Mit jedem
Bau kommt eine neue Fassung dazu; behalten (und spaeter freigegeben) wird je Paket die erste Fassung jedes
Tages, damit der Pool klein bleibt. Freigegeben wird die neueste behaltene Fassung, die alt genug ist.

  python3 paket/freigabe.py bauen SEITE NEU...   Pool und Packages beider Suites nach SEITE/apt schreiben
                                                 (NEU: Ordner mit den eben gebauten .deb-Dateien)
  python3 paket/freigabe.py faellig              Exit 0, wenn jetzt etwas an alle freizugeben ist
  python3 paket/freigabe.py zeigen               was gerade wartet (aus der veroeffentlichten Quelle)
  python3 paket/freigabe.py pruefen              nur paket/freigabe pruefen (Schreibweise)

Umgebung: BOSKOOP_QUELLE (veroeffentlichte Quelle, Vorgabe https://miccitant.github.io/boskoop/apt),
BOSKOOP_QUELLE_SCHLUESSEL (Schluessel dazu), BOSKOOP_JETZT (Uhrzeit als Unix-Zeit, nur zum Testen),
BOSKOOP_ERSTER_LAUF=1 (es gibt noch gar keine Quelle), BOSKOOP_FREIGABE (andere Regeldatei, zum Testen).
Alles, was aus der veroeffentlichten Quelle kommt, wird wie bei apt geprueft: Unterschrift (InRelease) ->
Packages -> Pruefsumme jeder Datei.
"""

import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = os.environ.get("BOSKOOP_QUELLE", "https://miccitant.github.io/boskoop/apt").rstrip("/")
SCHLUESSEL = os.environ.get("BOSKOOP_QUELLE_SCHLUESSEL", os.path.join(C, "paket", "boskoop-archiv.gpg"))
REGELN = os.environ.get("BOSKOOP_FREIGABE") or os.path.join(C, "paket", "freigabe")
STABIL, VORAB = "boskoop", "boskoop-vorab"
TAG = 86400
VORIGE = 2          # so viele vorige Fassungen bleiben je Suite gelistet (kein 404 waehrend des Wechsels)


def jetzt():
    return int(os.environ.get("BOSKOOP_JETZT") or time.time())


def notiz(text, art="notice"):
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::{art}::{text}")
    else:
        print(text)


# ---------------------------------------------------------------- Debian-Versionen vergleichen (wie dpkg)

def _ordnung(z):
    if z == "~":
        return -1
    if z.isdigit():
        return 0
    if z.isalpha():
        return ord(z)
    return ord(z) + 256


def _teil(a, b):
    while a or b:
        ka = re.match(r"[^0-9]*", a).group()
        kb = re.match(r"[^0-9]*", b).group()
        a, b = a[len(ka):], b[len(kb):]
        for i in range(max(len(ka), len(kb))):
            x = _ordnung(ka[i]) if i < len(ka) else 0
            y = _ordnung(kb[i]) if i < len(kb) else 0
            if x != y:
                return -1 if x < y else 1
        za = re.match(r"[0-9]*", a).group()
        zb = re.match(r"[0-9]*", b).group()
        a, b = a[len(za):], b[len(zb):]
        x, y = int(za or 0), int(zb or 0)
        if x != y:
            return -1 if x < y else 1
    return 0


def vergleich(a, b):
    def zerlegen(v):
        e, _, r = v.partition(":") if ":" in v else ("0", "", v)
        o, _, rev = r.rpartition("-") if "-" in r else (r, "", "0")
        return int(e or 0), o, rev
    ea, oa, ra = zerlegen(a)
    eb, ob, rb = zerlegen(b)
    if ea != eb:
        return -1 if ea < eb else 1
    return _teil(oa, ob) or _teil(ra, rb)


def neueste(versionen):
    m = None
    for v in versionen:
        if m is None or vergleich(v, m) > 0:
            m = v
    return m


def sortiert(versionen):
    import functools
    return sorted(versionen, key=functools.cmp_to_key(vergleich))


# ---------------------------------------------------------------- Regeln (paket/freigabe)

def regeln_lesen(pfad=REGELN):
    """tage N | tage QUELLE N | anhalten alles | anhalten QUELLE [AB-VERSION] | auslassen QUELLE VERSION |
    sofort QUELLE VERSION"""
    r = {"tage": 3, "tage_je": {}, "alles_halten": False, "halten": {}, "auslassen": set(), "sofort": {}}
    fehler = []
    try:
        zeilen = open(pfad, encoding="utf-8").read().splitlines()
    except OSError:
        return r, fehler
    for n, z in enumerate(zeilen, 1):
        z = z.split("#", 1)[0].split()
        if not z:
            continue
        w, rest = z[0], z[1:]
        if w == "tage" and len(rest) == 1 and rest[0].isdigit():
            r["tage"] = int(rest[0])
        elif w == "tage" and len(rest) == 2 and rest[1].isdigit():
            r["tage_je"][rest[0]] = int(rest[1])
        elif w == "anhalten" and rest == ["alles"]:
            r["alles_halten"] = True
        elif w == "anhalten" and len(rest) in (1, 2):
            r["halten"][rest[0]] = rest[1] if len(rest) == 2 else ""
        elif w == "auslassen" and len(rest) == 2:
            r["auslassen"].add((rest[0], rest[1]))
        elif w == "sofort" and len(rest) in (1, 2):
            # ohne Version: die neueste Fassung, einmal (danach gilt die Zeile als erledigt)
            r["sofort"].setdefault(rest[0], set()).add(rest[1] if len(rest) == 2 else "")
        else:
            fehler.append(f"paket/freigabe Zeile {n}: {' '.join(z)!r} verstehe ich nicht")
    return r, fehler


def gehalten(r, quelle, version):
    if r["alles_halten"] or (quelle, version) in r["auslassen"]:
        return True
    if quelle not in r["halten"]:
        return False
    ab = r["halten"][quelle]
    return not ab or vergleich(version, ab) >= 0


# ---------------------------------------------------------------- Packages lesen

def stanzas(text):
    # Trenner ist eine wirklich leere Zeile (neuigkeiten.py schreibt Zeilen aus Leerzeichen + geschuetztem
    # Leerzeichen in die Beschreibung; die gehoeren zum Feld)
    for block in re.split(r"\n\n+", text.strip("\n")):
        if not block.strip():
            continue
        felder, letztes = {}, None
        for zeile in block.split("\n"):
            if zeile[:1] in (" ", "\t") and letztes:
                felder[letztes] += "\n" + zeile
            elif ":" in zeile:
                k, _, v = zeile.partition(":")
                letztes = k.strip()
                felder[letztes] = v.strip()
        yield block, felder


def einheit(f):
    """(Quellpaket, Version): alle Binaerpakete einer Quelle in einer Version gehen zusammen."""
    q = f.get("Source", "").split(" ")[0] or f["Package"]
    return q, f["Version"]


# ---------------------------------------------------------------- veroeffentlichte Quelle holen

class NichtDa(Exception):
    pass


def laden(url, ziel=None):
    for versuch in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as a:
                daten = a.read()
            if ziel:
                with open(ziel, "wb") as f:
                    f.write(daten)
            return daten
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise NichtDa(url)
            fehler = e
        except urllib.error.URLError as e:
            if isinstance(e.reason, FileNotFoundError):
                raise NichtDa(url)
            fehler = e
        except OSError as e:
            fehler = e
        time.sleep(5 * (versuch + 1))
    raise SystemExit(f"Veroeffentlichte Quelle nicht erreichbar: {url} ({fehler})")


def suite_holen(suite, tmp):
    """Geprueft wie apt: Liste der Stanzas oder None, wenn es die Suite noch nicht gibt."""
    try:
        laden(f"{LIVE}/dists/{suite}/InRelease", os.path.join(tmp, "InRelease"))
    except NichtDa:
        return None
    rel = os.path.join(tmp, f"{suite}.Release")
    r = subprocess.run(["gpgv", "--keyring", SCHLUESSEL, "--output", rel, os.path.join(tmp, "InRelease")],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"Veroeffentlichte Suite {suite}: Unterschrift ungueltig")
    soll, an = None, False
    for z in open(rel, encoding="utf-8"):
        if z.startswith("SHA256:"):
            an = True
        elif not z.startswith(" "):
            an = False
        elif an and z.split()[2:] == ["main/binary-amd64/Packages"]:
            soll = z.split()[0]
    daten = laden(f"{LIVE}/dists/{suite}/main/binary-amd64/Packages")
    if not soll or sha256(daten) != soll:
        raise SystemExit(f"Veroeffentlichte Suite {suite}: Packages passt nicht zur Unterschrift")
    return [f for _b, f in stanzas(daten.decode("utf-8"))]


def sha256(daten):
    import hashlib
    return hashlib.sha256(daten).hexdigest()


def live_lesen():
    tmp = tempfile.mkdtemp()
    try:
        stabil = suite_holen(STABIL, tmp)
        if stabil is None:
            if not os.environ.get("BOSKOOP_ERSTER_LAUF"):
                raise SystemExit("Veroeffentlichte Suite boskoop fehlt. Ist das der allererste Lauf, "
                                 "BOSKOOP_ERSTER_LAUF=1 setzen; sonst lieber nichts veroeffentlichen.")
            stabil = []
        vorab = suite_holen(VORAB, tmp)
        try:
            stand = json.loads(laden(f"{LIVE}/freigabe.json"))
        except NichtDa:
            stand = {}
        except ValueError:
            raise SystemExit("Veroeffentlichte freigabe.json ist kaputt")
        # Die Datei liegt ausserhalb der Unterschrift: sie bestimmt nur Zeitpunkte und nennt Fassungen,
        # die ohnehin aus der signierten Vorab-Suite kommen muessen.
        if vorab is None:
            vorab = list(stabil)      # erster Lauf mit Vorab-Kanal
        return stabil, vorab, stand.get("fassungen", {}), stand.get("sofort", {})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- planen

def planen(stabil, vorab, neu, seit_alt, r, zeit, genutzt_alt=None, entfernen=False):
    """stabil/vorab: Stanzas der veroeffentlichten Suites, neu: {(quelle, version): ...} dieses Baus.
    Ergebnis: Fassungen je Suite {quelle: [versionen]}, neue Ankunftszeiten, Bericht.
    entfernen: eine Quelle, die dieser Bau nicht mehr liefert (z. B. Zeile aus paket/fremd/liste geloescht),
    verschwindet aus beiden Suites, wie frueher, als der Pool bei jedem Bau neu entstand."""
    def je_quelle(liste):
        d = {}
        for e in liste:
            d.setdefault(e[0], set()).add(e[1])
        return d
    s_live = je_quelle(einheit(f) for f in stabil)
    v_live = je_quelle(einheit(f) for f in vorab)
    n = je_quelle(neu)
    plan_s, plan_v, seit_neu, bericht = {}, {}, {}, []
    genutzt_alt = genutzt_alt or {}
    genutzt = {}
    for q in sorted(set(s_live) | set(v_live) | set(n)):
        if entfernen and q not in n:
            bericht.append(f"nicht mehr gebaut, aus der Quelle genommen: {q}")
            continue
        da = s_live.get(q, set()) | v_live.get(q, set()) | n.get(q, set())
        kopf = neueste(da)
        seit = {v: int(t) for v, t in seit_alt.get(q, {}).items() if v in da}
        seit.setdefault(kopf, zeit)
        s_jetzt = neueste(s_live.get(q, set()))
        tage = r["tage_je"].get(q, r["tage"])
        reif = [v for v, t in seit.items() if zeit - t >= tage * TAG and not gehalten(r, q, v)]
        sofort = [v for v in r["sofort"].get(q, ()) if v in da]
        for v in r["sofort"].get(q, ()):
            if v and v not in da and (s_jetzt is None or vergleich(v, s_jetzt) > 0):
                bericht.append(f"sofort {q} {v}: diese Fassung gibt es nicht (mehr) im Vorab-Kanal")
        if "" in r["sofort"].get(q, ()):
            # "sofort QUELLE": die Fassung, die beim ersten Lauf mit dieser Zeile die neueste war
            genutzt[q] = genutzt_alt.get(q) or kopf
            if genutzt[q] in da:
                sofort.append(genutzt[q])
        wahl = neueste([v for v in reif + sofort if s_jetzt is None or vergleich(v, s_jetzt) > 0])
        s_neu = wahl or s_jetzt
        if wahl:
            bericht.append(f"an alle: {q} {wahl}" + (f" (vorher {s_jetzt})" if s_jetzt else ""))
        # an alle: die neue Fassung + die vorigen
        if s_neu:
            frueher = [v for v in sortiert(s_live.get(q, set())) if vergleich(v, s_neu) < 0][-VORIGE:]
            plan_s[q] = frueher + [s_neu]
        # behalten (spaeter freigeben): der Kopf + die erste Fassung jedes Tages, die neuer ist als "an alle"
        behalten, zuletzt = {}, None
        for v in sorted(seit, key=lambda v: (seit[v], v)):
            if s_neu and vergleich(v, s_neu) <= 0:
                continue
            if (q, v) in r["auslassen"] and v != kopf:      # die naechste Fassung rueckt nach
                bericht.append(f"ausgelassen: {q} {v}")
                continue
            if v == kopf or zuletzt is None or seit[v] - zuletzt >= TAG:
                behalten[v] = seit[v]
                zuletzt = seit[v]
        if behalten:
            seit_neu[q] = behalten
        # Vorab: alles von "an alle", die behaltenen und die letzten Koepfe
        letzte = sortiert(v_live.get(q, set()) | n.get(q, set()))[-(VORIGE + 1):]
        plan_v[q] = sortiert(set(plan_s.get(q, [])) | set(behalten) | set(letzte))
        for v in sortiert(behalten):
            if gehalten(r, q, v):
                bericht.append(f"angehalten: {q} {v}")
    return plan_s, plan_v, seit_neu, bericht, genutzt


def wartet_text(seit_neu, plan_s, r):
    zeilen = []
    for q in sorted(seit_neu):
        tage = r["tage_je"].get(q, r["tage"])
        for v, t in sorted(seit_neu[q].items(), key=lambda x: x[1]):
            wann = "angehalten" if gehalten(r, q, v) else time.strftime(
                "ab %Y-%m-%d %H:%M UTC", time.gmtime(t + tage * TAG))
            zeilen.append(f"{q} {v}: im Vorab-Kanal seit {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(t))}, "
                          f"an alle {wann}")
    for q in sorted(plan_s):
        zeilen.append(f"{q}: an alle {plan_s[q][-1]}")
    return "\n".join(zeilen) + "\n"


# ---------------------------------------------------------------- bauen

def deb_felder(pfad):
    r = subprocess.run(["dpkg-deb", "-f", pfad, "Package", "Version", "Source"],
                       capture_output=True, text=True, check=True)
    f = {}
    for z in r.stdout.splitlines():
        k, _, v = z.partition(":")
        f[k.strip()] = v.strip()
    return f


def bauen(seite, neu_ordner):
    r, fehler = regeln_lesen()
    for x in fehler:
        raise SystemExit(x)
    stabil, vorab, seit_alt, genutzt_alt = live_lesen()
    zeit = jetzt()
    # neue Dateien dieses Laufs
    neu = {}
    for o in neu_ordner:
        if not os.path.isdir(o):
            continue
        for n in sorted(os.listdir(o)):
            if n.endswith(".deb"):
                p = os.path.join(o, n)
                neu.setdefault(einheit(deb_felder(p)), {})[n] = p
    plan_s, plan_v, seit_neu, bericht, genutzt = planen(stabil, vorab, neu, seit_alt, r, zeit, genutzt_alt, entfernen=True)
    gewollt = {(q, v) for plan in (plan_s, plan_v) for q, vs in plan.items() for v in vs}
    pool = os.path.join(seite, "apt", "pool", "main")
    os.makedirs(pool, exist_ok=True)
    # 1. aus der veroeffentlichten Quelle (gleiche Datei, gleiche Pruefsumme), geprueft gegen Packages
    live_datei = {}
    for f in stabil + vorab:
        e = einheit(f)
        if e in gewollt:
            live_datei[os.path.basename(f["Filename"])] = (f["Filename"], f["SHA256"], e)
    for n, (fn, h, _e) in sorted(live_datei.items()):
        z = os.path.join(pool, n)
        daten = laden(f"{LIVE}/{fn}")
        if sha256(daten) != h:
            raise SystemExit(f"{n} aus der veroeffentlichten Quelle: Pruefsumme falsch")
        with open(z, "wb") as d:
            d.write(daten)
    # 2. neu gebaute Dateien (nur, was es nicht schon gibt)
    for e, dateien in neu.items():
        if e not in gewollt:
            continue
        for n, p in dateien.items():
            if not os.path.exists(os.path.join(pool, n)):
                shutil.copy(p, os.path.join(pool, n))
    fehlt = gewollt - {einheit(deb_felder(os.path.join(pool, n))) for n in os.listdir(pool)}
    if fehlt:
        raise SystemExit("Diese Fassungen fehlen im Pool: " + ", ".join(f"{q} {v}" for q, v in sorted(fehlt)))
    # 3. Packages je Suite
    alle = subprocess.run(["apt-ftparchive", "packages", "pool"], cwd=os.path.join(seite, "apt"),
                          capture_output=True, text=True, check=True).stdout
    for suite, plan in ((STABIL, plan_s), (VORAB, plan_v)):
        rein = {(q, v) for q, vs in plan.items() for v in vs}
        text = "".join(b.strip() + "\n\n" for b, f in stanzas(alle) if einheit(f) in rein)
        d = os.path.join(seite, "apt", "dists", suite, "main", "binary-amd64")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "Packages"), "w", encoding="utf-8") as p:
            p.write(text)
        with open(os.path.join(d, "Packages"), "rb") as p, gzip.GzipFile(
                os.path.join(d, "Packages.gz"), "wb", 9, mtime=0) as g:
            g.write(p.read())
    with open(os.path.join(seite, "apt", "freigabe.json"), "w", encoding="utf-8") as j:
        json.dump({"stand": 1, "zeit": zeit, "tage": r["tage"], "fassungen": seit_neu, "sofort": genutzt}, j, indent=1, sort_keys=True)
    with open(os.path.join(seite, "apt", "freigabe.txt"), "w", encoding="utf-8") as t:
        t.write(wartet_text(seit_neu, plan_s, r))
    for b in bericht:
        notiz(b, "warning" if b.startswith("sofort") else "notice")
    print(wartet_text(seit_neu, plan_s, r), end="")
    # fuer index.html und boskoop-updates-einschalten.deb: das Paket, das alle bekommen
    print("boskoop an alle:", (plan_s.get("boskoop") or ["-"])[-1])
    return plan_s


def faellig():
    r, fehler = regeln_lesen()
    if fehler:
        raise SystemExit("\n".join(fehler))
    stabil, vorab, seit_alt, genutzt_alt = live_lesen()
    plan_s, _v, _s, bericht, _g = planen(stabil, vorab, {}, seit_alt, r, jetzt(), genutzt_alt)
    vorher = {}
    for f in stabil:
        q, v = einheit(f)
        if vorher.get(q) is None or vergleich(v, vorher[q]) > 0:
            vorher[q] = v
    neu = {q: vs[-1] for q, vs in plan_s.items()}
    if neu != vorher:
        for b in bericht:
            print(b)
        return 0
    print("Nichts freizugeben.")
    return 1


def main():
    a = sys.argv[1:]
    if a[:1] == ["bauen"] and len(a) >= 2:
        bauen(a[1], a[2:])
        return 0
    if a == ["faellig"]:
        return faellig()
    if a == ["pruefen"]:
        _r, fehler = regeln_lesen()
        for x in fehler:
            print(x)
        return 1 if fehler else 0
    if a == ["zeigen"]:
        r, _f = regeln_lesen()
        stabil, vorab, seit_alt, genutzt_alt = live_lesen()
        plan_s, _v, seit_neu, _b, _g = planen(stabil, vorab, {}, seit_alt, r, jetzt(), genutzt_alt)
        print(wartet_text(seit_neu, plan_s, r), end="")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
