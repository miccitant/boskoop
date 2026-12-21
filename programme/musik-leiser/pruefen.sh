#!/bin/sh
# Prueft boskoop-musik-leiser gegen ein laufendes Tonsystem (PulseAudio oder pipewire-pulse) mit einem
# Lautsprecher und einem Mikrofon als Standard. Spielt nichts Hoerbares ab, wenn der Standard-Lautsprecher
# ein Null-Ausgang ist (so laeuft es im Container):
#   pulseaudio -n --load=module-native-protocol-unix --load="module-null-sink sink_name=lautsprecher" \
#              --load="module-null-source source_name=mikro" --daemonize
#   sh programme/musik-leiser/pruefen.sh
set -u
H=$(cd "$(dirname "$0")" && pwd)
# Nur gegen das Test-Tonsystem oben: Auf einem echten Mac stellte der Test sonst echte Lautstaerken um (er nahm
# "die erste Wiedergabe", und das war dort die Weiche "Lautsprecher (nur links, Mono)"), und das laufende
# boskoop-musik-leiser der Sitzung machte mit.
if [ "$(pactl get-default-sink 2>/dev/null)" != lautsprecher ]; then
    echo "Nur mit einem Test-Tonsystem (Null-Ausgang \"lautsprecher\" als Standard, siehe oben)."
    exit 2
fi
D="$H/boskoop-musik-leiser"
T=$(mktemp -d)
export MUSIK_LEISER_CONF="$T/musik-leiser.conf" MUSIK_LEISER_ZUSTAND="$T/zustand.json"
FEHLER=0
# eigene Programmnamen fuer Wiedergabe und Aufnahme (pacat heisst sonst ueberall gleich)
PACAT=$(command -v pacat)
cp "$PACAT" "$T/spotify"; cp "$PACAT" "$T/signal"; cp "$PACAT" "$T/youtube"
python3 - "$T/ton.wav" <<'EOF'
import math, struct, sys, wave
w = wave.open(sys.argv[1], "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
w.writeframes(b"".join(struct.pack("<hh", int(3000 * math.sin(i * .05)), int(3000 * math.sin(i * .05)))
                       for i in range(44100 * 40)))
EOF
spielen() { "$T/$1" --playback --file-format=wav "$T/ton.wav" >/dev/null 2>&1 & }
prozent() {   # Lautstaerke der Wiedergabe eines Programms
    "$D" --status | sed -n "s/^Wiedergabe #[0-9]* $1: \([0-9]*\) %.*/\1/p" | head -1
}
soll() {      # soll NAME ERWARTET TEXT
    ist=$(prozent "$1")
    if [ "$ist" = "$2" ]; then echo "ok    $3 ($1 $ist %)"; else echo "FEHLER $3: $1 ist ${ist:-?} %, soll $2 %"; FEHLER=1; fi
}
eigene() {    # Nummer der Wiedergabe des Prozesses $1
    pactl -f json list sink-inputs | python3 -c 'import json,sys
print(next(x["index"] for x in json.load(sys.stdin) if x["properties"].get("application.process.id") == sys.argv[1]))' "$1"
}
aufnehmen() { "$T/signal" --record --file-format=wav "$T/aufnahme.wav" >/dev/null 2>&1 & echo $!; }

spielen spotify; SP=$!
sleep 1
pactl set-sink-input-volume "$(eigene $SP)" 80%
"$D" & M=$!
sleep 1
soll spotify 80 "ohne Aufnahme unveraendert"

R=$(aufnehmen); sleep 0.1
soll spotify 80 "kurzes Antippen des Mikros zaehlt nicht"
sleep 1
soll spotify 20 "waehrend der Aufnahme leiser (25 % von 80 %)"
spielen youtube; YT=$!; sleep 1
soll youtube 25 "neue Wiedergabe waehrend der Aufnahme auch leiser"
spielen signal; SG=$!; sleep 1
soll signal 100 "Ton des aufnehmenden Programms (Gegenseite im Anruf) bleibt laut"
kill $SG
kill $R; sleep 0.5
soll spotify 20 "kurz nach der Aufnahme noch leise (kein Pumpen)"
sleep 2
soll spotify 80 "danach wieder die alte Lautstaerke"
soll youtube 100 "auch die spaeter dazugekommene"

# Weiche des Tonsystems (Loopback wie "Lautsprecher (nur links, Mono)") bleibt unberuehrt
L=$(pactl load-module module-loopback source=lautsprecher.monitor sink=lautsprecher sink_input_properties=node.virtual=true)
sleep 0.5
R=$(aufnehmen); sleep 1.5
W=$(pactl -f json list sink-inputs | python3 -c 'import json,sys; print(min(round(100*sum(v["value"] for v in x["volume"].values())/len(x["volume"])/65536) for x in json.load(sys.stdin) if not x["properties"].get("application.process.id")))')
if [ "$W" = 100 ]; then echo "ok    Loopback-Weiche bleibt bei 100 %"; else echo "FEHLER Loopback-Weiche bei $W %"; FEHLER=1; fi
kill $R; sleep 2.5; pactl unload-module "$L"

# selbst verstellt waehrend leise -> bleibt so
R=$(aufnehmen); sleep 1.5
pactl set-sink-input-volume "$(eigene $SP)" 50%
kill $R; sleep 2.5
soll spotify 50 "selbst verstellt waehrend leise: bleibt so"

# Einstellung staerke und aus
printf 'an=1\nstaerke=50\n' > "$MUSIK_LEISER_CONF"
R=$(aufnehmen); sleep 1.5
soll spotify 25 "staerke=50"
printf 'an=0\n' > "$MUSIK_LEISER_CONF"; sleep 1.8
soll spotify 50 "ausschalten waehrend leise: sofort zurueck"
sleep 1; soll spotify 50 "aus: Aufnahme laeuft, nichts wird leiser"
kill $R; sleep 0.5

# Absturz waehrend leise: beim naechsten Start wieder laut
printf 'an=1\n' > "$MUSIK_LEISER_CONF"
R=$(aufnehmen); sleep 1.5
soll spotify 12 "wieder leise (25 % von 50 %)"
kill -9 $M; kill $R; sleep 0.3
"$D" & M=$!; sleep 1.5
soll spotify 50 "nach Absturz beim Start wieder laut"

# Beenden (Abmelden) waehrend leise: sofort zurueck
R=$(aufnehmen); sleep 1.5
kill $M; sleep 0.8
soll spotify 50 "beim Beenden wieder laut"
kill $R $SP $YT 2>/dev/null
wait 2>/dev/null
rm -rf "$T"
[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
