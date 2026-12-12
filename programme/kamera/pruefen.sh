#!/bin/sh
# Prueft boskoop-kamera ohne Mac: nachgebildete PCI-Karte 14e4:1570, DKMS und Firmware-Download als Attrappe.
#   sh programme/kamera/pruefen.sh            schnell, aendert nichts am System
#   sudo sh programme/kamera/pruefen.sh --bauen   baut den Treiber wirklich mit DKMS fuer jeden Kernel, dessen
#                                                 Header installiert sind, und raeumt danach wieder auf
D=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "ok     $1"; }
fehler() { echo "FEHLER $1"; FEHLER=1; }
pruef() { if [ "$2" = "$3" ]; then ok "$1"; else fehler "$1: ist '$2', soll '$3'"; fi; }
PY=/usr/bin/python3; [ -x /usr/bin/python3.12 ] && PY=/usr/bin/python3.12

# --- Dateien: Treiber vollstaendig, Firmware-Skript unveraendert vom Projekt
pruef "Treiber-Quelltext vollstaendig" "$(ls "$D/facetimehd"/*.c | wc -l) $(grep -c 'PACKAGE_VERSION="0.7.2"' "$D/facetimehd/dkms.conf")" "8 1"
pruef "Version im Programm passt zu dkms.conf" "$(sed -n 's/^V=//p' "$D/boskoop-kamera")" "$(sed -n 's/^PACKAGE_VERSION="\(.*\)"/\1/p' "$D/facetimehd/dkms.conf")"
pruef "Firmware-Skript unveraendert (Stand 961774d)" "$(sha256sum "$D/firmware/facetimehd-firmware-install.sh" | cut -c1-64)" "400e20691e5d2ba6a917707ed7a9db3a9e8cd6852806e9adc6e279649662db8a"
bash -n "$D/firmware/facetimehd-firmware-install.sh" && sh -n "$D/boskoop-kamera" && sh -n "$D/boskoop-kamera-hinweis" && ok "Skripte ohne Syntaxfehler" || fehler "Syntaxfehler"
grep -q -- '-k ' "$D/firmware/facetimehd-firmware-install.sh" && fehler "Firmware-Skript schaltet die TLS-Pruefung ab" || ok "Firmware-Download mit TLS-Pruefung"
"$PY" -I -m py_compile "$D/boskoop-kamera-fenster" 2>/dev/null && ok "Fenster ohne Syntaxfehler" || fehler "boskoop-kamera-fenster: Syntaxfehler"
rm -rf "$D/__pycache__"

# --- Attrappen: dkms merkt sich in einer Datei, was "installiert" ist; die Firmware kommt aus einem Skript
mkdir -p "$T/bin"
cat > "$T/bin/dkms" <<'DK'
#!/bin/sh
L=$DKMS_ATTRAPPE
case "$1" in
  status) [ -s "$L" ] && cat "$L"; exit 0;;
  add) exit 0;;
  install) [ -n "$DKMS_KAPUTT" ] && exit 1; echo "$2, $4, x86_64: installed" > "$L"; exit 0;;
  remove) : > "$L"; exit 0;;
