#!/usr/bin/env python3
"""Setzt in einer xfce4-panel.xml beim Whisker-Menue-Knopf das Symbol (button-icon).
Aufruf: knopf-setzen.py DATEI SYMBOL   (SYMBOL leer = Eintrag entfernen)
Gibt das bisherige Symbol aus (leer, wenn keins gesetzt war)."""
import sys, xml.etree.ElementTree as ET
pfad, symbol = sys.argv[1], sys.argv[2]
baum = ET.parse(pfad); wurzel = baum.getroot()
vorher = ""
for plugins in wurzel.findall("property"):
    if plugins.get("name") != "plugins":
        continue
    for p in plugins.findall("property"):
        if p.get("value") != "whiskermenu":
            continue
        alt = [c for c in p.findall("property") if c.get("name") == "button-icon"]
        for c in alt:
            vorher = c.get("value", "")
            p.remove(c)
        if symbol:
            ET.SubElement(p, "property", name="button-icon", type="string", value=symbol)
print(vorher)
baum.write(pfad, encoding="UTF-8", xml_declaration=True)
