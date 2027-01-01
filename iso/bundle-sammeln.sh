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
# GameMode: gilt systemweit aus /etc/gamemode.ini (Paket boskoop), nichts ins Konto kopieren
for f in .gtkrc-2.0 .gtkrc-xfce; do
    [ -f "$S/$f" ] && install -D -m 644 "$S/$f" "$K/$f"
done

# Persoenliches / Geraeteabhaengiges raus
rm -rf "$K/.config/toshy/"*.bak* "$K/.config/xfce4/xfce4-screenshooter" "$K/.config/toshy/keymapper-temp"
# Toshy: Das ⌘-Symbol oben rechts gehoert ab Werk dazu, auch wenn es im Referenz-Konto ausgeschaltet ist;
# die Liste zuletzt benutzter Tastaturbelegungen und persoenliche Bemerkungen nicht
ln -sfn "$S/.local/share/applications/Toshy_Tray.desktop" "$K/.config/autostart/Toshy_Tray.desktop"
[ -f "$K/.config/toshy/toshy_config.py" ] && sed -i 's/(Michael: /(/' "$K/.config/toshy/toshy_config.py"
if [ -f "$K/.config/toshy/toshy_user_preferences.sqlite" ]; then
    python3 -I - "$K/.config/toshy/toshy_user_preferences.sqlite" <<'PY'
import sqlite3, sys
d = sqlite3.connect(sys.argv[1])
d.execute("UPDATE config_preferences SET value='True' WHERE name='autoload_tray_icon'")
d.execute("DELETE FROM mru_layouts")
d.commit(); d.execute("VACUUM"); d.close()
PY
fi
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
# Lage der Symbole nennt Dateien vom Schreibtisch des Referenz-Kontos, bookmarks dessen Ordner
rm -rf "$K/.config/xfce4/desktop" "$K/.config/gtk-3.0/bookmarks"
X=$K/.config/xfce4/xfconf/xfce-perchannel-xml
rm -f "$X/displays.xml" "$X/keyboard-layout.xml" "$X/xfce4-screenshooter.xml"   # Bildschirm/Tastatur waehlt jeder selbst
cp "$C/config/skel/.config/xfce4/xfconf/xfce-perchannel-xml/displays.xml" "$X/displays.xml"   # nur: neuer Bildschirm erweitert ohne Nachfrage
rm -f  "$K/.config/autostart/tastatur-auto.desktop" "$K/.config/systemd/user/tastatur-auto.service" \
       "$K/.config/systemd/user/default.target.wants/tastatur-auto.service"
