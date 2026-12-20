#!/bin/sh
# Nimmt die boskoop-Pixel-Symbole wieder heraus (WhiteSur zeigt dann wieder seine eigenen).
#   sudo sh zurueck.sh   (alles)      sh zurueck.sh   (nur eigenes Konto)
raus() { # $1 = Theme-Ordner
    [ -d "$1" ] || return 0   # Muster ohne Treffer ("WhiteSur*"): sonst legte touch eine leere Datei dieses Namens an
    t=$1; rm -rf "$t/boskoop-pixel" "$t/boskoop-pixel@2x"
    [ -f "$t/index.theme" ] && python3 -I - "$t/index.theme" <<'PY'
import sys
p = sys.argv[1]; z = open(p, encoding="utf-8").read().splitlines(); o = []; weg = False
for l in z:
    for key in ("Directories=", "ScaledDirectories="):
        if l.startswith(key):
            l = key + ",".join(d for d in l.split("=", 1)[1].split(",") if not d.startswith("boskoop-pixel"))
    if l.startswith("["):
        weg = l.startswith("[boskoop-pixel")
    if not weg:
        o.append(l)
while o and o[-1] == "":
    o.pop()
open(p, "w", encoding="utf-8").write("\n".join(o) + "\n")
PY
    touch "$t"; [ -f "$t/icon-theme.cache" ] && gtk-update-icon-cache -f -q "$t" 2>/dev/null && chown --reference="$t" "$t/icon-theme.cache" 2>/dev/null
    true
}
if [ "$(id -u)" = 0 ]; then
    systemctl disable --now boskoop-kalender.timer >/dev/null 2>&1
    rm -f /etc/systemd/system/boskoop-kalender.service /etc/systemd/system/boskoop-kalender.timer /usr/local/bin/boskoop-kalender-heute
    systemctl daemon-reload 2>/dev/null
    # die boskoop-...-Namen in hicolor bleiben: boskoops Programm-Eintraege verwenden sie
    rm -rf /usr/share/boskoop/pixel-symbole
    for t in /usr/share/icons/WhiteSur* /home/*/.local/share/icons/WhiteSur*; do raus "$t"; done
else
    for t in "$HOME"/.local/share/icons/WhiteSur*; do raus "$t"; done
fi
echo "Pixel-Symbole entfernt (Dock neu starten oder ab- und anmelden)."
