#!/usr/bin/env python3
"""Fuegt dem Finder (Thunar) das Rechtsklick-Untermenue "Tags" hinzu (farbige Tags wie am Mac).
  tags-aktion.py ~/.config/Thunar/uca.xml [--weg]"""
import re
import sys

FARBEN = [("rot", "Red", "Rot"), ("orange", "Orange", "Orange"), ("gelb", "Yellow", "Gelb"), ("gruen", "Green", "Grün"),
          ("blau", "Blue", "Blau"), ("lila", "Purple", "Lila"), ("grau", "Gray", "Grau"), ("keine", "No Tags", "Keine Tags")]
TYPEN = "\t<directories/>\n\t<audio-files/>\n\t<image-files/>\n\t<other-files/>\n\t<text-files/>\n\t<video-files/>\n"


def aktion(kurz, en, de):
    icon = "edit-clear" if kurz == "keine" else "boskoop-tag-" + kurz
    return ("<action>\n\t<icon>%s</icon>\n\t<name>%s</name>\n\t<name xml:lang=\"de\">%s</name>\n"
            "\t<submenu>Tags</submenu>\n\t<unique-id>boskoop-tag-%s</unique-id>\n\t<command>boskoop-tags %s %%F</command>\n"
            "\t<description>Mark with a colour like in the Mac Finder</description>\n"
            "\t<description xml:lang=\"de\">Farbig markieren wie im Mac-Finder</description>\n"
            "\t<range></range>\n\t<patterns>*</patterns>\n%s</action>\n") % (icon, en, de, kurz, kurz, TYPEN)


pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    xml = f.read()
xml = re.sub(r"<action>(?:(?!</action>).)*<unique-id>boskoop-tag-.*?</action>\n?", "", xml, flags=re.S)
if "--weg" not in sys.argv:
    xml = xml.replace("</actions>", "".join(aktion(*f) for f in FARBEN) + "</actions>")
with open(pfad, "w", encoding="utf-8") as f:
    f.write(xml)
