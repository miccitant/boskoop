#!/bin/sh
# Baut EIN angepasstes Paket (z. B. plank-stapel) fuer die boskoop-Paketquelle, im Container linuxmintd/mint22.3-amd64
# (welche Fassung: paket/angepasst/bild) als root (siehe .github/workflows/paketquelle.yml und
# paket/angepasst/LIESMICH.md).
#   sh paket/angepasst/bauen.sh ORDNER AUS
# 1. Welche Version bekommen Mint-Nutzer gerade? (apt im Mint-Container, ohne boskoop-Quelle)
# 2. Gibt es die boskoop-Fassung davon (VERSION+KENNUNG) schon in der veroeffentlichten Quelle? Dann nur
#    herunterladen (gleiche Datei, gleiche Pruefsumme: wer schon "apt update" gemacht hat, bekommt keinen Fehler).
# 3. Sonst mit programme/ORDNER/deb-bauen.sh neu bauen (Quelle geprueft wie bei apt, Patches drauf).
# 4. Immer dazu: die vorige veroeffentlichte Fassung (bleibt im Pool, kein 404 waehrend des Wechsels). Scheitert
#    der Bau, bleibt so die letzte funktionierende boskoop-Fassung in der Quelle und die Nutzer behalten sie.
# Ergebnis in AUS: *.deb, status ("ORDNER PAKET neu|vorhanden|fehler VERSION MINT-VERSION"), bau.log
# Beendet sich mit 0, auch wenn der Bau scheitert (das meldet der Workflow als Alarm, siehe status).
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
O=${1:?ORDNER fehlt}; AUS=$(realpath -m "${2:?AUS fehlt}")
LIVE=${BOSKOOP_QUELLE:-https://miccitant.github.io/boskoop/apt}
SCHLUESSEL=${BOSKOOP_QUELLE_SCHLUESSEL:-$C/paket/boskoop-archiv.gpg}   # anderer nur zum Testen
mkdir -p "$AUS"; LOG=$AUS/bau.log; : > "$LOG"
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8

eintrag=$(sh "$C/paket/angepasst/liste.sh" | awk -v o="$O" '$1 == o')
[ -n "$eintrag" ] || { echo "$O steht nicht in boskoop-wache (bewachen)"; exit 1; }
PAKET=$(echo "$eintrag" | awk '{print $2}')
WERKZEUGE=$(echo "$eintrag" | cut -d' ' -f3-)
SKRIPT=$C/programme/$O/deb-bauen.sh
KENNUNG=$(sed -n 's/^NEU=\$V+//p' "$SKRIPT")
[ -n "$KENNUNG" ] || { echo "Keine Zeile NEU=\$V+... in $SKRIPT"; exit 1; }

apt-get update -q >>"$LOG" 2>&1
V=$(apt-cache policy "$PAKET" | sed -n 's/^ *Candidate: //p')
[ -n "$V" ] && [ "$V" != "(none)" ] || { echo "$PAKET gibt es in Mint nicht"; exit 1; }
QUELLE=$(apt-cache show "$PAKET=$V" | sed -n 's/^Source: \([^ ]*\).*/\1/p' | head -1); QUELLE=${QUELLE:-$PAKET}
ZIEL=$V+$KENNUNG
echo "$O: Mint hat $PAKET $V (Quelle $QUELLE), boskoop-Fassung $ZIEL"

# ---- Veroeffentlichte Quelle lesen, geprueft wie apt (Signatur -> Packages -> Pruefsumme je Datei) ----
L=$(mktemp -d); trap 'rm -rf "$L"' EXIT
holen() { curl -fsSL --connect-timeout 20 --retry 3 --retry-all-errors --retry-delay 5 -m 600 -o "$2" "$1"; }
: > "$L/Packages"
# Vorab-Kanal zuerst: dort ist immer das Neueste (und alles, was an alle ging); fehlt er noch, die Suite boskoop
SUITE=boskoop-vorab
holen "$LIVE/dists/$SUITE/InRelease" "$L/InRelease" 2>/dev/null || SUITE=boskoop
if [ $SUITE = boskoop-vorab ] || holen "$LIVE/dists/$SUITE/InRelease" "$L/InRelease" 2>/dev/null; then
    gpgv --keyring "$SCHLUESSEL" --output "$L/Release" "$L/InRelease" 2>/dev/null \
        || { echo "Veroeffentlichte Quelle: Unterschrift ungueltig"; exit 1; }
    soll=$(awk '/^SHA256:/{s=1;next} /^[^ ]/{s=0} s && $3=="main/binary-amd64/Packages" {print $1}' "$L/Release")
    holen "$LIVE/dists/$SUITE/main/binary-amd64/Packages" "$L/Packages"
    echo "$soll  $L/Packages" | sha256sum --quiet -c || { echo "Veroeffentlichte Packages: Pruefsumme falsch"; exit 1; }
else
    echo "Noch keine veroeffentlichte Quelle erreichbar (erster Lauf?)"
fi
# Versionen dieser Quelle in der veroeffentlichten Paketquelle, aelteste zuerst
live_versionen() {
    awk -v q="$QUELLE" 'BEGIN{RS="";FS="\n"} {p="";s="";v=""
        for(i=1;i<=NF;i++){ if($i~/^Package: /)p=substr($i,10); if($i~/^Source: /){s=substr($i,9); sub(/ .*/,"",s)}
                            if($i~/^Version: /)v=substr($i,10) }
        if(s=="")s=p; if(s==q) print v}' "$L/Packages" | sort -uV
}
# alle Pakete dieser Quelle in Version $1 herunterladen und pruefen
live_holen() {
    awk -v q="$QUELLE" -v w="$1" 'BEGIN{RS="";FS="\n"} {p="";s="";v="";f="";h=""
        for(i=1;i<=NF;i++){ if($i~/^Package: /)p=substr($i,10); if($i~/^Source: /){s=substr($i,9); sub(/ .*/,"",s)}
                            if($i~/^Version: /)v=substr($i,10); if($i~/^Filename: /)f=substr($i,11); if($i~/^SHA256: /)h=substr($i,9) }
        if(s=="")s=p; if(s==q && v==w) print h, f}' "$L/Packages" | while read -r h f; do
        n=$(basename "$f"); holen "$LIVE/$f" "$AUS/$n"
        echo "$h  $AUS/$n" | sha256sum --quiet -c || { echo "$n: Pruefsumme falsch"; rm -f "$AUS/$n"; exit 1; }
        echo "  aus der Quelle: $n"
    done
}
vorige() { live_versionen | awk -v z="$1" '$0 != z' | sort -V | tail -1; }

