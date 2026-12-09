#!/bin/sh
# Macht einrichten.sh rueckgaengig (entfernt nur den menue-zuklappen-Block aus gtk.css).
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
CSS="$HOME/.config/gtk-3.0/gtk.css"
python3 - "$CSS" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s = re.sub(r'\n?/\* menue-zuklappen BEGIN \*/.*?/\* menue-zuklappen END \*/\n?', '\n', s, flags=re.S)
open(p, 'w').write(s.rstrip('\n') + '\n')
PY
"$DIR/neu-laden.sh"
echo "Zurueckgesetzt."
