#!/bin/sh
# Prueft mo-bauen.py: "--help" legt keinen Ordner "--help" an, ein Zielordner bekommt die .mo-Dateien.
#   sh sprachen/pruefen-mo.sh
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
(cd "$T" && python3 -I "$H/mo-bauen.py" --help >/dev/null 2>&1)
if [ -z "$(ls -A "$T")" ]; then echo "  ok      --help zeigt nur die Hilfe"; else echo "  FEHLER  --help legt an: $(ls -A "$T")"; FEHLER=1; fi
python3 -I "$H/mo-bauen.py" "$T/locale" >/dev/null
if [ -s "$T/locale/en/LC_MESSAGES/boskoop.mo" ]; then echo "  ok      Zielordner bekommt en/LC_MESSAGES/boskoop.mo"
else echo "  FEHLER  keine .mo-Datei gebaut"; FEHLER=1; fi
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
