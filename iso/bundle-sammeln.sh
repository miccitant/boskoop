#!/bin/sh
# Sammelt das "boskoop"-Setup in build/bundle (OHNE sudo).
# Quelle der Benutzer-Einstellungen ist ein fertig eingerichtetes Referenz-Konto (Standard: das eigene $HOME,
# anderes mit QUELLE=/home/name). Toshy, WhiteSur-Theme und -Icons muessen dort schon installiert sein.
# Nur eine Positivliste. Nichts Persoenliches: kein Browser, keine Passwoerter, keine Logins,
# kein Claude, kein GitHub, keine Kinderkonten, keine Kindersicherung, kein Drucker.
set -e
S=${QUELLE:-$HOME}
C=$(cd "$(dirname "$0")/.." && pwd)   # Repo-Ordner
B=${BUNDLE:-$C/build/bundle}
rm -rf "$B"; mkdir -p "$B/skel" "$B/root"
K=$B/skel
R=$B/root

# ---------- Benutzer-Einstellungen (werden zu /etc/skel) ----------
cp_dir() { [ -d "$S/$1" ] || return 0; mkdir -p "$K/$1"; rsync -a "$S/$1/" "$K/$1/"; }
cp_dir .config/xfce4
cp_dir .config/gtk-3.0
# Menues oben: 2. Klick aufs Symbol klappt zu (Menue-Schatten nur nach unten), auch wenn das Referenz-Konto es nicht hat
G=$K/.config/gtk-3.0/gtk.css; mkdir -p "$(dirname "$G")"; touch "$G"
grep -q 'menue-zuklappen BEGIN' "$G" || cat "$C/extras/menue-zuklappen/schatten.css" >> "$G"
cp_dir .config/plank
cp_dir .config/touchegg
cp_dir .config/toshy
cp_dir .config/autostart
cp_dir .config/systemd/user
cp_dir .config/Thunar
# Thunar-Rechtsklick-Aktionen zweisprachig (Englisch + Deutsch) statt der Sprache des Referenz-Kontos
install -D -m 644 "$C/config/skel/.config/Thunar/uca.xml" "$K/.config/Thunar/uca.xml"
mkdir -p "$K/.local/bin" "$K/.local/share/applications" "$K/.config/keepassxc"
cp -a "$S"/.local/bin/toshy-* "$K/.local/bin/"
for f in app.toshy.preferences.desktop Toshy_Tray.desktop thunar.desktop org.keepassxc.KeePassXC.desktop; do
    cp -a "$S/.local/share/applications/$f" "$K/.local/share/applications/"
done
# KeePassXC: nur die Sicherheits-Einstellungen, NICHT den privaten KeeShare-Schluessel
awk '/^\[/{keep = ($0 !~ /^\[KeeShare\]/)} keep' "$S/.config/keepassxc/keepassxc.ini" > "$K/.config/keepassxc/keepassxc.ini"
for f in .gtkrc-2.0 .gtkrc-xfce .config/gamemode.ini; do
    [ -f "$S/$f" ] && install -D -m 644 "$S/$f" "$K/$f"
done

# Persoenliches / Geraeteabhaengiges raus
rm -rf "$K/.config/toshy/"*.bak* "$K/.config/xfce4/xfce4-screenshooter" "$K/.config/toshy/keymapper-temp"
# Toshy-Leistensymbol: Einstellungen nur alle 3 s statt jede Sekunde neu lesen, Dienste alle 5 s statt 2 s
# pruefen (spart im Leerlauf ~1 % CPU; frueher meldete es Aenderungen nur schneller)
TM=$K/.config/toshy/toshy_common/monitoring.py
if [ -f "$TM" ]; then
    python3 -I - "$TM" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s2 = re.sub(r"(def _monitor_loop\(self\):.*?while not self\.stop_monitoring:\s*\n\s*)time\.sleep\(1\)", r"\1time.sleep(3)", s, count=1, flags=re.S)
s2 = s2.replace("time.sleep(2)  # Check every 2 seconds", "time.sleep(5)  # boskoop: alle 5 s")
open(p, "w").write(s2)
print("Toshy-Symbol sparsamer:", "ja" if s2 != s else "nicht gefunden (Toshy geaendert?)")
PY
fi
rm -f  "$K/.config/xfce4/desktop/"icons.screen*.rc "$K/.config/gtk-3.0/bookmarks"
X=$K/.config/xfce4/xfconf/xfce-perchannel-xml
rm -f "$X/displays.xml" "$X/keyboard-layout.xml" "$X/xfce4-screenshooter.xml"   # Bildschirm/Tastatur waehlt jeder selbst
rm -f  "$K/.config/autostart/tastatur-auto.desktop" "$K/.config/systemd/user/tastatur-auto.service" \
       "$K/.config/systemd/user/default.target.wants/tastatur-auto.service"
