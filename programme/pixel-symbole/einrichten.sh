#!/bin/sh
# boskoop-Pixel-Symbole einbauen: eigene Symbole fuer Mac-Programme, Ordner und Papierkorb.
#   sudo sh einrichten.sh     systemweit, fuer alle Konten, mit taeglich neuem Kalenderblatt
#   sh einrichten.sh          nur im eigenen Konto (ohne sudo; Kalenderdatum dann nicht taeglich)
# Rueckgaengig: sudo sh zurueck.sh
# Wie: in jedes WhiteSur-Symbolthema kommt ein eigener Ordner boskoop-pixel, ganz vorne in index.theme
# und fuer alle Groessen (8-512) zustaendig. So gewinnt in JEDER Groesse dasselbe Bild; WhiteSur selbst
# bleibt unveraendert darunter. Updatefest: apt fasst WhiteSur, /usr/local und die Konten nicht an.
D=$(dirname "$(readlink -f "$0")")
FINDER=$D/../finder-symbol/boskoop-finder.svg
[ -f "$FINDER" ] || FINDER=/usr/local/share/icons/hicolor/scalable/apps/boskoop-finder.svg
# --konto: von der Einrichtung mit Systemrechten fuer jedes Konto aufgerufen (boskoop-als-konto). Sie fasst die
# Dateien in den Konten nie selbst an; das Thema im Konto baut das Konto mit seinen eigenen Rechten um.
KONTO=; [ "$1" = --konto ] && KONTO=1
[ -n "$KONTO" ] && [ "$(id -u)" = 0 ] && exit 0

if [ -n "$KONTO" ] && [ -f /usr/share/boskoop/pixel-symbole/namen.txt ]; then
    Q=/usr/share/boskoop/pixel-symbole      # gerade vom System aufgefrischt, hier nur gelesen
elif [ "$(id -u)" = 0 ]; then
    Q=/usr/share/boskoop/pixel-symbole
    if [ "$(readlink -f "$D")" != "$(readlink -f "$Q/quelle" 2>/dev/null)" ]; then
        mkdir -p "$Q"; rm -rf "$Q/symbole"
        cp -r "$D/symbole" "$Q/symbole"; cp "$D/namen.txt" "$Q/namen.txt"
    else
        cp -r "$D/symbole" "$Q/" 2>/dev/null; cp "$D/namen.txt" "$Q/namen.txt"
    fi
    [ -f "$FINDER" ] && cp "$FINDER" "$Q/symbole/@finder.svg"
else
    Q=$(mktemp -d); trap 'rm -rf "$Q"' EXIT
    cp -r "$D/symbole" "$Q/symbole"; cp "$D/namen.txt" "$Q/namen.txt"
    [ -f "$FINDER" ] && cp "$FINDER" "$Q/symbole/@finder.svg"
fi

