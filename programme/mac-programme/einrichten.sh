#!/bin/sh
# Ersatz fuer die Apple-Programme, die Mac-Umsteiger taeglich nutzen (alle Konten, duerfen angemeldet sein):
#   Vorschau  -> Xreader heisst "Vorschau"; dazu "PDF-Seiten" (PDF Arranger) und Unterschreiben (Xournal++)
#   Fotos     -> Shotwell heisst "Fotos" (Mediathek, Import vom iPhone)
#   Mail, Kalender, Kontakte -> Thunderbird (auch mit iCloud), je ein eigener Eintrag
#   Notizen, Erinnerungen, Fotos, iCloud Drive -> iCloud im eigenen Fenster
#   Pages, Numbers, Keynote -> LibreOffice mit Mac-Symbolen; Spotlight findet es unter den Apple-Namen
#   Aktivitaetsanzeige, Festplattendienstprogramm, Systemeinstellungen, App Store -> vorhandene Programme,
#   unter den Mac-Namen auffindbar
#   sudo sh einrichten.sh                         Rueckgaengig: sudo sh zurueck.sh
#   sudo OHNE_ICLOUD="urs" sh einrichten.sh       in diesen Konten keine iCloud-Eintraege
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
S=/usr/share/boskoop/mac-programme

echo "1/5 Programme laden (PDF Arranger, Xournal++, Shotwell, LibreOffice-Symbole) ..."
apt-get install -y -q --no-install-recommends pdfarranger xournalpp shotwell libreoffice-style-sukapura thunderbird zenity >/dev/null 2>&1 \
    || echo "  Hinweis: nicht alle Programme installiert (kein Internet?)"

echo "2/5 Dateien ..."
install -Dm755 "$D/boskoop-mac-namen" /usr/local/sbin/boskoop-mac-namen
install -Dm755 "$D/boskoop-icloud" /usr/local/bin/boskoop-icloud
install -Dm644 -t /usr/share/applications "$D"/boskoop-*.desktop
install -Dm644 "$D/99boskoop-mac-namen" /etc/apt/apt.conf.d/99boskoop-mac-namen
install -Dm755 -t $S "$D/programme-konto" "$D/pdf-aktionen.py"
# Thunderbird: Nachricht rechts neben der Liste wie in Apple Mail
[ -d /usr/lib/thunderbird/defaults/pref ] && install -m644 "$D/thunderbird-boskoop.js" /usr/lib/thunderbird/defaults/pref/boskoop.js
# LibreOffice: Mac-Symbole (Sukapura) als Voreinstellung fuer neue Konten (boskoop ist dunkel)
R=/usr/lib/libreoffice/share/registry
if [ -d $R ]; then
    STIL=sukapura; ls /usr/lib/libreoffice/share/config/images_sukapura_dark* >/dev/null 2>&1 && STIL=sukapura_dark
    sed "s/@@STIL@@/$STIL/" "$D/libreoffice-boskoop.xcd" > $R/boskoop.xcd; chmod 644 $R/boskoop.xcd
fi
# Kalender-Einladungen (.ics) oeffnen im Kalender von Thunderbird
M=/etc/xdg/mimeapps.list
[ -f $M ] || printf '[Default Applications]\n' > $M
grep -q '^\[Default Applications\]' $M || printf '[Default Applications]\n' >> $M
for z in $(grep '=' "$D/mimeapps.list"); do
    grep -q "^${z%%=*}=" $M || sed -i "/^\[Default Applications\]/a $z" $M
done

echo "3/5 Mac-Namen ..."
/usr/local/sbin/boskoop-mac-namen
update-desktop-database -q /usr/share/applications /usr/local/share/applications 2>/dev/null || true

echo "4/5 Konten ..."
sh "$D/konten.sh" an
# neue Konten: Rechtsklick-Aktionen fuer PDFs
[ -f /etc/skel/.config/Thunar/uca.xml ] && python3 -I $S/pdf-aktionen.py /etc/skel/.config/Thunar/uca.xml

echo "5/5 Fertig."
echo "Die Suche (⌘ Leertaste) findet jetzt z. B. Vorschau, Fotos, Mail, Kalender, Kontakte, Pages, Numbers, Keynote,"
echo "Aktivitätsanzeige, Festplattendienstprogramm, Systemeinstellungen und App Store."
echo "iCloud mit dem iPhone verbinden: Programm „Mit iPhone abgleichen (iCloud)“."
