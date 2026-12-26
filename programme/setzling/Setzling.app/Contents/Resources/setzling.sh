#!/bin/bash
# Setzling (EN: Seedling): macht am Mac einen boskoop-USB-Stick, ganz ohne Terminal.
# Laedt das aktuelle boskoop-ISO, prueft die Pruefsumme, laesst nur externe Datentraeger waehlen,
# schreibt das Abbild (Admin-Passwort) und liest es zur Kontrolle wieder zurueck.
# Laeuft mit dem, was jedes macOS ab 10.9 mitbringt: bash 3.2, osascript, curl, shasum, diskutil, dd.
# Siehe programme/setzling/LIESMICH.md

URL="https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso"
# Die gueltigen Pruefsummen stehen im Repo auf GitHub (iso/pruefsummen), getrennt vom Download-Ort
LISTE_URL="https://raw.githubusercontent.com/miccitant/boskoop/main/iso/pruefsummen"
ANLEITUNG_DE="https://github.com/miccitant/boskoop/blob/main/docs/SO-GEHTS.md#schritt-4-den-mac-vom-stick-starten"
ANLEITUNG_EN="https://github.com/miccitant/boskoop/blob/main/docs/HOW-TO.md"
MIN_GROESSE=4000000000          # kleinere Datentraeger passen nicht
MAX_GROESSE=300000000000        # groessere sind fast sicher Festplatten, keine Sticks

# SETZLING_TEST: nur fuer test.sh (Attrappen fuer osascript, diskutil ... unter Linux)
export LC_ALL=en_US.UTF-8 PATH="${SETZLING_TEST:+$SETZLING_TEST:}/usr/bin:/bin:/usr/sbin:/sbin"
PLISTBUDDY=/usr/libexec/PlistBuddy; [ -n "$SETZLING_TEST" ] && PLISTBUDDY="$SETZLING_TEST/PlistBuddy"
RES="$(cd "$(dirname "$0")" && pwd)"   # dieses Skript liegt in Resources (gestartet vom Starter MacOS/Setzling)
SYMBOL="$RES/setzling.icns"
# Probe fuer den Workflow: startet der Starter das Skript und findet es seine Dateien?
if [ -n "$SETZLING_PROBE" ]; then [ -f "$RES/fortschritt.js" ] && echo "probe-ok $RES"; exit 0; fi
# Ablage: ~/Library/Caches/Setzling (nicht "Downloads": dort verbietet macOS ab 10.15 Skript-Programmen das Lesen,
# "Operation not permitted"). Nach erfolgreichem Schreiben wird die Datei geloescht.
ABLAGE="$HOME/Library/Caches/Setzling"; mkdir -p "$ABLAGE" 2>/dev/null
ZIEL="$ABLAGE/boskoop.iso"
TMP="$(mktemp -d /tmp/setzling.XXXXXX)" || exit 1
trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$TMP"' EXIT

# Protokoll zur Fehlersuche: ~/Library/Logs/Setzling.log (Konsole.app zeigt es auch)
LOG="$HOME/Library/Logs/Setzling.log"; mkdir -p "$(dirname "$LOG")" 2>/dev/null
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG" 2>/dev/null; }
trap 'r=$?; log "beendet (Status $r, Zeile $LINENO)"; kill $(jobs -p) 2>/dev/null; rm -rf "$TMP"' EXIT
log "--- Setzling $(defaults read "$RES/../Info" CFBundleShortVersionString 2>/dev/null) auf macOS $(sw_vers -productVersion 2>/dev/null), App: $0"

# Mac waehrend der Arbeit nicht einschlafen lassen
caffeinate -i -w $$ >/dev/null 2>&1 &

case "$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p)" in
	*de*) DE=1 ;; *) DE= ;;
