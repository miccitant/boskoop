#!/usr/bin/env python3
"""Rechtsklick im Finder (Thunar) auf PDFs: Seiten ordnen/zusammenfuegen und Unterschreiben/Markieren.
  pdf-aktionen.py ~/.config/Thunar/uca.xml [--weg]"""
import os
import re
import sys

AKTIONEN = """<action>
	<icon>com.github.jeromerobert.pdfarranger</icon>
	<name>Arrange or merge pages</name>
	<name xml:lang="de">Seiten ordnen oder zusammenfügen</name>
	<submenu></submenu>
	<unique-id>boskoop-pdf-seiten-1</unique-id>
	<command>pdfarranger %F</command>
	<description>Move, rotate, delete pages or merge several PDFs</description>
	<description xml:lang="de">Seiten verschieben, drehen, löschen oder mehrere PDFs zusammenfügen</description>
	<range></range>
	<patterns>*.pdf;*.PDF</patterns>
	<other-files/>
</action>
<action>
	<icon>com.github.xournalpp.xournalpp</icon>
	<name>Sign or mark up</name>
	<name xml:lang="de">Unterschreiben oder markieren</name>
	<submenu></submenu>
	<unique-id>boskoop-pdf-unterschreiben-1</unique-id>
	<command>xournalpp %f</command>
	<description>Write, draw or sign on the PDF, then File → Export as PDF</description>
	<description xml:lang="de">Auf das PDF schreiben, zeichnen oder unterschreiben, dann Datei → Als PDF exportieren</description>
	<range>1-1</range>
	<patterns>*.pdf;*.PDF</patterns>
	<other-files/>
</action>
"""
# Thunar zeigt sonst teils den Namen ohne Sprachangabe: Hauptname in der Sprache des Kontos
if os.environ.get("LANG", "").startswith("de"):
    AKTIONEN = re.sub(r"\t<(name|description)>([^<]*)</\1>\n\t<\1 xml:lang=\"de\">([^<]*)</\1>",
                      r'\t<\1>\3</\1>\n\t<\1 xml:lang="en">\2</\1>', AKTIONEN)
pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    xml = f.read()
xml = re.sub(r"<action>(?:(?!</action>).)*boskoop-pdf-(?:seiten|unterschreiben)-1.*?</action>\n?", "", xml, flags=re.S)
if "--weg" not in sys.argv:
    xml = xml.replace("</actions>", AKTIONEN + "</actions>")
with open(pfad, "w", encoding="utf-8") as f:
    f.write(xml)
