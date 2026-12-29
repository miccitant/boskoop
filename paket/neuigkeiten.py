#!/usr/bin/env python3
"""Baut die Beschreibung des Pakets "boskoop" aus paket/neu/*.txt: Was ist in diesem Update neu?

    python3 paket/neuigkeiten.py VERSION [REPO]      gibt die Description-Felder fuer DEBIAN/control aus
    python3 paket/neuigkeiten.py --text VERSION [de|en]   zeigt, was die Aktualisierungsverwaltung zeigt
    python3 paket/neuigkeiten.py --alle [REPO]            alle Eintraege als JSON (Update-Verlauf in den
                                                          Systemeinstellungen, /usr/share/boskoop/neuigkeiten.json)
    python3 paket/neuigkeiten.py --pruefen                prueft, ob alle Eintraege kurz genug sind

Die Aktualisierungsverwaltung (mintupdate) zeigt von einem Paket aus fremder Quelle nur zwei Dinge:
in der Liste die erste Zeile der Beschreibung, darunter im Reiter "Informationen" den Rest. Ein
Aenderungsprotokoll holt sie nur fuer Mint, Ubuntu, Debian und PPAs. Also steht das Neue in der Beschreibung.
Die Zeile in der Liste bleibt immer gleich kurz ("Neues für deinen Mac · zum Lesen anklicken"): ein langer Text
wird dort rechts abgeschnitten. Was neu ist, steht als Punkte im Reiter darunter.

paket/neu/<thema>.txt (eine Datei je Aenderung, damit sich gleichzeitige PRs nicht in die Quere kommen):

    de: Neuer Energiemodus „Ausgewogen“ zwischen Leise und Power
    en: New “Balanced” energy mode between Quiet and Power

Kurz und bündig: ein Satz, hoechstens 80 Zeichen (besser um 60), was man davon hat, nicht wie es gebaut ist.
--pruefen meldet zu lange Eintraege (laeuft bei jedem Pull Request).

Mehrere Paare je Datei sind erlaubt; "en:" gehoert zum "de:" davor. Zur Version gehoert ein Eintrag ueber
den Commit, der die Datei angelegt hat (22.3.2+N, N = Anzahl der Commits). "version: N" in der Datei setzt
N fest (fuer Nachtraege). Commits ohne Eintrag (Bau-Skripte, interne Aenderungen) erscheinen nicht: was
Nutzer nicht merken, gehoert nicht in die Aktualisierungsverwaltung.
"""
import glob
import hashlib
import json
import os
import re
import signal
import subprocess
import sys

WIE_VIELE = 8          # so viele Versionen mit Neuigkeiten zeigen
ZURUECK = 60           # so viele Commits zurueck danach suchen
HOECHSTENS = 16        # so viele Punkte insgesamt
LAENGE = 80            # hoechstens so viele Zeichen je Eintrag ("kurz und bündig")
LEER = "  \u00a0"      # Leerzeile: geschuetztes Leerzeichen, weil dpkg keine leeren Zeilen im Feld erlaubt

FEST = {
    "de": ("Neu", "Neu in dieser Version ({v}):", "Version {v}:",
           ["boskoop macht alte Macs wieder flott: Apfelmenü, Systemeinstellungen, Willkommenstour,",
            "Lupe, Vogelperspektive, Kontrollzentrum, Energiemodus, Akku-Limit und alles Weitere,",
            "was boskoop ausmacht. Deine eigenen Einstellungen bleiben bei jedem Update, wie sie sind."],
           "Alle Änderungen: https://github.com/miccitant/boskoop/commits/main",
           "Neues für deinen Mac · zum Lesen anklicken",
           "boskoop: Linux für alte Macs"),
    "en": ("New", "New in this version ({v}):", "Version {v}:",
           ["boskoop makes old Macs fast again: Apple menu, System Settings, welcome tour, Loupe,",
            "Bird's Eye, Control Centre, energy modes, battery limit and everything else that",
            "makes boskoop. Your own settings stay as they are with every update."],
           "All changes: https://github.com/miccitant/boskoop/commits/main",
           "What's new for your Mac · click to read",
           "boskoop: Linux for old Macs"),
}