esac
t() { if [ -n "$DE" ]; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
NAME="$(t Setzling Seedling)"
ABBRECHEN="$(t Abbrechen Cancel)"

# WICHTIG: Variable direkt vor einem Sonderzeichen (z. B. „ “ –) immer mit Klammern schreiben: ${X}.
# bash 3.2 (macOS) zaehlt das erste Byte von „“ sonst zum Variablennamen: Name leer, Text kaputt (Fehler -1700).
# test/test.sh prueft das.

# ---------- Dialoge (Text kommt als Argument, nie in den Skripttext: keine Anfuehrungszeichen-Probleme) ----------
# dialog TEXT KNOEPFE(mit | getrennt) STANDARD [SEKUNDEN] [warnung]  -> gibt den Knopf aus, "" bei Zeitablauf
dialog() {
	# Texte als Dateien uebergeben (nicht als Argumente): macOS nahm die Loesch-Frage als Argument nicht an (-1700)
	local nr d="$TMP/dialog" fe="$TMP/dialog.fehler"
	rm -rf "$d"; mkdir -p "$d"
	printf '%s' "$1" > "$d/text"; printf '%s' "$2" > "$d/knoepfe"; printf '%s' "$3" > "$d/std"
	printf '%s' "$NAME" > "$d/titel"; printf '%s' "$SYMBOL" > "$d/symbol"
	nr="$(osascript "$RES/dialog.applescript" "$d" "${4:-0}" "${5:-}" 2>"$fe")"
	cat "$fe" >> "$LOG"
	if [ -n "$SETZLING_AUTO" ] || { [ -z "$nr" ] && [ -s "$fe" ]; }; then
		log "Dialog-Text (hex): $(printf '%s' "$1" | od -An -tx1 | tr -s ' \n' ' ' | cut -c1-900) | Datei: $(od -An -tx1 "$d/text" | tr -s ' \n' ' ' | cut -c1-300)"
	fi
	log "Dialog-Antwort: ${nr:-keine}"
	# Knopf-Nummer -> Knopftext
	case "$nr" in [1-9]) printf '%s\n' "$2" | tr '|' '\n' | sed -n "${nr}p" ;; esac
}

ende() { log "Ende: $1"; [ -n "$1" ] && dialog "$1" "OK" "OK" 0 warnung >/dev/null; exit 1; }

q() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }

gb() { awk -v b="$1" 'BEGIN{ printf "%.1f", b/1000000000 }' | sed "s/\./$(t , .)/"; }

prozent() { awk -v a="$1" -v b="$2" 'BEGIN{ if (b>0) printf "%d", a*100/b; else print 0 }'; }

groesse() { stat -f %z "$1" 2>/dev/null || echo 0; }

# ---------- 1. Begruessung ----------
log "Begruessung"
WAHL="$(dialog "$(t "Setzling macht einen boskoop-USB-Stick.

1. boskoop laden (etwa 4 GB)
2. prüfen, ob die Datei heil angekommen ist
3. auf deinen USB-Stick schreiben und nachprüfen

Du brauchst einen USB-Stick mit mindestens 8 GB. Alles, was darauf ist, wird gelöscht." \
"Seedling makes a boskoop USB stick.

1. download boskoop (about 4 GB)
2. check that the file arrived intact
3. write it to your USB stick and check it again

You need a USB stick with at least 8 GB. Everything on it will be erased.")" \
	"$ABBRECHEN|$(t "Eigene ISO-Datei …" "Own ISO file …")|$(t Los Start)" "$(t Los Start)")"
case "$WAHL" in
	"$(t Los Start)") ;;
	"$(t "Eigene ISO-Datei …" "Own ISO file …")")
		ZIEL="$(osascript - "$(t "Wähle das boskoop-ISO" "Choose the boskoop ISO")" <<'EOF' 2>/dev/null
on run argv
	activate
	return POSIX path of (choose file with prompt (item 1 of argv))
end run
EOF
)" || exit 0
		[ -f "$ZIEL" ] || exit 0
		EIGENE=1 ;;
	*) exit 0 ;;
esac

log "Wahl: $WAHL"
# ---------- 2. Pruefsumme holen ----------
SOLL="$(curl -fsSL --max-time 30 "$URL.sha256" 2>/dev/null | grep -Eo '[0-9a-fA-F]{64}' | head -1 | tr 'A-F' 'a-f')"
# Gegenprobe: Die Pruefsumme vom Download-Ort muss auch in der Liste im Repo stehen. Es gelten die letzten zwei
# Zeilen: die aktuelle Version und, waehrend eine neue hochgeladen wird, die davor. Ist GitHub nicht erreichbar
# (sehr altes macOS), gilt wie bisher die Pruefsumme vom Download-Ort.
GUELTIG="$(curl -fsSL --connect-timeout 8 --max-time 15 "$LISTE_URL" 2>/dev/null | grep -Eo '^[0-9a-fA-F]{64}' | tail -2 | tr 'A-F' 'a-f')"
if [ -z "$GUELTIG" ]; then
	log "Liste der Pruefsummen auf GitHub nicht erreichbar, es gilt die vom Download-Ort"
