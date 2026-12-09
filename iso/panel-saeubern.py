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
# Knopf oben links: Apfel-Menue wie am Mac (eigenes Menueprogramm hinter einem Starter), statt Whisker-Menue
import os, shutil
for plugins in r.findall("property"):
    if plugins.get("name") != "plugins": continue
    for pl in plugins.findall("property"):
        if pl.get("value") not in ("whiskermenu", "applicationsmenu", "launcher"): continue
        items = [v.get("value") for c in pl.findall("property") if c.get("name") == "items" for v in c]
        if pl.get("value") == "launcher" and "boskoop-apfelmenue.desktop" not in items: continue
        for c in list(pl): pl.remove(c)
        pl.set("type", "string"); pl.set("value", "launcher")
        it = ET.SubElement(pl, "property", name="items", type="array")
        ET.SubElement(it, "value", type="string", value="boskoop-apfelmenue.desktop")
        for n, v in (("disable-tooltips", "true"), ("show-label", "false"), ("move-first", "false")):
            ET.SubElement(pl, "property", name=n, type="bool", value=v)
        starter = os.path.join(os.path.dirname(p), "..", "..", "panel", "launcher-" + pl.get("name").split("-")[-1])
        os.makedirs(starter, exist_ok=True)
        for alt in os.listdir(starter): os.remove(os.path.join(starter, alt))
        quelle = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "programme", "apfelmenue", "boskoop-apfelmenue.desktop")
        shutil.copy(quelle, os.path.join(starter, "boskoop-apfelmenue.desktop"))
        break
for parent in r.iter("property"):
    for c in list(parent):
        if c.get("name") == "recent": parent.remove(c)
t.write(p, encoding="UTF-8", xml_declaration=True)
