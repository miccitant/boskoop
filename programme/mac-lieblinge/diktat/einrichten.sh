#!/bin/sh
# Spracherkennung fuer das Diktieren: Vosk (offline) und die kleinen Sprachmodelle Deutsch und Englisch
# (zusammen ca. 90 MB Download, ca. 150 MB auf der Platte).  Laeuft als root, auch im ISO-Bau (chroot).
#   sh einrichten.sh [ZIELWURZEL]
R=${1:-}
L=$R/opt/boskoop/diktat/lib
M=$R/usr/share/boskoop/diktat
# Bibliotheken, die Vosk braucht, kommen aus Ubuntu; Vosk selbst als fertiges Paket von PyPI
if [ -z "$R" ]; then
    apt-get install -y -q --no-install-recommends python3-pip python3-cffi python3-requests python3-tqdm python3-srt \
        python3-websockets pulseaudio-utils >/dev/null 2>&1 || true
fi
if [ ! -d "$L/vosk" ]; then
    mkdir -p "$L"
    python3 -m pip install -q --no-deps --no-compile --target "$L" --break-system-packages "vosk==0.3.45" 2>/dev/null || \
        python3 -m pip install -q --no-deps --no-compile --target "$L" "vosk==0.3.45" || { echo "Hinweis: Vosk nicht installiert (kein Internet?)"; exit 1; }
fi
laden() { # Sprache, Modellname
    [ -f "$M/$1/am/final.mdl" ] && return 0
    T=$(mktemp -d)
    if curl -fsSL --retry 3 -m 900 -o "$T/m.zip" "https://alphacephei.com/vosk/models/$2.zip"; then
        python3 -I -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$T/m.zip" "$T" && \
            rm -rf "$M/$1" && mkdir -p "$M" && mv "$T/$2" "$M/$1" && echo "Sprachmodell $1: ok"
    else
        echo "Hinweis: Sprachmodell $1 nicht geladen (kein Internet?)"
    fi
    rm -rf "$T"
}
laden de vosk-model-small-de-0.15
laden en vosk-model-small-en-us-0.15
chmod -R a+rX "$R/opt/boskoop" "$M" 2>/dev/null
exit 0