elif ! printf '%s\n' "$GUELTIG" | grep -qx "${SOLL:-keine}"; then
	log "Pruefsumme vom Download-Ort (${SOLL:-keine}) steht nicht in der Liste auf GitHub"
	if [ -n "$EIGENE" ]; then
		SOLL="$(printf '%s\n' "$GUELTIG" | tail -1)"   # eigene Datei: mit der veroeffentlichten Pruefsumme vergleichen
	elif [ -n "$SOLL" ]; then
		ende "$(t "Die Datei am Download-Ort passt nicht zu der Prüfsumme, die boskoop auf GitHub veröffentlicht hat. Bitte versuch es später noch einmal. Bleibt es dabei, sag bitte auf github.com/miccitant/boskoop Bescheid." \
			"The file at the download location does not match the checksum boskoop has published on GitHub. Please try again later. If it stays that way, please let us know at github.com/miccitant/boskoop.")"
	fi
fi
if [ -z "$SOLL" ]; then
	if [ -n "$EIGENE" ]; then
		[ "$(dialog "$(t "Ich erreiche den boskoop-Server gerade nicht und kann die Datei deshalb nicht mit der offiziellen Prüfsumme vergleichen. Sie wird trotzdem nach dem Schreiben mit dem Stick verglichen." \
			"I can't reach the boskoop server right now, so I can't compare the file with the official checksum. It will still be compared with the stick after writing.")" \
			"$ABBRECHEN|$(t Weiter Continue)" "$(t Weiter Continue)" 0 warnung)" = "$(t Weiter Continue)" ] || exit 0
	else
		ende "$(t "Keine Verbindung zum boskoop-Server. Ist der Mac mit dem Internet verbunden? Dann versuch es bitte gleich nochmal." \
			"No connection to the boskoop server. Is the Mac connected to the internet? Then please try again in a moment.")"
	fi
fi

# ---------- Fortschrittsfenster (eins, mit Balken; Resources/fortschritt.js) ----------
FENSTER="$TMP/fenster"; FPID=
# fenster_zeigen TITEL fest|offen VON BIS  (VON/BIS: Wachstum des Setzlings, Stufen 0..9)
fenster_zeigen() {
	VON=$3; BIS=$4; ST=$3
	printf '%s\n' "-1 $VON" > "$FENSTER"
	osascript -l JavaScript "$RES/fortschritt.js" "$FENSTER" "$1" "$2" "$(t de en)" "$RES" > "$TMP/fenster.antwort" 2>>"$LOG" &
	FPID=$!
}
# fenster_stand "PROZENT\nTEXT": rechnet dazu die Groesse des Setzlings (VON..BIS) aus
fenster_stand() {
	p=$(printf '%s\n' "$1" | head -1)
	if [ "$p" -ge 0 ] 2>/dev/null; then st=$(( VON + p * (BIS - VON + 1) / 101 )); [ "$st" -gt "$ST" ] && ST=$st; fi
	{ echo "$p $ST"; printf '%s\n' "$1" | tail -n +2; } > "$FENSTER.neu" && mv -f "$FENSTER.neu" "$FENSTER"
}
fenster_zu() {
	[ -n "$FPID" ] || return 0
	echo ENDE > "$FENSTER"; wait "$FPID" 2>/dev/null; FPID=
}

# warten PID TEXT-FUNKTION VON BIS: zeigt den Stand, bis PID fertig ist. Fenster schliessen = abbrechen (Rueckgabe 2)
warten() {
	pid=$1; text=$2
	fenster_zeigen "$NAME" offen "$3" "$4"
	while kill -0 "$pid" 2>/dev/null; do
		fenster_stand "$($text)"
		if ! kill -0 "$FPID" 2>/dev/null && grep -q abbruch "$TMP/fenster.antwort" 2>/dev/null; then
			log "Fenster geschlossen: Abbruch"
			kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; FPID=; return 2
		fi
		sleep 1
	done
	fenster_zu
	# Status des Hintergrundprozesses nur melden; 2 heisst hier immer "abgebrochen"
	wait "$pid"; rc=$?
	log "$text fertig (Status $rc)"
	[ $rc = 2 ] && rc=1
	return $rc
}