esac
DK
chmod +x "$T/bin/dkms"
cat > "$T/fw.sh" <<'FW'
[ -n "$FW_KAPUTT" ] && exit 1
mkdir -p "$1"; if [ "$2" = --osx-10.11.5 ]; then echo alt > "$1/firmware.bin"; else echo neu > "$1/firmware.bin"; echo x > "$1/1771_01XX.dat"; fi
FW
mac() {   # ORDNER [ohne]
  R=$1; rm -rf "$R"; mkdir -p "$R/sys/bus/pci/devices/0000:00:02.0" "$R/sys/class/video4linux" "$R/sys/module"
  echo 0x8086 > "$R/sys/bus/pci/devices/0000:00:02.0/vendor"; echo 0x0a2e > "$R/sys/bus/pci/devices/0000:00:02.0/device"
  if [ "$2" != ohne ]; then mkdir -p "$R/sys/bus/pci/devices/0000:02:00.0"
    echo 0x14e4 > "$R/sys/bus/pci/devices/0000:02:00.0/vendor"; echo 0x1570 > "$R/sys/bus/pci/devices/0000:02:00.0/device"; fi
  : > "$T/dkms.liste"
}
treiber_laeuft() { mkdir -p "$R/sys/module/facetimehd" "$R/sys/class/video4linux/video0"; echo "Apple Facetime HD" > "$R/sys/class/video4linux/video0/name"; }
K() { PATH="$T/bin:$PATH" DKMS_ATTRAPPE=$T/dkms.liste KAMERA_WURZEL=$R KAMERA_TEST=1 KAMERA_TEILE=$D KAMERA_KERNEL=7.0.0-44-generic \
      KAMERA_TEST_FIRMWARE=$T/fw.sh KAMERA_QUELLE=$R/usr/src KAMERA_LOG=$R/kamera.log LANG=de_DE.UTF-8 sh "$D/boskoop-kamera" "$@"; }

mac "$T/a" ohne
pruef "Mac ohne diese Kamera: Zustand" "$(K status --wort)" keine
pruef "Mac ohne diese Kamera: einrichten tut nichts" "$(K einrichten >/dev/null; echo $?) $(ls "$R" | tr '\n' ' ')" "2 sys "
mac "$T/b"
pruef "Kamera da, nicht eingerichtet" "$(K status --wort)" fehlt
K status | grep -q "noch nicht eingerichtet" && ok "status sagt es in Worten" || fehler "status: $(K status)"
aus=$(K einrichten); rc=$?
pruef "einrichten: Treiber, Firmware, Sperre fuer bdc_pci" "$rc $(cat "$T/dkms.liste") $(cat "$R/lib/firmware/facetimehd/firmware.bin") $(grep -c '^blacklist bdc_pci' "$R/etc/modprobe.d/boskoop-kamera.conf") $(ls "$R/usr/src/facetimehd-0.7.2/fthd_drv.c" | wc -l)" \
      "0 facetimehd/0.7.2, 7.0.0-44-generic, x86_64: installed neu 1 1"
pruef "nach dem Bild: Treiber darf beim Hochfahren laden" "$(grep -c '^blacklist facetimehd' "$R/etc/modprobe.d/boskoop-kamera.conf")" 0
treiber_laeuft
pruef "danach: bereit" "$(K status --wort)" bereit
K status | grep -q "/dev/video0" && ok "status nennt das Geraet" || fehler "status: $(K status)"
echo eigene > "$R/lib/firmware/facetimehd/firmware.bin"
K einrichten >/dev/null
pruef "zweites einrichten laesst vorhandene Firmware in Ruhe" "$(cat "$R/lib/firmware/facetimehd/firmware.bin")" eigene
K einrichten --alte-firmware >/dev/null
pruef "--alte-firmware holt die aeltere" "$(cat "$R/lib/firmware/facetimehd/firmware.bin")" alt
K entfernen >/dev/null
pruef "entfernen: alles weg" "$(cat "$T/dkms.liste") $(ls "$R/lib/firmware" 2>/dev/null | wc -l) $(ls "$R/etc/modprobe.d" | wc -l) $(ls "$R/usr/src" | wc -l)" " 0 0 0"

# kein Bild mit der neuen Firmware: einmal mit der aelteren versuchen, dann ehrlich melden
mac "$T/c"; treiber_laeuft
aus=$(KAMERA_TEST_BILD=1 K einrichten); rc=$?
pruef "kein Bild: aeltere Firmware versucht, dann Fehler" "$rc $(cat "$R/lib/firmware/facetimehd/firmware.bin") $(echo "$aus" | grep -c 'kein Bild')" "1 alt 2"
pruef "kein Bild: Treiber laedt beim Hochfahren nicht von selbst" "$(grep -c '^blacklist facetimehd' "$R/etc/modprobe.d/boskoop-kamera.conf")" 1
# Treiber laesst sich nicht bauen / Firmware nicht holen: Fehler, nichts halb Fertiges behauptet
mac "$T/d"
pruef "Treiber baut nicht: Fehler mit Hinweis aufs Protokoll" "$(DKMS_KAPUTT=1 K einrichten | grep -c 'boskoop-kamera.log\|kamera.log'; )" 1
mac "$T/e"
pruef "Firmware nicht zu holen: Fehler" "$(FW_KAPUTT=1 K einrichten >/dev/null; echo $?) $(K status --wort)" "1 fehlt"

