#!/usr/bin/env python3
"""Nimmt aus den Xfce-Einstellungen in /etc/skel, was nur zum Referenz-Konto gehoert:
zweiter Bildschirm, gewaehlte Symbole und Toene, Fenstergroessen, Listen benutzter Programme, eigene Befehle.
  konto-saeubern.py ORDNER_xfce-perchannel-xml"""
import os, sys, xml.etree.ElementTree as ET
X = sys.argv[1]

def laden(name):
    p = os.path.join(X, name + ".xml")
    if not os.path.isfile(p): return None, None
    return p, ET.parse(p)

def kind(e, name):
    return next((c for c in e.findall("property") if c.get("name") == name), None) if e is not None else None

def pfad(e, *namen):
    for n in namen: e = kind(e, n)
    return e

def setzen(e, name, typ, wert):
    c = kind(e, name)
    if c is None: c = ET.SubElement(e, "property", name=name)
    for u in list(c): c.remove(u)
    c.set("type", typ); c.set("value", wert)

def weg(e, name):
    c = kind(e, name)
    if c is not None: e.remove(c)

def sichern(p, t): t.write(p, encoding="UTF-8", xml_declaration=True)

# reine Fenstergroessen und eigene Suchvorlieben
for n in ("catfish", "xfce4-settings-editor", "xfce4-settings-manager",
          # iPhone-Fotos: boskoop-nachruesten traegt den richtigen Befehl ein, wenn hier nichts steht
          "thunar-volman"):
    try: os.remove(os.path.join(X, n + ".xml"))
    except FileNotFoundError: pass

p, t = laden("xfce4-panel")
if t:   # Menueleisten weiterer Bildschirme (panel-101, plugin-10xx) legt boskoop-bildschirme bei Bedarf selbst an
    r = t.getroot(); panels = kind(r, "panels"); plugins = kind(r, "plugins")
    if panels is not None:
        for c in list(panels):
            if (c.tag == "value" and c.get("value") != "1") or (c.tag == "property" and c.get("name", "").startswith("panel-") and c.get("name") != "panel-1"):
                panels.remove(c)
    if plugins is not None:
        for c in list(plugins):
            nr = c.get("name", "").split("-")[-1]
            if nr.isdigit() and int(nr) >= 1000: plugins.remove(c)
    sichern(p, t)

p, t = laden("xfce4-desktop")
if t:   # Hintergruende angesteckter Bildschirme
    s = pfad(t.getroot(), "backdrop", "screen0")
    if s is not None:
        for c in list(s):
            n = c.get("name", "")
            if n.startswith("monitor") and not (n[7:].isdigit() or n[7:] in ("eDP-1", "eDP1", "LVDS-1", "LVDS1", "screen")): s.remove(c)
    l = kind(t.getroot(), "last")
    if l is not None: t.getroot().remove(l)
    sichern(p, t)

p, t = laden("xfce4-notifyd")
if t:   # welche Programme sich schon gemeldet haben
    a = kind(t.getroot(), "applications")
    if a is not None: t.getroot().remove(a)
    weg(t.getroot(), "do-not-disturb")   # "Nicht stoeren" war gerade an
    sichern(p, t)

p, t = laden("xfce4-appfinder")
if t:
    l = kind(t.getroot(), "last")
    if l is not None: t.getroot().remove(l)
    sichern(p, t)

p, t = laden("thunar")
if t:   # Ansicht, Spalten, Leiste und Fenster: Standard statt der letzten Wahl
    r = t.getroot()
    for c in list(r):
        if c.get("name", "").startswith("last-"): r.remove(c)
    setzen(r, "last-view", "string", "ThunarIconView")
    setzen(r, "last-icon-view-zoom-level", "string", "THUNAR_ZOOM_LEVEL_100_PERCENT")
    setzen(r, "last-separator-position", "int", "170")
    sichern(p, t)

p, t = laden("xsettings")
if t:   # Pixel-Symbole und boskoop-Toene ab Werk; die Akzentfarbe nimmt bundle-sammeln.sh heraus
    n = kind(t.getroot(), "Net")
    if n is not None:
        setzen(n, "IconThemeName", "string", "WhiteSur-dark")
        setzen(n, "SoundThemeName", "string", "boskoop")
    sichern(p, t)

p, t = laden("xfce4-power-manager")
if t:   # Deckel zu = Ruhezustand, auch am Netzteil (3 = nur sperren setzt boskoop-bildschirme am zweiten Bildschirm)
    m = kind(t.getroot(), "xfce4-power-manager")
    if m is not None:
        setzen(m, "lid-action-on-ac", "uint", "1")
        weg(m, "presentation-mode")      # "Wach halten" war gerade an
    sichern(p, t)
