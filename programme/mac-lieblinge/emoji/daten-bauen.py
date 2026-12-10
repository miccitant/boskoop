#!/usr/bin/env python3
"""Baut emoji.tsv fuer boskoop-emoji aus den Unicode-Daten (emoji-test.txt + CLDR-Namen Deutsch/Englisch).
Nur noetig, wenn neue Emoji dazukommen sollen; emoji.tsv liegt fertig im Repo.
  python3 daten-bauen.py ORDNER     (ORDNER enthaelt emoji-test.txt, ann-de.json, ann-en.json, der-de.json, der-en.json)
Quellen: https://github.com/unicode-org/unicodetools (emoji-test.txt), https://github.com/unicode-org/cldr-json
(Lizenz: Unicode License v3, siehe THIRD-PARTY.md).
Zeilenformat: Gruppe <TAB> Emoji <TAB> deutscher Name|Stichwoerter <TAB> englischer Name|Stichwoerter"""
import json, os, sys

d = sys.argv[1]
def namen(sprache):
    n = {}
    for datei, schluessel in ((f"ann-{sprache}.json", "annotations"), (f"der-{sprache}.json", "annotationsDerived")):
        j = json.load(open(os.path.join(d, datei), encoding="utf-8"))
        for e, w in j[schluessel]["annotations"].items():
            n[e.replace("️", "")] = (w.get("tts", [""])[0], w.get("default", []))
    return n
de, en = namen("de"), namen("en")
gruppen = {"Smileys & Emotion": 0, "People & Body": 1, "Animals & Nature": 2, "Food & Drink": 3,
           "Travel & Places": 4, "Activities": 5, "Objects": 6, "Symbols": 7, "Flags": 8}
aus = []
gruppe = None
for z in open(os.path.join(d, "emoji-test.txt"), encoding="utf-8"):
    if z.startswith("# group:"):
        gruppe = gruppen.get(z.split(":", 1)[1].strip())
        continue
    if gruppe is None or z.startswith("#") or "; fully-qualified" not in z:
        continue
    cps = z.split(";")[0].split()
    # Hautfarben-Varianten weglassen (wie die Grundauswahl am Mac)
    if any(c in ("1F3FB", "1F3FC", "1F3FD", "1F3FE", "1F3FF") for c in cps):
        continue
    e = "".join(chr(int(c, 16)) for c in cps)
    k = e.replace("️", "")
    englisch = z.split("#", 1)[1].split(" ", 3)[-1].strip() if "#" in z else ""
    nd, wd = de.get(k, ("", []))
    ne, we = en.get(k, (englisch, []))
    sauber = lambda s: s.replace("\t", " ").replace("|", "/").replace("\n", " ")
    aus.append("%d\t%s\t%s|%s\t%s|%s" % (gruppe, e, sauber(nd or ne), sauber(" ".join(wd)), sauber(ne or englisch), sauber(" ".join(we))))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "emoji.tsv"), "w", encoding="utf-8").write("\n".join(aus) + "\n")
print(len(aus), "Emoji")