rm -f  "$K/.config/autostart/trackpad-richtung.desktop"
# Persoenliche Autostarts aus dem Referenz-Konto (Leise/Power startet systemweit aus /etc/xdg/autostart;
# eine gleichnamige Datei im Benutzerordner wuerde sie verdecken)
rm -f  "$K/.config/autostart/leise-leiste.desktop" "$K/.config/autostart/sperre-nach-strom.desktop"
# Ausschaltknopf-Waechter startet systemweit aus /etc/xdg/autostart. Solange er laeuft, steht die
# Knopf-Aktion des power-managers auf 0; der Wert des Referenz-Kontos darf nicht ins ISO (Mint-Standard: fragen)
rm -f  "$K/.config/autostart/ausschaltknopf.desktop"
sed -i '/name="power-button-action"/d' "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-power-manager.xml" 2>/dev/null || true
# Bildschirmschoner und Zeiten fuer dunklen Bildschirm/Energiesparen sind persoenlich: Mint-Standard behalten
rm -f "$X/xfce4-screensaver.xml"
sed -i -E '/name="(blank-on-(ac|battery)|dpms-on-(ac|battery)-(off|sleep)|inactivity-on-(ac|battery)|inactivity-sleep-mode-on-(ac|battery))"/d' \
    "$X/xfce4-power-manager.xml" 2>/dev/null || true
# Schwung startet systemweit aus /etc/xdg/autostart; KeePassXC-Autostart ist persoenlich (feste Skalierung);
# light-locker abgeschaltet heisst ohne eigenen Bildschirmschoner: keine Bildschirmsperre
rm -f  "$K/.config/autostart/schwung.desktop" "$K/.config/autostart/org.keepassxc.KeePassXC.desktop" \
       "$K/.config/autostart/light-locker.desktop"
# Blasses Thunar kommt im ISO als Paket; der Umweg ueber ~/.local/bin gilt nur fuer das Referenz-Konto
rm -rf "$K/.config/systemd/user/thunar.service.d"
rm -f  "$K/.config/plank/dock1/launchers/"*.dockitem
find "$K" -name '__pycache__' -prune -exec rm -rf {} +

# Dock: die Eintraege baut im-chroot.sh, wenn alle Programme installiert sind (nur was es wirklich gibt,
# keine Pfade ins eigene Home: Plank wirft Eintraege weg, deren Programm es beim ersten Start nicht findet)

# Icons/Themes liegen im ISO systemweit -> Pfade umbiegen
grep -rIl "$S/.local/share/icons" "$K" | while read -r f; do
    sed -i "s#$S/.local/share/icons#/usr/share/icons#g" "$f"; done
