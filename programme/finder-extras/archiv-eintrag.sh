#!/bin/sh
# "Archiv erstellen ..." (und "Hier entpacken"/"Entpacken nach ...") aus dem Rechtsklickmenue nehmen: dafuer gibt es
# in boskoop "Komprimieren" (zip ohne Rueckfrage, wie im Finder) und Doppelklick zum Auspacken.
# Die Erweiterung kommt mit Mints Paket thunar-archive-plugin und hat keine Einstellung zum Ausblenden; das Paket
# zu entfernen wuerde Mints Grundpaket mitnehmen. Darum legt dpkg-divert ihre Datei beiseite (bleibt bei Updates so).
#   sh archiv-eintrag.sh weg | zurueck      (als root)
A=$(dpkg-architecture -qDEB_HOST_MULTIARCH 2>/dev/null || gcc -dumpmachine 2>/dev/null || echo x86_64-linux-gnu)
D=/usr/lib/$A/thunarx-3/thunar-archive-plugin.so
B=/usr/lib/boskoop/thunarx-aus/thunar-archive-plugin.so
case "$1" in
    weg)
        dpkg-divert --list "$D" 2>/dev/null | grep -q boskoop && exit 0
        mkdir -p "${B%/*}"
        dpkg-divert --package boskoop --rename --divert "$B" --add "$D" >/dev/null ;;
    zurueck)
        dpkg-divert --list "$D" 2>/dev/null | grep -q boskoop || exit 0
        dpkg-divert --package boskoop --rename --remove "$D" >/dev/null
        rmdir "${B%/*}" 2>/dev/null ;;
    *) echo "Aufruf: sh archiv-eintrag.sh weg|zurueck"; exit 1 ;;
esac
exit 0
