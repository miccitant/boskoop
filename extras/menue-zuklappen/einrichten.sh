#!/bin/sh
# Menues oben in der Leiste: 2. Klick aufs selbe Symbol klappt das Menue zu (wie macOS).
# Ohne sudo. Rueckgaengig: ./zurueck.sh
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
CSS="$HOME/.config/gtk-3.0/gtk.css"
mkdir -p "$(dirname "$CSS")"; touch "$CSS"
[ -f "$DIR/gtk.css.vorher" ] || cp "$CSS" "$DIR/gtk.css.vorher"
# alten Block (auch die erste Version ohne Marker) entfernen, dann neu anhaengen
python3 - "$CSS" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s = re.sub(r'\n?/\* menue-zuklappen BEGIN \*/.*?/\* menue-zuklappen END \*/\n?', '\n', s, flags=re.S)
s = re.sub(r'\n?/\* menue-zuklappen: Menue-Schatten.*?\n}\n', '\n', s, flags=re.S)
open(p, 'w').write(s.rstrip('\n') + '\n')
PY
cat "$DIR/schatten.css" >> "$CSS"
"$DIR/neu-laden.sh"
echo "Fertig. Programme, die schon liefen, uebernehmen es spaetestens nach dem naechsten Anmelden."
