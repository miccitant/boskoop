#!/usr/bin/env python3
"""Fuegt dem Finder (Thunar) den Rechtsklick "Mit LocalSend senden" hinzu (AirDrop-Ersatz).
  localsend-aktion.py ~/.config/Thunar/uca.xml [--weg]"""
import re
import sys

AKTION = """<action>
	<icon>localsend</icon>
	<name>Send with LocalSend (like AirDrop)</name>
	<name xml:lang="de">Mit LocalSend senden (wie AirDrop)</name>
	<submenu></submenu>
	<unique-id>boskoop-localsend-1</unique-id>
	<command>flatpak run org.localsend.localsend_app %F</command>
	<description>Send to an iPhone, iPad, Mac or PC nearby</description>
	<description xml:lang="de">An ein iPhone, iPad, einen Mac oder PC in der Nähe schicken</description>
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
pfad = sys.argv[1]
with open(pfad, encoding="utf-8") as f:
    xml = f.read()
xml = re.sub(r"<action>(?:(?!</action>).)*boskoop-localsend-1.*?</action>\n?", "", xml, flags=re.S)
if "--weg" not in sys.argv:
    xml = xml.replace("</actions>", AKTION + "</actions>")
with open(pfad, "w", encoding="utf-8") as f:
    f.write(xml)
