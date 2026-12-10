#!/bin/sh
# Symbole oben in der Menueleiste passend zum Design (Hell: dunkle Symbole, Dunkel: helle Symbole):
# Toshy (⌘ statt Regenbogen) und der Pixel-Apfel in der Akzentfarbe. Legt sie in die WhiteSur-Symbolthemen,
# die mit Hell/Dunkel mitwechseln (WhiteSur = hell, WhiteSur-dark = dunkel).
# KeePassXC liest sein Symbol nur beim Start: dafuer ein graues Symbol, das auf beiden passt
# (Qt sucht es im Thema "application"; ohne eigene index.theme, die kommt von KeePassXC selbst).
#   sh einbauen.sh            nur eigenes Konto (ohne sudo)
#   sudo sh einbauen.sh       zusaetzlich systemweit und fuer alle Konten
D=$(dirname "$(readlink -f "$0")")
setze() { # $1 = Theme-Ordner (mit index.theme), $2 = Besitzer oder leer
    t=$1; n=$(basename "$t")
    case "$n" in WhiteSur-dark*) art=dunkel;; WhiteSur|WhiteSur-light) art=hell;; *) return;; esac
    z=$t/apps/scalable; mkdir -p "$z"
    for f in "$D/$art"/*.svg "$D/boskoop-apfel.svg"; do
        cp "$f" "$z/"; [ -n "$2" ] && chown "$2" "$z/$(basename "$f")"
    done
    [ -f "$t/icon-theme.cache" ] && gtk-update-icon-cache -f -q "$t" 2>/dev/null
    [ -n "$2" ] && [ -f "$t/icon-theme.cache" ] && chown "$2" "$t/icon-theme.cache"
    true
}
keepass() { # $1 = Ziel-Ordner .../icons, $2 = Besitzer oder leer
    z=$1/application/scalable/apps; mkdir -p "$z"
    for f in "$D"/keepassxc/*.svg; do
        cp "$f" "$z/"; [ -n "$2" ] && chown "$2" "$z/$(basename "$f")"
    done
    [ -n "$2" ] && chown "$2" "$1/application" "$1/application/scalable" "$z"
    true
}
if [ "$(id -u)" = 0 ]; then
    keepass /usr/local/share/icons ""
    for t in /usr/share/icons/WhiteSur*; do
        [ -f "$t/index.theme" ] || continue
        # systemweit in /usr/local (apt fasst das nicht an); index.theme mitnehmen, damit es gefunden wird
        l=/usr/local/share/icons/$(basename "$t"); mkdir -p "$l"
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
