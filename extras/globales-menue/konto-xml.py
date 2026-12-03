#!/usr/bin/python3 -I
# Traegt das Menue-Plugin direkt in die xfconf-XML eines abgemeldeten Kontos ein (oder entfernt es).
# Aufruf: konto-xml.py <home> an|aus
import sys, xml.etree.ElementTree as ET
home, mode = sys.argv[1], sys.argv[2]
d = home + "/.config/xfce4/xfconf/xfce-perchannel-xml/"
PID = 15

def find(parent, name):
    for c in parent.findall("property"):
        if c.get("name") == name:
            return c
    return None

# Leiste
p = d + "xfce4-panel.xml"; t = ET.parse(p); r = t.getroot()
plugins = find(r, "plugins"); ids = find(find(find(r, "panels"), "panel-1"), "plugin-ids")
old = find(plugins, "plugin-%d" % PID)
if old is not None: plugins.remove(old)
for v in list(ids):
    if v.get("value") == str(PID): ids.remove(v)
if mode == "an":
    e = ET.SubElement(plugins, "property", name="plugin-%d" % PID, type="string", value="appmenu")
    ET.SubElement(e, "property", name="compact-mode", type="bool", value="false")
    ET.SubElement(e, "property", name="bold-application-name", type="bool", value="true")
    vals = [v.get("value") for v in ids]
    pos = vals.index("5") + 1 if "5" in vals else (vals.index("7") if "7" in vals else 1)
    nv = ET.Element("value", type="int", value=str(PID)); ids.insert(pos, nv)
ET.indent(t, "  "); t.write(p, encoding="UTF-8", xml_declaration=True)

# GTK-Einstellungen
p = d + "xsettings.xml"; t = ET.parse(p); r = t.getroot()
gtk = find(r, "Gtk")
if gtk is None: gtk = ET.SubElement(r, "property", name="Gtk", type="empty")
for n in ("ShellShowsMenubar", "ShellShowsAppmenu", "Modules"):
    o = find(gtk, n)
    if o is not None: gtk.remove(o)
if mode == "an":
    ET.SubElement(gtk, "property", name="ShellShowsMenubar", type="bool", value="true")
    ET.SubElement(gtk, "property", name="ShellShowsAppmenu", type="bool", value="true")
    ET.SubElement(gtk, "property", name="Modules", type="string", value="appmenu-gtk-module")
ET.indent(t, "  "); t.write(p, encoding="UTF-8", xml_declaration=True)
print("OK", home, mode)