# --- Hinweis beim Anmelden: Menue-Eintrag nur auf Macs mit Kamera, Marke nur wenn sie noch fehlt
for z in keine bereit; do printf '#!/bin/sh\necho %s\n' "$z" > "$T/k-$z"; chmod +x "$T/k-$z"; done
mkdir -p "$T/h1" "$T/h2"
HOME=$T/h1 BOSKOOP_KAMERA=$T/k-keine BOSKOOP_KAMERA_EINTRAG=$D/boskoop-kamera.desktop "$PY" -I "$D/boskoop-kamera-fenster" --hinweis
pruef "Hinweis: Mac ohne Kamera bekommt nichts" "$(find "$T/h1" -type f | wc -l)" 0
HOME=$T/h2 BOSKOOP_KAMERA=$T/k-bereit BOSKOOP_KAMERA_EINTRAG=$D/boskoop-kamera.desktop "$PY" -I "$D/boskoop-kamera-fenster" --hinweis
pruef "Hinweis: Mac mit fertiger Kamera bekommt den Menue-Eintrag, keinen Hinweis" "$(ls "$T/h2/.local/share/applications" 2>/dev/null) $(ls "$T/h2/.config/boskoop" 2>/dev/null | wc -l)" "boskoop-kamera.desktop 0"
# Kamera da, aber nicht eingerichtet: Menue-Eintrag, genau ein Hinweis (auch beim zweiten Anmelden kein weiterer)
printf '#!/bin/sh\necho fehlt\n' > "$T/k-fehlt"; chmod +x "$T/k-fehlt"
mkdir -p "$T/h3" "$T/bin"
printf '#!/bin/sh\necho "$@" >> "%s"\n' "$T/h3/gemeldet" > "$T/bin/notify-send"; chmod +x "$T/bin/notify-send"
for i in 1 2; do
  HOME=$T/h3 PATH=$T/bin:$PATH BOSKOOP_KAMERA_WARTEN=0 BOSKOOP_KAMERA=$T/k-fehlt BOSKOOP_KAMERA_EINTRAG=$D/boskoop-kamera.desktop "$PY" -I "$D/boskoop-kamera-fenster" --hinweis
