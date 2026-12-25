#!/bin/sh
# Prueft boskoop-aktualisieren ohne root und ohne Paketverwaltung:
#   Wird das Fenster (Leser der Ausgabe) mitten im Aktualisieren geschlossen, muss der Helfer weiterarbeiten.
#   sh programme/softwareupdate/pruefen.sh
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0

# Leser liest eine Zeile und beendet sich (wie die Einstellungen bei Cmd+Q); der Helfer meldet danach weiter.
python3 -I - "$H/boskoop-aktualisieren" "$T" <<'EOF' | head -n 1 >/dev/null
import importlib.machinery, sys, time
m = importlib.machinery.SourceFileLoader("aktualisieren", sys.argv[1]).load_module()
m.LOG = sys.argv[2] + "/log"
m.melde("SCHRITT pakete")
time.sleep(0.5)                          # jetzt ist der Leser weg
for i in range(200):
    m.melde("PROZENT %.1f paket%d" % (i / 2, i))
open(sys.argv[2] + "/fertig", "w").write("ja")
m.melde("FERTIG {}")
EOF
if [ -f "$T/fertig" ]; then echo "  ok      Fenster zu: Helfer arbeitet zu Ende"
else echo "  FEHLER  Fenster zu: Helfer bricht mittendrin ab"; FEHLER=1; fi

# --nebenbei: die Suche im Hintergrund (und was sie startet) laeuft mit niedrigstem Vorrang
N=$(python3 -I - "$H/boskoop-aktualisieren" <<'EOF'
import importlib.machinery, subprocess, sys
m = importlib.machinery.SourceFileLoader("aktualisieren", sys.argv[1]).load_module()
assert m.argumente(["--nebenbei"])["nebenbei"] and not m.argumente([])["nebenbei"]
m.nebenbei()
print(subprocess.run(["nice"], stdout=subprocess.PIPE, text=True).stdout.strip())
EOF
)
if [ "$N" = 19 ]; then echo "  ok      Suche nebenbei: niedrigster Vorrang"
else echo "  FEHLER  Suche nebenbei: Vorrang $N statt 19"; FEHLER=1; fi

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
