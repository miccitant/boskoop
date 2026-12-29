#!/usr/bin/env python3
"""Baut daten/feiertage.zip: gesetzliche Feiertage aller Länder und Regionen, damit die App dafür kein Internet braucht.

  pip install holidays babel && python3 programme/kalender/quelle/feiertage-machen.py [VON BIS]

Quelle ist das Python-Paket „holidays“ (MIT-Lizenz). Einmal im Jahr neu laufen lassen: Gesetze ändern sich.
Im Archiv: index.json {"stand", "von", "bis", "laender": {"AT": "Österreich|Austria"}} und je Land AT.json:
  r  {"9": "Wien"}                                Regionen
  t  ["Neujahr|Neujahr|New Year's Day", …]        Namen: Landessprache, Deutsch, Englisch
  d  {"2026": [[Tag im Jahr, Nummer in t], …]}    im ganzen Land
  x  {"9": {"2026": [[was dazukommt], [Tage, die wegfallen]]}}   je Region"""
import datetime
import json
import os
import sys
import warnings
import zipfile

import babel
import holidays
from holidays.registry import COUNTRIES

warnings.simplefilter("ignore")
LAND = [babel.Locale(x).territories for x in ("de", "en")]
VON, BIS = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (2024, 2040)
jahre = range(VON, BIS + 1)
ZIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "daten", "feiertage.zip")


def holen(code, region, sprache):
    try:
        return dict(holidays.country_holidays(code, subdiv=region, years=jahre, language=sprache).items())
    except Exception:       # noqa: BLE001 - manche Länder kennen die Sprache nicht
        return None


laender = {}
for modul, namen in COUNTRIES.items():
    klasse, code = namen[0], namen[1]
    K = getattr(holidays, klasse)
    sprachen = K.supported_languages or ()
    de = next((s for s in sprachen if s.startswith("de")), None)
    en = next((s for s in sprachen if s == "en_US"), None) or next((s for s in sprachen if s.startswith("en")), None)
    texte, nummer = [], {}

    def tage(region):
        a = holen(code, region, None)
        if a is None:
            return None
        d = holen(code, region, de) if de else None
        e = holen(code, region, en) if en else None
        aus = {}
        for tag, name in a.items():
            t = "|".join(x.replace("|", "/").replace("; ", ", ") for x in (name, (d or {}).get(tag, "") or "", (e or {}).get(tag, "") or ""))
            if t not in nummer:
                nummer[t] = len(texte)
                texte.append(t)
            aus.setdefault(str(tag.year), []).append([tag.timetuple().tm_yday, nummer[t]])
        return {j: sorted(x) for j, x in aus.items() if int(j) in jahre}
    grund = tage(None)
    if not grund:
        continue
    regionen, extra = {}, {}
    kurz = {}           # der längste Name ist der volle (Wien, nicht W)
    for lang, k in (getattr(K, "subdivisions_aliases", None) or {}).items():
        if len(lang) > len(kurz.get(k, "")):
            kurz[k] = lang
    for r in K.subdivisions or ():
        t = tage(r)
        if t is None:
            continue
        regionen[r] = kurz.get(r, r)
        ab = {}
        for j in map(str, jahre):
            g, x = {tuple(q) for q in grund.get(j, [])}, {tuple(q) for q in t.get(j, [])}
            if g != x:
                ab[j] = [sorted(x - g), sorted(q[0] for q in g - x)]
        extra[r] = ab
    name = "|".join(x.get(code, klasse) for x in LAND)
    laender[code] = {"e": name, "r": regionen, "t": texte, "d": grund, "x": extra}
os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
with zipfile.ZipFile(ZIEL, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    def dazu(name, inhalt):
        z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), json.dumps(inhalt, ensure_ascii=False, separators=(",", ":"), sort_keys=True),
                   zipfile.ZIP_DEFLATED, 9)
    dazu("index.json", {"stand": datetime.date.today().isoformat(), "quelle": "holidays " + holidays.__version__, "von": VON, "bis": BIS,
                        "laender": {c: x.pop("e") for c, x in laender.items()}})
    for code, x in laender.items():
        dazu(code + ".json", x)
print(len(laender), "Länder,", os.path.getsize(ZIEL) // 1024, "KB")