GROESSEN="16 22 24 32 48 64 96 128 256 512"
setze() { # $1 = Theme-Ordner mit index.theme
    t=$1; z=$t/boskoop-pixel
    # nur Themen, die dem gehoeren, der hier arbeitet (System: root, Konto: das Konto selbst)
    [ -O "$t" ] && [ -O "$t/index.theme" ] && [ ! -L "$t/index.theme" ] || return 0
    rm -rf "$z" "$t/boskoop-pixel@2x"; mkdir -p "$z/scalable"
    grep -v '^#' "$Q/namen.txt" | while read -r motiv namen; do
        [ -n "$motiv" ] || continue
        f=$Q/symbole/$motiv.svg
        [ "$motiv" = kalender ] && f=$Q/symbole/kalender/$(date +%-d).svg
        [ -f "$f" ] || continue
        for n in $namen; do cp "$f" "$z/scalable/$n.svg"; done
    done
    # Ein Bild, aber fuer jede uebliche Groesse ein eigener Eintrag: GTK nimmt sonst bei 16/22/24 px
    # die festen WhiteSur-Ordner (die zeichnen kleine Bilder anders) und bei 128 px dessen scalable.
    for g in $GROESSEN; do ln -sfn scalable "$z/$g"; ln -sfn scalable "$z/$g@2x"; done
    python3 -I - "$t/index.theme" $GROESSEN <<'PY'
import sys
p = sys.argv[1]; g = sys.argv[2:]
EIGENE = 16, 22, 24, 32, 48, 64, 96, 128, 256, 512
z = open(p, encoding="utf-8").read().splitlines()
# fruehere boskoop-pixel-Eintraege entfernen
o, weg = [], False
for l in z:
    if l.startswith("["):
        weg = l.startswith(("[boskoop-pixel", "[boskoop-eigene"))
    if not weg:
        o.append(l)
z = o
while z and z[-1] == "":
    z.pop()
# GTK nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner; es liest Directories= und danach
# ScaledDirectories= (dort stehen WhiteSurs @2x-Ordner). Darum unsere Ordner jeweils ans Ende.
einfach = [f"boskoop-pixel/{x}" for x in g] + ["boskoop-pixel/scalable", "boskoop-pixel/scalable64"]
doppelt = [f"boskoop-pixel/{x}@2x" for x in g] + ["boskoop-pixel/2x", "boskoop-pixel/2x64"]
# Eigene Icons eines Kontos (Knopfpresse, programme/knopfpresse): ganz am Ende, damit sie ueberall gewinnen. Hier
# stehen nur die Eintraege; die Bilder liegen im jeweiligen Konto (~/.local/share/icons/<Thema>/boskoop-eigene).
eigen1 = ["boskoop-eigene/scalable", "boskoop-eigene/scalable64"] + [f"boskoop-eigene/{x}" for x in EIGENE]
eigen2 = ["boskoop-eigene/2x", "boskoop-eigene/2x64"] + [f"boskoop-eigene/{x}@2x" for x in EIGENE]
einfach += eigen1
doppelt += eigen2
hat_scaled = any(l.startswith("ScaledDirectories=") for l in z)
for i, l in enumerate(z):
    for key in ("Directories=", "ScaledDirectories="):
        if l.startswith(key):
            alt = [d for d in l.split("=", 1)[1].split(",") if d and not d.startswith(("boskoop-pixel", "boskoop-eigene"))]
            if key == "Directories=":
                neu = alt + einfach + ([] if hat_scaled else doppelt)
            else:
                neu = alt + doppelt
            z[i] = key + ",".join(neu)
for x in g:
    z += ["", f"[boskoop-pixel/{x}]", "Context=Applications", f"Size={x}", "Type=Fixed"]
for x in g:   # HiDPI (Massstab 2): WhiteSur hat dafuer eigene feste Ordner (places@2x/16 ...)
    z += ["", f"[boskoop-pixel/{x}@2x]", "Context=Applications", f"Size={x}", "Scale=2", "Type=Fixed"]
z += ["", "[boskoop-pixel/scalable]", "Context=Applications", "Size=48", "MinSize=8", "MaxSize=512", "Type=Scalable",
      "", "[boskoop-pixel/2x]", "Context=Applications", "Size=48", "Scale=2", "MinSize=8", "MaxSize=512", "Type=Scalable",
      # WhiteSur hat places@2x/scalable mit Size=64: bei Dock-Groessen um 57-63 px gewann sonst dessen
      # Papierkorb. Darum dieselben Bilder auch als skalierbarer Ordner mit Size=64.
      "", "[boskoop-pixel/scalable64]", "Context=Applications", "Size=64", "MinSize=8", "MaxSize=512", "Type=Scalable",
      "", "[boskoop-pixel/2x64]", "Context=Applications", "Size=64", "Scale=2", "MinSize=8", "MaxSize=512", "Type=Scalable"]
for n, groesse, mal in (("scalable", 48, 1), ("scalable64", 64, 1), ("2x", 48, 2), ("2x64", 64, 2)):
    z += ["", f"[boskoop-eigene/{n}]", "Context=Applications", f"Size={groesse}", f"Scale={mal}", "MinSize=8",
          "MaxSize=512", "Type=Scalable"]
for x in EIGENE:
    z += ["", f"[boskoop-eigene/{x}]", "Context=Applications", f"Size={x}", "Type=Fixed",
          "", f"[boskoop-eigene/{x}@2x]", "Context=Applications", f"Size={x}", "Scale=2", "Type=Fixed"]
open(p, "w", encoding="utf-8").write("\n".join(z) + "\n")
PY
    ln -sfn scalable "$z/2x"; ln -sfn scalable "$z/scalable64"; ln -sfn scalable "$z/2x64"
    touch "$t"
    if [ -f "$t/icon-theme.cache" ]; then
        gtk-update-icon-cache -f -q "$t" 2>/dev/null
    fi
    true
}

