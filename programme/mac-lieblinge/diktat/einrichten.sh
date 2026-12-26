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
# Genau diese Datei und keine andere: Version und Pruefsumme des fertigen Pakets fuer 64-Bit-Intel, wie PyPI sie nennt
# (vosk-0.3.45-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.whl, https://pypi.org/project/vosk/0.3.45/#files)
VOSK="vosk==0.3.45 --hash=sha256:25e025093c4399d7278f543568ed8cc5460ac3a4bf48c23673ace1e25d26619f"
if [ ! -d "$L/vosk" ]; then
    mkdir -p "$L"
    A=$(mktemp); echo "$VOSK" > "$A"
    python3 -m pip install -q --no-deps --no-compile --only-binary :all: --require-hashes --target "$L" --break-system-packages -r "$A" 2>/dev/null || \
        python3 -m pip install -q --no-deps --no-compile --only-binary :all: --require-hashes --target "$L" -r "$A" || { rm -f "$A"; echo "Hinweis: Vosk nicht installiert (kein Internet?)"; exit 1; }
    rm -f "$A"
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
