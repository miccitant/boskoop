#!/bin/sh
# Symbole oben in der Menueleiste passend zum Design (Hell: dunkle Symbole, Dunkel: helle Symbole):
# Toshy (⌘ statt Regenbogen), das Kontrollzentrum und der Pixel-Apfel in der Akzentfarbe. Legt sie in die WhiteSur-Symbolthemen,
# die mit Hell/Dunkel mitwechseln (WhiteSur = hell, WhiteSur-dark = dunkel).
# KeePassXC: die Menueleiste holt sein Symbol ueber den Namen (keepassxc-monochrome-*) aus dem Symbolthema.
# Darum liegen alle vier Namen in hell/ und dunkel/ in passender Farbe: es wechselt sofort mit, egal was
# KeePassXC selbst eingestellt hat, ohne Neustart. Fuer KeePassXC selbst (Qt) zusaetzlich ein graues Symbol. Als PNG, weil Qt
# PNG vor SVG nimmt und sonst das in KeePassXC eingebaute SVG gewinnt.
# (Qt sucht es im Thema "application"; ohne eigene index.theme, die kommt von KeePassXC selbst).
#   sh einbauen.sh            nur eigenes Konto (ohne sudo)
#   sudo sh einbauen.sh       zusaetzlich systemweit und fuer alle Konten
D=$(dirname "$(readlink -f "$0")")
setze() { # $1 = Theme-Ordner, $2 = Besitzer oder leer
    t=$1; n=$(basename "$t")
    case "$n" in WhiteSur-dark*) art=dunkel;; WhiteSur|WhiteSur-light) art=hell;; *) return;; esac
    if [ -f "$t/index.theme" ]; then
        # Eigene Theme-Kopie (z. B. im Konto): dort ist apps/scalable bei WhiteSur-dark oft nur ein
        # Verweis auf WhiteSur, hell und dunkel teilten sich sonst eine Datei. Darum ein eigener Ordner
        # boskoop/scalable, vorne in index.theme eingetragen, und alte Kopien aus apps/scalable weg.
        z=$t/boskoop/scalable
        for f in "$D/$art"/*.svg "$D/boskoop-apfel.svg"; do rm -f "$t/apps/scalable/$(basename "$f")"; done
        python3 -I - "$t/index.theme" <<'PY2'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "[boskoop/scalable]" not in s:
    z = s.splitlines()
    for i, l in enumerate(z):
        if l.startswith("Directories="):
            z[i] = "Directories=boskoop/scalable," + l.split("=", 1)[1]
            break
    z += ["", "[boskoop/scalable]", "Context=Applications", "Size=16", "MinSize=8", "MaxSize=512", "Type=Scalable"]
    open(p, "w", encoding="utf-8").write("\n".join(z) + "\n")
PY2
        [ -n "$2" ] && chown "$2" "$t/index.theme"
    else
        z=$t/apps/scalable      # /usr/local: echte Ordner, index.theme kommt aus /usr/share
    fi
    mkdir -p "$z"
    for f in "$D/$art"/*.svg "$D/boskoop-apfel.svg"; do
        cp "$f" "$z/"; [ -n "$2" ] && chown "$2" "$z/$(basename "$f")"
    done
    [ -n "$2" ] && chown "$2" "$(dirname "$z")" "$z"
    [ -f "$t/icon-theme.cache" ] && gtk-update-icon-cache -f -q "$t" 2>/dev/null
    [ -n "$2" ] && [ -f "$t/icon-theme.cache" ] && chown "$2" "$t/icon-theme.cache"
    true
}
keepass() { # $1 = Ziel-Ordner .../icons, $2 = Besitzer oder leer
    z=$1/application/scalable/apps; mkdir -p "$z"
    rm -f "$z"/keepassxc-monochrome-*.svg   # fruehere SVG-Fassung (verlor gegen das eingebaute Symbol)
    for f in "$D"/keepassxc/*.png; do
        cp "$f" "$z/"; [ -n "$2" ] && chown "$2" "$z/$(basename "$f")"
    done
    [ -n "$2" ] && chown "$2" "$1/application" "$1/application/scalable" "$z"
    true
}
if [ "$(id -u)" = 0 ]; then
    keepass /usr/local/share/icons ""
    for t in /usr/share/icons/WhiteSur*; do
        [ -f "$t/index.theme" ] || continue
        # systemweit in /usr/local (apt fasst das nicht an); ohne eigene index.theme, die kommt aus /usr/share
        l=/usr/local/share/icons/$(basename "$t"); mkdir -p "$l"; [ -L "$l/apps/scalable" ] && rm -f "$l/apps/scalable"
        setze "$l" ""
    done
    for h in /home/*; do
        u=$(stat -c %U "$h")
        for t in "$h"/.local/share/icons/WhiteSur*; do [ -f "$t/index.theme" ] && setze "$t" "$u:$(id -gn "$u")"; done
        # alte eigene Kopie im Konto haette Vorrang: auch dort ersetzen
        [ -d "$h/.local/share/icons/application" ] && keepass "$h/.local/share/icons" "$u:$(id -gn "$u")"
    done
else
    for t in "$HOME"/.local/share/icons/WhiteSur*; do [ -f "$t/index.theme" ] && setze "$t" ""; done
    keepass "$HOME/.local/share/icons" ""
fi
echo "Symbole der Menüleiste passen jetzt zu Hell und Dunkel."
