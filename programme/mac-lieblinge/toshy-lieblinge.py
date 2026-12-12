#!/usr/bin/env python3
"""Traegt in Toshy (~/.config/toshy/toshy_config.py) Mac-Tasten der Mac-Lieblinge ein:
⌘` -> Super+Alt+` (boskoop-fensterwechsel), ⌃⌘ Leertaste und ⌃⌘F unveraendert an Xfce (Emoji, Vollbild),
⌘Q beendet Brave (wie Chrome, mit Alt+F4).
Steht im Bereich "user_apps", den Toshy bei Updates behaelt.   --weg  nimmt es wieder heraus."""
import os
import sys

DATEI = os.path.expanduser("~/.config/toshy/toshy_config.py")
ANFANG = "# boskoop-lieblinge: Anfang"
ENDE = "# boskoop-lieblinge: Ende"
BLOCK = [ANFANG,
         'keymap("boskoop: Mac-Lieblinge", {',
         '    C("RC-Grave"): C("Super-Alt-Grave"),              # ⌘` Fenster desselben Programms',
         '    C("Shift-RC-Grave"): C("Shift-Super-Alt-Grave"),  # ⇧⌘` rueckwaerts',
         '    C("Super-RC-Space"): C("Super-RC-Space"),         # ⌃⌘ Leertaste: Emoji',
         '    C("Super-RC-f"): C("Super-RC-f"),                 # ⌃⌘F: Vollbild',
         '}, when = lambda ctx: cnfg.screen_has_focus)',
         'keymap("boskoop: Brave mit Cmd+Q beenden", {',
         '    C("RC-q"): C("Alt-F4"),   # ⌘Q wie bei Chrome (Toshy schickt sonst Strg+Q, das Brave ignoriert)',
         '}, when = lambda ctx: cnfg.screen_has_focus and matchProps(clas=browsers_braveStr)(ctx))',
         ENDE]

if not os.path.exists(DATEI):
    print("Toshy ist in diesem Konto nicht eingerichtet, uebersprungen.")
    sys.exit(0)
with open(DATEI, encoding="utf-8") as f:
    zeilen = f.readlines()
# alten Block entfernen
nr = [i for i, z in enumerate(zeilen) if z.strip() in (ANFANG, ENDE)]
if len(nr) == 2:
    del zeilen[nr[0]:nr[1] + 1]
if "--weg" not in sys.argv:
    marke = [i for i, z in enumerate(zeilen) if "SLICE_MARK_START: user_apps" in z]
    if not marke:
        print("Toshy: Bereich user_apps nicht gefunden, Tasten nicht eingetragen.")
        sys.exit(1)
    z = zeilen[marke[0]]
    einzug = z[:len(z) - len(z.lstrip())]     # so weit eingerueckt wie die Markierung
    zeilen[marke[0] + 1:marke[0] + 1] = [einzug + b + "\n" for b in BLOCK]
neu = "".join(zeilen)
try:
    compile(neu, DATEI, "exec")
except SyntaxError as e:
    print("Toshy: Aenderung wuerde die Einstellung kaputt machen, nichts geaendert (%s)" % e)
    sys.exit(1)
with open(DATEI, "w", encoding="utf-8") as f:
    f.write(neu)
print("Toshy: Tasten der Mac-Lieblinge %s." % ("entfernt" if "--weg" in sys.argv else "eingetragen"))
