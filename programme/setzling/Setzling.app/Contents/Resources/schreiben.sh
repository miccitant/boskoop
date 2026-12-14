#!/bin/sh
# Setzling: schreibt das boskoop-ISO auf den Stick und liest es zur Kontrolle zurueck. Laeuft als root
# (vom Setzling ueber das macOS-Passwortfenster gestartet). Prueft selbst noch einmal, dass das Ziel
# ein ganzer, externer Datentraeger ist. Fortschritt und Ergebnis als Zeilen in STAND:
#   start | schreibe BYTES | pruefe | fertig ok | fehler GRUND
# Aufruf: schreiben.sh DISK ISO STAND [SHA256]
export LC_ALL=C PATH="${SETZLING_TEST:+$SETZLING_TEST:}/usr/bin:/bin:/usr/sbin:/sbin"
PLISTBUDDY=/usr/libexec/PlistBuddy DEV=/dev; [ -n "$SETZLING_TEST" ] && PLISTBUDDY="$SETZLING_TEST/PlistBuddy" DEV="${SETZLING_DEV:-$SETZLING_TEST/dev}"
D=$1 ISO=$2 STAND=$3 SOLL=$4
melde() { echo "$*" >> "$STAND"; }
exec 2>> "$STAND.fehler"
fehler() { melde "fehler $1"; exit 1; }
melde start

case "$D" in disk[0-9]|disk[0-9][0-9]) ;; *) fehler disk ;; esac
[ -f "$ISO" ] || fehler iso
P=$(mktemp /tmp/setzling-info.XXXXXX) || fehler tmp
diskutil info -plist "$D" > "$P" 2>/dev/null || fehler disk
pb() { "$PLISTBUDDY" -c "Print :$1" "$P" 2>/dev/null; }
[ "$(pb WholeDisk)" = true ] || fehler disk
if [ "$(pb Internal)" = true ] && [ "$(pb BusProtocol)" != "Secure Digital" ]; then fehler intern; fi
rm -f "$P"
for v in / "$ISO"; do
	case "$(df "$v" | awk 'NR==2{print $1}')" in /dev/"$D"|/dev/"$D"s*) fehler system ;; esac
done

GROESSE=$(stat -f %z "$ISO")
diskutil unmountDisk force "/dev/$D" >/dev/null 2>&1 || fehler aushaengen

LOG=$(mktemp /tmp/setzling-dd.XXXXXX) || fehler tmp
# bis zu 3 Versuche: macOS haengt einen frischen Stick manchmal gleich wieder ein ("Resource busy")
for versuch in 1 2 3; do
	: > "$LOG"
	# conv=sync: letzten Block auf 1 MB auffuellen; ein Rohgeraet nimmt nur ganze Sektoren ("Invalid argument")
	dd if="$ISO" of="$DEV/r$D" bs=1m conv=sync 2> "$LOG" &
	PID=$!
	while kill -0 $PID 2>/dev/null; do
		sleep 2
		kill -INFO $PID 2>/dev/null
		sleep 0.2
		n=$(grep -Eo '^[0-9]+ bytes' "$LOG" | tail -1 | cut -d' ' -f1)
		[ -n "$n" ] && melde "schreibe $n"
	done
	wait $PID
	# Erfolg an der Schlusszeile von dd messen (wait liefert in manchen sh nach dem Ende nur 127)
	n=$(grep -Eo '^[0-9]+ bytes' "$LOG" | tail -1 | cut -d' ' -f1)
	[ -n "$n" ] && [ "$n" -ge "$GROESSE" ] && break
	# Fehlermeldung von dd ins Protokoll (kommt im Setzling-Log an)
	echo "dd Versuch $versuch: $(grep -v '^[0-9]* records\|bytes' "$LOG" | tr '\n' ' ') ($n Bytes)" >&2
	ls -l "$DEV/r$D" >&2
	mount | grep "/dev/$D" >&2
	grep -q 'busy' "$LOG" || break
	sleep 2
	diskutil unmountDisk force "/dev/$D" >/dev/null 2>&1
done
rm -f "$LOG"
[ -n "$n" ] && [ "$n" -ge "$GROESSE" ] || fehler schreiben
sync
melde "schreibe $GROESSE"

melde pruefe
[ -n "$SOLL" ] || SOLL=$(shasum -a 256 "$ISO" | cut -c1-64)
BLOECKE=$(( (GROESSE + 1048575) / 1048576 ))
IST=$(dd if="$DEV/r$D" bs=1m count=$BLOECKE 2>/dev/null | head -c "$GROESSE" | shasum -a 256 | cut -c1-64)
diskutil eject "/dev/$D" >/dev/null 2>&1
[ "$IST" = "$SOLL" ] || fehler pruefung
melde "fertig ok"
