#!/usr/bin/env python3
"""Traegt in Toshy (~/.config/toshy/toshy_config.py) die Mac-Tasten der Bedienungshilfen ein.
Toshy: RC = ⌘, Alt = ⌥, Super = ⌃.  Die Ausgabe sind Kombinationen, die Xfce an boskoop-hilfen gibt
(siehe hilfen-konto).  Ausgabe nur mit F-Tasten und Esc: die liegen bei jedem Tastaturlayout gleich.
Nie Strg+Alt+F-Taste ausgeben: das wechselt in X auf eine Textkonsole.  Steht im Bereich "user_apps", den Toshy bei Updates behaelt.   --weg  nimmt es heraus."""
import glob
import os
import re
import sys

DATEI = os.path.expanduser("~/.config/toshy/toshy_config.py")
ANFANG = "# boskoop-hilfen: Anfang"
ENDE = "# boskoop-hilfen: Ende"


def taste_bekannt(name):
    """Nur Tasten eintragen, die Toshys Tastenliste kennt (eine unbekannte wuerde Toshy anhalten)."""
    for f in glob.glob(os.path.expanduser("~/.config/toshy/.venv/lib/python3*/site-packages/*/models/key.py")):
        try:
            if re.search(r"\n\s+%s\s*=" % re.escape(name), open(f, encoding="utf-8").read()):
                return True
        except OSError:
            pass
    return False


ZEILEN = [
    '    C("RC-F5"): C("Super-Alt-F5"),                 # ⌘F5 VoiceOver',
    '    C("Alt-RC-F5"): C("Shift-Super-Alt-F5"),        # ⌥⌘F5 Bedienungshilfen-Kurzbefehle',
    '    C("Alt-RC-8"): C("Super-Alt-F6"),              # ⌥⌘8 Zoom ein/aus',
    '    C("Alt-RC-Equal"): C("Super-Alt-F7"),          # ⌥⌘= vergroessern',
    '    C("Alt-RC-Right_Brace"): C("Super-Alt-F7"),   # ⌥⌘+ (deutsche Tastatur)',
    '    C("Alt-RC-Minus"): C("Super-Alt-F8"),          # ⌥⌘- verkleinern',
    '    C("Alt-RC-Slash"): C("Super-Alt-F8"),          # ⌥⌘- (deutsche Tastatur)',
    '    C("Super-Alt-RC-8"): C("Shift-Super-Alt-F6"),   # ⌃⌥⌘8 Farben umkehren',
    '    C("Alt-Esc"): C("Super-Alt-Esc"),              # ⌥Esc Text vorlesen',
]
# Auf MacBooks ist F5 ohne fn die Tastaturbeleuchtung: ⌘ mit dieser Taste soll auch gehen (wie am Mac)
if taste_bekannt("KBDILLUMDOWN"):
    ZEILEN += ['    C("RC-KBDILLUMDOWN"): C("Super-Alt-F5"),',
               '    C("Alt-RC-KBDILLUMDOWN"): C("Shift-Super-Alt-F5"),']
BLOCK = [ANFANG, 'keymap("boskoop: Bedienungshilfen", {'] + ZEILEN + \
        ['}, when = lambda ctx: cnfg.screen_has_focus)', ENDE]

if not os.path.exists(DATEI):
    print("Toshy ist in diesem Konto nicht eingerichtet, uebersprungen.")
    sys.exit(0)
with open(DATEI, encoding="utf-8") as f:
    zeilen = f.readlines()
nr = [i for i, z in enumerate(zeilen) if z.strip() in (ANFANG, ENDE)]
if len(nr) == 2:
    del zeilen[nr[0]:nr[1] + 1]
if "--weg" not in sys.argv:
    marke = [i for i, z in enumerate(zeilen) if "SLICE_MARK_START: user_apps" in z]
    if not marke:
        print("Toshy: Bereich user_apps nicht gefunden, Tasten nicht eingetragen.")
        sys.exit(1)
    z = zeilen[marke[0]]
    einzug = z[:len(z) - len(z.lstrip())]
    zeilen[marke[0] + 1:marke[0] + 1] = [einzug + b + "\n" for b in BLOCK]
neu = "".join(zeilen)
try:
    compile(neu, DATEI, "exec")
except SyntaxError as e:
    print("Toshy: Aenderung wuerde die Einstellung kaputt machen, nichts geaendert (%s)" % e)
    sys.exit(1)
with open(DATEI, "w", encoding="utf-8") as f:
    f.write(neu)
print("Toshy: Tasten der Bedienungshilfen %s." % ("entfernt" if "--weg" in sys.argv else "eingetragen"))