STATUS=
if live_versionen | grep -qxF "$ZIEL"; then
    echo "$ZIEL ist schon veroeffentlicht, wird nur uebernommen"
    live_holen "$ZIEL"; STATUS=vorhanden
else
    echo "Baue $ZIEL ..."
    apt-get install -y -q --no-install-recommends $WERKZEUGE >>"$LOG" 2>&1 || { echo "Werkzeuge liessen sich nicht installieren"; tail -20 "$LOG"; exit 1; }
    # im frischen Container zusaetzlich alle Bauabhaengigkeiten der Quelle (z. B. libthunarx-3-dev fuer xfdesktop4,
    # das die Wache am Geraet bewusst nicht installiert); hier kann nichts zurueckgestuft werden
    apt-get build-dep -y -q "$QUELLE=$V" >>"$LOG" 2>&1 || echo "Hinweis: apt-get build-dep $QUELLE=$V ging nicht, baue mit der Werkzeugliste"
    NEU=$(mktemp -d)
    if sh "$SKRIPT" "$NEU" "$V" >>"$LOG" 2>&1 && ls "$NEU"/*_"${ZIEL#*:}"_*.deb >/dev/null 2>&1; then
        cp "$NEU"/*.deb "$AUS"/; STATUS=neu
        echo "Gebaut: $(cd "$NEU" && ls *.deb | tr '\n' ' ')"
    else
        STATUS=fehler
        echo "::error title=$O passt nicht auf $PAKET $V::Der Patch passt nicht mehr oder der Bau ist gescheitert. Nutzer behalten die vorige boskoop-Fassung."
        tail -40 "$LOG"
    fi
    rm -rf "$NEU"
fi
# vorige Fassung bleibt im Pool (bei "fehler" ist sie die, die Nutzer behalten)
alt=$(vorige "$ZIEL")
[ -n "$alt" ] && live_holen "$alt"
echo "$O $PAKET $STATUS $ZIEL $V" > "$AUS/status"
echo "Status: $(cat "$AUS/status")"