done
pruef "Hinweis: Mac mit Kamera ohne Treiber bekommt Menue-Eintrag und genau einen Hinweis" "$(ls "$T/h3/.local/share/applications" 2>/dev/null) $(grep -c einrichten= "$T/h3/gemeldet" 2>/dev/null)" "boskoop-kamera.desktop 1"
# Ruhezustand: Treiber vorher entladen, danach wieder laden; nur wenn er geladen war, und nicht, wenn er benutzt wird
mac "$T/s1"; treiber_laeuft
K schlaf pre;  pruef "Schlaf: vor dem Einschlafen ist der Treiber entladen" "$([ -d "$R/sys/module/facetimehd" ] && echo da || echo weg) $([ -e "$R/run/boskoop-kamera-schlaf" ] && echo Marke)" "weg Marke"
K schlaf post; pruef "Schlaf: nach dem Aufwachen ist er wieder geladen" "$([ -d "$R/sys/module/facetimehd" ] && echo da || echo weg) $([ -e "$R/run/boskoop-kamera-schlaf" ] && echo Marke)" "da "
mac "$T/s2"
K schlaf pre; K schlaf post; pruef "Schlaf: war er nicht geladen, wird er auch nicht geladen" "$([ -d "$R/sys/module/facetimehd" ] && echo da || echo weg)" "weg"
mac "$T/s3"; treiber_laeuft
KAMERA_TEST_BENUTZT=1 K schlaf pre; pruef "Schlaf: Kamera in Benutzung bleibt, wie sie ist" "$([ -d "$R/sys/module/facetimehd" ] && echo da || echo weg) $([ -e "$R/run/boskoop-kamera-schlaf" ] && echo Marke)" "da "
pruef "Paket: der Ruhezustand ruft boskoop-kamera" "$(grep -c '^put .*boskoop-kamera-schlaf usr/lib/systemd/system-sleep/boskoop-kamera 755' "$D/../../paket/inhalt.sh") $(sh -n "$D/boskoop-kamera-schlaf" && echo ok)" "1 ok"
# Eintrag fuer alle Konten (macht das Paket bei jedem Update): nur auf Macs mit Kamera, sonst wieder weg
mac "$T/m1"; K eintrag
pruef "Eintrag: Mac mit Kamera bekommt 'Kamera einrichten' ins Programm-Menue" "$(ls "$R/usr/local/share/applications" 2>/dev/null)" "boskoop-kamera.desktop"
mac "$T/m2" ohne; mkdir -p "$R/usr/local/share/applications"; : > "$R/usr/local/share/applications/boskoop-kamera.desktop"; K eintrag
pruef "Eintrag: Mac ohne Kamera bekommt keinen (ein alter verschwindet)" "$(ls "$R/usr/local/share/applications" | wc -l)" 0
pruef "Paket: das Update legt den Eintrag an" "$(grep -c '^\[ -x /usr/local/sbin/boskoop-kamera \] && /usr/local/sbin/boskoop-kamera eintrag' "$D/../../paket/postinst")" 1
# Der Hinweis ist im Paket, und was er startet, auch
I=$D/../../paket/inhalt.sh
pruef "Paket: Hinweis beim Anmelden ist drin, samt Skript" "$(grep -c '^put .*boskoop-kamera-hinweis.desktop etc/xdg/autostart/' "$I") $(grep -c '^put .*usr/local/bin/boskoop-kamera-hinweis 755' "$I") $(grep -c '^Exec=/usr/local/bin/boskoop-kamera-hinweis$' "$D/boskoop-kamera-hinweis.desktop")" "1 1 1"

# --- echter Bau mit DKMS (nur auf Wunsch, als root): fuer jeden Kernel mit installierten Headern
if [ "$1" = --bauen ]; then
  if [ "$(id -u)" != 0 ] || ! command -v dkms >/dev/null 2>&1; then fehler "--bauen braucht root und dkms"
  else
    n=0
    for b in /lib/modules/*/build/Makefile; do
      [ -e "$b" ] || continue
      kv=${b#/lib/modules/}; kv=${kv%%/*}; n=$((n + 1)); mac "$T/bau"
      KAMERA_WURZEL=$R KAMERA_TEST=1 KAMERA_TEILE=$D KAMERA_KERNEL=$kv KAMERA_TEST_FIRMWARE=$T/fw.sh sh "$D/boskoop-kamera" einrichten >/dev/null
      ko=$(find "/lib/modules/$kv" -name 'facetimehd.ko*' | head -1)
      if [ -n "$ko" ] && modinfo "$ko" | grep -q 'pci:v000014E4d00001570'; then ok "echter Bau fuer Kernel $kv: $(modinfo -F vermagic "$ko" | cut -d' ' -f1)"
      else fehler "echter Bau fuer Kernel $kv: $(tail -3 /var/log/boskoop-kamera.log 2>/dev/null | tr '\n' ' ')"; fi
      KAMERA_WURZEL=$R KAMERA_TEST=1 KAMERA_KERNEL=$kv sh "$D/boskoop-kamera" entfernen >/dev/null
      [ -z "$(dkms status facetimehd)" ] && [ ! -e /usr/src/facetimehd-0.7.2 ] || fehler "echter Bau: nach entfernen nicht sauber"
    done
    [ "$n" -gt 0 ] || fehler "--bauen: keine Kernel-Header installiert"
  fi
fi

[ "$FEHLER" = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
