#!/bin/sh
# Mac-Lieblinge fuer schon installierte Systeme (das ISO bringt sie mit), fuer ALLE Konten:
#   Kontrollzentrum, Mitteilungszentrale mit Widgets, Night Shift, Emoji (⌃⌘ Leertaste),
#   Diktieren (zweimal fn), ⌘Tab mit grossen Symbolen und ⌘`, Dock-Vergroesserung, farbige Tags im Finder,
#   Genie-Effekt und gruener Knopf = Vollbild (baut den Fenstermanager, ca. 5 Minuten).
#   sudo sh einrichten.sh          Rueckgaengig: sudo sh zurueck.sh
#   OHNE_GENIE=1 sudo sh einrichten.sh     ohne Fenstermanager-Umbau
#   OHNE_DIKTAT=1 sudo sh einrichten.sh    ohne Spracherkennung (spart ca. 90 MB Download)
D=$(cd "$(dirname "$0")" && pwd)
B=$(cd "$D/../.." && pwd)     # Repo-Ordner
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/mac-lieblinge
inst() { apt-get install -y -q --no-install-recommends "$@" >/dev/null 2>&1; }

echo "1/6 Programme bauen ..."
inst xfce4-genmon-plugin pavucontrol curl || echo "Hinweis: nicht alle Pakete installiert (kein Internet?)"
if ! sh "$D/bauen.sh" /usr/local/bin 2>/dev/null; then
    inst gcc libc6-dev pkg-config libpulse-dev libgtk-3-dev libx11-dev libxrandr-dev libxtst-dev libatspi2.0-dev
    sh "$D/bauen.sh" /usr/local/bin || { echo "Die Programme liessen sich nicht bauen."; exit 1; }
fi
install -m 755 "$D/diktat/boskoop-diktat" "$D/tags/boskoop-tags" /usr/local/bin/
install -Dm644 "$D/emoji/emoji.tsv" /usr/share/boskoop/emoji.tsv
install -Dm755 -t $S "$D/lieblinge-konto" "$D/toshy-lieblinge.py" "$D/tags/tags-aktion.py" "$D/hud/hud-konto"
for f in "$D"/symbole/boskoop-kontrollzentrum*.svg; do install -Dm644 "$f" /usr/local/share/icons/hicolor/scalable/apps/$(basename "$f"); done
for f in "$D"/tags/boskoop-tag-*.svg; do install -Dm644 "$f" /usr/local/share/icons/hicolor/scalable/emblems/$(basename "$f"); done
[ -f /usr/local/share/icons/hicolor/index.theme ] || cp /usr/share/icons/hicolor/index.theme /usr/local/share/icons/hicolor/ 2>/dev/null
gtk-update-icon-cache -q -f /usr/local/share/icons/hicolor 2>/dev/null || true
for f in boskoop-kontrollzentrum boskoop-nachtmodus boskoop-emoji boskoop-diktat; do
    install -Dm644 "$D/starter/$f.desktop" /usr/share/applications/$f.desktop
done
install -Dm644 "$D/starter/autostart-boskoop-nachtschicht.desktop" /etc/xdg/autostart/boskoop-nachtschicht.desktop
install -Dm644 "$D/starter/autostart-boskoop-diktat-taste.desktop" /etc/xdg/autostart/boskoop-diktat-taste.desktop
install -Dm644 "$D/zentrale/autostart-boskoop-zentrale-bereit.desktop" /etc/xdg/autostart/boskoop-zentrale-bereit.desktop
install -Dm644 "$D/zentrale/autostart-boskoop-aufnahmepunkt.desktop" /etc/xdg/autostart/boskoop-aufnahmepunkt.desktop
update-desktop-database -q /usr/share/applications 2>/dev/null || true

echo "2/6 Übersetzungen ..."
[ -f "$B/sprachen/mo-bauen.py" ] && python3 -I "$B/sprachen/mo-bauen.py" /usr/share/locale >/dev/null

echo "3/6 Diktieren (Spracherkennung ohne Internet) ..."
if [ -z "$OHNE_DIKTAT" ]; then sh "$D/diktat/einrichten.sh"; else echo "  übersprungen"; fi

echo "4/6 Konten ..."
sh "$D/konten.sh" an

echo "5/6 Genie-Effekt und grüner Knopf (Fenstermanager bauen, dauert ein paar Minuten) ..."
if [ -z "$OHNE_GENIE" ]; then sh "$B/programme/fenster-genie/einrichten.sh" || echo "Hinweis: Fenstermanager nicht umgebaut, alles andere geht."
else echo "  übersprungen"; fi
# Dock mit fluessiger Vergroesserung (Plank +stapel2), wenn das boskoop-Dock schon da ist
if dpkg-query -W -f='${Version}' plank 2>/dev/null | grep -q '+stapel' && [ -f "$B/programme/plank-stapel/einrichten.sh" ]; then
    sh "$B/programme/plank-stapel/einrichten.sh" || echo "Hinweis: Dock nicht neu gebaut, alles andere geht."
fi

echo "6/6 Fertig."
echo "Kontrollzentrum: Symbol oben rechts. Mitteilungen: Klick auf die Uhr. ⌃⌘ Leertaste: Emoji. Zweimal fn: Diktieren."
echo "⌘Tab: Programme, ⌘\`: Fenster. Gelber Knopf: Genie, grüner Knopf: Vollbild (⌃⌘F zurück). Finder: Rechtsklick > Tags."
