#!/bin/sh
# Legt alle Dateien des Pakets "boskoop" in ZIEL ab (wie spaeter im System: ZIEL/usr/local/bin/...).
# Nur boskoops eigene Programme und Systemdateien aus diesem Repo, nichts aus einem Benutzerkonto.
#   sh paket/inhalt.sh ZIEL
# Benutzt von paket/deb-bauen.sh (Paketquelle und ISO). Braucht zum Bauen:
#   gcc pkg-config rsync python3 libgtk-3-dev libx11-dev libxi-dev libxrandr-dev libxcomposite-dev
#   libxrender-dev libxft-dev libxdamage-dev libglib2.0-dev libxtst-dev libatspi2.0-dev libpolkit-agent-1-dev
#   libxfixes-dev libxext-dev libxpresent-dev libcairo2-dev libpulse-dev libnm-dev libxfce4panel-2.0-dev
#   xserver-xorg-dev
# Regeln: keine Datei, die einem anderen Paket gehoert (dpkg wuerde abbrechen); nichts, was Benutzer
# selbst einstellen (das bleibt in ihren Konten); Einstellungen in /etc, die man aendern darf
# (leise.conf, wache.conf), kommen als Vorgabe nach /usr/share/boskoop/vorgaben (postinst ergaenzt sie).
set -e
C=$(cd "$(dirname "$0")/.." && pwd)
R=${1:?Zielordner fehlt}
mkdir -p "$R"
put() { install -D -m "$3" "$1" "$R/$2"; }
# WhiteSur-Symbolthemen, die boskoop mitbringt (das ISO kopiert sie aus dem Referenz-Konto)
THEMEN="WhiteSur WhiteSur-dark WhiteSur-light"
BAU=$(mktemp -d); trap 'rm -rf "$BAU"' EXIT

# ---------- Kernel-Updates nie wegen eines Zusatz-Treibers abbrechen ----------
# Baut ein DKMS-Treiber (APFS, WLAN, Kamera) fuer einen neuen Kernel nicht, brach bisher das ganze Update ab und der
# Kernel blieb halb installiert. Mit dieser Datei wird der Kernel trotzdem fertig eingerichtet; der Treiber fehlt
# dann nur fuer diesen Kernel (die boskoop-Wache baut den WLAN-Treiber nach und meldet, wenn es nicht geht).
put $C/paket/dkms-ohne-abbruch etc/dkms/no-autoinstall-errors 644

# ---------- Live-Stick: Bildschirm bleibt an, sperrt nicht (waehrend der Installation) ----------
put $C/programme/live-wach/boskoop-live-wach         usr/local/bin/boskoop-live-wach 755
put $C/programme/live-wach/boskoop-live-wach.desktop etc/xdg/autostart/boskoop-live-wach.desktop 644

# ---------- Akku-Limit ----------
cc -O2 -o "$BAU/smc-akku" "$C/programme/akku-limit/smc-akku.c"
put $BAU/smc-akku                                  usr/local/bin/smc-akku 755
put $C/programme/akku-limit/akku-limit-apply       usr/local/bin/akku-limit-apply 755
put $C/programme/akku-limit/akku-limit-gui         usr/local/bin/akku-limit-gui 755
put $C/programme/akku-limit/akku-limit.service     etc/systemd/system/akku-limit.service 644
put $C/programme/akku-limit/at.macfixer.akkulimit.policy usr/share/polkit-1/actions/at.macfixer.akkulimit.policy 644
put $C/programme/akku-limit/akku-limit.desktop     usr/share/applications/akku-limit.desktop 644
# MacBooks 2006-2008 mit Smart-Battery-Akku: upower soll ihn nicht staendig abfragen (tut auf allen anderen Macs nichts)
put $C/programme/akku-limit/boskoop-akku-sbs         usr/local/sbin/boskoop-akku-sbs 755
put $C/programme/akku-limit/boskoop-akku-sbs.service etc/systemd/system/boskoop-akku-sbs.service 644
put $C/programme/akku-limit/boskoop-akku-sbs-auffrischen.service etc/systemd/system/boskoop-akku-sbs-auffrischen.service 644
put $C/programme/akku-limit/boskoop-akku-sbs-auffrischen.timer etc/systemd/system/boskoop-akku-sbs-auffrischen.timer 644
put $C/programme/akku-limit/boskoop-akku-sbs-treiber.service etc/systemd/system/boskoop-akku-sbs-treiber.service 644
put $C/programme/akku-limit/akku-limit-sbs           usr/local/sbin/akku-limit-sbs 755
put $C/programme/akku-limit/akku-limit-sbs.service   etc/systemd/system/akku-limit-sbs.service 644
for f in sbshc.c sbshc.h Makefile dkms.conf; do put "$C/programme/akku-sbs/$f" "usr/share/boskoop/akku-sbs/$f" 644; done
# nur auf Macs mit Apple-SMC starten
sed -i '/^\[Unit\]/a ConditionPathExists=/sys/devices/platform/applesmc.768' "$R/etc/systemd/system/akku-limit.service"