rm -f  "$K/.config/autostart/trackpad-richtung.desktop"
# Nur echte Autostart-Eintraege mitnehmen: Sicherungskopien (*.alt, *.bak, *~ ...) des Referenz-Kontos nicht
find "$K/.config/autostart" -maxdepth 1 -type f ! -name "*.desktop" -delete 2>/dev/null || true
# Aus dem Referenz-Konto nur Toshy. Alles andere startet systemweit aus /etc/xdg/autostart: eine Kopie hier
# wuerde neuere Fassungen aus dem Paket fuer immer verdecken, und eigene Programme gehoeren nicht ins ISO.
find "$K/.config/autostart" -mindepth 1 -maxdepth 1 ! -name 'Toshy_*' -delete
# Mints Systemberichte-Symbol "(i)" startet in neuen Konten nicht
printf '[Desktop Entry]\nType=Application\nName=System Reports\nExec=mintreport-tray\nHidden=true\n' > "$K/.config/autostart/mintreport.desktop"
# Mints Aktualisierungsverwaltung auch nicht: ihr Symbol oben rechts oeffnete das alte Fenster statt boskoops
# Softwareupdate (meldet Updates selbst). Bestehende Konten: nachruesten/schritte/99-update-symbol-weg.sh
printf '[Desktop Entry]\nType=Application\nName=Update Manager\nExec=mintupdate-launcher\nHidden=true\n' > "$K/.config/autostart/mintupdate.desktop"
# Persoenliche Autostarts aus dem Referenz-Konto (Leise/Power startet systemweit aus /etc/xdg/autostart;
# eine gleichnamige Datei im Benutzerordner wuerde sie verdecken)
rm -f  "$K/.config/autostart/leise-leiste.desktop" "$K/.config/autostart/sperre-nach-strom.desktop"
# ... aber neue Konten haben boskoops Menues oben rechts schon in der Leiste: dort steckt Leise/Power im
# Akku-Menue. Das eigene Leise/Power-Symbol gar nicht erst starten (sonst stand es nach dem Anmelden
# ein paar Sekunden hinter einem Pfeil, samt haengendem "Energiemodus"-Hinweis, bis boskoop-nachruesten
# es wegnahm). boskoop-leiste-konto aus holt es zurueck.
printf '[Desktop Entry]\nType=Application\nName=Leise / Power\nHidden=true\n' > "$K/.config/autostart/leise-leiste.desktop"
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
rm -rf "$K/.config/plank/"*/launchers*; mkdir -p "$K/.config/plank/dock1/launchers"
# Probe-Einstellungen fuer Dienste: die gueltigen Fassungen kommen mit dem Paket nach /etc/systemd/user
find "$K/.config/systemd/user" -name '*.conf' -path '*.service.d/*' -delete
find "$K/.config/systemd/user" -type d -name '*.service.d' -empty -delete
# Aus dem Referenz-Konto nur Toshys Dienste. Eingeschaltete Zeitplaene (Schlafenszeit, Ordner aufraeumen) sind
# persoenlich: sonst ginge jeder neue Mac zu dessen Zeiten schlafen. boskoops Dienste kommen mit dem Paket.
find "$K/.config/systemd/user" \( -type f -o -type l \) ! -iname '*toshy*' -delete
find "$K/.config/systemd/user" -mindepth 1 -depth -type d -empty -delete
rm -f  "$K/.config/touchegg/".touchegg*.lock "$K/.config/Thunar/spaltenbreiten"
# Menueleiste am zweiten Bildschirm (boskoop-bildschirme, Nummern ab 1000): nur im Referenz-Konto
rm -rf "$K/.config/xfce4/panel/"*-1[0-9][0-9][0-9] "$K/.config/xfce4/panel/"*-1[0-9][0-9][0-9].rc
python3 -I "$C/iso/konto-saeubern.py" "$X"
find "$K" -name '__pycache__' -prune -exec rm -rf {} +

# Dock: die Eintraege baut im-chroot.sh, wenn alle Programme installiert sind (nur was es wirklich gibt,
# keine Pfade ins eigene Home: Plank wirft Eintraege weg, deren Programm es beim ersten Start nicht findet)

# Icons/Themes liegen im ISO systemweit -> Pfade umbiegen
grep -rIl "$S/.local/share/icons" "$K" | while read -r f; do
    sed -i "s#$S/.local/share/icons#/usr/share/icons#g" "$f"; done
grep -rIl "$S/.themes" "$K" | while read -r f; do sed -i "s#$S/.themes#/usr/share/themes#g" "$f"; done
# Akzentfarbe des Referenz-Kontos (z. B. WhiteSur-Dark-solid-graphit, Rahmen WhiteSur-Dark-solid-xhdpi-blau) gibt es nur in dessen ~/.local/share/themes:
# neue Konten bekommen das Grundthema (Akzent Blau), sonst faellt GTK auf ein helles Standardthema zurueck
# "Kontrast erhöhen" (Zusatz-Thema <Thema>-kontrast) gibt es ebenso nur im Referenz-Konto
grep -rIlE 'WhiteSur-[A-Za-z-]*-kontrast\b' "$K" | while read -r f; do sed -i -E 's#(WhiteSur-[A-Za-z-]*)-kontrast\b#\1#g' "$f"; done
grep -rIlE 'WhiteSur-[A-Za-z-]*-(blau|lila|rosa|rot|orange|gelb|gruen|graphit)\b' "$K" | while read -r f; do
    sed -i -E 's#(WhiteSur-[A-Za-z-]*)-(blau|lila|rosa|rot|orange|gelb|gruen|graphit)\b#\1#g' "$f"; done
