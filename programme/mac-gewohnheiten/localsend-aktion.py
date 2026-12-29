#!/usr/bin/env python3
"""Fuegt der Spuernase (Thunar) und dem Schreibtisch das Rechtsklick-Untermenue "Teilen" hinzu, wie am Mac:
Mail, Brieftaube (LocalSend), iPhone per QR-Code. Eigene Aktionen des Kontos bleiben, wie sie sind.
  localsend-aktion.py ~/.config/Thunar/uca.xml [--weg]"""
import os
import re
import sys

# Der Name eines Untermenues kennt in Thunar keine Uebersetzung, darum entscheidet die Sprache des Kontos
SPRACHE = next((os.environ[v] for v in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(v)), "")
if not SPRACHE:         # ohne Sitzung eingerichtet: Sprache des Systems
    try:
        with open("/etc/default/locale", encoding="utf-8") as f:
            SPRACHE = "".join(z.split("=", 1)[1].strip().strip('"') for z in f if z.startswith("LANG="))
    except OSError:
        pass
MENUE = "Teilen" if SPRACHE.startswith("de") else "Share"

# Kennung, Symbol, Weg, Name en/de, Beschreibung en/de
WEGE = [
    ("boskoop-teilen-mail-1", "thunderbird", "mail", "Mail", "Mail",
     "New e-mail with the selected items attached", "Neue E-Mail mit den gewählten Objekten als Anhang"),
    ("boskoop-localsend-1", "org.localsend.localsend_app", "brieftaube", "Carrier Pigeon", "Brieftaube",
     "Send to an iPhone, iPad, Mac or PC nearby", "An ein iPhone, iPad, einen Mac oder PC in der Nähe schicken"),
    ("boskoop-brieftaube-iphone-1", "boskoop-brieftaube-iphone", "iphone", "iPhone (QR code)", "iPhone (QR-Code)",
     "Scan the QR code with the iPhone camera, no app needed",
     "QR-Code mit der iPhone-Kamera scannen, keine App nötig"),
]


def aktion(kennung, symbol, weg, en, de, ben, bde):
    return ("<action>\n\t<icon>%s</icon>\n\t<name>%s</name>\n\t<name xml:lang=\"de\">%s</name>\n"
            "\t<submenu>%s</submenu>\n\t<unique-id>%s</unique-id>\n\t<command>boskoop-teilen %s %%F</command>\n"
            "\t<description>%s</description>\n\t<description xml:lang=\"de\">%s</description>\n"
            "\t<range></range>\n\t<patterns>*</patterns>\n\t<directories/>\n\t<audio-files/>\n\t<image-files/>\n"
            "\t<other-files/>\n\t<text-files/>\n\t<video-files/>\n</action>\n"
            ) % (symbol, en, de, MENUE, kennung, weg, ben, bde)


pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    xml = f.read()
for w in WEGE:
    xml = re.sub(r"<action>(?:(?!</action>).)*<unique-id>" + w[0] + r"</unique-id>.*?</action>\n?", "", xml, flags=re.S)
if "--weg" not in sys.argv:
    neu = "".join(aktion(*w) for w in WEGE)
    # wie am Mac direkt ueber den Tags, sonst ans Ende
    tags = re.search(r"<action>(?:(?!</action>).)*<unique-id>boskoop-tag-", xml, flags=re.S)
    stelle = tags.start() if tags else xml.rfind("</actions>")
    if stelle >= 0:
        xml = xml[:stelle] + neu + xml[stelle:]
with open(pfad, "w", encoding="utf-8") as f:
    f.write(xml)