grep -rIl "$S/.themes" "$K" | while read -r f; do sed -i "s#$S/.themes#/usr/share/themes#g" "$f"; done
# restliche Pfade ins Referenz-Home -> Platzhalter (wird beim ersten Anmelden ersetzt)
grep -rIl "$S" "$K" | while read -r f; do sed -i "s#$S#@@HOME@@#g" "$f"; done
find "$K" -type l | while read -r l; do
    t=$(readlink "$l"); case "$t" in "$S"/*) ln -sfn "@@HOME@@${t#$S}" "$l";; esac
done
cat > "$K/.config/autostart/mac-erster-start.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Mac-Einstellungen uebernehmen
Exec=/usr/local/bin/mac-erster-start
X-GNOME-Autostart-Phase=Initialization
NoDisplay=true
EOF

# ---------- System-Dateien (werden ins ISO-Wurzelverzeichnis kopiert) ----------
put() { install -D -m "$3" "$1" "$R/$2"; }
[ -x "$C/programme/akku-limit/smc-akku" ] || cc -O2 -o "$C/programme/akku-limit/smc-akku" "$C/programme/akku-limit/smc-akku.c"
put $C/programme/akku-limit/smc-akku               usr/local/bin/smc-akku 755
put $C/programme/akku-limit/akku-limit-apply       usr/local/bin/akku-limit-apply 755
put $C/programme/akku-limit/akku-limit-gui         usr/local/bin/akku-limit-gui 755
put $C/programme/akku-limit/akku-limit.service     etc/systemd/system/akku-limit.service 644
put $C/programme/akku-limit/at.macfixer.akkulimit.policy usr/share/polkit-1/actions/at.macfixer.akkulimit.policy 644
put $C/programme/akku-limit/akku-limit.desktop     usr/share/applications/akku-limit.desktop 644
put $C/iso/erster-start.sh          usr/local/bin/mac-erster-start 755
put $C/iso/efi32-installieren.sh    usr/local/sbin/boskoop-efi32 755
put $C/config/root/etc/X11/xorg.conf.d/30-touchpad.conf etc/X11/xorg.conf.d/30-touchpad.conf 644
put $C/config/root/etc/default/zramswap                etc/default/zramswap 644
put $C/config/root/etc/udev/rules.d/70-toshy-keymapper-input.rules etc/udev/rules.d/70-toshy-keymapper-input.rules 644
put $C/config/root/etc/modules-load.d/uinput.conf      etc/modules-load.d/uinput.conf 644
put $C/config/root/etc/mbpfan.conf etc/mbpfan.conf 644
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
mkdir -p "$R/usr/share/themes" "$R/usr/share/icons"
rsync -a "$S/.themes/" "$R/usr/share/themes/"
rsync -a --exclude eigene --exclude hicolor "$S/.local/share/icons/" "$R/usr/share/icons/"

echo "--- Kontrolle ---"
echo "Hinweise auf Referenz-Konto/Rechnername: $(grep -rIlE "$S|$(hostname)" "$B" | wc -l)  (soll 0 sein)"
echo "Geheimes: $(find "$B" \( -name '*.kdbx' -o -name 'hosts.yml' -o -name 'accounts.json' -o -name 'Login Data' -o -name '*.keyring' \) | wc -l)  (soll 0 sein)"
du -sh "$K" "$R"

# ---------- dconf-Voreinstellungen (Dock, Theme, Schriften) ----------
mkdir -p "$R/etc/dconf/db/local.d" "$R/etc/dconf/profile"
printf 'user-db:user\nsystem-db:local\n' > "$R/etc/dconf/profile/user"
cat > "$R/etc/dconf/db/local.d/10-boskoop" <<'EOT'
[net/launchpad/plank/docks/dock1]
dock-items=['thunar.dockitem', 'boskoop-programme.dockitem', 'firefox.dockitem', 'xfce4-terminal.dockitem', 'keepassxc.dockitem', 'prismlauncher.dockitem', 'boskoop-einstellungen.dockitem', 'trash.dockitem']
hide-mode='intelligent'
icon-size=44
theme='Transparent'
zoom-enabled=false

[org/gnome/desktop/interface]
color-scheme='prefer-dark'
font-name='Inter 10'
gtk-theme='WhiteSur-Dark-solid'
icon-theme='WhiteSur-dark'
monospace-font-name='JetBrains Mono 10'

[apps/light-locker]
late-locking=false
lock-after-screensaver=uint32 5
lock-on-lid=false
lock-on-suspend=true
EOT
echo "dconf-Voreinstellungen geschrieben."

# Option-Taste als AltGr (fuer Toshy), egal welches Tastaturlayout beim Installieren gewaehlt wird
mkdir -p "$R/etc/X11/xorg.conf.d"
cat > "$R/etc/X11/xorg.conf.d/00-option-altgr.conf" <<'EOT'
Section "InputClass"
    Identifier "Option-Taste als AltGr"
    MatchIsKeyboard "on"
    Option "XkbOptions" "lv3:ralt_switch"
EndSection
EOT
echo "Private Schluessel: $(grep -rIlE "PRIVATE KEY|PrivateKey|BEGIN OPENSSH" "$B" | wc -l)  (soll 0 sein)"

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

# ---------- Persoenliche Reste in den Einstellungen saeubern ----------
python3 -I "$C/iso/panel-saeubern.py" "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
printf 'WebBrowser=firefox\nTerminalEmulator=xfce4-terminal\n' > "$K/.config/xfce4/helpers.rc"
sed -i 's/^Name=Thunar File Manager$/Name=Finder/' "$K/.local/share/applications/thunar.desktop"
# Finder: eigenes Symbol (Pixel-Gesicht mit Sonnenbrille) statt des Apple-Finders aus WhiteSur
sed -i 's#^Icon=.*#Icon=boskoop-finder#' "$K/.local/share/applications/thunar.desktop"
# ... und systemweit, damit das Dock "Finder" ohne Pfad ins eigene Home starten kann
if grep -q '@@HOME@@' "$K/.local/share/applications/thunar.desktop"; then
    echo "HINWEIS: thunar.desktop enthaelt Pfade ins Home, Dock nimmt das normale Thunar"
else
    put "$K/.local/share/applications/thunar.desktop" usr/local/share/applications/thunar.desktop 644
fi
# Finder: versteckte Dateien wie am Mac zuerst ausgeblendet, keine Fenstergroesse des Referenz-Kontos
sed -i -E '/name="last-(show-hidden|window-width|window-height|window-maximized)"/d' \
    "$K/.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml"
# Bildabgleich (vblank) automatisch; erster-start.sh stellt auf Intel-Grafik "glx" ein
sed -i 's#name="vblank_mode" type="string" value="[a-z]*"#name="vblank_mode" type="string" value="auto"#' \
    "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
sed -i 's/solange Minecraft laeuft/solange ein Spiel laeuft/' "$K/.config/gamemode.ini"
echo "Chrome/Claude-Reste: $(grep -rIl -i -E 'google-chrome|anthropic|claude|tuxsitter' "$K" --exclude-dir=.venv --exclude-dir=toshy | wc -l)  (soll 0 sein)"

# ---------- Willkommenstour + Mac-Extras ----------
put $C/programme/willkommen/willkommen usr/local/bin/willkommen 755
mkdir -p "$R/etc/boskoop" "$R/usr/share/applications" "$R/usr/share/xfce4/helpers"
printf "%s\n" "Eingerichtet von MacFixer · powered by wauwauweb.com" > "$R/etc/boskoop/marke"
put $C/programme/willkommen/willkommen.desktop usr/share/applications/willkommen.desktop 644
cat > "$K/.config/autostart/willkommen.desktop" <<'EOT'
[Desktop Entry]
Type=Application
Name=Willkommen
Exec=willkommen --einmal
NoDisplay=true
EOT
# Umzugsassistent "Daten vom Mac uebernehmen" (Time Machine, Mac-Festplatte, Ordner)
U=$C/programme/daten-uebernehmen
put $U/daten-uebernehmen usr/local/bin/daten-uebernehmen 755
put $U/daten-uebernehmen.desktop usr/share/applications/daten-uebernehmen.desktop 644
put $U/at.macfixer.daten-uebernehmen.policy usr/share/polkit-1/actions/at.macfixer.daten-uebernehmen.policy 644
put $U/daten-uebernehmen.svg usr/share/icons/hicolor/scalable/apps/daten-uebernehmen.svg 644

# ---------- Mac-Gewohnheiten: Spotlight, Uebersicht, Bildschirmfotos, Mission Control, aktive Ecken ----------
M=$C/programme/mac-gewohnheiten
[ -x "$M/mission-control/boskoop-ecken" ] || cc -O2 -o "$M/mission-control/boskoop-ecken" "$M/mission-control/boskoop-ecken.c" -lX11 -lXi -lXrandr
cc -O2 -o "$M/mission-control/boskoop-mission" "$M/mission-control/boskoop-mission.c" \
    $(pkg-config --cflags --libs x11 xcomposite xrender xft xrandr xdamage gio-2.0) -lm
put $M/mission-control/boskoop-mission        usr/local/bin/boskoop-mission 755
put $M/spotlight/boskoop-spotlight            usr/local/bin/boskoop-spotlight 755
put $M/spotlight/boskoop-spotlight.desktop    usr/share/applications/boskoop-spotlight.desktop 644
put $M/uebersicht/boskoop-uebersicht          usr/local/bin/boskoop-uebersicht 755
put $M/bildschirmfoto/boskoop-bildschirmfoto  usr/local/bin/boskoop-bildschirmfoto 755
put $M/mission-control/boskoop-mission-control usr/local/bin/boskoop-mission-control 755
put $M/mission-control/boskoop-ecken          usr/local/bin/boskoop-ecken 755
put $M/mission-control/boskoop-ecken-einstellen usr/local/bin/boskoop-ecken-einstellen 755
put $M/mission-control/boskoop-ecken.desktop  etc/xdg/autostart/boskoop-ecken.desktop 644
put $M/mission-control/ecken.conf             etc/xdg/boskoop/ecken.conf 644
put $M/mission-control/boskoop-ecken-einstellen.desktop usr/share/applications/boskoop-ecken-einstellen.desktop 644
put $M/mission-control/mission-control.desktop usr/share/applications/mission-control.desktop 644
for f in gewohnheiten-konto toshy-bildschirmfoto.py localsend-aktion.py; do
    put $M/$f usr/share/boskoop/mac-gewohnheiten/$f 755; done
put $M/touchegg.conf usr/share/boskoop/mac-gewohnheiten/touchegg.conf 644
install -D -m 644 "$M/touchegg.conf" "$K/.config/touchegg/touchegg.conf"
rm -f "$K/.config/touchegg/touchegg.conf.vor-boskoop" "$K/.config/Thunar/keine-uebersicht" "$K/.config/boskoop/ecken.conf"

# ---------- Mac-Lieblinge: Kontrollzentrum, Mitteilungszentrale, Night Shift, Emoji, Diktieren, ⌘Tab/⌘`, Tags ----------
# Konten bekommen es ueber die Willkommenstour (Extra "lieblinge", Standard an); siehe programme/mac-lieblinge
L=$C/programme/mac-lieblinge
sh "$L/bauen.sh" "$R/usr/local/bin"
put $L/diktat/boskoop-diktat                  usr/local/bin/boskoop-diktat 755
put $L/tags/boskoop-tags                      usr/local/bin/boskoop-tags 755
put $L/emoji/emoji.tsv                        usr/share/boskoop/emoji.tsv 644
for f in lieblinge-konto toshy-lieblinge.py tags/tags-aktion.py; do
    put $L/$f usr/share/boskoop/mac-lieblinge/$(basename $f) 755; done
put $L/diktat/einrichten.sh                   usr/share/boskoop/mac-lieblinge/diktat-einrichten.sh 755
put $L/symbole/boskoop-kontrollzentrum.svg    usr/local/share/icons/hicolor/scalable/apps/boskoop-kontrollzentrum.svg 644
for f in $L/tags/boskoop-tag-*.svg; do put $f usr/local/share/icons/hicolor/scalable/emblems/$(basename $f) 644; done
for f in boskoop-kontrollzentrum boskoop-nachtmodus boskoop-emoji boskoop-diktat; do
    put $L/starter/$f.desktop usr/share/applications/$f.desktop 644; done
put $L/starter/autostart-boskoop-nachtschicht.desktop  etc/xdg/autostart/boskoop-nachtschicht.desktop 644
put $L/starter/autostart-boskoop-diktat-taste.desktop  etc/xdg/autostart/boskoop-diktat-taste.desktop 644

# ---------- Verschiedene MacBooks (2012-2015): Skalierung, KeePassXC ----------
put $C/programme/mac-skalierung/mac-skalierung.sh usr/local/bin/mac-skalierung 755
put $C/programme/mac-skalierung/keepassxc-skaliert.sh usr/local/bin/keepassxc-skaliert 755
# Auch Starts ueber den Namen "keepassxc" (Sitzung wiederherstellen) skaliert
put $C/programme/mac-skalierung/keepassxc-skaliert.sh usr/local/bin/keepassxc 755
# alle Exec-Zeilen (auch Aktionen): fruehere feste Skalierung oder der Wrapper im eigenen Home (~/.local/bin/keepassxc)
sed -i -E 's#^Exec=env QT_SCALE_FACTOR=[0-9.]* keepassxc#Exec=keepassxc-skaliert#; s#^Exec=[^ ]*/keepassxc( |$)#Exec=keepassxc-skaliert\1#' \
    "$K/.local/share/applications/org.keepassxc.KeePassXC.desktop"