pruefen_text() { echo -1; t "Prüfe, ob die Datei heil ist … (1 bis 3 Minuten)" "Checking that the file is intact … (1 to 3 minutes)"; }

# pruefen DATEI -> 0 wenn Pruefsumme passt (oder keine bekannt), 1 falsch, 2 abgebrochen
pruefen() {
	log "Pruefsumme soll: ${SOLL:-unbekannt}, pruefe $1"
	[ -z "$SOLL" ] && return 0
	: > "$TMP/summe"
	shasum -a 256 "$1" > "$TMP/summe" 2>>"$LOG" &
	warten $! pruefen_text 6 6
	[ $? = 2 ] && { log "Pruefen abgebrochen"; return 2; }
	log "Pruefsumme ist: $(cut -c1-64 "$TMP/summe")"
	[ "$(cut -c1-64 "$TMP/summe")" = "$SOLL" ]
}

# ---------- 3. Laden (oder vorhandene Datei nehmen) ----------
if [ -z "$EIGENE" ] && [ -f "$ZIEL" ]; then
	pruefen "$ZIEL"; r=$?
	[ $r = 2 ] && exit 0
	[ $r = 0 ] && FERTIG=1 || rm -f "$ZIEL"
fi
if [ -n "$EIGENE" ]; then
	pruefen "$ZIEL"; r=$?
	[ $r = 2 ] && exit 0
	if [ $r = 1 ]; then
		[ "$(dialog "$(t "Diese Datei ist nicht das aktuelle boskoop oder sie ist beim Laden beschädigt worden. Lass Setzling lieber selbst laden." \
			"This file is not the current boskoop, or it got damaged while downloading. Better let Seedling download it.")" \
			"$ABBRECHEN|$(t "Selbst laden" "Download")" "$(t "Selbst laden" "Download")" 0 warnung)" = "$(t "Selbst laden" "Download")" ] || exit 0
		EIGENE=; ZIEL="$ABLAGE/boskoop.iso"
	else
		FERTIG=1
	fi
fi

laden_text() {
	jetzt=$(groesse "$ZIEL.teil")
	prozent "$jetzt" "$GESAMT"; echo
	t "boskoop wird geladen … $(prozent "$jetzt" "$GESAMT") %
$(gb "$jetzt") von $(gb "$GESAMT") GB

Abbrechen: Fenster schließen. Beim nächsten Mal geht es an derselben Stelle weiter." \
	"Downloading boskoop … $(prozent "$jetzt" "$GESAMT") %
$(gb "$jetzt") of $(gb "$GESAMT") GB

To cancel, close this window. Next time it continues where it stopped."
}

while [ -z "$FERTIG" ]; do
	GESAMT="$(curl -fsIL --max-time 30 "$URL" 2>/dev/null | tr -d '\r' | awk 'tolower($1)=="content-length:"{n=$2} END{print n+0}')"
	[ "$GESAMT" -gt 1000000000 ] 2>/dev/null || ende "$(t "Keine Verbindung zum boskoop-Server. Bitte gleich nochmal versuchen." "No connection to the boskoop server. Please try again in a moment.")"
	frei=$(( $(df -k "$ABLAGE" | awk 'NR==2{print $4}') * 1024 ))
	[ $(( GESAMT - $(groesse "$ZIEL.teil") + 200000000 )) -lt "$frei" ] || \
		ende "$(t "Auf dem Mac ist zu wenig Platz. Es braucht etwa $(gb "$GESAMT") GB freien Platz." \
			"Not enough free space on the Mac. About $(gb "$GESAMT") GB of free space are needed.")"
	curl -fsSL --retry 5 -C - -o "$ZIEL.teil" "$URL" 2>"$TMP/curl" &
	log "lade $URL ($GESAMT Bytes) nach $ZIEL.teil"
	warten $! laden_text 0 6; r=$?
	log "Laden beendet: $r, $(groesse "$ZIEL.teil") Bytes, $(tail -c 300 "$TMP/curl" 2>/dev/null)"
	[ $r = 2 ] && exit 0
	if [ $r != 0 ] && [ "$(groesse "$ZIEL.teil")" -lt "$GESAMT" ]; then
		[ "$(dialog "$(t "Das Laden ist abgebrochen (Internet weg?)." "The download stopped (internet gone?).")" \
			"$ABBRECHEN|$(t "Nochmal" "Try again")" "$(t "Nochmal" "Try again")" 0 warnung)" = "$(t "Nochmal" "Try again")" ] || exit 0
		continue
	fi
	mv -f "$ZIEL.teil" "$ZIEL"
	pruefen "$ZIEL"; r=$?
	[ $r = 2 ] && exit 0
	if [ $r = 0 ]; then FERTIG=1; else
		rm -f "$ZIEL"
		[ "$(dialog "$(t "Die Datei ist beim Laden beschädigt worden. Noch einmal laden?" "The file got damaged while downloading. Download again?")" \
			"$ABBRECHEN|$(t "Nochmal" "Try again")" "$(t "Nochmal" "Try again")" 0 warnung)" = "$(t "Nochmal" "Try again")" ] || exit 0
	fi
