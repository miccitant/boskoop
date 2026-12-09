#!/usr/bin/env python3
"""Entfernt persoenliche Eintraege des Referenz-Kontos (Claude, Chrome, Verlauf ...) aus xfce4-panel.xml in /etc/skel."""
import sys, xml.etree.ElementTree as ET
p = sys.argv[1]
t = ET.parse(p); r = t.getroot()
FAV = ["firefox.desktop", "nemo.desktop", "thunar.desktop", "xfce4-terminal.desktop", "mintinstall.desktop",
       "org.keepassxc.KeePassXC.desktop", "pix.desktop", "org.gnome.Calculator.desktop", "willkommen.desktop"]
for prop in r.iter("property"):
    n = prop.get("name")
    if n == "favorites":
        for v in list(prop): prop.remove(v)
        for f in FAV: ET.SubElement(prop, "value", type="string", value=f)
    elif n in ("recent", "known-items", "known-legacy-items"):
        for v in list(prop): prop.remove(v)
    elif n == "known-players":
        prop.set("value", "")
# Knopf oben links: Apfel-Menue wie am Mac statt Whisker-Menue (siehe programme/apfelmenue)
APFEL = {"custom-menu": ("bool", "true"), "custom-menu-file": ("string", "/usr/share/boskoop/apfelmenue/apfelmenue.menu"),
         "button-icon": ("string", "boskoop-apfel"), "show-button-title": ("bool", "false"),
         "show-menu-icons": ("bool", "false"), "show-tooltips": ("bool", "false"), "show-generic-names": ("bool", "false")}
for plugins in r.findall("property"):
    if plugins.get("name") != "plugins": continue
    for pl in plugins.findall("property"):
        if pl.get("value") not in ("whiskermenu", "applicationsmenu"): continue
        for c in list(pl): pl.remove(c)
        pl.set("type", "string"); pl.set("value", "applicationsmenu")
        for n, (typ, v) in APFEL.items(): ET.SubElement(pl, "property", name=n, type=typ, value=v)
for parent in r.iter("property"):
    for c in list(parent):
        if c.get("name") == "recent": parent.remove(c)
t.write(p, encoding="UTF-8", xml_declaration=True)
