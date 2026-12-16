#!/bin/sh
# boskoops Diashow in den Installer bauen: ersetzt Linux Mints Folien (ubiquity-slideshow-mint).
#   sh iso/diashow/einbauen.sh ZIEL     ZIEL = .../usr/share/ubiquity-slideshow (im entpackten ISO-System)
# Laeuft beim ISO-Bau (iso-bauen.sh). Der Installer laedt ZIEL/slides/index.html#?locale=xx;
# slideshow.conf (Groesse) bleibt die von Mint, die Seite passt sich an.
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
Z=${1:?Zielordner fehlt}
[ -d "$Z" ] || { echo "HINWEIS: $Z fehlt, Installer-Diashow bleibt die von Mint"; exit 0; }
rm -rf "$Z/slides"
mkdir -p "$Z/slides/bilder"
install -m 644 "$C/iso/diashow/index.html" "$C/iso/diashow/diashow.css" "$Z/slides/"
# Der Installer schaut in slides/l10n/, welche Sprachen es gibt, und gibt sonst "C" weiter (= Englisch)
for s in de en; do mkdir -p "$Z/slides/l10n/$s"; printf 'boskoop: Texte stehen in index.html\n' > "$Z/slides/l10n/$s/LIESMICH"; done
P=$C/programme/pixel-symbole/symbole
for b in programme missioncontrol suche browser mail fotos text appladen aktualisierung passwoerter \
         zeitmaschine aktivitaet festplatten teilen; do
    install -m 644 "$P/$b.svg" "$Z/slides/bilder/$b.svg"
done
install -m 644 "$P/kalender/16.svg" "$Z/slides/bilder/kalender.svg"
install -m 644 "$C/programme/finder-symbol/boskoop-finder.svg" "$Z/slides/bilder/spuernase.svg"
install -m 644 "$C/iso/boskoop-apfel.svg" "$Z/slides/bilder/apfel.svg"
install -m 644 "$C/iso/boskoop-zeichen.svg" "$Z/slides/bilder/boskoop-zeichen.svg"
# jedes Bild, das die Seite nennt (bilder: [...]), muss da sein
fehlt=$(sed -n 's/.*bilder: \[\([^]]*\)\].*/\1/p' "$C/iso/diashow/index.html" | tr ',' '\n' | tr -d '" ' | sort -u |
        while read -r b; do [ -f "$Z/slides/bilder/$b.svg" ] || echo "$b"; done)
[ -z "$fehlt" ] || { echo "HINWEIS: Diashow-Bilder fehlen: $fehlt"; exit 1; }
echo "Installer-Diashow: boskoop ($(ls "$Z/slides/bilder" | wc -l) Bilder)"
