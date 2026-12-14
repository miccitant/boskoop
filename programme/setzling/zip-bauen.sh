#!/bin/sh
# Packt Setzling.app als Setzling.zip (mit Ausfuehrungsrechten, die das macOS-Archivprogramm uebernimmt).
# Aufruf: sh programme/setzling/zip-bauen.sh ZIEL.zip   (unsigniert; signiert baut es .github/workflows/setzling.yml)
set -e
H=$(cd "$(dirname "$0")" && pwd)
python3 - "$H" "$1" <<'PY'
import os, sys, zipfile, time
h, ziel = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(ziel, 'w', zipfile.ZIP_DEFLATED) as z:
    for wurzel, ordner, dateien in os.walk(os.path.join(h, 'Setzling.app')):
        ordner.sort()
        for n in sorted(dateien):
            p = os.path.join(wurzel, n)
            rel = os.path.relpath(p, h)
            i = zipfile.ZipInfo(rel, time.localtime(os.path.getmtime(p))[:6])
            i.create_system = 3   # Unix: Rechte gelten
            i.external_attr = (0o100755 if os.access(p, os.X_OK) else 0o100644) << 16
            i.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(i, open(p, 'rb').read())
print('gebaut:', ziel)
PY