done
ISO_GROESSE=$(groesse "$ZIEL")

# ---------- 4. Stick waehlen: nur externe Datentraeger in Stick-Groesse ----------
ganz() { df "$1" 2>/dev/null | awk 'NR==2{print $1}' | sed -E 's#^/dev/(disk[0-9]+).*#\1#'; }
NICHT="$(ganz /) $(ganz "$ZIEL")"
pb() { "$PLISTBUDDY" -c "Print :$1" "$2" 2>/dev/null; }

# stick_ok DISK -> gibt "Name|Bytes" aus, wenn es ein waehlbarer Stick ist
stick_ok() {
	d=$1; p="$TMP/$d.plist"
	case " $NICHT " in *" $d "*) return 1 ;; esac
	diskutil info -plist "$d" > "$p" 2>/dev/null || return 1
	[ "$(pb WholeDisk "$p")" = true ] || return 1
	proto="$(pb BusProtocol "$p")"
	[ "$proto" = "Disk Image" ] && return 1
	[ "$(pb VirtualOrPhysical "$p")" = Virtual ] && return 1
	if [ "$(pb Internal "$p")" = true ] && [ "$proto" != "Secure Digital" ]; then return 1; fi
	bytes="$(pb TotalSize "$p")"; [ -z "$bytes" ] && bytes="$(pb Size "$p")"
	[ "${bytes:-0}" -ge "$MIN_GROESSE" ] && [ "$bytes" -le "$MAX_GROESSE" ] && [ "$bytes" -gt "$ISO_GROESSE" ] || return 1
	name="$(pb MediaName "$p")"; [ -z "$name" ] && name="$(t "USB-Stick" "USB stick")"
	echo "$name|$bytes"
}

while :; do
	: > "$TMP/liste"; : > "$TMP/namen"; : > "$TMP/disks"
	for d in $(diskutil list 2>/dev/null | grep -Eo '^/dev/disk[0-9]+' | sed 's#/dev/##'); do
		s="$(stick_ok "$d")" || continue
		# Name und Disk getrennt merken (kein Zerschneiden von Text mit Sonderzeichen noetig)
		echo "${s%|*} ($(gb "${s#*|}") GB)" >> "$TMP/namen"; echo "$d" >> "$TMP/disks"
		echo "${s%|*} ($(gb "${s#*|}") GB) – $d" >> "$TMP/liste"
	done
	[ -s "$TMP/liste" ] && break
	[ "$(dialog "$(t "Steck jetzt den USB-Stick ein (mindestens 8 GB) und klick dann auf „Suchen“.

Interne Festplatten und große externe Festplatten zeigt Setzling absichtlich nicht an." \
		"Plug in the USB stick now (at least 8 GB), then click “Search”.

Seedling deliberately never shows internal disks or big external hard drives.")" \
		"$ABBRECHEN|$(t Suchen Search)" "$(t Suchen Search)")" = "$(t Suchen Search)" ] || exit 0
	sleep 2
done

NAMEN=(); DISKS=()
while IFS= read -r z; do NAMEN+=("$z"); done < "$TMP/namen"
while IFS= read -r z; do DISKS+=("$z"); done < "$TMP/disks"
printf '%s' "$NAME" > "$TMP/liste.titel"
t "Auf welchen Stick soll boskoop?" "Which stick should boskoop go to?" > "$TMP/liste.frage"
NR="$(osascript "$RES/liste.applescript" "$TMP" 2>>"$LOG")"
STICK_NAME= DISK=
case "$NR" in [1-9]|[1-9][0-9]) STICK_NAME="${NAMEN[$((NR-1))]}" DISK="${DISKS[$((NR-1))]}" ;; esac
log "Stick: ${STICK_NAME:-keiner gewaehlt} – ${DISK:-}"
[ -n "$DISK" ] || exit 0
case "$DISK" in disk[0-9]*) ;; *) exit 1 ;; esac

