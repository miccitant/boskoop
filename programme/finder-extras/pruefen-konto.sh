#!/bin/sh
# Prueft konto.py in einem Wegwerf-Konto: Ohne eigene uca.xml muessen die Rechtsklick-Aktionen des Systems erhalten
# bleiben (Thunar liest sonst nur noch die eigene Datei), und --weg nimmt nur "Komprimieren" wieder heraus.
#   sh programme/finder-extras/pruefen-konto.sh
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
mkdir -p "$T/xdg/Thunar" "$T/home/.config/Thunar"
cat > "$T/xdg/Thunar/uca.xml" <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<actions>
<action>
	<name>Open Terminal Here</name>
	<unique-id>1-1</unique-id>
	<command>exo-open --working-directory %f --launch TerminalEmulator</command>
</action>
</actions>
X
U=$T/home/.config/Thunar/uca.xml
XDG_CONFIG_DIRS=$T/xdg python3 -I "$H/konto.py" "$U" "$T/home/thunar.xml"
n=$(grep -c '<action>' "$U"); grep -q 'Open Terminal Here' "$U" && grep -q boskoop-komprimieren-1 "$U" && [ "$n" = 2 ] \
    && echo "  ok      neue uca.xml: System-Aktionen bleiben, Komprimieren dazu" \
    || { echo "  FEHLER  neue uca.xml: $n Aktionen, Terminal $(grep -c 'Open Terminal' "$U")"; FEHLER=1; }
XDG_CONFIG_DIRS=$T/xdg python3 -I "$H/konto.py" "$U" "$T/home/thunar.xml" --weg
grep -q 'Open Terminal Here' "$U" && ! grep -q boskoop-komprimieren-1 "$U" \
    && echo "  ok      --weg: nur Komprimieren entfernt" || { echo "  FEHLER  --weg: $(cat "$U")"; FEHLER=1; }
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
