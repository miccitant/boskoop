#!/usr/bin/env python3
"""Rechtsklick auf den Schreibtisch: "Widgets bearbeiten ..." wie am Mac. Der Schreibtisch (xfdesktop) zeigt dieselben
Benutzerdefinierten Aktionen wie Thunar; das Muster ist der Name des Schreibtisch-Ordners, darum steht der Eintrag nur dort.
  rechtsklick.py ~/.config/Thunar/uca.xml [--weg]"""
import os
import re
import subprocess
import sys

KENNUNG = "boskoop-widgets-1"
namen = ["Schreibtisch", "Desktop"]
try:
    eigen = os.path.basename(subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip().rstrip("/"))
    if eigen and eigen not in namen and eigen != os.path.basename(os.path.expanduser("~")) and not re.search(r"[;*?\\[\\]&<>]", eigen):
        namen.append(eigen)
except (OSError, subprocess.SubprocessError):
    pass
AKTION = """<action>
\t<icon>boskoop-fensterbrett</icon>
\t<name>Edit Widgets …</name>
\t<name xml:lang="de">Widgets bearbeiten …</name>
\t<submenu></submenu>
\t<unique-id>%s</unique-id>
\t<command>boskoop-fensterbrett --bibliothek</command>
\t<description>Add clocks, weather, photos and more to the desktop</description>
\t<description xml:lang="de">Uhren, Wetter, Fotos und mehr auf den Schreibtisch legen</description>
\t<range></range>
\t<patterns>%s</patterns>
\t<directories/>
</action>
""" % (KENNUNG, ";".join(namen))

pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    xml = f.read()
xml = re.sub(r"<action>(?:(?!</action>).)*<unique-id>" + KENNUNG + r"</unique-id>.*?</action>\n?", "", xml, flags=re.S)
stelle = xml.find("<action>")
if stelle < 0:
    stelle = xml.rfind("</actions>")
if "--weg" not in sys.argv and stelle >= 0:
    xml = xml[:stelle] + AKTION + xml[stelle:]
with open(pfad + ".neu", "w", encoding="utf-8") as f:
    f.write(xml)
os.replace(pfad + ".neu", pfad)
