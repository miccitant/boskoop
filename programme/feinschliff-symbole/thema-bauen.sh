#!/bin/sh
# Baut aus den Feinschliff-Bildern zwei Symbolthemen (hell und dunkel).
#   sh thema-bauen.sh ORDNER      z. B. /usr/share/icons oder ~/.local/share/icons
# Es enthaelt nur boskoops eigene Motive. Alles andere (Leisten-Symbole, Dateitypen, fremde Programme) kommt
# ueber "Inherits" aus WhiteSur: GTK sucht zuerst hier und erst danach dort.
# Die Symbolnamen stehen in ../pixel-symbole/namen.txt, damit dieser Satz mindestens dieselben Programme abdeckt, und
# in namen.txt daneben: Programme von Mint und boskoop, die es nur hier gibt.
set -e
D=$(dirname "$(readlink -f "$0")")
Z=$1; [ -n "$Z" ] || { echo "Aufruf: sh thema-bauen.sh ORDNER"; exit 2; }
N=$D/../pixel-symbole/namen.txt
[ -f "$N" ] || N=/usr/share/boskoop/pixel-symbole/namen.txt
[ -f "$N" ] || { echo "namen.txt der Pixel-Symbole fehlt"; exit 1; }

H=$Z/boskoop-feinschliff
rm -rf "$H" "$H-dark"
mkdir -p "$H/symbole" "$H-dark"
[ -f "$D/namen.txt" ] || { echo "namen.txt fehlt"; exit 1; }
{ grep -v '^#' "$N"
  grep -v '^#' "$D/namen.txt" | sed 's/:.*//'    # rechts vom Doppelpunkt: nur fuer die Knopfpresse
  # nicht in namen.txt: diese zwei bringen ihr Pixel-Symbol selbst mit (hicolor)
  echo "einstellungen boskoop-einstellungen"
  echo "rettung boskoop-rettung"
} | while read -r motiv namen; do
    case "$motiv" in
        "") continue;;
        @finder) f=$D/symbole/spuernase.svg;;
        kalender) f=$D/symbole/kalender/$(date +%-d).svg;;    # haelt boskoop-kalender-heute aktuell
        *) f=$D/symbole/$motiv.svg;;
    esac
    [ -f "$f" ] || { echo "Bild fehlt: $motiv" >&2; continue; }
    erster=
    for n in $namen; do
        if [ -z "$erster" ]; then install -m 644 "$f" "$H/symbole/$n.svg"; erster=$n
        else ln -s "$erster.svg" "$H/symbole/$n.svg"; fi
    done
done
ln -s ../boskoop-feinschliff/symbole "$H-dark/symbole"

# Eigene Icons eines Kontos (Knopfpresse): hier stehen nur die Eintraege, die Bilder liegen im Konto unter
# ~/.local/share/icons/<Thema>/boskoop-eigene. GTK nimmt bei gleich guten Treffern den zuletzt gelesenen Ordner.
EIGENE="16 22 24 32 48 64 96 128 256 512"
eigene() { for g in $EIGENE; do printf '%sboskoop-eigene/%s%s' "$k" "$g" "$1"; k=,; done; k=; }
index() { # $1 = Ordner, $2 = Name, $3 = darunterliegende Themen
    cat > "$1/index.theme" <<X
[Icon Theme]
Name=$2
Comment=Eingelegte, polierte boskoop-Symbole (Systemeinstellungen, Erscheinungsbild)
Inherits=$3
Directories=symbole,boskoop-eigene/scalable,$(eigene "")
ScaledDirectories=symbole@2x,boskoop-eigene/2x,$(eigene @2x)

[symbole]
Context=Applications
Size=48
MinSize=8
MaxSize=512
Type=Scalable

[symbole@2x]
Context=Applications
Size=48
Scale=2
MinSize=8
MaxSize=512
Type=Scalable

[boskoop-eigene/scalable]
Context=Applications
Size=48
MinSize=8
MaxSize=512
Type=Scalable

[boskoop-eigene/2x]
Context=Applications
Size=48
Scale=2
MinSize=8
MaxSize=512
Type=Scalable
X
    for g in $EIGENE; do
        printf '\n[boskoop-eigene/%s]\nContext=Applications\nSize=%s\nType=Fixed\n' "$g" "$g"
        printf '\n[boskoop-eigene/%s@2x]\nContext=Applications\nSize=%s\nScale=2\nType=Fixed\n' "$g" "$g"
    done >> "$1/index.theme"
    ln -s symbole "$1/symbole@2x"
    chmod 644 "$1/index.theme"
}
index "$H" "boskoop Feinschliff" WhiteSur,hicolor
index "$H-dark" "boskoop Feinschliff dunkel" WhiteSur-dark,WhiteSur,hicolor
