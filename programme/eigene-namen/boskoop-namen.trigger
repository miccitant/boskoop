#!/bin/sh
# boskoop: Flatpak-Programme unter boskoops eigenem Namen zeigen (Programm-Menue, Obstkorb, Dock, Lupe).
# LocalSend heisst in boskoop "Brieftaube" / "Carrier Pigeon" (eigener Name statt AirDrop, siehe LIESMICH.md).
# Flatpak ruft jede Datei in /usr/share/flatpak/triggers nach Installieren, Aktualisieren und Entfernen auf,
# mit dem Ordner der Installation als $1. Ein Update ersetzt den Eintrag wieder durch den Verweis ins Programm;
# dann laeuft dieses Skript erneut. Am iPhone heisst die App weiter LocalSend (so steht sie im App Store).
# Liste: App-ID | Name (englisch) | Name (deutsch) | weitere Suchwoerter (mit ; getrennt)
LISTE='
org.localsend.localsend_app|Carrier Pigeon|Brieftaube|AirDrop
'
A="$1/exports/share/applications"
[ -d "$A" ] || exit 0
echo "$LISTE" | while IFS='|' read -r id en de mehr; do
    [ -n "$id" ] || continue
    d="$A/$id.desktop"
    if [ ! -d "$1/app/$id/current" ]; then
        # App entfernt: nur unsere eigene Kopie wegraeumen
        [ -f "$d" ] && [ ! -L "$d" ] && grep -q '^X-Boskoop-Name=' "$d" && rm -f "$d"
        continue
    fi
    [ -e "$d" ] || continue
    grep -q "^X-Boskoop-Name=$en\$" "$d" && grep -qx "Name=$en" "$d" && continue
    t="$d.boskoop-name.$$"
    # nur im Abschnitt [Desktop Entry] (nicht in [Desktop Action ...]): alle Name-Zeilen ersetzen,
    # der alte Name kommt zu den Suchwoertern (die Lupe findet "LocalSend" und "AirDrop" weiter)
    alt=$(awk '/^\[/{h=($0=="[Desktop Entry]")} h&&/^Name=/{print substr($0,6); exit}' "$d")
    kw=$(awk '/^\[/{h=($0=="[Desktop Entry]")} h&&/^Keywords=/{print substr($0,10); exit}' "$d")
    for w in $(printf "%s;%s" "$alt" "$mehr" | tr " ;" "_ "); do w=$(printf %s "$w" | tr _ " "); case ";$kw;" in *";$w;"*) ;; *) kw="$kw;$w" ;; esac; done
    kw="${kw#;};"
    kw=$(printf '%s' "$kw" | sed 's/;;*/;/g')
    awk -v en="$en" -v de="$de" -v kw="$kw" '
        /^\[/ { haupt = ($0 == "[Desktop Entry]") }
        haupt && /^(Name|Keywords)(\[[^]]*\])?=/ { next }
        haupt && /^X-Boskoop-Name=/ { next }
        { print }
        $0 == "[Desktop Entry]" { print "Name=" en; print "Name[de]=" de; print "Keywords=" kw; print "X-Boskoop-Name=" en }
' "$d" > "$t" || { rm -f "$t"; continue; }
    chmod 644 "$t" && mv -f "$t" "$d"
done
exit 0