# ---------- Erster Start, 32-Bit-EFI, Tastatur, Trackpad ----------
put $C/iso/erster-start.sh          usr/local/bin/mac-erster-start 755
put $C/iso/efi32-installieren.sh    usr/local/sbin/boskoop-efi32 755
put $C/config/root/etc/X11/xorg.conf.d/30-touchpad.conf etc/X11/xorg.conf.d/30-touchpad.conf 644
put $C/config/root/etc/udev/rules.d/70-toshy-keymapper-input.rules etc/udev/rules.d/70-toshy-keymapper-input.rules 644
put $C/config/root/etc/modules-load.d/uinput.conf      etc/modules-load.d/uinput.conf 644
# Nach dem Anmelden gleich das Schreibtischbild statt Schwarz, bis xfdesktop fertig ist
gcc -O2 -o "$BAU/boskoop-hintergrund-frueh" "$C/programme/flink/boskoop-hintergrund-frueh.c" $(pkg-config --cflags --libs gdk-pixbuf-2.0 x11 xrandr xrender)
put "$BAU/boskoop-hintergrund-frueh" usr/local/bin/boskoop-hintergrund-frueh 755
put $C/programme/flink/xsession-hintergrund-frueh etc/X11/Xsession.d/55boskoop-hintergrund-frueh 644
put $C/programme/flink/xsession-dienste-frisch etc/X11/Xsession.d/55boskoop-dienste-frisch 644
# Hintergrundprogramme der vorigen Anmeldung beenden (sonst laufen sie nach Ab- und Anmelden doppelt)
put $C/programme/flink/boskoop-altlasten usr/local/bin/boskoop-altlasten 755
put $C/programme/flink/xsession-altlasten etc/X11/Xsession.d/56boskoop-altlasten 644
# Firefox scrollt das Trackpad pixelgenau und weich (siehe programme/firefox-scrollen/LIESMICH.md)
put $C/programme/firefox-scrollen/xsession-firefox-xinput2 etc/X11/Xsession.d/55boskoop-firefox-xinput2 644
put $C/programme/firefox-scrollen/boskoop-scrollen.js usr/lib/firefox/defaults/pref/boskoop-scrollen.js 644
put $C/programme/firefox-scrollen/boskoop-titelleiste.js usr/lib/firefox/defaults/pref/boskoop-titelleiste.js 644
# Firefox-Menue oben in der Leiste (siehe programme/firefox-menue/LIESMICH.md)
put $C/programme/firefox-menue/boskoop-globales-menue.js usr/lib/firefox/defaults/pref/boskoop-globales-menue.js 644
# Links aus allen Programmen gehen an den eingestellten Browser (nicht immer an Firefox)
put $C/programme/standardbrowser/boskoop-standardbrowser.js usr/lib/firefox/defaults/pref/boskoop-standardbrowser.js 644
put $C/programme/standardbrowser/mimeapps.list usr/share/boskoop/mimeapps/standardbrowser.list 644
put $C/config/root/etc/firefox/policies/policies.json etc/firefox/policies/policies.json 644
# Ohne Flackern vom Startbild zum Anmeldefenster (siehe programme/flink/LIESMICH.md)
put $C/programme/flink/grafik-frueh.conf usr/share/initramfs-tools/modules.d/boskoop-grafik 644
put $C/programme/flink/lightdm-ohne-flackern.conf usr/share/lightdm/lightdm.conf.d/60-boskoop-ohne-flackern.conf 644
# Pruefsummen-Kontrolle des Sticks nur am Stick (sonst rote FAILED-Zeile, sichtbar beim Abmelden)
put $C/programme/flink/casper-md5check-nur-stick.conf etc/systemd/system/casper-md5check.service.d/boskoop.conf 644
# Aktualisierungen schneller (siehe programme/flink/LIESMICH.md)
put $C/programme/flink/apt-schlank.conf etc/apt/apt.conf.d/60boskoop-schlank 644
put $C/programme/flink/pk-debconf-sparsam.conf etc/systemd/user/pk-debconf-helper.service.d/boskoop.conf 644
put $C/programme/flink/bamfdaemon-bleibt.conf etc/systemd/user/bamfdaemon.service.d/boskoop.conf 644
# Startbildschirm (Plymouth): Pixel-Apfel statt Linux Mint
for f in "$C"/extras/startbild/boskoop/*; do put "$f" "usr/share/plymouth/themes/boskoop/$(basename "$f")" 644; done
mkdir -p "$R/etc/polkit-1/rules.d"
cat > "$R/etc/polkit-1/rules.d/50-gamemode-governor.rules" <<'EOF'
// GameMode darf fuer angemeldete Benutzer den CPU-Modus auf "performance" stellen (nur waehrend eines Spiels)
polkit.addRule(function(action, subject) {
    if (action.id == "com.feralinteractive.GameMode.governor-helper" && subject.local && subject.active) {
        return polkit.Result.YES;
    }
});
EOF
# Option-Taste als AltGr (fuer Toshy), egal welches Tastaturlayout beim Installieren gewaehlt wird
mkdir -p "$R/etc/X11/xorg.conf.d"
cat > "$R/etc/X11/xorg.conf.d/00-option-altgr.conf" <<'EOT'
Section "InputClass"
    Identifier "Option-Taste als AltGr"
    MatchIsKeyboard "on"
    Option "XkbOptions" "lv3:ralt_switch"
EndSection
EOT
# Mac-Tastatur automatisch erkennen (vor dem Anmeldebildschirm)
put $C/programme/mac-tastatur/mac-tastatur.sh usr/local/sbin/mac-tastatur 755
cat > "$R/etc/systemd/system/mac-tastatur.service" <<'EOT'
[Unit]
Description=Apple-Tastatur erkennen und Mac-Layout einstellen
After=systemd-udev-settle.service systemd-udev-trigger.service
Before=display-manager.service lightdm.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/mac-tastatur

[Install]
WantedBy=multi-user.target
EOT

# ---------- Willkommenstour, Umzugsassistent ----------
put $C/programme/willkommen/willkommen usr/local/bin/willkommen 755
put $C/programme/willkommen/willkommen.desktop usr/share/applications/willkommen.desktop 644
U=$C/programme/daten-uebernehmen
put $U/daten-uebernehmen usr/local/bin/daten-uebernehmen 755
put $U/daten-uebernehmen.desktop usr/share/applications/daten-uebernehmen.desktop 644
put $U/at.macfixer.daten-uebernehmen.policy usr/share/polkit-1/actions/at.macfixer.daten-uebernehmen.policy 644
put $U/daten-uebernehmen.svg usr/share/icons/hicolor/scalable/apps/daten-uebernehmen.svg 644

# ---------- Mac-Gewohnheiten: Spotlight, Uebersicht, Bildschirmfotos, Mission Control, aktive Ecken ----------
M=$C/programme/mac-gewohnheiten
cc -O2 -o "$BAU/boskoop-ecken" "$M/mission-control/boskoop-ecken.c" $(pkg-config --cflags --libs cairo) -lX11 -lXi -lXrandr -lXfixes -lm
cc -O2 -o "$BAU/boskoop-vollbild-raum" "$M/mission-control/boskoop-vollbild-raum.c" -lX11 -lXrandr
cc -O2 -o "$BAU/boskoop-mission" "$M/mission-control/boskoop-mission.c" \
    $(pkg-config --cflags --libs x11 xcomposite xrender xft xrandr xdamage gio-2.0) -lm
cc -O2 -o "$BAU/boskoop-wischen" "$M/mission-control/boskoop-wischen.c" \
    $(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext xrandr gio-2.0) -lm
cc -O2 -o "$BAU/boskoop-auswahl" "$M/bildschirmfoto/boskoop-auswahl.c" \
    $(pkg-config --cflags --libs x11 xcomposite xrender xext xtst gdk-pixbuf-2.0) -lm
cc -O2 -o "$BAU/boskoop-miniatur" "$M/bildschirmfoto/boskoop-miniatur.c" \
    $(pkg-config --cflags --libs gtk+-3.0 x11) -lm
put $BAU/boskoop-auswahl                      usr/local/bin/boskoop-auswahl 755
put $BAU/boskoop-miniatur                     usr/local/bin/boskoop-miniatur 755
put $M/bildschirmfoto/boskoop-miniatur.desktop etc/xdg/autostart/boskoop-miniatur.desktop 644
put $BAU/boskoop-mission                      usr/local/bin/boskoop-mission 755
put $BAU/boskoop-wischen                      usr/local/bin/boskoop-wischen 755
put $BAU/boskoop-ecken                        usr/local/bin/boskoop-ecken 755
put $BAU/boskoop-vollbild-raum                usr/local/bin/boskoop-vollbild-raum 755
put $M/mission-control/boskoop-vollbild-raum.desktop etc/xdg/autostart/boskoop-vollbild-raum.desktop 644
put $M/spotlight/boskoop-spotlight.sh         usr/local/bin/boskoop-spotlight 755
put $M/spotlight/boskoop-spotlight            usr/local/bin/boskoop-spotlight-fenster 755
put $M/spotlight/autostart-boskoop-spotlight.desktop etc/xdg/autostart/boskoop-spotlight.desktop 644
put $M/spotlight/boskoop-spotlight.desktop    usr/share/applications/boskoop-spotlight.desktop 644
put $M/uebersicht/boskoop-uebersicht          usr/local/bin/boskoop-uebersicht 755
put $M/bildschirmfoto/boskoop-bildschirmfoto  usr/local/bin/boskoop-bildschirmfoto 755
put $M/bildschirmfoto/boskoop-aufnahme       usr/local/bin/boskoop-aufnahme 755
put $M/bildschirmfoto/boskoop-markieren      usr/local/bin/boskoop-markieren 755
put $M/bildschirmfoto/boskoop-markieren.desktop usr/local/share/applications/boskoop-markieren.desktop 644
# Schaukasten: eigene Vorschau für Bilder und PDFs (benutzt den Markieren-Editor von oben)
SK=$C/programme/schaukasten
put $SK/boskoop-vorschau usr/local/bin/boskoop-vorschau 755
put $SK/boskoop-vorschau.desktop usr/local/share/applications/boskoop-vorschau.desktop 644
put $SK/mimeapps.list usr/share/boskoop/mimeapps/schaukasten.list 644
for f in "$SK"/schaukasten/*.py; do put "$f" "usr/lib/boskoop/schaukasten/$(basename "$f")" 644; done
# Knipskiste: Fotos, Fotostreifen und Videos mit Effekten (wie Photo Booth), GStreamer, auch für Macs von 2008
KK=$C/programme/knipskiste
put $KK/boskoop-fotobox usr/local/bin/boskoop-fotobox 755
put $KK/boskoop-fotobox.desktop usr/local/share/applications/boskoop-fotobox.desktop 644
for f in "$KK"/knipskiste/*.py; do put "$f" "usr/lib/boskoop/knipskiste/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/fotobox.svg usr/share/icons/hicolor/scalable/apps/boskoop-fotobox.svg 644
# Sofakino: Filme, Musik und Fotos im Vollbild (wie Front Row), libmpv kommt mit Celluloid; alte Apple-Fernbedienung
KI=$C/programme/kino
put $KI/boskoop-kino usr/local/bin/boskoop-kino 755
put $KI/boskoop-kino.desktop usr/local/share/applications/boskoop-kino.desktop 644
for f in "$KI"/kino/*.py; do put "$f" "usr/lib/boskoop/kino/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/kino.svg usr/share/icons/hicolor/scalable/apps/boskoop-kino.svg 644
put $KI/boskoop-fernbedienung usr/local/bin/boskoop-fernbedienung 755
put $KI/boskoop-fernbedienung.desktop etc/xdg/autostart/boskoop-fernbedienung.desktop 644
put $KI/70-boskoop-fernbedienung.rules etc/udev/rules.d/70-boskoop-fernbedienung.rules 644

# Zettelkasten: Notizen mit Ordnern, Bildern und Checklisten (wie Notizen am Mac), gespeichert als Markdown-Dateien
ZK=$C/programme/notizen
put $ZK/boskoop-notizen usr/local/bin/boskoop-notizen 755
put $ZK/boskoop-notizen.desktop usr/local/share/applications/boskoop-notizen.desktop 644
for f in "$ZK"/notizen/*.py; do put "$f" "usr/lib/boskoop/notizen/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/zettel.svg usr/share/icons/hicolor/scalable/apps/boskoop-notizen.svg 644

# Kalender: eigene App fuer iCloud, Google, Microsoft, Nextcloud, Abos und .ics (loest den Kalender von Thunderbird ab)
KD=$C/programme/kalender
put $KD/boskoop-kalender usr/local/bin/boskoop-kalender 755
put $KD/boskoop-kalender-dienst usr/local/bin/boskoop-kalender-dienst 755
put $KD/boskoop-kalender.desktop usr/share/applications/boskoop-kalender.desktop 644
for f in "$KD"/kalender/*.py; do put "$f" "usr/lib/boskoop/kalender/$(basename "$f")" 644; done
put $KD/daten/feiertage.zip usr/lib/boskoop/kalender/feiertage.zip 644
put $KD/mimeapps.list usr/share/boskoop/mimeapps/kalender.list 644
put $KD/autostart-boskoop-kalender-dienst.desktop etc/xdg/autostart/boskoop-kalender-dienst.desktop 644
# Erinnerungen kommen von boskoops Dienst: der von Evolution wuerde jeden Termin ein zweites Mal melden
put $KD/autostart-evolution-alarm-aus.desktop etc/xdg/xdg-xfce/autostart/org.gnome.Evolution-alarm-notify.desktop 644
# Flaschenpost: SMS und iMessage vom iPhone (wie Nachrichten am Mac); die Verbindung haelt BlueFerry (paket/fremd)
FP=$C/programme/nachrichten
put $FP/boskoop-nachrichten usr/local/bin/boskoop-nachrichten 755
put $FP/boskoop-nachrichten.desktop usr/local/share/applications/boskoop-nachrichten.desktop 644
# BlueFerry ruft bei einem Klick auf seine Mitteilung "blueferry-gtk" und nennt diese Startdatei: beides ist hier die Flaschenpost
put $FP/boskoop-nachrichten usr/local/bin/blueferry-gtk 755
put $FP/io.weirdware.BlueFerry.Gtk.desktop usr/local/share/applications/io.weirdware.BlueFerry.Gtk.desktop 644
for f in "$FP"/nachrichten/*.py; do put "$f" "usr/lib/boskoop/nachrichten/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/flaschenpost.svg usr/share/icons/hicolor/scalable/apps/boskoop-nachrichten.svg 644

# Sammelalbum: Texte, Bilder und Links ablegen und wieder herausziehen (wie das Scrapbook von 1984)
SA=$C/programme/sammelalbum
put $SA/boskoop-sammelalbum usr/local/bin/boskoop-sammelalbum 755
put $SA/boskoop-sammelalbum.desktop usr/local/share/applications/boskoop-sammelalbum.desktop 644
for f in "$SA"/sammelalbum/*.py; do put "$f" "usr/lib/boskoop/sammelalbum/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/sammelalbum.svg usr/share/icons/hicolor/scalable/apps/boskoop-sammelalbum.svg 644
# Knopfpresse: eigene Pixel-Icons machen und gleich im System benutzen
KP=$C/programme/knopfpresse
put $KP/boskoop-knopfpresse usr/local/bin/boskoop-knopfpresse 755
put $KP/boskoop-knopfpresse.desktop usr/local/share/applications/boskoop-knopfpresse.desktop 644
for f in "$KP"/knopfpresse/*.py; do put "$f" "usr/lib/boskoop/knopfpresse/$(basename "$f")" 644; done
for f in "$KP"/web/*; do put "$f" "usr/lib/boskoop/knopfpresse/web/$(basename "$f")" 644; done
put $C/programme/pixel-symbole/symbole/knopfpresse.svg usr/share/icons/hicolor/scalable/apps/boskoop-knopfpresse.svg 644
put $M/mission-control/boskoop-mission-control usr/local/bin/boskoop-mission-control 755
put $M/mission-control/boskoop-ecken-einstellen usr/local/bin/boskoop-ecken-einstellen 755
put $M/mission-control/boskoop-ecken.desktop  etc/xdg/autostart/boskoop-ecken.desktop 644
put $M/mission-control/ecken.conf             etc/xdg/boskoop/ecken.conf 644
put $C/programme/fenster-genie/weiterlaufen.conf etc/xdg/boskoop/weiterlaufen.conf 644
put $M/mission-control/boskoop-ecken-einstellen.desktop usr/share/applications/boskoop-ecken-einstellen.desktop 644
put $M/mission-control/mission-control.desktop usr/share/applications/mission-control.desktop 644
for f in gewohnheiten-konto toshy-bildschirmfoto.py localsend-aktion.py; do
    put $M/$f usr/share/boskoop/mac-gewohnheiten/$f 755; done
put $M/touchegg.conf usr/share/boskoop/mac-gewohnheiten/touchegg.conf 644

# ---------- Mac-Lieblinge: Kontrollzentrum, Mitteilungszentrale, Night Shift, Emoji, Diktieren, Tags ----------
L=$C/programme/mac-lieblinge
sh "$L/bauen.sh" "$R/usr/local/bin"
put $L/diktat/boskoop-diktat                  usr/local/bin/boskoop-diktat 755
put $L/tags/boskoop-tags                      usr/local/bin/boskoop-tags 755
put $L/emoji/emoji.tsv                        usr/share/boskoop/emoji.tsv 644
for f in lieblinge-konto toshy-lieblinge.py tags/tags-aktion.py hud/hud-konto; do
    put $L/$f usr/share/boskoop/mac-lieblinge/$(basename $f) 755; done
put $L/diktat/einrichten.sh                   usr/share/boskoop/mac-lieblinge/diktat-einrichten.sh 755
for f in $L/symbole/boskoop-kontrollzentrum*.svg; do put $f usr/local/share/icons/hicolor/scalable/apps/$(basename $f) 644; done
for f in $L/tags/boskoop-tag-*.svg; do put $f usr/local/share/icons/hicolor/scalable/emblems/$(basename $f) 644; done
for f in boskoop-kontrollzentrum boskoop-nachtmodus boskoop-emoji boskoop-diktat; do
    put $L/starter/$f.desktop usr/share/applications/$f.desktop 644; done
put $L/starter/autostart-boskoop-nachtschicht.desktop  etc/xdg/autostart/boskoop-nachtschicht.desktop 644
put $L/starter/autostart-boskoop-diktat-taste.desktop  etc/xdg/autostart/boskoop-diktat-taste.desktop 644
put $L/zentrale/autostart-boskoop-zentrale-bereit.desktop etc/xdg/autostart/boskoop-zentrale-bereit.desktop 644
put $L/zentrale/autostart-boskoop-aufnahmepunkt.desktop etc/xdg/autostart/boskoop-aufnahmepunkt.desktop 644

# ---------- Tipphilfen: Akzente durch Gedrueckthalten, Textersetzung ----------
sh $C/programme/tipphilfen/bauen.sh "$R/usr/local/bin"
put $C/programme/tipphilfen/autostart-boskoop-tipphilfen.desktop etc/xdg/autostart/boskoop-tipphilfen.desktop 644

# ---------- Woerterbuch: Wort nachschlagen mit Ctrl+Cmd+D ----------
put $C/programme/nachschlagen/boskoop-nachschlagen         usr/local/bin/boskoop-nachschlagen 755
put $C/programme/nachschlagen/boskoop-nachschlagen.desktop usr/share/applications/boskoop-nachschlagen.desktop 644

# ---------- Verschiedene MacBooks: Skalierung, KeePassXC ----------
put $C/programme/mac-skalierung/mac-skalierung.sh usr/local/bin/mac-skalierung 755
put $C/programme/mac-skalierung/keepassxc-skaliert.sh usr/local/bin/keepassxc-skaliert 755
# Auch Starts ueber den Namen "keepassxc" (Sitzung wiederherstellen) skaliert
put $C/programme/mac-skalierung/keepassxc-skaliert.sh usr/local/bin/keepassxc 755
# Alle Qt- und winit-Programme (KDE Connect, VLC, ArtCraft Launcher, ...) folgen der Xfce-Skalierung (siehe xsession-qt-skalierung)
put $C/programme/mac-skalierung/xsession-qt-skalierung etc/X11/Xsession.d/55boskoop-qt-skalierung 644
# Tresor mit der Anmeldung entsperren (Passwort im Anmelde-Schluesselbund, auf Wunsch)
put $C/programme/mac-skalierung/keepassxc-schluessel usr/local/bin/keepassxc-schluessel 755
put $C/programme/mac-skalierung/keepassxc-schluessel.desktop usr/share/applications/keepassxc-schluessel.desktop 644

# ---------- Aeltere Macs (2009-2011): Festplatten-Optimierung ----------
mkdir -p "$R/etc/udev/rules.d" "$R/etc/systemd/system/preload.service.d" "$R/usr/local/sbin"
cat > "$R/etc/udev/rules.d/60-festplatte-bfq.rules" <<'EOT'
# Drehende Festplatten (HDD): BFQ-Planer, damit das System beim Kopieren nicht haengt
ACTION=="add|change", KERNEL=="sd[a-z]", ATTR{queue/rotational}=="1", ATTR{queue/scheduler}="bfq"
EOT
cat > "$R/usr/local/sbin/ist-hdd" <<'EOT'
#!/bin/sh
# Erfolg (0), wenn das System auf einer drehenden Festplatte liegt
src=$(findmnt -n -o SOURCE /); disk=$(lsblk -ndo PKNAME "$src" 2>/dev/null)
[ -n "$disk" ] && [ "$(cat /sys/block/$disk/queue/rotational 2>/dev/null)" = 1 ]
EOT
chmod 755 "$R/usr/local/sbin/ist-hdd"
cat > "$R/etc/systemd/system/preload.service.d/nur-hdd.conf" <<'EOT'
[Service]
# preload laedt oft genutzte Programme vor: lohnt sich nur bei langsamen Festplatten
ExecCondition=/usr/local/sbin/ist-hdd
EOT

# ---------- Energiemodus: Leise / Ausgewogen / Power ----------
P=$C/programme/leise
put $P/leise usr/local/bin/leise 755
put $P/leise-spiel usr/local/bin/leise-spiel 755
put $P/leise-messen usr/local/sbin/leise-messen 755
put $P/leise-wechsel.service etc/systemd/system/leise-wechsel.service 644
put $P/leise-spiel.path etc/systemd/system/leise-spiel.path 644
put $P/60-leise-strom.rules etc/udev/rules.d/60-leise-strom.rules 644
put $P/leise.tmpfiles etc/tmpfiles.d/leise.conf 644
# GameMode: waehrend eines Spiels Power, danach zurueck (gilt fuer alle Konten)
put $P/gamemode.ini etc/gamemode.ini 644
put $P/leise-power usr/local/bin/leise-power 755
put $P/leise-leiste usr/local/bin/leise-leiste 755
put $P/leise.conf usr/share/boskoop/vorgaben/etc/leise.conf 644
put $P/leise.service etc/systemd/system/leise.service 644
put $P/leise-resume.service etc/systemd/system/leise-resume.service 644
put $P/at.macfixer.leise.policy usr/share/polkit-1/actions/at.macfixer.leise.policy 644
put $P/leise-power.desktop usr/share/applications/leise-power.desktop 644
put $P/leise-leiste.desktop etc/xdg/autostart/leise-leiste.desktop 644
put $P/leise-modelle.conf usr/share/boskoop/leise-modelle.conf 644
# boskoop-klima: Luefter und Leistung in einem Regler (nur mit KLIMA=1, siehe docs/ENERGIE.md)
cc -O2 -o "$BAU/boskoop-klima" "$C/programme/klima/boskoop-klima.c"
put "$BAU/boskoop-klima" usr/local/sbin/boskoop-klima 755
put $C/programme/klima/boskoop-klima.service etc/systemd/system/boskoop-klima.service 644
# boskoop-sparsam: Stromspar-Schalter fuer den Leerlauf (von selbst nur an, was am Modell gemessen ist, siehe docs/ENERGIE.md)
put $C/programme/sparsam/boskoop-sparsam usr/local/sbin/boskoop-sparsam 755
put $C/programme/sparsam/sparsam-modelle.conf usr/share/boskoop/sparsam-modelle.conf 644
put $C/programme/sparsam/at.macfixer.boskoop-sparsam.policy usr/share/polkit-1/actions/at.macfixer.boskoop-sparsam.policy 644
# boskoop-kamera: FaceTime-HD-Kamera der MacBooks 2013 bis 2017 einrichten. Der Treiber (facetimehd, GPL 2) liegt als
# Quelltext bei und wird erst beim Einrichten auf dem Mac mit DKMS gebaut; die Firmware holt das Skript des
# Treiber-Projekts beim Nutzer von Apple (sie darf nicht weitergegeben werden und ist NICHT im Paket).
KA=$C/programme/kamera
put $KA/boskoop-kamera usr/local/sbin/boskoop-kamera 755
put $KA/boskoop-kamera-fenster usr/local/bin/boskoop-kamera-fenster 755
put $KA/boskoop-kamera-hinweis usr/local/bin/boskoop-kamera-hinweis 755
put $KA/boskoop-kamera-schlaf usr/lib/systemd/system-sleep/boskoop-kamera 755
for f in "$KA"/facetimehd/*; do put "$f" "usr/share/boskoop/kamera/facetimehd/$(basename "$f")" 644; done
put $KA/firmware/facetimehd-firmware-install.sh usr/share/boskoop/kamera/firmware/facetimehd-firmware-install.sh 644
put $KA/firmware/LICENSE usr/share/boskoop/kamera/firmware/LICENSE 644
put $KA/boskoop-kamera.desktop usr/share/boskoop/kamera/boskoop-kamera.desktop 644
# Hinweis beim Anmelden: seit der Bestaetigung auf einem echten Mac (MacBookPro11,1, 12.12.2026) im Paket. Er tut nur
# auf Macs mit dieser Kamera etwas: Menue-Eintrag "Kamera einrichten" und einmal das Angebot, sie einzurichten.
put $KA/boskoop-kamera-hinweis.desktop etc/xdg/autostart/boskoop-kamera-hinweis.desktop 644
put $KA/at.macfixer.boskoop-kamera.policy usr/share/polkit-1/actions/at.macfixer.boskoop-kamera.policy 644
# boskoop-isight: erste iSight (2006-2008) braucht Firmware; sie kommt aus dem Mac OS X auf dem Mac (nicht im Paket).
# udev startet den Dienst nur, wenn so eine Kamera da ist (05ac:8300); der Installer nimmt sie ins neue System mit.
put $KA/boskoop-isight usr/local/sbin/boskoop-isight 755
put $KA/boskoop-isight.service etc/systemd/system/boskoop-isight.service 644
put $KA/70-boskoop-isight.rules etc/udev/rules.d/70-boskoop-isight.rules 644
put $KA/at.macfixer.boskoop-isight.policy usr/share/polkit-1/actions/at.macfixer.boskoop-isight.policy 644
put $C/programme/sparsam/boskoop-sparsam.service etc/systemd/system/boskoop-sparsam.service 644
# boskoop-extern: im Live-System "Auf externe Platte installieren" (Startteil nur auf die externe Platte, die
# eingebaute bleibt unberuehrt). Symbol auf dem Schreibtisch nur im Live-System, im installierten System tut es nichts.
EX=$C/programme/extern
put $EX/boskoop-extern usr/local/sbin/boskoop-extern 755
put $EX/boskoop-extern-fenster usr/local/bin/boskoop-extern-fenster 755
put $EX/boskoop-extern.desktop usr/share/boskoop/extern/boskoop-extern.desktop 644
put $EX/boskoop-platte.icns usr/share/boskoop/extern/boskoop-platte.icns 644
put $EX/boskoop-extern-live.desktop etc/xdg/autostart/boskoop-extern-live.desktop 644
put $EX/90boskoop-extern etc/apt/apt.conf.d/90boskoop-extern 644

# ---------- Live-Stick: Uhrzeit in der richtigen Zeitzone (statt UTC) ----------
LZ=$C/programme/live-zeitzone
put $LZ/boskoop-live-zeitzone          usr/local/sbin/boskoop-live-zeitzone 755
put $LZ/boskoop-live-zeitzone.service  etc/systemd/system/boskoop-live-zeitzone.service 644
put $LZ/90-boskoop-live-zeitzone       etc/NetworkManager/dispatcher.d/90-boskoop-live-zeitzone 755

# ---------- Abstimmung: Arbeitsspeicher (zram), Schutz vor Einfrieren, Luefter nur am MacBook, Browser je Mac ----------
AB=$C/programme/abstimmung
put $AB/boskoop-speicher          usr/local/sbin/boskoop-speicher 755
# Ausschalten wartet hoechstens 10 s auf einen haengenden Dienst (statt 90), Systemprotokoll hoechstens 100 MB
put $AB/stoppzeit-boskoop.conf    etc/systemd/system.conf.d/50-boskoop-stoppzeit.conf 644
put $AB/stoppzeit-boskoop.conf    etc/systemd/user.conf.d/50-boskoop-stoppzeit.conf 644
put $AB/journal-boskoop.conf      etc/systemd/journald.conf.d/50-boskoop.conf 644
# Kopieren auf USB-Sticks: Der Balken stimmt, Auswerfen haengt nicht
put $C/programme/wechselplatten/boskoop-schreibgrenze usr/local/sbin/boskoop-schreibgrenze 755
put $C/programme/wechselplatten/62-boskoop-wechselplatten.rules etc/udev/rules.d/62-boskoop-wechselplatten.rules 644
put $AB/zramswap-boskoop.conf     etc/systemd/system/zramswap.service.d/boskoop.conf 644
put $AB/earlyoom-boskoop.conf     etc/systemd/system/earlyoom.service.d/boskoop.conf 644
put $AB/mbpfan-nur-macbook.conf   etc/systemd/system/mbpfan.service.d/nur-macbook.conf 644
put $AB/boskoop-anpassen.service  etc/systemd/system/boskoop-anpassen.service 644
put $AB/61-boskoop-mobilfunk.rules etc/udev/rules.d/61-boskoop-mobilfunk.rules 644
put $AB/boskoop-speicherhinweis   usr/local/bin/boskoop-speicherhinweis 755
put $AB/boskoop-speicherhinweis.desktop etc/xdg/autostart/boskoop-speicherhinweis.desktop 644
put $C/programme/browser-titelleiste/boskoop-browser-titelleiste usr/local/bin/boskoop-browser-titelleiste 755
put $C/programme/fensterwache/boskoop-fensterwache usr/local/bin/boskoop-fensterwache 755
put $C/programme/fensterwache/boskoop-fensterwache.desktop etc/xdg/autostart/boskoop-fensterwache.desktop 644
put $C/programme/browser-titelleiste/boskoop-browser-titelleiste.desktop etc/xdg/autostart/boskoop-browser-titelleiste.desktop 644

# ---------- Passwortabfrage (polkit-Agent) ----------
PW=$C/programme/passwort
cc -O2 -o "$BAU/boskoop-passwort" "$PW/boskoop-passwort.c" $(pkg-config --cflags --libs gtk+-3.0 polkit-agent-1 x11)
put "$BAU/boskoop-passwort"       usr/local/bin/boskoop-passwort 755
put $PW/boskoop-passwort.desktop  etc/xdg/autostart/boskoop-passwort.desktop 644

# ---------- Ausschaltknopf, Schwung ----------
put $C/programme/ausschaltknopf/ausschaltknopf usr/local/bin/ausschaltknopf 755
put $C/programme/ausschaltknopf/ausschaltknopf.desktop etc/xdg/autostart/ausschaltknopf.desktop 644
put $C/programme/schwung/schwung usr/local/bin/schwung 755
put $C/programme/schwung/schwung.desktop etc/xdg/autostart/schwung.desktop 644

# ---------- boskoop-Wache: Anpassungen nach Updates pruefen und wiederherstellen ----------
U=$C/programme/updatefest
W=usr/local/share/boskoop/wache
put $U/boskoop-wache          usr/local/sbin/boskoop-wache 755
put $U/boskoop-wache.service  etc/systemd/system/boskoop-wache.service 644
put $U/boskoop-wache.timer    etc/systemd/system/boskoop-wache.timer 644
put $U/99boskoop-wache        etc/apt/apt.conf.d/99boskoop-wache 644
# angepasste Pakete aus der boskoop-Paketquelle haben Vorrang vor Mint/Ubuntu (siehe paket/angepasst/LIESMICH.md)
put $C/paket/boskoop.pref     etc/apt/preferences.d/boskoop.pref 644
put $U/wache.conf             usr/share/boskoop/vorgaben/etc/boskoop/wache.conf 644
put $U/quelle-holen.sh        $W/quelle-holen.sh 644
put $C/programme/trackpad-treiber/deb-bauen.sh $W/trackpad-treiber/deb-bauen.sh 644
# alle Aenderungen (vorher fehlten die neueren, dann scheiterte der Neubau der Wache)
for f in deb-bauen.sh $(cd $C/programme/thunar-blass && ls *.patch); do
    put $C/programme/thunar-blass/$f $W/thunar-blass/$f 644; done
# alle Aenderungen am Dock (deb-bauen.sh wendet sie an), damit der Wache keine fehlt
for f in deb-bauen.sh $(cd $C/programme/plank-stapel && ls *.patch); do
    put $C/programme/plank-stapel/$f $W/plank-stapel/$f 644; done
put $C/programme/plank-stapel/boskoop-dock    usr/local/bin/boskoop-dock 755
# Dock kommt wie am Mac zum Bildschirm, an dessen unteren Rand man den Zeiger schiebt
cc -O2 -o "$BAU/boskoop-dock-folgt" "$C/programme/plank-stapel/boskoop-dock-folgt.c" $(pkg-config --cflags --libs gio-2.0) -lX11 -lXi -lXrandr -lXfixes
put $BAU/boskoop-dock-folgt                   usr/local/bin/boskoop-dock-folgt 755
put $C/programme/plank-stapel/boskoop-dock-folgt.desktop etc/xdg/autostart/boskoop-dock-folgt.desktop 644
# mehrere Bildschirme wie am Mac: Anordnung merken, Menueleiste ueberall, Deckel zu mit Bildschirm (ruft boskoop-dock-folgt auf)
put $C/programme/bildschirme/boskoop-bildschirme usr/local/bin/boskoop-bildschirme 755
# ... und schon am Anmeldeschirm so angeordnet
put $C/programme/bildschirme/boskoop-anmelde-bildschirme    usr/local/sbin/boskoop-anmelde-bildschirme 755
put $C/programme/bildschirme/boskoop-anmelde-bildschirme.py usr/lib/boskoop/anmelde-bildschirme.py 644
put $C/programme/bildschirme/lightdm-bildschirme.conf       usr/share/lightdm/lightdm.conf.d/62-boskoop-bildschirme.conf 644
# Mauszeiger zuckt nicht mehr, wenn ein Bildschirm skaliert ist (Modul fuer den X-Server)
sh $C/programme/zeiger/bauen.sh "$BAU/libboskoopzeiger.so"
put $BAU/libboskoopzeiger.so                      usr/lib/xorg/modules/extensions/libboskoopzeiger.so 644
put $C/programme/zeiger/20-boskoop-zeiger.conf    usr/share/X11/xorg.conf.d/20-boskoop-zeiger.conf 644
# alle Aenderungen am Fenstermanager (vorher fehlten kacheln.patch und einblenden.patch, dann scheiterte der Neubau)
for f in deb-bauen.sh $(cd $C/programme/fenster-genie && ls *.patch); do
    put $C/programme/fenster-genie/$f $W/fenster-genie/$f 644; done
put $C/programme/appmenu-fest/deb-bauen.sh    $W/appmenu-fest/deb-bauen.sh 644
for f in $(cd $C/programme/appmenu-fest && ls *.patch); do
  put $C/programme/appmenu-fest/$f $W/appmenu-fest/$f 644
done
put $C/programme/schreibtisch-klick/deb-bauen.sh $W/schreibtisch-klick/deb-bauen.sh 644
# alle Aenderungen (eine vergessene liess die Wache am Schreibtisch-Programm scheitern)
for f in $(cd $C/programme/schreibtisch-klick && ls *.patch); do
    put $C/programme/schreibtisch-klick/$f $W/schreibtisch-klick/$f 644; done
put $C/programme/obstkorb-sofort/deb-bauen.sh $W/obstkorb-sofort/deb-bauen.sh 644
put $C/programme/obstkorb-sofort/sofort.patch $W/obstkorb-sofort/sofort.patch 644
put $C/programme/tippen-ueberall/deb-bauen.sh $W/tippen-ueberall/deb-bauen.sh 644
put $C/programme/tippen-ueberall/tippen.patch $W/tippen-ueberall/tippen.patch 644
put $C/programme/tippen-ueberall/wischen-ein-finger.patch $W/tippen-ueberall/wischen-ein-finger.patch 644
put $C/programme/obstkorb-sofort/autostart-obstkorb.desktop etc/xdg/autostart/boskoop-obstkorb.desktop 644
put $C/programme/obstkorb/boskoop-obstkorb.sh    usr/local/bin/boskoop-obstkorb 755
put $C/programme/obstkorb/boskoop-obstkorb       usr/local/bin/boskoop-obstkorb-fenster 755
put $C/programme/obstkorb/obstkorb_ansicht.py    usr/share/boskoop/lib/obstkorb_ansicht.py 644
# Programme loeschen wie am Mac (Obstkorb: lange druecken / Rechtsklick, Papierkorb im Dock)
put $C/programme/obstkorb/boskoop-programm-entfernen usr/local/bin/boskoop-programm-entfernen 755
put $C/programme/obstkorb/programme_entfernen.py  usr/share/boskoop/lib/programme_entfernen.py 644
put $C/programme/obstkorb/boskoop-programm-entfernen-helfer usr/local/sbin/boskoop-programm-entfernen-helfer 755
put $C/programme/obstkorb/at.macfixer.boskoop-programm-entfernen.policy usr/share/polkit-1/actions/at.macfixer.boskoop-programm-entfernen.policy 644
# zram-Einstellung gehoert dem Paket zram-tools: Kopie, die die Wache nach Updates zurueckholt
put $C/config/root/etc/default/zramswap etc/boskoop/geschuetzt/etc/default/zramswap 644

# ---------- Sperrbild sofort beim Aufklappen: sperren und warten, bis die Sperre zu sehen ist ----------
put $C/programme/sperrbild-sofort/boskoop-sperren usr/local/bin/boskoop-sperren 755
put $C/programme/sperrbild-sofort/boskoop-sperrwache usr/local/bin/boskoop-sperrwache 755
put $C/programme/sperrbild-sofort/boskoop-sperrwache.desktop etc/xdg/autostart/boskoop-sperrwache.desktop 644

# ---------- Toene wie am Mac (selbst gerechnet): Klangthema boskoop, Startton ----------
TO=$C/programme/toene
python3 -I "$TO/machen.py" "$R/usr/share/sounds/boskoop/stereo" >/dev/null
put $TO/index.theme               usr/share/sounds/boskoop/index.theme 644
put $TO/boskoop-ton               usr/local/bin/boskoop-ton 755
put $TO/boskoop-startton.desktop  etc/xdg/autostart/boskoop-startton.desktop 644
put $TO/boskoop-stromton.desktop  etc/xdg/autostart/boskoop-stromton.desktop 644

# ---------- Bildschirmschoner "Alte Sorten" (alte Linux-Oberflaechen, siehe programme/alte-sorten/LIESMICH.md) ----------
AS=$C/programme/alte-sorten
cc -O2 -o "$BAU/boskoop-alte-sorten" "$AS/boskoop-alte-sorten.c" -lX11 -lXext -lXpresent -lXrandr -lm
put "$BAU/boskoop-alte-sorten"       usr/libexec/xfce4-screensaver/boskoop-alte-sorten 755
put $AS/boskoop-alte-sorten.desktop  usr/share/applications/screensavers/boskoop-alte-sorten.desktop 644
put $AS/SCHRIFT-LIZENZ.txt          usr/share/doc/boskoop/alte-sorten-schriften.txt 644      # Adobe/DEC verlangen den Hinweis bei jeder Kopie

# ---------- Bedienungshilfen wie am Mac (VoiceOver, Zoom, Farbfilter, Vorlesen, Untertitel ...) ----------
BH=$C/programme/bedienungshilfen
cc -O2 -o "$BAU/boskoop-hilfen-dienst" "$BH/boskoop-hilfen-dienst.c" $(pkg-config --cflags --libs x11 xi xfixes xext cairo) -lm
put $BAU/boskoop-hilfen-dienst              usr/local/bin/boskoop-hilfen-dienst 755
put $BH/boskoop-hilfen                      usr/local/bin/boskoop-hilfen 755
put $BH/boskoop-untertitel                  usr/local/bin/boskoop-untertitel 755
put $BH/hilfen-konto                        usr/share/boskoop/bedienungshilfen/hilfen-konto 755
put $BH/toshy-hilfen.py                     usr/share/boskoop/bedienungshilfen/toshy-hilfen.py 755
put $BH/autostart-boskoop-hilfen.desktop    etc/xdg/autostart/boskoop-hilfen.desktop 644
put $BH/boskoop-hilfen-kurzbefehle.desktop  usr/share/applications/boskoop-hilfen-kurzbefehle.desktop 644
put $BH/boskoop-untertitel.desktop          usr/share/applications/boskoop-untertitel.desktop 644

# ---------- Leisten-Menues: WLAN, Bluetooth, Akku, Ton oben rechts im boskoop-Stil (Xfce-Leisten-Plugin) ----------
LM=$C/programme/leisten-menues
sh $LM/bauen.sh "$BAU/leiste"
put $BAU/leiste/libboskoop-leiste.so   usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/libboskoop-leiste.so 644
for f in $LM/boskoop-leiste*.desktop; do put "$f" "usr/share/xfce4/panel/plugins/$(basename "$f")" 644; done
put $LM/leiste-konto                   usr/local/bin/boskoop-leiste-konto 755

# ---------- flink: Toshy ohne Dauerabfrage und ohne 3 s Wartezeit beim Anmelden ----------
FL=$C/programme/flink
put $FL/boskoop-toshy-sitzung usr/local/bin/boskoop-toshy-sitzung 755
put $FL/toshy-sitzung.conf etc/systemd/user/toshy-session-monitor.service.d/boskoop.conf 644
for u in kwin cosmic polo wlroots; do
    put $FL/toshy-wayland-nur-wayland.conf etc/systemd/user/toshy-$u-dbus.service.d/boskoop.conf 644; done
put $FL/boskoop-startfarbe         usr/local/sbin/boskoop-startfarbe 755
put $FL/boskoop-startfarbe.service etc/systemd/system/boskoop-startfarbe.service 644
put $FL/boskoop-startbild-grub         usr/local/sbin/boskoop-startbild-grub 755
put $FL/boskoop-startbild-grub.service etc/systemd/system/boskoop-startbild-grub.service 644
put $FL/grub-boskoop-startbild         etc/grub.d/00_boskoop_startbild 755
put $FL/boskoop-startplatte          usr/local/sbin/boskoop-startplatte 755
put $FL/boskoop-startplatte.service  etc/systemd/system/boskoop-startplatte.service 644

# ---------- Nachruesten: neue Konto-Einstellungen nach Updates auch in bestehenden Konten ----------
put $C/programme/eigene-namen/boskoop-eigene-namen usr/local/sbin/boskoop-eigene-namen 755
NR=$C/programme/nachruesten
put $NR/boskoop-nachruesten          usr/local/bin/boskoop-nachruesten 755
put $NR/boskoop-nachruesten.desktop  etc/xdg/autostart/boskoop-nachruesten.desktop 644
put $NR/xsession-nachruesten-frueh  etc/X11/Xsession.d/57boskoop-nachruesten-frueh 644
for f in "$NR"/schritte/*.sh; do put "$f" "usr/share/boskoop/nachruesten/$(basename "$f")" 644; done

# ---------- Mac-Programme: Vorschau, Fotos, Mail/Kalender/Kontakte, iCloud, Office ----------
MP=$C/programme/mac-programme
mkdir -p "$R/usr/share/boskoop/mac-programme"; rsync -a --exclude LIESMICH.md "$MP/" "$R/usr/share/boskoop/mac-programme/quelle/"
put $MP/boskoop-mac-namen      usr/local/sbin/boskoop-mac-namen 755
put $MP/boskoop-icloud         usr/local/bin/boskoop-icloud 755
for f in "$MP"/boskoop-*.desktop; do put "$f" "usr/share/applications/$(basename "$f")" 644; done
put $MP/99boskoop-mac-namen    etc/apt/apt.conf.d/99boskoop-mac-namen 644
put $MP/programme-konto        usr/share/boskoop/mac-programme/programme-konto 755
put $MP/pdf-aktionen.py        usr/share/boskoop/mac-programme/pdf-aktionen.py 755
# Thunderbird-Vorgaben (Mail wie am Mac, Kalender ohne Konto-Assistent); bisher nur vom ISO gesetzt
put $MP/thunderbird-boskoop.js  usr/lib/thunderbird/defaults/pref/boskoop.js 644

# ---------- Finder-Extras: Archive auspacken, Komprimieren, Objektanzahl ----------
FE=$C/programme/finder-extras
mkdir -p "$R/usr/share/boskoop/finder-extras"; rsync -a --exclude LIESMICH.md "$FE/" "$R/usr/share/boskoop/finder-extras/quelle/"
put $FE/boskoop-auspacken          usr/local/bin/boskoop-auspacken 755
put $FE/boskoop-komprimieren       usr/local/bin/boskoop-komprimieren 755
put $FE/boskoop-auspacken.desktop  usr/local/share/applications/boskoop-auspacken.desktop 644
put $FE/mimeapps.list              usr/share/boskoop/mimeapps/finder-extras.list 644
put $FE/konto.py                   usr/share/boskoop/finder-extras/konto.py 755
put $FE/konto.sh                   usr/share/boskoop/finder-extras/konto.sh 755
put $FE/archiv-eintrag.sh          usr/share/boskoop/finder-extras/archiv-eintrag.sh 755
put $FE/boskoop-finder-dienst.desktop etc/xdg/autostart/boskoop-finder-dienst.desktop 644
# Systemordner der Startplatte (bin, etc, usr ...) wie am Mac unsichtbar (postinst schreibt /.hidden)
put $FE/boskoop-systemordner-ausblenden usr/local/sbin/boskoop-systemordner-ausblenden 755

# ---------- Mac-/Windows-Programme: Linux-Version anbieten; AppImage in Programme legen ----------
FP=$C/programme/fremde-programme
put $FP/boskoop-fremdes-programm          usr/local/bin/boskoop-fremdes-programm 755
put $FP/boskoop-fremdes-programm.desktop  usr/local/share/applications/boskoop-fremdes-programm.desktop 644
put $FP/boskoop-appimage                  usr/local/bin/boskoop-appimage 755
put $FP/boskoop-appimage.desktop          usr/local/share/applications/boskoop-appimage.desktop 644
put $FP/boskoop-flatpak                   usr/local/bin/boskoop-flatpak 755
put $FP/boskoop-flatpak.desktop           usr/local/share/applications/boskoop-flatpak.desktop 644
put $FP/boskoop-installieren              usr/local/bin/boskoop-installieren 755
put $FP/boskoop-installieren.desktop      usr/local/share/applications/boskoop-installieren.desktop 644
put $FP/boskoop-downloads.path            usr/lib/systemd/user/boskoop-downloads.path 644
put $FP/boskoop-downloads.service         usr/lib/systemd/user/boskoop-downloads.service 644
put $FP/boskoop-downloads-wache.desktop   etc/xdg/autostart/boskoop-downloads-wache.desktop 644
put $FP/mimeapps.list                     usr/share/boskoop/mimeapps/fremde-programme.list 644
put $FP/boskoop_hinweis.py               usr/share/boskoop/lib/boskoop_hinweis.py 644

# ---------- App Store: ausgesuchte Programme für Mac-Umsteiger ----------
put $C/programme/appstore/boskoop-appstore          usr/local/bin/boskoop-appstore 755
put $C/programme/appstore/boskoop-appstore.desktop  usr/local/share/applications/boskoop-appstore.desktop 644

# ---------- Pflücker: Programme von GitHub installieren, ohne Terminal ----------
PF=$C/programme/pfluecker
put $PF/boskoop-pfluecker                 usr/local/bin/boskoop-pfluecker 755
put $PF/pfluecker_kern.py                 usr/share/boskoop/lib/pfluecker_kern.py 644
put $PF/pfluecker_laden.py                usr/share/boskoop/lib/pfluecker_laden.py 644
put $PF/boskoop-pfluecker.desktop         usr/local/share/applications/boskoop-pfluecker.desktop 644
put $PF/boskoop-pfluecker-updates.desktop etc/xdg/autostart/boskoop-pfluecker-updates.desktop 644
put $C/programme/pixel-symbole/symbole/pfluecker.svg usr/share/icons/hicolor/scalable/apps/boskoop-pfluecker.svg 644

# ---------- Anmeldebildschirm aufgeräumt wie am Mac (slick-greeter-Vorgaben) ----------
put $C/programme/anmeldung/90_boskoop-anmeldung.gschema.override  usr/share/glib-2.0/schemas/90_boskoop-anmeldung.gschema.override 644
# Helligkeitstasten am Anmeldefenster; der Ausschaltknopf dort schickt schlafen statt sofort auszuschalten
gcc -shared -fPIC -O2 -o "$BAU/libboskoop-sondertasten.so" "$C/programme/anmeldung/sondertasten.c" $(pkg-config --cflags --libs gtk+-3.0)
put "$BAU/libboskoop-sondertasten.so" usr/lib/boskoop/libboskoop-sondertasten.so 644
put $C/programme/anmeldung/boskoop-anmeldefenster usr/lib/boskoop/boskoop-anmeldefenster 755
put $C/programme/anmeldung/lightdm-sondertasten.conf usr/share/lightdm/lightdm.conf.d/63-boskoop-sondertasten.conf 644
put $C/programme/anmeldung/logind-ausschaltknopf.conf usr/lib/systemd/logind.conf.d/50-boskoop-ausschaltknopf.conf 644

# ---------- Dock: Flatpak-Starter mit falscher Fensterklasse (z.B. Signal zeigte zwei Symbole) ----------
put $C/programme/dock-zuordnung/boskoop-fensterklasse.trigger  usr/share/flatpak/triggers/boskoop-fensterklasse.trigger 755
# Flatpak-Programme unter boskoops eigenem Namen (LocalSend -> Brieftaube)
put $C/programme/eigene-namen/boskoop-namen.trigger  usr/share/flatpak/triggers/boskoop-namen.trigger 755

# ---------- Musik leiser, solange ein Programm das Mikrofon benutzt (Sprachnachricht, Anruf) ----------
put $C/programme/musik-leiser/boskoop-musik-leiser  usr/local/bin/boskoop-musik-leiser 755
put $C/programme/musik-leiser/autostart-boskoop-musik-leiser.desktop etc/xdg/autostart/boskoop-musik-leiser.desktop 644

# ---------- PreSonus Studio 1810: Pro Audio + 96 kHz, sonst haengt es sich auf ----------
put $C/programme/audio/51-boskoop-presonus-studio-1810.lua   usr/share/wireplumber/main.lua.d/51-boskoop-presonus-studio-1810.lua 644
put $C/programme/audio/51-boskoop-presonus-studio-1810.conf  usr/share/wireplumber/wireplumber.conf.d/51-boskoop-presonus-studio-1810.conf 644
put $C/programme/audio/51-boskoop-groesserer-puffer.conf     usr/share/pipewire/pipewire.conf.d/51-boskoop-groesserer-puffer.conf 644
# Studio 1810: eigener snd-usb-audio (Ubuntus Kernel 7.0 + 1810 wie 1810c) per DKMS, beim Anstecken eingerichtet
ST=$C/programme/studio1810
put $ST/boskoop-studio1810 usr/local/sbin/boskoop-studio1810 755
put $ST/70-boskoop-studio1810.rules etc/udev/rules.d/70-boskoop-studio1810.rules 644
put $ST/boskoop-studio1810.service etc/systemd/system/boskoop-studio1810.service 644
for f in "$ST"/treiber-7.0/*; do put "$f" "usr/share/boskoop/studio1810/treiber-7.0/$(basename "$f")" 644; done

# ---------- AirPlay-Lautsprecher als Tonausgabe (PipeWire RAOP) ----------
# AirPlay laeuft in einem eigenen PipeWire-Prozess: bricht AirPlay ab, faellt nicht der ganze Ton aus.
# (Frueher lag die Datei in pipewire.conf.d/ und lief im Haupt-PipeWire mit; dpkg raeumt die alte weg.)
put $C/programme/airplay/boskoop-airplay.conf  usr/share/pipewire/boskoop-airplay.conf 644
put $C/programme/airplay/boskoop-airplay.service  usr/lib/systemd/user/boskoop-airplay.service 644
mkdir -p "$R/usr/lib/systemd/user/pipewire.service.wants"
ln -sf ../boskoop-airplay.service "$R/usr/lib/systemd/user/pipewire.service.wants/boskoop-airplay.service"
put $C/programme/airplay/boskoop-airplay-kennung  usr/local/sbin/boskoop-airplay-kennung 755
put $C/programme/airplay/99boskoop-airplay  etc/apt/apt.conf.d/99boskoop-airplay 644

# ---------- Gemeinsame Zwischenablage (KDE Connect): Passwoerter bleiben auf dem Geraet ----------
ZA=$C/programme/zwischenablage
put $ZA/boskoop-zwischenablage          usr/local/bin/boskoop-zwischenablage 755
put $ZA/boskoop-zwischenablage.path     usr/lib/systemd/user/boskoop-zwischenablage.path 644
put $ZA/boskoop-zwischenablage.service  usr/lib/systemd/user/boskoop-zwischenablage.service 644
mkdir -p "$R/usr/lib/systemd/user/default.target.wants"
ln -sf ../boskoop-zwischenablage.path "$R/usr/lib/systemd/user/default.target.wants/boskoop-zwischenablage.path"

# Text vom iPhone per Kurzbefehl: der Socket wird erst beim Einrichten eingeschaltet
put $ZA/boskoop-iphone-kopieren          usr/local/bin/boskoop-iphone-kopieren 755
put $ZA/boskoop-iphone-kopieren.socket   usr/lib/systemd/user/boskoop-iphone-kopieren.socket 644
put $ZA/boskoop-iphone-kopieren.service  usr/lib/systemd/user/boskoop-iphone-kopieren.service 644
put $ZA/kurzbefehl-de.shortcut           usr/share/boskoop/iphone/kurzbefehl-de.shortcut 644
put $ZA/kurzbefehl-en.shortcut           usr/share/boskoop/iphone/kurzbefehl-en.shortcut 644

# ---------- iPhone anstecken: Fotos importieren (thunar-volman autophoto) ----------
IF=$C/programme/iphone-fotos
put $IF/boskoop-iphone-fotos          usr/local/bin/boskoop-iphone-fotos 755
put $IF/boskoop-iphone-fotos.desktop  usr/local/share/applications/boskoop-iphone-fotos.desktop 644
put $IF/mitteilung-stumm.sh          usr/share/boskoop/iphone-fotos/mitteilung-stumm.sh 755

# ---------- Brieftaube und iPhone: QR-Code ohne App, LocalSend einrichten ----------
BT=$C/programme/brieftaube
put $BT/boskoop-brieftaube-iphone          usr/local/bin/boskoop-brieftaube-iphone 755
put $BT/boskoop-brieftaube-iphone.desktop  usr/local/share/applications/boskoop-brieftaube-iphone.desktop 644
put $BT/qrcodegen.py                       usr/share/boskoop/lib/qrcodegen.py 644

# ---------- Rechtsklick "Teilen": Mail, Brieftaube, iPhone ----------
put $C/programme/teilen/boskoop-teilen               usr/local/bin/boskoop-teilen 755
put $C/programme/teilen/thunar-sendto-email.desktop  usr/local/share/Thunar/sendto/thunar-sendto-email.desktop 644

# ---------- Papierkorb im Dock (deutsche Plank-Texte) ----------
PK=$C/programme/papierkorb
mkdir -p "$R/usr/share/boskoop/papierkorb"; rsync -a --exclude LIESMICH.md "$PK/" "$R/usr/share/boskoop/papierkorb/quelle/"
put $PK/papierkorb-konto   usr/share/boskoop/papierkorb/papierkorb-konto 755
put $PK/plank-deutsch.py   usr/share/boskoop/papierkorb/plank-deutsch.py 755
put $PK/boskoop-papierkorb-leeren usr/local/bin/boskoop-papierkorb-leeren 755

# ---------- Pixel-Symbole (postinst baut sie in die WhiteSur-Themen ein) ----------
PS=$C/programme/pixel-symbole
mkdir -p "$R/usr/share/boskoop/pixel-symbole"; rsync -a --exclude LIESMICH.md --exclude quelle --exclude "pruefen*" "$PS/" "$R/usr/share/boskoop/pixel-symbole/quelle/"
put $PS/boskoop-kalender-heute   usr/local/bin/boskoop-kalender-heute 755
put $PS/boskoop-als-konto        usr/local/sbin/boskoop-als-konto 755
put $PS/boskoop-kalender.service etc/systemd/system/boskoop-kalender.service 644
put $PS/boskoop-kalender.timer   etc/systemd/system/boskoop-kalender.timer 644

# ---------- Zweiter Symbolsatz "Feinschliff" (Systemeinstellungen, Erscheinungsbild); Pixel bleibt Standard ----------
FS=$C/programme/feinschliff-symbole
mkdir -p "$R/usr/share/boskoop/feinschliff-symbole" "$R/usr/share/icons"
cp -r "$FS/symbole" "$R/usr/share/boskoop/feinschliff-symbole/"
sh "$FS/thema-bauen.sh" "$R/usr/share/icons"

# ---------- Profilbilder zur Auswahl (Systemeinstellungen, Konto) ----------
mkdir -p "$R/usr/share/boskoop/profilbilder"
install -m644 "$C"/programme/profilbilder/bilder/*.svg "$R/usr/share/boskoop/profilbilder/"

# ---------- Sprachen: Uebersetzungen der eigenen Programme (Deutsch ist eingebaut) ----------
python3 -I "$C/sprachen/mo-bauen.py" "$R/usr/share/locale"
# Menueleiste oben: deutsche Texte fuer das Ersatzmenue (Ubuntu liefert sie leer), im Sprachpaket-Pfad (wird zuerst gelesen)
python3 -I "$C/sprachen/mo-bauen.py" --datei "$C/programme/menueleiste-deutsch/vala-panel-appmenu.de.po" \
    "$R/usr/share/locale-langpack/de/LC_MESSAGES/vala-panel-appmenu.mo"

# ---------- Eigene Hintergrundbilder (10 Motive in allen MacBook-Aufloesungen) ----------
HG=$C/programme/hintergruende
mkdir -p "$R/usr/share/boskoop/hintergruende"; rsync -a --exclude LIESMICH.md --exclude machen.py --exclude bilder "$HG/" "$R/usr/share/boskoop/hintergruende/quelle/"
put $HG/boskoop-hintergrund-passend usr/local/bin/boskoop-hintergrund-passend 755
# Anmeldefenster zeigt das Schreibtischbild des Benutzers (wie am Mac)
put $HG/boskoop-anmeldebild usr/local/bin/boskoop-anmeldebild 755
put $HG/autostart-boskoop-anmeldebild.desktop etc/xdg/autostart/boskoop-anmeldebild.desktop 644
put $HG/boskoop-anmeldebild-merken usr/local/sbin/boskoop-anmeldebild-merken 755
put $HG/lightdm-anmeldebild.conf usr/share/lightdm/lightdm.conf.d/61-boskoop-anmeldebild.conf 644
BG=$R/usr/share/backgrounds/boskoop
mkdir -p "$BG/groessen"
cp "$HG"/bilder/2880x1800/*.jpg "$BG/"
for g in "$HG"/bilder/*x*; do cp -r "$g" "$BG/groessen/"; done
ln -s boskoop.jpg "$BG/boskoop.png"        # alter Name (fruehere boskoop-Versionen)
chmod -R a+rX "$BG"

# ---------- Logo, Finder-Symbol, Systemeinstellungen, Menueleisten-Symbole ----------
put $C/iso/boskoop-logo.svg usr/share/icons/hicolor/scalable/apps/boskoop.svg 644
for n in boskoop-finder org.xfce.thunar Thunar; do
    put $C/programme/finder-symbol/boskoop-finder.svg usr/local/share/icons/hicolor/scalable/apps/$n.svg 644
done
for n in $THEMEN; do
    put $C/programme/finder-symbol/boskoop-finder.svg "usr/local/share/icons/$n/apps/scalable/file-manager.svg" 644
done
# Symbole der Spuernase-Symbolleiste (Spaltenansicht, Tags)
for n in boskoop-spalten-symbolic boskoop-galerie-symbolic boskoop-tags-symbolic; do
    put $C/programme/thunar-blass/$n.svg usr/share/icons/hicolor/scalable/actions/$n.svg 644
done
for f in $C/programme/thunar-blass/leiste-symbole/*.svg; do
    put $f usr/share/icons/hicolor/scalable/actions/$(basename $f) 644
done
put $C/programme/systemeinstellungen/boskoop-einstellungen usr/local/bin/boskoop-einstellungen 755
put $C/programme/systemeinstellungen/boskoop-einstellungen.desktop usr/share/applications/boskoop-einstellungen.desktop 644
put $C/programme/systemeinstellungen/boskoop-einstellungen.svg usr/share/icons/hicolor/scalable/apps/boskoop-einstellungen.svg 644
put $C/programme/systemeinstellungen/boskoop-modus.service usr/lib/systemd/user/boskoop-modus.service 644
put $C/programme/systemeinstellungen/boskoop-modus.timer usr/lib/systemd/user/boskoop-modus.timer 644
put $C/programme/systemeinstellungen/boskoop-fokus.service usr/lib/systemd/user/boskoop-fokus.service 644
put $C/programme/systemeinstellungen/boskoop-fokus.timer usr/lib/systemd/user/boskoop-fokus.timer 644
# Softwareupdate mit einem Klick (Systemeinstellungen -> Allgemein -> Softwareupdate, Mitteilung bei neuen Updates);
# Administratoren brauchen in ihrer eigenen Sitzung kein Passwort dafuer (polkit-Regel)
SU=$C/programme/softwareupdate
put $SU/boskoop-aktualisieren usr/local/sbin/boskoop-aktualisieren 755
put $SU/updateverlauf.py usr/share/boskoop/lib/updateverlauf.py 644
put $SU/boskoopupdate.slice etc/systemd/system/boskoopupdate.slice 644
put $SU/sicherung-automatisch.conf etc/systemd/system/mintupdate-automation-upgrade.service.d/boskoop-sicherung.conf 644
put $SU/boskoop-softwareupdate usr/local/bin/boskoop-softwareupdate 755
put $SU/boskoop-aktualisierungsverwaltung usr/local/bin/boskoop-aktualisierungsverwaltung 755
put $SU/boskoop-softwareupdate.desktop usr/share/applications/boskoop-softwareupdate.desktop 644
put $SU/autostart-boskoop-softwareupdate.desktop etc/xdg/autostart/boskoop-softwareupdate.desktop 644
put $SU/at.macfixer.boskoop-softwareupdate.policy usr/share/polkit-1/actions/at.macfixer.boskoop-softwareupdate.policy 644
put $SU/49-boskoop-softwareupdate.rules etc/polkit-1/rules.d/49-boskoop-softwareupdate.rules 644
# Firewall fragt wie am Mac, ob ein Programm Verbindungen aus dem lokalen Netz annehmen darf; Freigaben pro Programm
# (Systemeinstellungen -> Datenschutz & Sicherheit); Administratoren brauchen dafuer kein Passwort (polkit-Regel)
FW=$C/programme/firewall-frage
put $FW/boskoop-firewall usr/local/sbin/boskoop-firewall 755
put $FW/boskoop-firewall-frage usr/local/bin/boskoop-firewall-frage 755
put $FW/autostart-boskoop-firewall-frage.desktop etc/xdg/autostart/boskoop-firewall-frage.desktop 644
put $FW/at.macfixer.boskoop-firewall.policy usr/share/polkit-1/actions/at.macfixer.boskoop-firewall.policy 644
put $FW/49-boskoop-firewall.rules etc/polkit-1/rules.d/49-boskoop-firewall.rules 644
# Freigaben nur im Zuhause-Netz: NetworkManager meldet Verbinden/Trennen (pre-up/pre-down: schon vorher zu)
put $FW/50-boskoop-firewall etc/NetworkManager/dispatcher.d/50-boskoop-firewall 755
mkdir -p "$R/etc/NetworkManager/dispatcher.d/pre-up.d" "$R/etc/NetworkManager/dispatcher.d/pre-down.d"
ln -sf ../50-boskoop-firewall "$R/etc/NetworkManager/dispatcher.d/pre-up.d/50-boskoop-firewall"
ln -sf ../50-boskoop-firewall "$R/etc/NetworkManager/dispatcher.d/pre-down.d/50-boskoop-firewall"
# Tempo und Datenschutz (Systemarbeiten fuer die Systemeinstellungen, per pkexec)
put $C/programme/besser/boskoop-pflege usr/local/sbin/boskoop-pflege 755
put $C/programme/besser/at.macfixer.boskoop-pflege.policy usr/share/polkit-1/actions/at.macfixer.boskoop-pflege.policy 644
# Zeitplan: zu festen Zeiten aufwachen (Systemdienst) und schlafen gehen (Timer im Konto); beides erst nach dem
# Einschalten unter Systemeinstellungen > Batterie > Zeitplan
ZP=$C/programme/zeitplan
put $ZP/boskoop-wecken usr/local/sbin/boskoop-wecken 755
put $ZP/boskoop-wecken.timer etc/systemd/system/boskoop-wecken.timer 644
put $ZP/boskoop-wecken.service etc/systemd/system/boskoop-wecken.service 644
put $ZP/boskoop-wecken-aus.service etc/systemd/system/boskoop-wecken-aus.service 644
put $ZP/at.macfixer.boskoop-wecken.policy usr/share/polkit-1/actions/at.macfixer.boskoop-wecken.policy 644
put $ZP/boskoop-schlafenszeit usr/local/bin/boskoop-schlafenszeit 755
put $ZP/boskoop-schlafenszeit.timer usr/lib/systemd/user/boskoop-schlafenszeit.timer 644
put $ZP/boskoop-schlafenszeit.service usr/lib/systemd/user/boskoop-schlafenszeit.service 644
# Ordner, die sich selbst aufraeumen (Timer im Konto, erst nach dem Einschalten unter Allgemein > Speicher)
AR=$C/programme/aufraeumen
put $AR/boskoop-aufraeumen usr/local/bin/boskoop-aufraeumen 755
put $AR/boskoop-aufraeumen.timer usr/lib/systemd/user/boskoop-aufraeumen.timer 644
put $AR/boskoop-aufraeumen.service usr/lib/systemd/user/boskoop-aufraeumen.service 644
# Ordner und Drucker im Zuhause-Netz teilen (erst nach dem Einschalten unter Allgemein > Teilen)
put $C/programme/heimnetz/boskoop-heimnetz usr/local/sbin/boskoop-heimnetz 755
put $C/programme/heimnetz/at.macfixer.boskoop-heimnetz.policy usr/share/polkit-1/actions/at.macfixer.boskoop-heimnetz.policy 644
# Streuobstwiese: alte Mac-Systeme im Browser besuchen (nur ein Verweis auf infinitemac.org)
put $C/programme/streuobstwiese/boskoop-streuobstwiese.desktop usr/share/applications/boskoop-streuobstwiese.desktop 644
put $C/programme/pixel-symbole/symbole/streuobstwiese.svg usr/share/icons/hicolor/scalable/apps/boskoop-streuobstwiese.svg 644
# Fensterbrett und Widgets am Schreibtisch (wie Dashboard und die Schreibtisch-Widgets am Mac)
FB=$C/programme/fensterbrett
put $FB/boskoop-fensterbrett usr/local/bin/boskoop-fensterbrett 755
for f in "$FB"/fensterbrett/*.py; do put "$f" "usr/lib/boskoop/fensterbrett/$(basename "$f")" 644; done
put $FB/boskoop-fensterbrett.desktop usr/share/applications/boskoop-fensterbrett.desktop 644
put $FB/boskoop-widgets.desktop usr/share/applications/boskoop-widgets.desktop 644
put $FB/autostart-boskoop-widgets.desktop etc/xdg/autostart/boskoop-widgets.desktop 644
put $FB/rechtsklick.py usr/share/boskoop/fensterbrett/rechtsklick.py 755
put $C/programme/pixel-symbole/symbole/fensterbrett.svg usr/share/icons/hicolor/scalable/apps/boskoop-fensterbrett.svg 644
# Mac retten (Dateien retten, Start reparieren, Rettungs-Stick); Symbol auf dem Schreibtisch nur in der Live-Sitzung
put $C/programme/besser/boskoop-rettung usr/local/bin/boskoop-rettung 755
put $C/programme/besser/boskoop-rettung.desktop usr/share/applications/boskoop-rettung.desktop 644
put $C/programme/besser/boskoop-rettung.svg usr/share/icons/hicolor/scalable/apps/boskoop-rettung.svg 644
put $C/programme/besser/boskoop-rettung-live.desktop etc/xdg/autostart/boskoop-rettung-live.desktop 644
# Mac retten ohne Stick: eigenes kleines System in /boot/boskoop-rettung, Taste R beim Einschalten
RS=$C/programme/rettungssystem
put $RS/boskoop-rettungssystem         usr/local/sbin/boskoop-rettungssystem 755
put $RS/boskoop-rettungssystem.service etc/systemd/system/boskoop-rettungssystem.service 644
put $RS/boskoop-rettungssystem.timer   etc/systemd/system/boskoop-rettungssystem.timer 644
put $RS/grub-boskoop-rettung           etc/grub.d/42_boskoop_rettung 755
for f in init rettung.py apfel.png; do put $RS/$f usr/share/boskoop/rettungssystem/$f 644; done
LS=$C/programme/systemeinstellungen/leiste-symbole
for n in $THEMEN; do
    case "$n" in WhiteSur-dark*) art=dunkel;; *) art=hell;; esac
    for f in "$LS/$art"/*.svg "$LS/boskoop-apfel.svg"; do put "$f" "usr/local/share/icons/$n/apps/scalable/$(basename "$f")" 644; done
done
for f in "$LS"/keepassxc/*.png; do put "$f" "usr/local/share/icons/application/scalable/apps/$(basename "$f")" 644; done

# ---------- Apfel-Menue oben links, Programme-Symbol im Dock ----------
put $C/iso/boskoop-apfel.svg usr/share/icons/hicolor/scalable/apps/boskoop-apfel.svg 644
A=$C/programme/apfelmenue
put $A/boskoop-apfel usr/local/bin/boskoop-apfel 755
put $A/boskoop-apfelmenue usr/local/bin/boskoop-apfelmenue 755
put $A/boskoop-apfelmenue-zeigen usr/local/bin/boskoop-apfelmenue-zeigen 755
put $A/boskoop-seriennummer.tmpfiles etc/tmpfiles.d/boskoop-seriennummer.conf 644
put $A/apfelmenue-konto usr/share/boskoop/apfelmenue/apfelmenue-konto 755
put $A/boskoop-apfelmenue.desktop usr/share/boskoop/apfelmenue/boskoop-apfelmenue.desktop 644
put $A/autostart-boskoop-apfelmenue.desktop etc/xdg/autostart/boskoop-apfelmenue.desktop 644
put $A/boskoop-programme.desktop usr/share/applications/boskoop-programme.desktop 644
# eigene Symbolnamen fuer boskoops Programm-Eintraege (sonst teilt sich "Kalender" ein Symbol mit .ics-Dateien)
for n in boskoop-programme boskoop-spotlight boskoop-kalender boskoop-kontakte boskoop-icloud-fotos \
         boskoop-icloud-erinnerungen boskoop-icloud-notizen boskoop-icloud-drive; do
    f=$R/usr/share/applications/$n.desktop
    [ -f "$f" ] && sed -i "0,/^Icon=/s/^Icon=.*/Icon=$n/" "$f"