[ "$(dialog "$(t "Alles auf „${STICK_NAME}“ wird gelöscht.

Danach steht dort boskoop drauf. Wirklich?" \
	"Everything on “${STICK_NAME}” will be erased.

Afterwards it will hold boskoop. Are you sure?")" \
	"$ABBRECHEN|$(t "Löschen und schreiben" "Erase and write")" "" 0 warnung)" = "$(t "Löschen und schreiben" "Erase and write")" ] || \
	{ dialog "$(t "Abgebrochen. Der Stick wurde nicht verändert." "Cancelled. The stick was not changed.")" "OK" "OK" >/dev/null; exit 0; }
# Noch einmal pruefen, kurz bevor geschrieben wird (Stick getauscht?)
s="$(stick_ok "$DISK")" && [ "${s%|*} ($(gb "${s#*|}") GB)" = "$STICK_NAME" ] || \
	ende "$(t "Der Stick hat sich inzwischen geändert. Bitte Setzling nochmal öffnen." "The stick changed in the meantime. Please open Seedling again.")"

# ---------- 5. Schreiben und nachpruefen ----------
# Das Schreiben macht MacOS/stickschreiber (quelle/stickschreiber.c). Es oeffnet den Stick ueber Apples
# authopen (Passwortfenster von macOS). dd "als Administrator" scheitert ab macOS 10.15 am Datenschutz:
# "dd: /dev/rdisk4: Operation not permitted" (Ventura, 14.12.2026).
STAND="$TMP/stand"; : > "$STAND"
DEVDIR=/dev; [ -n "$SETZLING_TEST" ] && DEVDIR="${SETZLING_DEV:-$SETZLING_TEST/dev}"
SCHREIBER="${SETZLING_SCHREIBER:-$RES/../MacOS/stickschreiber}"
log "schreibe $ZIEL ($ISO_GROESSE Bytes) auf $DISK ($STICK_NAME) mit $SCHREIBER"
if ! diskutil unmountDisk "/dev/$DISK" >>"$LOG" 2>&1; then
	sleep 2
	diskutil unmountDisk force "/dev/$DISK" >>"$LOG" 2>&1 || \
		ende "$(t "Der Stick lässt sich nicht aushängen. Ist darauf noch eine Datei geöffnet? Schließ sie und versuch es nochmal." \
			"The stick can't be unmounted. Is a file on it still open? Close it and try again.")"
fi
if [ -n "$SETZLING_AUTO" ]; then
	# Probelauf auf dem Test-Mac: als root, authopen fragt dann nicht nach dem Passwort
	sudo "$SCHREIBER" "$DEVDIR/r$DISK" "$ZIEL" "$STAND" "$SOLL" 2>"$TMP/admin.fehler" &
else
	"$SCHREIBER" "$DEVDIR/r$DISK" "$ZIEL" "$STAND" "$SOLL" 2>"$TMP/admin.fehler" &
fi
ADMIN=$!

schreiben_text() {
	z="$(tail -1 "$STAND" 2>/dev/null)"
	case "$z" in
		schreibe*) n=${z#schreibe }
			prozent "$n" "$ISO_GROESSE"; echo
			t "boskoop wird auf den Stick geschrieben … $(prozent "$n" "$ISO_GROESSE") %
$(gb "$n") von $(gb "$ISO_GROESSE") GB

Bitte den Stick nicht abziehen." \
			"Writing boskoop to the stick … $(prozent "$n" "$ISO_GROESSE") %
$(gb "$n") of $(gb "$ISO_GROESSE") GB

Please don't unplug the stick." ;;
		start) echo -1; t "Der Stick wird vorbereitet …" "Preparing the stick …" ;;
		pruefe*) echo -1; t "Fast fertig: Setzling liest den Stick zur Kontrolle noch einmal …" "Almost done: Seedling reads the stick back to check it …" ;;
		*) echo -1; t "Warte auf dein Passwort …" "Waiting for your password …" ;;
	esac
}
# Solange das Passwortfenster offen ist, keinen Dialog zeigen (der wuerde ihm den Fokus stehlen)
while kill -0 "$ADMIN" 2>/dev/null && [ ! -s "$STAND" ]; do sleep 1; done
# Abbrechen geht hier nicht (der Schreibvorgang laeuft als Administrator): Fenster ohne Schliessknopf
if kill -0 "$ADMIN" 2>/dev/null; then
	fenster_zeigen "$NAME" fest 6 9
	while kill -0 "$ADMIN" 2>/dev/null; do fenster_stand "$(schreiben_text)"; sleep 1; done
	fenster_zu
