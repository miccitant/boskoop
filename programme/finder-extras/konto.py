#!/usr/bin/env python3
"""Finder-Extras fuer ein Konto: Rechtsklick "Komprimieren" und Anzahl der Objekte als Ordnergroesse.
  konto.py UCA.XML THUNAR.XML [--weg]   (fehlende Dateien werden angelegt bzw. uebersprungen)"""
import os, re, sys

AKTION = """<action>
	<icon>package-x-generic</icon>
	<name>Compress</name>
	<name xml:lang="de">Komprimieren</name>
	<submenu></submenu>
	<unique-id>boskoop-komprimieren-1</unique-id>
	<command>boskoop-komprimieren %F</command>
	<description>Make a .zip next to the selected items, like the Finder</description>
	<description xml:lang="de">Eine .zip-Datei neben den gewählten Objekten anlegen, wie im Finder</description>
	<range></range>
	<patterns>*</patterns>
	<directories/>
	<audio-files/>
	<image-files/>
	<other-files/>
	<text-files/>
	<video-files/>
</action>
"""
if os.environ.get("LANG", "").startswith("de"):
    AKTION = re.sub(r"\t<(name|description)>([^<]*)</\1>\n\t<\1 xml:lang=\"de\">([^<]*)</\1>",
                    r'\t<\1>\3</\1>\n\t<\1 xml:lang="en">\2</\1>', AKTION)
weg = "--weg" in sys.argv
uca, thunar = sys.argv[1], sys.argv[2]



def vorlage():
    """Thunar liest die eigene uca.xml statt der des Systems, sobald es sie gibt. Eine neue nur mit "Komprimieren"
    nahm deshalb die Standard-Aktionen (z. B. "Terminal hier oeffnen") weg - auch nach zurueck.sh. Darum wie
    mac-programme/programme-konto erst die Vorlage des Systems nehmen."""
    dirs = (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg/xdg-xfce:/etc/xdg").split(":") + ["/etc/skel/.config"]
    for d in dirs:
        try:
            return open(os.path.join(d, "Thunar", "uca.xml"), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            pass
    return '<?xml version="1.0" encoding="UTF-8"?>\n<actions>\n</actions>\n'


if os.path.exists(uca) or not weg:
    xml = open(uca, encoding="utf-8").read() if os.path.exists(uca) else vorlage()
    xml = re.sub(r"<action>(?:(?!</action>).)*?boskoop-komprimieren-1.*?</action>\n?", "", xml, flags=re.S)
    if not weg:
        xml = xml.replace("</actions>", AKTION + "</actions>")
    os.makedirs(os.path.dirname(uca), exist_ok=True)
    open(uca, "w", encoding="utf-8").write(xml)

# Ordner zeigen in der Liste die Anzahl der Objekte statt "4,0 KiB" (nur lokale Ordner, schont alte Platten)
if os.path.exists(thunar):
    xml = open(thunar, encoding="utf-8").read()
    xml = re.sub(r'\s*<property name="misc-folder-item-count"[^>]*/>', "", xml)
    if not weg:
        xml = xml.replace("</channel>", '  <property name="misc-folder-item-count" type="string" value="THUNAR_FOLDER_ITEM_COUNT_ONLY_LOCAL"/>\n</channel>')
    open(thunar, "w", encoding="utf-8").write(xml)
