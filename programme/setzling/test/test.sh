#!/bin/bash
# Probelauf des Setzlings unter Linux mit Attrappen (osascript, diskutil, PlistBuddy, curl ...).
# Prueft den Ablauf: laden -> pruefen -> Stick waehlen -> schreiben -> zuruecklesen.
# Aufruf: bash programme/setzling/test/test.sh   (braucht ~1,2 GB freien Platz in /tmp, Datei ist duenn)
set -e
H="$(cd "$(dirname "$0")" && pwd)"; APP="$H/../Setzling.app"
W=$(mktemp -d /tmp/setzling-test.XXXXXX); trap 'rm -rf "$W"' EXIT
B="$W/bin"; mkdir -p "$B" "$B/dev" "$W/home/Downloads" "$W/server"
truncate -s 1100000000 "$W/server/boskoop.iso"; head -c 3000000 /dev/urandom | dd of="$W/server/boskoop.iso" conv=notrunc status=none
sha256sum "$W/server/boskoop.iso" | sed 's#  .*#  boskoop-test.iso#' > "$W/server/boskoop.iso.sha256"
: > "$B/dev/rdisk2"; : > "$W/log"
export SETZLING_TEST="$B" HOME="$W/home" W

cat > "$B/osascript" <<'X'
#!/bin/bash
if [ "$1" = -l ]; then   # Fortschrittsfenster: bis ENDE den Stand mitschreiben
  f=$4; a=
  while ! grep -q '^ENDE' "$f" 2>/dev/null; do b=$(sed -n 2p "$f"); [ "$b" != "$a" ] && echo "FENSTER: $(head -1 "$f") $b" >> "$W/log"; a=$b; sleep 0.2; done
  echo ok; exit
fi
if [ "${1##*.}" = applescript ]; then   # Dialog: Antwort ist die Knopf-Nummer
  shift; case "$1" in *„*) echo "execution error: Probe-Fehler (-1700)" >&2; exit 1 ;; esac   # wie am deutschen Mac
  echo "DIALOG: $(echo "$1" | head -1) [$2]" >> "$W/log"
  if [ "$4" != 0 ]; then sleep 0.3; echo; exit; fi
  case "$2" in *"schen und schreiben"*) echo 2; exit ;; esac
  printf '%s\n' "$2" | tr '|' '\n' | grep -nxF -- "$3" | cut -d: -f1; exit
fi
shift; s=$(cat)
case "$s" in
 *"display dialog"*) echo "DIALOG: $(echo "$1" | head -1) [$2]" >> "$W/log"
   if [ "$4" != 0 ]; then sleep 0.3; echo; exit; fi
   case "$2" in *"Löschen und schreiben"*) echo "Löschen und schreiben"; exit ;; esac
   echo "$3" ;;
 *"choose from list"*) echo "LISTE: ${*:3}" >> "$W/log"; echo 1 ;;
 *"do shell script"*) sh "$1" "$2" "$3" "$4" "$5" ;;
esac
X
cat > "$B/diskutil" <<'X'
#!/bin/sh
case "$1" in
 list) printf '/dev/disk0 (internal, physical):\n/dev/disk1 (synthesized):\n/dev/disk2 (external, physical):\n/dev/disk3 (disk image):\n/dev/disk4 (external, physical):\n' ;;
 info) echo "$3" ;;
 *) echo "diskutil $*" >> "$W/log" ;;
esac
X
cat > "$B/PlistBuddy" <<'X'
#!/bin/sh
k=${2#Print :}; d=$(cat "$3")
case "$d:$k" in
 *:WholeDisk) echo true ;;
 disk0:Internal|disk1:Internal) echo true ;;
 *:Internal) echo false ;;
 disk3:BusProtocol) echo "Disk Image" ;;
 *:BusProtocol) echo USB ;;
 disk4:TotalSize) echo 2000398934016 ;;
 *:TotalSize) echo 16008609792 ;;
 disk2:MediaName) echo "SanDisk Cruzer Blade" ;;
 *) exit 1 ;;
esac
X
cat > "$B/curl" <<'X'
#!/bin/bash
u="${@: -1}"; f="$W/server/${u##*/}"; o=
for a in "$@"; do [ "$p" = -o ] && o=$a; p=$a; done
case " $* " in *" -fsIL "*) printf 'HTTP/1.1 200 OK\r\ncontent-length: %s\r\n\r\n' "$(stat -c %s "$f")"; exit ;; esac
if [ -n "$o" ]; then cp "$f" "$o"; else cat "$f"; fi
X
printf '#!/bin/sh\n[ "$1" = -f ] && shift 2; exec /usr/bin/stat -c %%s "$@"\n' > "$B/stat"
printf '#!/bin/sh\nshift 2; exec sha256sum "$@"\n' > "$B/shasum"
printf '#!/bin/sh\nprintf "(\\n    \\"de-AT\\"\\n)\\n"\n' > "$B/defaults"
printf '#!/bin/sh\nexit 0\n' > "$B/caffeinate"; cp "$B/caffeinate" "$B/open"
printf '#!/bin/bash\nexec /bin/dd "${@//bs=1m/bs=1M}"\n' > "$B/dd"
chmod +x "$B"/*

r=0; bash ${TRACE:+-x} "$APP/Contents/Resources/setzling.sh" || r=$?
cat "$W/log"
grep -q "LISTE: SanDisk Cruzer Blade (16,0 GB) – disk2$" "$W/log" || { echo "FEHLER: Stick-Liste falsch"; exit 1; }
grep -q "DIALOG: Fertig!" "$W/log" || { echo "FEHLER: nicht fertig"; exit 1; }
cmp -n 1100000000 "$W/server/boskoop.iso" "$B/dev/rdisk2" || { echo "FEHLER: Stick-Inhalt"; exit 1; }
[ ! -f "$W/home/Library/Caches/Setzling/boskoop.iso" ] || { echo "FEHLER: ISO nicht aufgeraeumt"; exit 1; }
echo "OK (Rueckgabe $r)"
