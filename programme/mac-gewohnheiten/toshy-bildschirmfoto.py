#!/usr/bin/env python3
"""Traegt in Toshy (~/.config/toshy/toshy_config.py) die Mac-Tasten fuer Bildschirmfotos ein:
⇧⌘3 -> Print, ⇧⌘4 -> Shift+Print, ⇧⌘5 -> Ctrl+Print (Xfce startet damit boskoop-bildschirmfoto),
dazu die Finder-Tasten auf dem Schreibtisch (xfdesktop, Toshy kennt ihn nicht als Dateiverwaltung):
⌘⌫ in den Papierkorb, ⌘↓ oeffnen.
Steht im Bereich "user_apps", den Toshy bei Updates behaelt.   --weg  nimmt es wieder heraus."""
import os
import sys

DATEI = os.path.expanduser("~/.config/toshy/toshy_config.py")
ANFANG = "# boskoop-bildschirmfoto: Anfang"
ENDE = "# boskoop-bildschirmfoto: Ende"
BLOCK = [ANFANG,
         'keymap("boskoop: Bildschirmfotos wie am Mac", {',
         '    C("RC-Shift-Key_3"): C("Print"),          # ganzer Bildschirm auf den Schreibtisch',
         '    C("RC-Shift-Key_4"): C("Shift-Print"),    # Bereich',
         '    C("RC-Shift-Key_5"): C("C-Print"),        # Fenster mit allen Moeglichkeiten',
         '}, when = lambda ctx: cnfg.screen_has_focus)',
         'keymap("boskoop: Schreibtisch wie der Finder", {',
         '    C("RC-Backspace"): C("Delete"),          # in den Papierkorb',
         '    C("RC-Down"): C("Enter"),                # oeffnen',
         '}, when = matchProps(clas="^xfdesktop$"))',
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
        print("Toshy: Bereich user_apps nicht gefunden, Bildschirmfoto-Tasten nicht eingetragen.")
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
print("Toshy: Bildschirmfoto-Tasten %s." % ("entfernt" if "--weg" in sys.argv else "eingetragen"))