done

# ---------- Merkhilfe zum Passwort an Anmeldebild und Sperrbildschirm (PAM-Profile, traegt postinst ein) ----------
MH=$C/programme/merkhilfe
put $MH/boskoop-merkhilfe-pam usr/lib/boskoop/boskoop-merkhilfe-pam 755
for p in zeigen fehler geschafft; do put "$MH/pam-$p" "usr/share/pam-configs/boskoop-merkhilfe-$p" 644; done

# ---------- Mac-Kuerzel in Menues (⌘S statt Strg+S): GTK-Modul ----------
GTKMOD=$(pkg-config --variable=libdir gtk+-3.0)/gtk-3.0/modules
gcc -shared -fPIC -O2 -o "$BAU/libmac-kuerzel.so" "$C/programme/mac-kuerzel/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0) -lm
put "$BAU/libmac-kuerzel.so" "${GTKMOD#/}/libmac-kuerzel.so" 644

# ---------- boskoop-info (Logo im Terminal) ----------
put $C/extras/ascii/boskoop.ans usr/share/boskoop/boskoop.ans 644
put $C/extras/ascii/boskoop-info usr/local/bin/boskoop-info 755

# ---------- Paketquelle: boskoop-Updates kommen mit der Aktualisierungsverwaltung ----------
put $C/paket/boskoop-archiv.gpg usr/share/keyrings/boskoop-archiv.gpg 644
put $C/paket/boskoop.list       etc/apt/sources.list.d/boskoop.list 644

