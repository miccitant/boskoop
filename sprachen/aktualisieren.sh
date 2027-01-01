#!/bin/sh
# Sammelt alle Texte der boskoop-Programme in sprachen/boskoop.pot und gleicht die
# Uebersetzungen (sprachen/*.po) damit ab. Braucht das Paket "gettext" (sudo apt install gettext).
# Collects all texts of the boskoop programs into sprachen/boskoop.pot and merges the
# translations (sprachen/*.po). Needs the "gettext" package.
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
cd "$C"
xgettext --language=Python --from-code=UTF-8 --keyword=_ --keyword=N_:1,2 --keyword=C_:1c,2 --keyword=anz:2,3 \
    --add-comments=Hinweis: --sort-by-file --package-name=boskoop --msgid-bugs-address="https://github.com/miccitant/boskoop/issues" \
    -o sprachen/boskoop.pot \
    programme/willkommen/willkommen programme/daten-uebernehmen/daten-uebernehmen programme/akku-limit/akku-limit-gui \
    programme/leise/leise-power programme/leise/leise-leiste programme/apfelmenue/boskoop-apfel programme/apfelmenue/boskoop-apfelmenue \
    programme/mac-gewohnheiten/spotlight/boskoop-spotlight programme/obstkorb/boskoop-obstkorb programme/mac-gewohnheiten/uebersicht/boskoop-uebersicht \
    programme/mac-gewohnheiten/mission-control/boskoop-ecken-einstellen \
    programme/systemeinstellungen/boskoop-einstellungen \
    programme/mac-lieblinge/diktat/boskoop-diktat programme/mac-lieblinge/tags/boskoop-tags programme/nachschlagen/boskoop-nachschlagen \
    programme/fremde-programme/boskoop-fremdes-programm programme/fremde-programme/boskoop-appimage programme/fremde-programme/boskoop-flatpak programme/fremde-programme/boskoop-installieren programme/papierkorb/boskoop-papierkorb-leeren programme/iphone-fotos/boskoop-iphone-fotos programme/brieftaube/boskoop-brieftaube-iphone programme/mac-gewohnheiten/bildschirmfoto/boskoop-aufnahme programme/mac-gewohnheiten/bildschirmfoto/boskoop-markieren programme/appstore/boskoop-appstore programme/besser/boskoop-rettung programme/zeitplan/boskoop-schlafenszeit programme/fensterbrett/fensterbrett/*.py programme/aufraeumen/boskoop-aufraeumen \
    programme/bedienungshilfen/boskoop-hilfen programme/bedienungshilfen/boskoop-untertitel \
    programme/pfluecker/boskoop-pfluecker programme/pfluecker/pfluecker_laden.py \
    programme/obstkorb/boskoop-programm-entfernen programme/obstkorb/programme_entfernen.py \
    programme/mac-skalierung/keepassxc-schluessel programme/schaukasten/schaukasten/*.py \
    programme/knipskiste/knipskiste/*.py programme/kino/kino/*.py programme/notizen/notizen/*.py programme/nachrichten/nachrichten/*.py programme/kalender/kalender/*.py programme/softwareupdate/boskoop-softwareupdate \
    programme/firewall-frage/boskoop-firewall-frage programme/teilen/boskoop-teilen programme/zwischenablage/boskoop-iphone-kopieren programme/sammelalbum/sammelalbum/*.py programme/knopfpresse/knopfpresse/*.py
# C-Programme (Kontrollzentrum, Mitteilungszentrale, Emoji) dazu
xgettext --language=C --from-code=UTF-8 --keyword=_ --keyword=N_ --join-existing --sort-by-file \
    --package-name=boskoop -o sprachen/boskoop.pot \
    programme/mac-lieblinge/zentrale/boskoop-kontrollzentrum.c programme/mac-lieblinge/zentrale/boskoop-mitteilungen.c \
    programme/mac-lieblinge/emoji/boskoop-emoji.c programme/mac-lieblinge/hud/boskoop-hud.c \
    programme/passwort/boskoop-passwort.c programme/leisten-menues/ton.h programme/leisten-menues/akku.h programme/leisten-menues/bt.h programme/leisten-menues/wlan.h programme/leisten-menues/leiste.c \
    programme/thunar-blass/texte.h
# Shell-Skripte (gettext "...") dazu
xgettext --language=Shell --from-code=UTF-8 --join-existing --sort-by-file --package-name=boskoop \
    -o sprachen/boskoop.pot programme/abstimmung/boskoop-speicherhinweis
for po in sprachen/*.po; do
    [ -f "$po" ] || continue
    msgmerge --quiet --update --backup=none --no-fuzzy-matching "$po" sprachen/boskoop.pot
    printf '%s: ' "$po"; msgfmt --check --statistics -o /dev/null "$po"
done
