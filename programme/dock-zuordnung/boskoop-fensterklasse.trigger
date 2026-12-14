#!/bin/sh
# boskoop: Flatpak-Starter mit falscher StartupWMClass berichtigen, damit das Dock (Plank/bamf)
# das laufende Fenster dem angehefteten Symbol zuordnet und kein zweites, unscharfes Symbol zeigt.
# Flatpak ruft jede Datei in /usr/share/flatpak/triggers nach Installieren, Aktualisieren und
# Entfernen auf, mit dem Ordner der Installation als $1 (System oder ~/.local/share/flatpak).
# Liste: App-ID Fensterklasse (WM_CLASS des Fensters, mit "xprop WM_CLASS" ermittelt)
LISTE='
org.signal.Signal org.signal.Signal
'
A="$1/exports/share/applications"
[ -d "$A" ] || exit 0
echo "$LISTE" | while read -r id klasse; do
    [ -n "$id" ] || continue
    d="$A/$id.desktop"
    if [ ! -d "$1/app/$id/current" ]; then
        # App entfernt: nur unsere eigene Kopie wegraeumen
        [ -f "$d" ] && [ ! -L "$d" ] && grep -q '^X-Boskoop-Fensterklasse=' "$d" && rm -f "$d"
        continue
    fi
    [ -e "$d" ] || continue
    grep -qx "StartupWMClass=$klasse" "$d" && continue
    t="$d.boskoop.$$"
    if grep -q '^StartupWMClass=' "$d"; then
        sed "s/^StartupWMClass=.*/StartupWMClass=$klasse/" "$d" > "$t"
    else
        sed "0,/^\[Desktop Entry\]/s//[Desktop Entry]\nStartupWMClass=$klasse/" "$d" > "$t"
    fi
    sed -i "0,/^StartupWMClass=/s//X-Boskoop-Fensterklasse=true\nStartupWMClass=/" "$t"
    chmod 644 "$t" && mv -f "$t" "$d"
done
exit 0
