#!/bin/sh
# Finder-Extras: Archive per Doppelklick auspacken, Rechtsklick "Komprimieren" (zip ohne Rueckfrage),
# Ordner zeigen in der Liste die Anzahl der Objekte. Fuer alle Konten und neue Konten.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
# Updatefest: eigene Dateien in /usr/local und /usr/share/boskoop, apt aendert nichts davon.
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
D=$(cd "$(dirname "$0")" && pwd)
S=/usr/share/boskoop/finder-extras

echo "1/3 Programme ..."
for p in file-roller zip; do
    dpkg-query -W -f='${Status}' $p 2>/dev/null | grep -q 'ok installed' || fehlt="$fehlt $p"
done
[ -n "$fehlt" ] && { apt-get install -y -q $fehlt >/dev/null 2>&1 || echo "HINWEIS: nicht installiert:$fehlt"; }
install -Dm755 "$D/boskoop-auspacken" /usr/local/bin/boskoop-auspacken
install -Dm755 "$D/boskoop-komprimieren" /usr/local/bin/boskoop-komprimieren
install -Dm644 "$D/boskoop-auspacken.desktop" /usr/local/share/applications/boskoop-auspacken.desktop
# Finder laeuft wie am Mac immer im Hintergrund (Ordner oeffnen sich sofort)
install -Dm644 "$D/boskoop-finder-dienst.desktop" /etc/xdg/autostart/boskoop-finder-dienst.desktop
install -Dm644 -t $S "$D/konto.py" "$D/konto.sh"
install -Dm755 "$D/archiv-eintrag.sh" $S/archiv-eintrag.sh
# "Archiv erstellen ..." aus dem Rechtsklickmenue (doppelt zu "Komprimieren")
sh $S/archiv-eintrag.sh weg
update-desktop-database -q /usr/local/share/applications 2>/dev/null || true

echo "2/3 Doppelklick auf Archive ..."
M=/etc/xdg/mimeapps.list
[ -f $M ] || printf '[Default Applications]\n' > $M
grep -q '^\[Default Applications\]' $M || printf '[Default Applications]\n' >> $M
for z in $(grep '=' "$D/mimeapps.list"); do
    grep -q "^${z%%=*}=" $M || sed -i "/^\[Default Applications\]/a $z" $M
done

echo "3/3 Konten ..."
[ -d /etc/skel/.config ] && python3 -I $S/konto.py /etc/skel/.config/Thunar/uca.xml \
    /etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml
for H in /home/*; do
    K=$(stat -c %U "$H" 2>/dev/null); [ -d "$H/.config/xfce4" ] || continue
    KID=$(id -u "$K" 2>/dev/null) || continue
    if pgrep -u "$K" -x xfconfd >/dev/null 2>&1 && [ -S /run/user/$KID/bus ]; then
        runuser -u "$K" -- env HOME="$H" LANG="$LANG" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KID/bus sh $S/konto.sh an
    else
        runuser -u "$K" -- env HOME="$H" LANG="$LANG" dbus-run-session -- sh $S/konto.sh an >/dev/null 2>&1
    fi
    echo "  $K: fertig"
done
echo "Fertig. Archive packen sich per Doppelklick aus, Rechtsklick > Komprimieren macht eine .zip."