dock_neu() { # $1 = Konto: Dock neu starten, damit es die neuen Bilder sofort zeigt
    [ -n "$BOSKOOP_PAKET" ] && return 0   # Paket-Update: Dock nicht mitten in der Arbeit neu starten
    uid=$(id -u "$1" 2>/dev/null) || return 0
    pgrep -u "$uid" -x plank >/dev/null || return 0
    pkill -u "$uid" -x plank; sleep 1
    if [ "$(id -u)" = 0 ]; then
        sudo -u "$1" env DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/$uid \
            DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$uid/bus setsid -f sh -c 'command -v boskoop-dock >/dev/null && exec boskoop-dock || exec plank' >/dev/null 2>&1 || true
    else
        DISPLAY=${DISPLAY:-:0} setsid -f sh -c 'command -v boskoop-dock >/dev/null && exec boskoop-dock || exec plank' >/dev/null 2>&1 || true
    fi
}

if [ "$(id -u)" = 0 ]; then
    # eigene Namen (boskoop-...) auch in hicolor, damit sie mit jedem Symbolthema da sind
    H=/usr/share/icons/hicolor/scalable/apps
    grep -v '^#' "$Q/namen.txt" | while read -r motiv namen; do
        f=$Q/symbole/$motiv.svg; [ "$motiv" = kalender ] && f=$Q/symbole/kalender/$(date +%-d).svg
        [ -f "$f" ] || continue
        for n in $namen; do case "$n" in boskoop-finder) ;; boskoop-*) install -Dm644 "$f" "$H/$n.svg";; esac; done
    done
    gtk-update-icon-cache -f -q /usr/share/icons/hicolor 2>/dev/null || true
    # boskoops eigene Programm-Eintraege bekommen eigene Symbolnamen (sonst teilten sie sich ein Symbol
    # mit Dateitypen, z. B. "Kalender" mit .ics-Dateien)
    for n in boskoop-programme boskoop-spotlight boskoop-kalender boskoop-kontakte boskoop-icloud-fotos \
             boskoop-icloud-erinnerungen boskoop-icloud-notizen boskoop-icloud-drive; do
        for f in /usr/share/applications/$n.desktop /usr/local/share/applications/$n.desktop; do
            [ -f "$f" ] && sed -i "0,/^Icon=/s/^Icon=.*/Icon=$n/" "$f"
        done
    done
    for t in /usr/share/icons/WhiteSur*; do [ -f "$t/index.theme" ] && setze "$t"; done
    # Kalender zeigt jeden Tag das heutige Datum
    install -Dm755 "$D/boskoop-als-konto" /usr/local/sbin/boskoop-als-konto
    install -Dm755 "$D/boskoop-kalender-heute" /usr/local/bin/boskoop-kalender-heute
    # Themen, die in einem Konto liegen (~/.local/share/icons): jedes Konto baut seines selbst um. Dafuer muss
    # jedes Konto dieses Skript lesen koennen (liegt es in einem Konto, eine Kopie neben die Symbole legen).
    S=$D/einrichten.sh
    if [ "$(readlink -f "$D")" != "$(readlink -f "$Q/quelle" 2>/dev/null)" ]; then
        install -m644 "$D/einrichten.sh" "$Q/konto-einrichten.sh" && S=$Q/konto-einrichten.sh
    fi
    for h in /home/*; do
        /usr/local/sbin/boskoop-als-konto "$h" env BOSKOOP_PAKET="$BOSKOOP_PAKET" sh "$S" --konto >/dev/null 2>&1 || true
    done
    install -Dm644 "$D/boskoop-kalender.service" /etc/systemd/system/boskoop-kalender.service
    install -Dm644 "$D/boskoop-kalender.timer" /etc/systemd/system/boskoop-kalender.timer
    systemctl daemon-reload 2>/dev/null || true
    systemctl enable boskoop-kalender.timer >/dev/null 2>&1 || true
    systemctl start boskoop-kalender.timer >/dev/null 2>&1 || true
    for h in /home/*; do dock_neu "$(stat -c %U "$h")"; done
else
    for t in "$HOME"/.local/share/icons/WhiteSur*; do [ -f "$t/index.theme" ] && setze "$t"; done
    [ -n "$KONTO" ] || dock_neu "$(id -un)"
fi
echo "Fertig: die boskoop-Pixel-Symbole sind eingebaut."