def git(repo, *args):
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return ""


def lesen(pfad):
    """[(nummer oder None, {"de":..., "en":...}), ...] aus einer Datei in paket/neu."""
    aus, nummer = [], None
    with open(pfad, encoding="utf-8") as f:
        for zeile in f:
            zeile = zeile.strip()
            m = re.match(r"(version|de|en):\s*(.*)$", zeile)
            if not m or zeile.startswith("#"):
                continue
            art, text = m.group(1), " ".join(m.group(2).split())
            if art == "version":
                nummer = int(text) if text.isdigit() else None
            elif art == "de" and text:
                aus.append((nummer, {"de": text}))
            elif art == "en" and text and aus and "en" not in aus[-1][1]:
                aus[-1][1]["en"] = text
    return aus


def nach_nummer(repo, kopf):
    """{Baunummer: [eintrag, ...]} ueber alle Dateien in paket/neu."""
    # ein git-Aufruf fuer alle Dateien: der aelteste Commit, der sie angelegt hat, steht zuletzt und bleibt stehen
    angelegt_in, h = {}, ""
    for z in git(repo, "log", "--diff-filter=A", "--no-renames", "--format=commit %H", "--name-only", "--",
                 "paket/neu").splitlines():
        if z.startswith("commit "):
            h = z[7:]
        elif z:
            angelegt_in[z] = h
    nummern = {h: git(repo, "rev-list", "--count", h).strip() for h in set(angelegt_in.values())}
    eintraege = {}
    for pfad in sorted(glob.glob(os.path.join(repo, "paket", "neu", "*.txt"))):
        n = nummern.get(angelegt_in.get(os.path.relpath(pfad, repo).replace(os.sep, "/")), "")
        angelegt = int(n) if n.isdigit() else kopf      # noch nicht im Repo: gehoert zu dieser Version
        for nummer, e in lesen(pfad):
            eintraege.setdefault(nummer if nummer is not None else angelegt, []).append(e)
    return eintraege


def alle_json(repo):
    """[[Baunummer, deutsch, englisch], ...], neueste zuerst, je Zeile ein Eintrag."""
    kopf = git(repo, "rev-list", "--count", "HEAD").strip()
    e = nach_nummer(repo, int(kopf) if kopf.isdigit() else 0)
    return "[\n" + ",\n".join(json.dumps([n, x["de"], x.get("en", "")], ensure_ascii=False)
                              for n in sorted(e, reverse=True) for x in e[n]) + "\n]"


def sammeln(repo, version):
    """[(anzeige, [eintrag, ...]), ...], neueste Version zuerst. eintrag = {"de":..., "en":...}"""
    kopf = git(repo, "rev-list", "--count", "HEAD").strip()
    kopf = int(kopf) if kopf.isdigit() else 0
    basis = version.split("+")[0]
    # die letzten Commits: Nummer, Betreff, damalige Grundversion
    commits = {}
    for zeile in git(repo, "log", "--first-parent", "-n", str(ZURUECK), "--format=%H%x09%s").splitlines():
        h, _, betreff = zeile.partition("\t")
        n = git(repo, "rev-list", "--count", h).strip()
        if not n.isdigit():
            continue
        alt = git(repo, "show", f"{h}:paket/version").strip() or basis
        commits[int(n)] = (h, re.sub(r"\s*\(#\d+\)\s*$", "", betreff).strip(), alt)
    eintraege = nach_nummer(repo, kopf)
    aus, punkte = [], 0
    nummern = sorted(n for n in eintraege if n > kopf - ZURUECK)
    for n in sorted(nummern, reverse=True)[:WIE_VIELE]:
        liste = eintraege[n]
        if punkte >= HOECHSTENS:
            continue
        liste = liste[:HOECHSTENS - punkte]
        punkte += len(liste)
        anzeige = version if n == kopf else f"{commits[n][2] if n in commits else basis}+{n}"
        aus.append((anzeige, liste))
    return aus