fi

ERGEBNIS="$(tail -1 "$STAND" 2>/dev/null)"
log "Ergebnis: ${ERGEBNIS:-leer} | $(tr '\n' ' ' < "$STAND") | $(tr '\n' ' ' < "$TMP/admin.fehler" 2>/dev/null)"
diskutil eject "/dev/$DISK" >>"$LOG" 2>&1
case "$ERGEBNIS" in
	"fertig ok")
		[ -z "$EIGENE" ] && rm -f "$ZIEL"   # 4 GB nicht versteckt liegen lassen; naechstes Mal wird neu geladen
		[ -f "$RES/fertig.icns" ] && SYMBOL="$RES/fertig.icns"   # der ausgewachsene Setzling mit Aepfeln
		if [ -n "$DE" ]; then ANL="$ANLEITUNG_DE"; else ANL="$ANLEITUNG_EN"; fi
		k="$(dialog "$(t "Fertig! Der boskoop-Stick ist geschrieben und geprüft. Du kannst ihn jetzt abziehen.

So startest du boskoop: Mac ausschalten, Stick einstecken, beim Einschalten die Wahltaste (Alt) gedrückt halten und „EFI Boot“ wählen.

Meldet der Mac jetzt, dass er den Stick nicht lesen kann: einfach „Auswerfen“ klicken, das ist normal." \
			"Done! The boskoop stick is written and checked. You can unplug it now.

To start boskoop: shut down the Mac, plug in the stick, hold the Option (Alt) key while switching on and choose “EFI Boot”.

If the Mac now says it can't read the stick: just click “Eject”, that's normal.")" \
			"$(t Anleitung Guide)|OK" "OK")"
		[ "$k" = "$(t Anleitung Guide)" ] && open "$ANL"
		exit 0 ;;
	"fehler zugang")
		ende "$(t "Setzling hat keinen Zugriff auf den Stick bekommen (Passwort abgebrochen?). Der Stick wurde nicht verändert. Versuch es nochmal; klappt es wieder nicht, schick bitte das Protokoll ~/Library/Logs/Setzling.log an boskoop." \
			"Seedling didn't get access to the stick (password cancelled?). The stick was not changed. Try again; if it fails again, please send the log ~/Library/Logs/Setzling.log to boskoop.")" ;;
	"fehler pruefung")
		ende "$(t "Der Stick wurde beschrieben, aber beim Nachprüfen stimmte etwas nicht. Der Stick ist vielleicht kaputt. Versuch es bitte mit einem anderen Stick." \
			"The stick was written, but the check found a problem. The stick may be faulty. Please try another stick.")" ;;
	fehler*)
		ende "$(t "Das Schreiben hat nicht geklappt ($ERGEBNIS). Zieh den Stick ab, steck ihn wieder ein und versuch es nochmal." \
			"Writing did not work ($ERGEBNIS). Unplug the stick, plug it in again and try once more.")" ;;
	*)	# Passwortfenster abgebrochen (-128): still beenden; sonst ist etwas schiefgegangen
		grep -q -- '-128' "$TMP/admin.fehler" 2>/dev/null && exit 0
		ende "$(t "Das Schreiben ist nicht gestartet. Details stehen im Protokoll ~/Library/Logs/Setzling.log, bitte schick es an boskoop." \
			"Writing did not start. Details are in the log ~/Library/Logs/Setzling.log, please send it to boskoop.")" ;;
esac
