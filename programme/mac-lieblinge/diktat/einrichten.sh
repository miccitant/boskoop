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
laden() { # Sprache, Modellname, sha256 der zip-Datei
    [ -f "$M/$1/am/final.mdl" ] && return 0
    T=$(mktemp -d)
    if ! curl -fsSL --retry 3 -m 900 -o "$T/m.zip" "${DIKTAT_MODELLE:-https://alphacephei.com/vosk/models}/$2.zip"; then
        echo "Hinweis: Sprachmodell $1 nicht geladen (kein Internet?)"
    elif ! echo "$3  $T/m.zip" | sha256sum --quiet -c - >/dev/null 2>&1; then
        # die Datei auf dem Server ist eine andere als die hier festgelegte: nicht auspacken
        echo "Hinweis: Sprachmodell $1 nicht eingerichtet (Pruefsumme der geladenen Datei passt nicht)"
    else
        python3 -I -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$T/m.zip" "$T" && \
            rm -rf "$M/$1" && mkdir -p "$M" && mv "$T/$2" "$M/$1" && echo "Sprachmodell $1: ok"
    fi
    rm -rf "$T"
}
# Pruefsummen der Dateien, wie alphacephei.com sie am 26.12.2026 ausgeliefert hat (der Anbieter nennt selbst keine)
laden de vosk-model-small-de-0.15    b7e53c90b1f0a38456f4cd62b366ecd58803cd97cd42b06438e2c131713d5e43
laden en vosk-model-small-en-us-0.15 30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498
chmod -R a+rX "$R/opt/boskoop" "$M" 2>/dev/null
exit 0