def kurz(versionen, sprache):
    """Die Zeile fuer die Liste: immer kurz, damit mintupdate nichts abschneidet (ein schmales Fenster zeigt
    nur rund 50 Zeichen). Das Neue selbst steht im Reiter darunter."""
    return FEST[sprache][5 if versionen else 6]


def pruefen(repo):
    """Alle Eintraege in paket/neu: zu lang oder ohne englische Fassung? Gibt die Zahl der Fehler zurueck."""
    fehler = 0
    for pfad in sorted(glob.glob(os.path.join(repo, "paket", "neu", "*.txt"))):
        name = os.path.relpath(pfad, repo)
        for _, e in lesen(pfad):
            if "en" not in e:
                print(f"{name}: „en:“ fehlt zu: {e['de']}")
                fehler += 1
            for sprache, t in e.items():
                if len(t) > LAENGE:
                    print(f"{name}: {sprache} hat {len(t)} Zeichen (höchstens {LAENGE}), bitte kürzer: {t}")
                    fehler += 1
    print("Alle Einträge kurz und bündig." if not fehler else f"{fehler} Eintrag/Einträge zu lang oder unvollständig.")
    return fehler


def lang(versionen, sprache, aktuell=None):
    """Zeilen des langen Teils (ohne das fuehrende Leerzeichen des control-Formats)."""
    _, neu, davor, worum, alle, _, _ = FEST[sprache]
    # Zeilen mit zwei Leerzeichen davor bleiben, wie sie sind (kein Umbruch). Nach so einer Zeile macht "."
    # in python-apt (und damit in der Aktualisierungsverwaltung) keine Leerzeile; LEER macht eine.
    z = []
    for i, (v, liste) in enumerate(versionen):
        z.append((neu if i == 0 and v == aktuell else davor).format(v=v))
        z += [f"  • {e.get(sprache) or e['de']}" for e in liste]
        z.append(LEER)
    return z + worum + [".", alle]


def feld(name, versionen, sprache, aktuell=None):
    return "\n".join([f"{name}: {kurz(versionen, sprache)}"] + [f" {z}" for z in lang(versionen, sprache, aktuell)])


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)      # ... | head
    arg = sys.argv[1:]
    hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if arg[:1] == ["--pruefen"]:
        sys.exit(1 if pruefen(hier) else 0)
    if arg[:1] == ["--alle"]:
        print(alle_json(arg[1] if len(arg) > 1 else hier))
        return
    text = arg[:1] == ["--text"]
    if text:
        arg = arg[1:]
    if not arg:
        sys.exit(__doc__)
    version = arg[0]
    if text:
        sprache = arg[1] if len(arg) > 1 else "de"
        v = sammeln(hier, version)
        print(kurz(v, sprache), "\n")
        for z in lang(v, sprache, version):
            print("" if z in (".", LEER) else z)
        return
    v = sammeln(arg[1] if len(arg) > 1 else hier, version)
    # Description: unuebersetzt (steht in der Liste der Aktualisierungsverwaltung). Description-de muss dabei
    # sein: sonst naehme apt fuer deutsche Systeme die englische Fassung (Sprachen: de, dann en, dann keine).
    # Description-md5 gehoert zu jeder Version dazu: ohne das Feld legt apt die uebersetzten Beschreibungen
    # (Description-de/-en) aller Versionen im Pool zusammen und zeigt die der aeltesten, die es gerade
    # findet (die Aktualisierungsverwaltung zeigte so +205 statt +210). md5 wie apt: Feldinhalt + "\n".
    beschreibung = feld("Description", v, "de", version)
    print("Description-md5: " + hashlib.md5((beschreibung.split(": ", 1)[1] + "\n").encode("utf-8")).hexdigest())
    print(beschreibung)
    print(feld("Description-de", v, "de", version))
    print(feld("Description-en", v, "en", version))


if __name__ == "__main__":
    main()