rm -f "$K/.config/boskoop/akzent"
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

# ---------- System-Dateien, die nur ins ISO gehoeren ----------
# boskoops eigene Programme und Systemdateien kommen als Paket "boskoop" (paket/inhalt.sh),
# iso-bauen.sh baut es, im-chroot.sh installiert es. Updates kommen dann ueber die Paketquelle.
put() { install -D -m "$3" "$1" "$R/$2"; }
# Einstellungen, die anderen Paketen gehoeren (zram-tools, mbpfan): nur im ISO, nicht im Paket boskoop
put $C/config/root/etc/default/zramswap                etc/default/zramswap 644
put $C/config/root/etc/mbpfan.conf etc/mbpfan.conf 644
# Firefox wuerde die Scroll-Schritte von Schwung noch einmal glaetten (nur ISO: der Pfad koennte einem
# Firefox-Paket gehoeren, dann darf ihn das Paket boskoop nicht mitbringen)
put $C/config/root/etc/firefox/policies/policies.json etc/firefox/policies/policies.json 644
mkdir -p "$R/usr/share/themes" "$R/usr/share/icons"
rsync -a "$S/.themes/" "$R/usr/share/themes/"
# nur die Themen des Setups, keine Symbole selbst installierter Programme
for t in "$S"/.local/share/icons/WhiteSur*; do [ -d "$t" ] && rsync -a --exclude boskoop-eigene "$t" "$R/usr/share/icons/"; done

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

[org/x/apps/portal]
color-scheme='prefer-dark'

# WLAN- und Bluetooth-Symbol im Statusbereich gleich aus: neue Konten haben boskoops Menues oben rechts.
# nm-applet und blueman-applet laufen weiter (Passwoerter, Kopplungs-PINs). Ohne diese Voreinstellung
# standen sie nach dem Anmelden ein paar Sekunden hinter einem Pfeil, bis boskoop-nachruesten sie wegnahm.
[org/gnome/nm-applet]
show-applet=false

[org/blueman/general]
plugin-list=['!StatusIcon', '!ShowConnected']

# Alte Aktualisierungsverwaltung: kein Hakerl "alles aktuell" mehr oben rechts (boskoop hat das Softwareupdate
# in den Systemeinstellungen). Mints eigene Einstellung; bei Updates kaeme das Symbol trotzdem, darum startet
# mintupdate in neuen Konten gar nicht mit (siehe oben, autostart/mintupdate.desktop).
[com/linuxmint/updates]
hide-systray=true
# Ihr Willkommensfenster ginge in jedem neuen Konto nach ein paar Minuten von selbst auf
show-welcome-page=false

[apps/light-locker]
late-locking=false
lock-after-screensaver=uint32 5
lock-on-lid=false
lock-on-suspend=true
EOT
echo "dconf-Voreinstellungen geschrieben."

echo "Private Schluessel: $(grep -rIlE "PRIVATE KEY|PrivateKey|BEGIN OPENSSH" "$B" | wc -l)  (soll 0 sein)"


# ---------- Persoenliche Reste in den Einstellungen saeubern ----------
python3 -I "$C/iso/panel-saeubern.py" "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
printf 'WebBrowser=firefox\nTerminalEmulator=xfce4-terminal\n' > "$K/.config/xfce4/helpers.rc"
sed -i -E -e '/^(Name|GenericName)\[/d' -e 's/^GenericName=.*/GenericName=File Manager\nGenericName[de]=Dateiverwaltung/' -e 's/^Name=(Thunar File Manager|Finder|Sniffer|Spürnase)$/Name=Sniffer\nName[de]=Spürnase/' "$K/.local/share/applications/thunar.desktop"
# Spuernase (wie der Finder): eigenes Symbol (Pixel-Gesicht mit Sonnenbrille) statt des Apple-Finders aus WhiteSur
sed -i 's#^Icon=.*#Icon=boskoop-finder#' "$K/.local/share/applications/thunar.desktop"
# ... und systemweit, damit das Dock die "Spürnase" ohne Pfad ins eigene Home starten kann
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
echo "Chrome/Claude-Reste: $(grep -rIl -i -E 'google-chrome|anthropic|claude|tuxsitter' "$K" --exclude-dir=.venv --exclude-dir=toshy | wc -l)  (soll 0 sein)"

