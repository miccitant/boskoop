"""Hilfsskript: legt sprachen/<sprache>.po aus boskoop.pot an und traegt Uebersetzungen aus einer
Python-Datei mit einem Woerterbuch UEB = {msgid: msgstr oder (einzahl, mehrzahl)} ein.
Fehlende Eintraege bleiben leer. Aufruf: python3 -I sprachen/po-fuellen.py en uebersetzung.py"""
import os, re, runpy, sys, time
D = os.path.dirname(os.path.abspath(__file__))
sprache, quelle = sys.argv[1], sys.argv[2]
ueb = runpy.run_path(quelle)["UEB"]
pot = open(os.path.join(D, "boskoop.pot"), encoding="utf-8").read()


def unesc(s):
    return s.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def esc(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"')
    if "\n" in s.rstrip("\n") or len(s) > 70:
        teile = re.findall(r"[^\n]*\n|[^\n]+$", s)
        return '""\n' + "\n".join('"%s"' % t.replace("\n", "\\n") for t in teile)
    return '"%s"' % s.replace("\n", "\\n")


bloecke = pot.split("\n\n")
kopf = bloecke[0]
kopf = kopf.replace('"Language: \\n"', '"Language: %s\\n"' % sprache)
kopf = kopf.replace("CHARSET", "UTF-8").replace('"Plural-Forms: nplurals=INTEGER; plural=EXPRESSION;\\n"',
                                                  '"Plural-Forms: nplurals=2; plural=(n != 1);\\n"')
kopf = re.sub(r"^#, fuzzy\n", "", kopf, flags=re.M)
jetzt = time.strftime("%Y-%m-%d %H:%M%z")
kopf = re.sub(r'"PO-Revision-Date: [^"]*"', '"PO-Revision-Date: %s\\\\n"' % jetzt, kopf)
kopf = re.sub(r'"Last-Translator: [^"]*"', '"Last-Translator: boskoop\\\\n"', kopf)
kopf = re.sub(r'"Language-Team: [^"]*"', '"Language-Team: boskoop\\\\n"', kopf)
kopf = re.sub(r"^# SOME DESCRIPTIVE TITLE.*\n# Copyright.*\n# This file.*\n# FIRST AUTHOR.*\n",
              "# boskoop: %s translation.\n# This file is distributed under the same license as boskoop (GPL-3.0).\n" % sprache, kopf, flags=re.M)
aus, fehlt = [kopf], []
for b in bloecke[1:]:
    if not b.strip():
        continue
    def feld(name):
        m = re.search(r"^%s ((?:\".*\"\n?)+)" % name, b + "\n", re.M)
        return unesc("".join(re.findall(r'"(.*)"', m.group(1)))) if m else None
    mid, mpl = feld("msgid"), feld("msgid_plural")
    kommentare = "\n".join(z for z in b.splitlines() if z.startswith("#"))
    u = ueb.get(mid)
    if u is None:
        fehlt.append(mid)
    teil = (kommentare + "\n" if kommentare else "") + "msgid " + esc(mid) + "\n"
    if mpl is not None:
        e, m = u if isinstance(u, tuple) else ("", "")
        teil += "msgid_plural " + esc(mpl) + "\nmsgstr[0] " + esc(e) + "\nmsgstr[1] " + esc(m)
    else:
        teil += "msgstr " + esc(u or "")
    aus.append(teil)
open(os.path.join(D, sprache + ".po"), "w", encoding="utf-8").write("\n\n".join(aus) + "\n")
print("fehlend:", len(fehlt))
for f in fehlt:
    print("  ", repr(f))
