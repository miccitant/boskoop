#!/usr/bin/env python3
"""Fuegt dem Finder (Thunar) die Rechtsklicks "Per Brieftaube senden" (LocalSend) und
"An iPhone schicken (QR-Code)" (boskoop-brieftaube-iphone, ohne App am iPhone) hinzu (AirDrop-Ersatz).
  localsend-aktion.py ~/.config/Thunar/uca.xml [--weg]"""
import re
import sys

AKTION = """<action>
	<icon>localsend</icon>
	<name>Send by Carrier Pigeon (LocalSend)</name>
	<name xml:lang="de">Per Brieftaube senden (LocalSend)</name>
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
IPHONE = """<action>
	<icon>phone</icon>
	<name>Send to iPhone (QR code)</name>
	<name xml:lang="de">An iPhone schicken (QR-Code)</name>
	<submenu></submenu>
	<unique-id>boskoop-brieftaube-iphone-1</unique-id>
	<command>boskoop-brieftaube-iphone --senden %F</command>
	<description>Scan the QR code with the iPhone camera, no app needed</description>
	<description xml:lang="de">QR-Code mit der iPhone-Kamera scannen, keine App nötig</description>
	<range></range>
	<patterns>*</patterns>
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
for kennung in ("boskoop-localsend-1", "boskoop-brieftaube-iphone-1"):
    xml = re.sub(r"<action>(?:(?!</action>).)*" + kennung + r".*?</action>\n?", "", xml, flags=re.S)
if "--weg" not in sys.argv:
    xml = xml.replace("</actions>", AKTION + IPHONE + "</actions>")
with open(pfad, "w", encoding="utf-8") as f:
    f.write(xml)