# ---------- Willkommenstour + Mac-Extras ----------
mkdir -p "$R/etc/boskoop" "$R/usr/share/applications" "$R/usr/share/xfce4/helpers"
printf "%s\n" "Eingerichtet von MacFixer · powered by wauwauweb.com" > "$R/etc/boskoop/marke"
cat > "$K/.config/autostart/willkommen.desktop" <<'EOT'
[Desktop Entry]
Type=Application
Name=Willkommen
Exec=willkommen --einmal
NoDisplay=true
EOT

# Mac-Gewohnheiten: Wischgesten fuer neue Konten (Programme kommen mit dem Paket)
install -D -m 644 "$C/programme/mac-gewohnheiten/touchegg.conf" "$K/.config/touchegg/touchegg.conf"
rm -f "$K/.config/touchegg/touchegg.conf.vor-boskoop" "$K/.config/Thunar/keine-uebersicht" "$K/.config/boskoop/ecken.conf"

# ---------- Verschiedene MacBooks (2012-2015): Skalierung, KeePassXC ----------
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

# Dock ueber die Absturz-Wache starten (Referenz-Konto startet evtl. plain "plank")
install -D -m 644 "$C/config/skel/.config/autostart/plank.desktop" "$K/.config/autostart/plank.desktop"
# Automatische Updates (mintupdate) sollen eigene Einstellungsdateien behalten
printf -- '--keep-configuration\n' > "$R/etc/mintupdate-automatic-upgrades.conf"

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
# Mac-Kuerzel in Menues (⌘S statt Strg+S) in /etc/skel einschalten (das GTK-Modul kommt mit dem Paket)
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
sed -i -E 's#value="/usr/share/(xfce4/backdrops|backgrounds)/[^"]*\.(jpg|png)"#value="/usr/share/backgrounds/boskoop/boskoop.jpg"#g' "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
echo "Hintergrund: $(grep -c boskoop/boskoop.jpg "$K/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml") Eintraege"

# ---------- Endkontrolle: nichts Persoenliches im Bundle, sonst bricht der ISO-Bau ab ----------
schlecht=0
pruefe() {   # pruefe BESCHREIBUNG LISTE
    n=$(printf '%s' "$2" | grep -c .) || true
    echo "$1: $n  (soll 0 sein)"
    [ "$n" = 0 ] || { printf '%s\n' "$2" | head -10 | sed 's/^/    /'; schlecht=1; }
}
echo "--- Endkontrolle ---"
# -a: auch in Binaerdateien und Datenbanken; Verweise (Symlinks) extra
pruefe "Pfade ins Referenz-Konto, Rechnername" "$(grep -rlaE "$S(/|\"|'|$)|$(hostname)" "$B" || true; find "$B" -type l -lname "$S/*")"
pruefe "Programme des Referenz-Kontos" "$(grep -rIliE 'photocraft|storyteller|brave-browser|google-chrome|anthropic|spotify|org\.signal|minecraft-urs' \
    "$B" --exclude-dir=toshy --exclude-dir=icons || true; find "$B" -iname '*photocraft*')"
pruefe "Geheimes" "$(grep -rlaE 'PRIVATE KEY-----|PrivateKey=' "$B" --exclude-dir=.venv || true
    find "$B" \( -name '*.kdbx' -o -name hosts.yml -o -name accounts.json -o -name 'Login Data' -o -name '*.keyring' -o -name 'key*.db' -o -name '.bash_history' \))"
pruefe "Fremde Dienste und Zeitplaene" "$(find "$K/.config/systemd/user" \( -type f -o -type l \) ! -iname '*toshy*' 2>/dev/null)"
pruefe "Angeheftete Dock-Programme" "$(find "$K/.config/plank" -name '*.dockitem')"
[ $schlecht = 0 ] || { echo "ABBRUCH: Persoenliches im Bundle"; exit 1; }
echo "Bundle fertig."