find "$R" -name '__pycache__' -prune -exec rm -rf {} +
# Schaukasten ist ein Paket aus mehreren Modulen: fertig übersetzt ausliefern (schneller Start)
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/schaukasten",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/schaukasten"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/knipskiste",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/knipskiste"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/kino",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/kino"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/notizen",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/notizen"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/nachrichten",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/nachrichten"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/kalender",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/kalender"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/sammelalbum",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/sammelalbum"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/knopfpresse",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/knopfpresse"
python3 -c 'import compileall, py_compile, sys
compileall.compile_dir(sys.argv[1], quiet=1, ddir="/usr/lib/boskoop/fensterbrett",
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' "$R/usr/lib/boskoop/fensterbrett"
# grosse Python-Programme mit fertig uebersetztem Code ausliefern (schnellerer Start, siehe programme/flink)
sh "$C/programme/flink/vorab-uebersetzen.sh" "$R" boskoop-einstellungen boskoop-markieren daten-uebernehmen \
    willkommen boskoop-hilfen boskoop-spotlight-fenster boskoop-aufnahme boskoop-apfel boskoop-appstore \
    boskoop-obstkorb-fenster
echo "Paketinhalt: $(find "$R" -type f | wc -l) Dateien, $(du -sh "$R" | cut -f1)"