cat > "$K/.config/autostart/mac-skalierung.desktop" <<'EOT'
[Desktop Entry]
Type=Application
Name=Bildschirm-Skalierung anpassen
Exec=/usr/local/bin/mac-skalierung
X-GNOME-Autostart-Phase=Initialization
NoDisplay=true
EOT
# Akku-Limit: merken, ob dieses MacBook es unterstuetzt (fuer die Willkommenstour)
sed -i 's#^exit \$RC$#mkdir -p /run/akku-limit; [ $RC = 0 ] \&\& echo ok > /run/akku-limit/status || echo nein > /run/akku-limit/status\nexit $RC#' "$R/usr/local/bin/akku-limit-apply"
echo "KeePassXC-Start: $(grep -c '^Exec=keepassxc-skaliert' "$K/.local/share/applications/org.keepassxc.KeePassXC.desktop")  (soll >=1)"
# Starter, die auf ein Programm im eigenen Home zeigen, das neue Konten gar nicht haben
kaputt=0
for f in $(grep -rlE '^Exec=@@HOME@@/' "$K" --include='*.desktop' 2>/dev/null); do
    for z in $(sed -nE 's#^Exec=@@HOME@@/([^ ]*).*#\1#p' "$f"); do
        p="$K/$z"
        # Verweise in /etc/skel zeigen auf @@HOME@@/...: im Bundle selbst nachsehen
        if [ -L "$p" ]; then t=$(readlink "$p"); case "$t" in @@HOME@@/*) p="$K/${t#@@HOME@@/}";; esac; fi
        [ -e "$p" ] || { kaputt=$((kaputt+1)); echo "  kaputter Starter: $f -> ~/$z"; }
    done
done
echo "Kaputte Starter: $kaputt  (soll 0)"
echo "Akku-Status: $(grep -c run/akku-limit/status "$R/usr/local/bin/akku-limit-apply")  (soll 1)"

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

# ---------- Leise / Power: leiser Lüfter oder volle Leistung (Symbol oben in der Leiste) ----------
P=$C/programme/leise
put $P/leise usr/local/bin/leise 755
put $P/leise-power usr/local/bin/leise-power 755
put $P/leise-leiste usr/local/bin/leise-leiste 755
put $P/leise.conf etc/leise.conf 644
put $P/leise.service etc/systemd/system/leise.service 644
put $P/leise-resume.service etc/systemd/system/leise-resume.service 644
put $P/at.macfixer.leise.policy usr/share/polkit-1/actions/at.macfixer.leise.policy 644
put $P/leise-power.desktop usr/share/applications/leise-power.desktop 644
put $P/leise-leiste.desktop etc/xdg/autostart/leise-leiste.desktop 644

# ---------- Ausschaltknopf wie am Mac: Ctrl+Option+Cmd+Knopf faehrt sofort herunter ----------
put $C/programme/ausschaltknopf/ausschaltknopf usr/local/bin/ausschaltknopf 755
put $C/programme/ausschaltknopf/ausschaltknopf.desktop etc/xdg/autostart/ausschaltknopf.desktop 644
# ---------- Trackpad: Nachscrollen (Schwung) und weiches Scrollen im Browser aus ----------
put $C/programme/schwung/schwung usr/local/bin/schwung 755
put $C/programme/schwung/schwung.desktop etc/xdg/autostart/schwung.desktop 644
# Firefox wuerde die Scroll-Schritte von Schwung noch einmal glaetten (Pause, dann zu langer Schwung)
put $C/config/root/etc/firefox/policies/policies.json etc/firefox/policies/policies.json 644

# ---------- boskoop-Wache: Anpassungen nach Updates pruefen und wiederherstellen ----------
U=$C/programme/updatefest
put $U/boskoop-wache          usr/local/sbin/boskoop-wache 755
put $U/boskoop-wache.service  etc/systemd/system/boskoop-wache.service 644
put $U/boskoop-wache.timer    etc/systemd/system/boskoop-wache.timer 644
put $U/99boskoop-wache        etc/apt/apt.conf.d/99boskoop-wache 644
put $U/wache.conf             etc/boskoop/wache.conf 644
put $C/programme/trackpad-treiber/deb-bauen.sh   usr/local/share/boskoop/wache/trackpad-treiber/deb-bauen.sh 644
put $C/programme/thunar-blass/deb-bauen.sh       usr/local/share/boskoop/wache/thunar-blass/deb-bauen.sh 644
put $C/programme/thunar-blass/versteckt-blass.patch usr/local/share/boskoop/wache/thunar-blass/versteckt-blass.patch 644
put $C/programme/thunar-blass/uebersicht.patch usr/local/share/boskoop/wache/thunar-blass/uebersicht.patch 644
put $C/programme/thunar-blass/umbenennen.patch usr/local/share/boskoop/wache/thunar-blass/umbenennen.patch 644
put $C/programme/thunar-blass/info-folgt.patch usr/local/share/boskoop/wache/thunar-blass/info-folgt.patch 644
put $C/programme/plank-stapel/deb-bauen.sh      usr/local/share/boskoop/wache/plank-stapel/deb-bauen.sh 644
put $C/programme/plank-stapel/stapel.patch      usr/local/share/boskoop/wache/plank-stapel/stapel.patch 644
put $C/programme/plank-stapel/zoom-fluessig.patch usr/local/share/boskoop/wache/plank-stapel/zoom-fluessig.patch 644
put $C/programme/plank-stapel/minimiert.patch  usr/local/share/boskoop/wache/plank-stapel/minimiert.patch 644
put $C/programme/plank-stapel/mac-ordnung.patch usr/local/share/boskoop/wache/plank-stapel/mac-ordnung.patch 644
put $C/programme/plank-stapel/log-sicher.patch usr/local/share/boskoop/wache/plank-stapel/log-sicher.patch 644
put $C/programme/plank-stapel/papierkorb-zuruecklegen.patch usr/local/share/boskoop/wache/plank-stapel/papierkorb-zuruecklegen.patch 644
put $C/programme/plank-stapel/boskoop-dock    usr/local/bin/boskoop-dock 755
# Dock ueber die Absturz-Wache starten (Referenz-Konto startet evtl. plain "plank")
install -D -m 644 "$C/config/skel/.config/autostart/plank.desktop" "$K/.config/autostart/plank.desktop"
put $C/programme/fenster-genie/deb-bauen.sh     usr/local/share/boskoop/wache/fenster-genie/deb-bauen.sh 644
put $C/programme/fenster-genie/genie.patch      usr/local/share/boskoop/wache/fenster-genie/genie.patch 644
put $C/programme/appmenu-fest/deb-bauen.sh      usr/local/share/boskoop/wache/appmenu-fest/deb-bauen.sh 644
put $C/programme/appmenu-fest/absturz-fix.patch usr/local/share/boskoop/wache/appmenu-fest/absturz-fix.patch 644
put $U/quelle-holen.sh       usr/local/share/boskoop/wache/quelle-holen.sh 644
# zram-Einstellung gehoert dem Paket zram-tools: Kopie, die die Wache nach Updates zurueckholt
put $C/config/root/etc/default/zramswap etc/boskoop/geschuetzt/etc/default/zramswap 644
# Automatische Updates (mintupdate) sollen eigene Einstellungsdateien behalten
printf -- '--keep-configuration\n' > "$R/etc/mintupdate-automatic-upgrades.conf"

# ---------- Mac-Programme: Vorschau, Fotos, Mail/Kalender/Kontakte, iCloud, Office ----------
# einrichten.sh laeuft im chroot (braucht die installierten Programme), Konten gibt es dort noch keine
mkdir -p "$R/usr/share/boskoop/mac-programme"
rsync -a --exclude LIESMICH.md "$C/programme/mac-programme/" "$R/usr/share/boskoop/mac-programme/quelle/"
# Finder-Extras: Archive per Doppelklick auspacken, Komprimieren, Objektanzahl als Ordnergroesse (im-chroot.sh)
mkdir -p "$R/usr/share/boskoop/finder-extras"
rsync -a --exclude LIESMICH.md "$C/programme/finder-extras/" "$R/usr/share/boskoop/finder-extras/quelle/"
# Papierkorb im Dock: deutsche Texte fuer Plank (im-chroot.sh richtet sie ein)
mkdir -p "$R/usr/share/boskoop/papierkorb"
rsync -a --exclude LIESMICH.md "$C/programme/papierkorb/" "$R/usr/share/boskoop/papierkorb/quelle/"
# Pixel-Symbole (Mac-Programme, Ordner, Papierkorb; im-chroot.sh baut sie in WhiteSur ein)
mkdir -p "$R/usr/share/boskoop/pixel-symbole"
rsync -a --exclude LIESMICH.md --exclude quelle "$C/programme/pixel-symbole/" "$R/usr/share/boskoop/pixel-symbole/quelle/"

# ---------- Sprachen: Uebersetzungen der eigenen Programme (Deutsch ist eingebaut) ----------
python3 -I "$C/sprachen/mo-bauen.py" "$R/usr/share/locale"

# ---------- Eigene Hintergrundbilder (10 Motive in allen MacBook-Aufloesungen; im-chroot.sh richtet sie ein) ----------
mkdir -p "$R/usr/share/boskoop/hintergruende"
rsync -a --exclude LIESMICH.md --exclude machen.py "$C/programme/hintergruende/" "$R/usr/share/boskoop/hintergruende/quelle/"
put $C/iso/boskoop-logo.svg usr/share/icons/hicolor/scalable/apps/boskoop.svg 644
# Finder-Symbol: eigener Name, Thunars Fenstersymbol und WhiteSurs "file-manager" (dort der Apple-Finder)
for n in boskoop-finder org.xfce.thunar Thunar; do
    put $C/programme/finder-symbol/boskoop-finder.svg usr/local/share/icons/hicolor/scalable/apps/$n.svg 644
done
for t in "$R"/usr/share/icons/WhiteSur*; do
    [ -e "$t/apps/scalable/file-manager.svg" ] || continue
    put $C/programme/finder-symbol/boskoop-finder.svg "usr/local/share/icons/$(basename "$t")/apps/scalable/file-manager.svg" 644
done
# Systemeinstellungen wie am Mac; siehe programme/systemeinstellungen
put $C/programme/systemeinstellungen/boskoop-einstellungen usr/local/bin/boskoop-einstellungen 755
put $C/programme/systemeinstellungen/boskoop-einstellungen.desktop usr/share/applications/boskoop-einstellungen.desktop 644
put $C/programme/systemeinstellungen/boskoop-einstellungen.svg usr/share/icons/hicolor/scalable/apps/boskoop-einstellungen.svg 644
# Menueleisten-Symbole passend zu Hell/Dunkel (Toshy als ⌘, Apfel in Akzentfarbe)
LS=$C/programme/systemeinstellungen/leiste-symbole
for t in "$R"/usr/share/icons/WhiteSur*; do
    n=$(basename "$t"); case "$n" in WhiteSur-dark*) art=dunkel;; WhiteSur|WhiteSur-light) art=hell;; *) continue;; esac
    for f in "$LS/$art"/*.svg "$LS/boskoop-apfel.svg"; do put "$f" "usr/local/share/icons/$n/apps/scalable/$(basename "$f")" 644; done
done
for f in "$LS"/keepassxc/*.png; do put "$f" "usr/local/share/icons/application/scalable/apps/$(basename "$f")" 644; done
# Apfel-Menue oben links (wie das Apple-Menue), Programme-Symbol im Dock; siehe programme/apfelmenue
put $C/iso/boskoop-apfel.svg usr/share/icons/hicolor/scalable/apps/boskoop-apfel.svg 644
A=$C/programme/apfelmenue
put $A/boskoop-apfel usr/local/bin/boskoop-apfel 755
put $A/boskoop-apfelmenue usr/local/bin/boskoop-apfelmenue 755
put $A/boskoop-apfelmenue-zeigen usr/local/bin/boskoop-apfelmenue-zeigen 755
put $A/apfelmenue-konto usr/share/boskoop/apfelmenue/apfelmenue-konto 755
put $A/boskoop-apfelmenue.desktop usr/share/boskoop/apfelmenue/boskoop-apfelmenue.desktop 644
put $A/autostart-boskoop-apfelmenue.desktop etc/xdg/autostart/boskoop-apfelmenue.desktop 644
put $A/boskoop-programme.desktop usr/share/applications/boskoop-programme.desktop 644
# Tastenkuerzel wie am Mac (Toshy: Cmd kommt als Strg, Ctrl als Super): ⌥⌘⎋ ⌃⌘Q ⇧⌘Q; Cmd allein ohne Belegung
python3 -I - "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
p = sys.argv[1]; t = ET.parse(p); r = t.getroot()
SOLL = {"<Primary><Alt>Escape": "boskoop-apfel beenden", "<Super><Primary>q": "xflock4",
        "<Primary><Shift>q": "boskoop-apfel abmelden", "<Alt>F1": "boskoop-apfelmenue-zeigen"}
WEG = ("Super_L",)  # Cmd allein bleibt frei (sonst feuert es zusaetzlich bei Cmd+Leertaste)
for cmd in r.findall("property"):
    if cmd.get("name") != "commands": continue
    for teil in cmd.findall("property"):
        if teil.get("name") != "custom": continue
        for c in list(teil):
            if c.get("name") in SOLL or c.get("name") in WEG: teil.remove(c)
        for k, v in SOLL.items(): ET.SubElement(teil, "property", name=k, type="string", value=v)
t.write(p, encoding="UTF-8", xml_declaration=True)
PY
[ -f "$K/.config/touchegg/touchegg.conf" ] && sed -i 's#<command>xfce4-popup-whiskermenu</command>#<command>xfce4-appfinder</command>#' "$K/.config/touchegg/touchegg.conf"
# Mac-Kuerzel in Menues (⌘S statt Strg+S): GTK-Modul bauen und in /etc/skel einschalten; siehe programme/mac-kuerzel
GTKMOD=$(pkg-config --variable=libdir gtk+-3.0)/gtk-3.0/modules
if gcc -shared -fPIC -O2 -o "$B/libmac-kuerzel.so" "$C/programme/mac-kuerzel/mac-kuerzel.c" $(pkg-config --cflags --libs gtk+-3.0); then
    put "$B/libmac-kuerzel.so" "${GTKMOD#/}/libmac-kuerzel.so" 644; rm -f "$B/libmac-kuerzel.so"
else echo "HINWEIS: Mac-Kuerzel nicht gebaut (sudo apt install gcc libgtk-3-dev)"; fi
python3 -I - "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
def neu(m):
    teile = [t for t in m.group(1).split(":") if t and t != "mac-kuerzel"] + ["mac-kuerzel"]
    return 'name="Modules" type="string" value="%s"' % ":".join(teile)
s2 = re.sub(r'name="Modules" type="string" value="([^"]*)"', neu, s)
if s2 == s and "mac-kuerzel" not in s:
    s2 = s.replace('<property name="Gtk" type="empty">', '<property name="Gtk" type="empty">\n    <property name="Modules" type="string" value="mac-kuerzel"/>', 1)
open(p, "w", encoding="utf-8").write(s2)
PY
put $C/extras/ascii/boskoop.ans usr/share/boskoop/boskoop.ans 644
put $C/extras/ascii/boskoop-info usr/local/bin/boskoop-info 755
sed -i -E 's#value="/usr/share/(xfce4/backdrops|backgrounds)/[^"]*\.(jpg|png)"#value="/usr/share/backgrounds/boskoop/boskoop.jpg"#g' "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
echo "Hintergrund: $(grep -c boskoop/boskoop.jpg "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml") Eintraege"
