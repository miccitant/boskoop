#!/bin/bash
# Probelauf des Setzlings mit Attrappen fuer Datentraeger und Server (diskutil, PlistBuddy, curl).
# Prueft den Ablauf: laden -> pruefen -> Stick waehlen -> Loesch-Frage -> schreiben -> zuruecklesen -> Fertig.
# Unter Linux sind auch osascript & Co. Attrappen.
# Auf einem echten Mac (GitHub-Workflow) laufen die ECHTEN Dialoge, das echte Fenster und echtes dd:
# SETZLING_AUTO=1 laesst jeden Dialog nach 2 s selbst antworten, geschrieben wird mit sudo in eine Datei als "Stick".
# Aufruf: bash programme/setzling/test/test.sh   (braucht ~1,2 GB freien Platz in /tmp, Datei ist duenn)
set -e
H="$(cd "$(dirname "$0")" && pwd)"; APP="$H/../Setzling.app"
W=$(mktemp -d /tmp/setzling-test.XXXXXX); trap 'rm -rf "$W"' EXIT
B="$W/bin"; mkdir -p "$B" "$B/dev" "$W/home/Downloads" "$W/server"
MAC=; [ "$(uname)" = Darwin ] && MAC=1
# bash 3.2 am Mac: "$NAME„" liest das Sonderzeichen-Byte als Teil des Namens -> immer "${NAME}„"
if LC_ALL=C grep -n '\$[A-Za-z_][A-Za-z0-9_]*[^ -~[:space:]]' "$APP"/Contents/Resources/*.sh; then echo "FEHLER: Variable vor Sonderzeichen ohne {}"; exit 1; fi
dd if=/dev/zero of="$W/server/boskoop.iso" bs=1 count=0 seek=1100000000 2>/dev/null; head -c 3000000 /dev/urandom | dd of="$W/server/boskoop.iso" conv=notrunc status=none
{ if [ -n "$MAC" ]; then shasum -a 256 "$W/server/boskoop.iso"; else sha256sum "$W/server/boskoop.iso"; fi; } | sed 's#  .*#  boskoop-test.iso#' > "$W/server/boskoop.iso.sha256"
: > "$B/dev/rdisk7"; : > "$W/log"
# STICK_DISK=diskN SETZLING_DEV=/dev: echtes Geraet (am Test-Mac eine RAM-Disk) statt Datei beschreiben
export STICK="${STICK_DISK:-disk7}"; GERAET="${SETZLING_DEV:+$SETZLING_DEV/r$STICK}"; GERAET="${GERAET:-$B/dev/rdisk7}"
export SETZLING_TEST="$B" HOME="$W/home" W
[ -n "$MAC" ] && export SETZLING_AUTO=1

cat > "$B/osascript" <<'X'
#!/bin/bash
if [ "$1" = -l ]; then   # Fortschrittsfenster: bis ENDE den Stand mitschreiben
  f=$4; a=
  while ! grep -q '^ENDE' "$f" 2>/dev/null; do b=$(sed -n 2p "$f"); [ "$b" != "$a" ] && echo "FENSTER: $(head -1 "$f") $b" >> "$W/log"; a=$b; sleep 0.2; done
  echo ok; exit
fi
case "$1" in
 *dialog.applescript) d=$2   # Dialog: Texte als Dateien, Antwort = Knopf-Nummer
   echo "DIALOG: $(head -1 "$d/text") [$(cat "$d/knoepfe")]" >> "$W/log"
   if [ "$3" != 0 ]; then sleep 0.3; echo; exit; fi
   case "$(cat "$d/knoepfe")" in *"Löschen und schreiben"*) echo 2; exit ;; esac
   tr '|' '\n' < "$d/knoepfe" | grep -nxF -- "$(cat "$d/std")" | cut -d: -f1; exit ;;
 *liste.applescript) echo "LISTE: $(tr '\n' '#' < "$2/liste")" >> "$W/log"; echo 1; exit ;;
esac
s=$(cat)
case "$s" in
 *"administrator privileges"*) sh "$2/los.sh" ;;
 *"choose file"*) echo ;;
esac
X
cat > "$B/diskutil" <<'X'
#!/bin/sh
case "$1" in
 list) printf '/dev/disk0 (internal, physical):\n/dev/disk1 (synthesized):\n/dev/%s (external, physical):\n/dev/disk97 (disk image):\n/dev/disk98 (external, physical):\n' "$STICK" ;;
 info) echo "$3" ;;
 *) echo "diskutil $*" >> "${W:-/tmp}/log" 2>/dev/null; exit 0 ;;
esac
X
cat > "$B/PlistBuddy" <<'X'
#!/bin/sh
k=${2#Print :}; d=$(cat "$3")
case "$d:$k" in
 *:WholeDisk) echo true ;;
 disk0:Internal|disk1:Internal) echo true ;;
 *:Internal) echo false ;;
 disk97:BusProtocol) echo "Disk Image" ;;
 *:BusProtocol) echo USB ;;
 disk98:TotalSize) echo 2000398934016 ;;
 *:TotalSize) echo 31500000000 ;;
 "$STICK":MediaName) echo "ProductCode" ;;
 *) exit 1 ;;
esac
X
cat > "$B/curl" <<'X'
#!/bin/bash
u="${@: -1}"; f="$W/server/${u##*/}"; o=
for a in "$@"; do [ "$p" = -o ] && o=$a; p=$a; done
case " $* " in *" -fsIL "*) printf 'HTTP/1.1 200 OK\r\ncontent-length: %s\r\n\r\n' "$(wc -c < "$f" | tr -d ' ')"; exit ;; esac
if [ -n "$o" ]; then cp "$f" "$o"; else cat "$f"; fi
X
if [ -z "$MAC" ]; then
printf '#!/bin/sh\n[ "$1" = -f ] && shift 2; exec /usr/bin/stat -c %%s "$@"\n' > "$B/stat"
printf '#!/bin/sh\nshift 2; exec sha256sum "$@"\n' > "$B/shasum"
printf '#!/bin/sh\nprintf "(\\n    \\"de-AT\\"\\n)\\n"\n' > "$B/defaults"
printf '#!/bin/bash\nexec /bin/dd "${@//bs=1m/bs=1M}"\n' > "$B/dd"
else
  rm -f "$B/osascript"   # echtes osascript: echte Dialoge, echtes Fenster
fi
printf '#!/bin/sh\nexit 0\n' > "$B/caffeinate"; cp "$B/caffeinate" "$B/open"
if [ -z "$MAC" ]; then   # Linux: Stickschreiber als Skript nachgebaut (am Mac laeuft der echte, MacOS/stickschreiber)
cat > "$B/stickschreiber" <<'X'
#!/bin/bash
g=$1 iso=$2 st=$3 soll=$4
echo start >> "$st"
n=$(stat -c %s "$iso")
dd if="$iso" of="$g" bs=1M conv=sync,notrunc status=none || { echo "fehler schreiben" >> "$st"; exit 1; }
echo "schreibe $n" >> "$st"; echo pruefe >> "$st"
[ "$(head -c "$n" "$g" | sha256sum | cut -c1-64)" = "$soll" ] && echo "fertig ok" >> "$st" || echo "fehler pruefung" >> "$st"
X
export SETZLING_SCHREIBER="$B/stickschreiber"
fi
chmod +x "$B"/*

# ---- Gegenprobe der Pruefsumme mit der Liste auf GitHub (iso/pruefsummen; die Attrappe curl liefert sie aus server/)
SL="$W/home/Library/Logs/Setzling.log"
SUMME=$(cut -c1-64 "$W/server/boskoop.iso.sha256")
ANDERE=0000000000000000000000000000000000000000000000000000000000000000
# a) Am Download-Ort liegt etwas, das nicht in der Liste steht: Schluss, bevor geladen wird
printf '# Liste\n%s  boskoop-alt.iso\n%s  boskoop-neu.iso\n' "${ANDERE%0}1" "$ANDERE" > "$W/server/pruefsummen"
r=0; bash "$APP/Contents/Resources/setzling.sh" || r=$?
[ "$r" != 0 ] && grep -q "steht nicht in der Liste auf GitHub" "$SL" && ! grep -q " lade " "$SL" \
  || { cat "$SL"; echo "FEHLER: fremde Datei am Download-Ort wird nicht abgewiesen"; exit 1; }
echo "ok: Pruefsumme nicht in der Liste -> es wird nichts geladen"
# b) Nur die letzten zwei Zeilen gelten: eine aeltere Version am Download-Ort wird ebenso abgewiesen
: > "$SL"; : > "$W/log"
printf '%s  boskoop-uralt.iso\n%s  boskoop-alt.iso\n%s  boskoop-neu.iso\n' "$SUMME" "${ANDERE%0}1" "$ANDERE" > "$W/server/pruefsummen"
r=0; bash "$APP/Contents/Resources/setzling.sh" || r=$?
[ "$r" != 0 ] && grep -q "steht nicht in der Liste auf GitHub" "$SL" && ! grep -q " lade " "$SL" \
  || { cat "$SL"; echo "FEHLER: drittletzte Zeile der Liste gilt noch"; exit 1; }
echo "ok: nur die letzten zwei Zeilen der Liste gelten"
# c) GitHub nicht erreichbar (sehr altes macOS): weiter wie bisher mit der Pruefsumme vom Download-Ort.
#    Damit der Lauf kurz bleibt, fehlt hier die ISO-Datei: er endet erst beim Laden.
: > "$SL"; : > "$W/log"; rm -f "$W/server/pruefsummen"; mv "$W/server/boskoop.iso" "$W/server/weg.iso"
r=0; bash "$APP/Contents/Resources/setzling.sh" || r=$?
mv "$W/server/weg.iso" "$W/server/boskoop.iso"
grep -q "Liste der Pruefsummen auf GitHub nicht erreichbar" "$SL" && ! grep -q "steht nicht in der Liste" "$SL" \
  && grep -q "Ende: .*boskoop.[Ss]erver" "$SL" \
  || { cat "$SL"; echo "FEHLER: ohne Liste geht es nicht weiter wie bisher"; exit 1; }
echo "ok: Liste nicht erreichbar -> weiter wie bisher"
# d) der ganze Ablauf: die Pruefsumme steht in der Liste (vorletzte Zeile: waehrend eine neue Version hochgeladen wird)
: > "$SL"; : > "$W/log"
printf '# Liste\n%s  boskoop-uralt.iso\n%s  boskoop-test.iso\n%s  boskoop-neu.iso\n' "${ANDERE%0}1" "$SUMME" "$ANDERE" > "$W/server/pruefsummen"

r=0; bash ${TRACE:+-x} "$APP/Contents/Resources/setzling.sh" || r=$?
! grep -q "steht nicht in der Liste\|Liste der Pruefsummen auf GitHub nicht erreichbar" "$SL" || { echo "FEHLER: Liste nicht gelesen"; exit 1; }
cat "$W/log"
echo "----- Setzling.log -----"; cat "$W/home/Library/Logs/Setzling.log"; echo "-----"
if [ -n "$MAC" ]; then
  L="$W/home/Library/Logs/Setzling.log"
  grep -q "Stick: ProductCode (31,5 GB) – $STICK$" "$L" || { echo "FEHLER: Stick-Auswahl"; exit 1; }
  grep -q "Ergebnis: fertig ok" "$L" || { echo "FEHLER: nicht fertig"; exit 1; }
  ! grep -q "Dialog-Fehler\|Dialog Stufe\|execution error\|Textlaenge 0)" "$L" || { echo "FEHLER: Dialog-Fehler im Protokoll"; exit 1; }
  grep -q "): Alles auf „ProductCode (31,5 GB)“ wird gelöscht." "$L" || { echo "FEHLER: Loesch-Frage ohne richtigen Text"; exit 1; }
  [ "$(grep -c 'Dialog-Antwort: [1-9]' "$L")" -ge 3 ] || { echo "FEHLER: zu wenige Dialog-Antworten"; exit 1; }
  a=$(sudo dd if="$GERAET" bs=1m count=1050 2>/dev/null | head -c 1100000000 | shasum -a 256 | cut -c1-64)
  [ "$a" = "$(shasum -a 256 < "$W/server/boskoop.iso" | cut -c1-64)" ] || { echo "FEHLER: Stick-Inhalt ($a)"; exit 1; }
  echo "OK auf echtem macOS (Rueckgabe $r)"; exit 0
fi
grep -q "LISTE: ProductCode (31,5 GB) – disk7#$" "$W/log" || { echo "FEHLER: Stick-Liste falsch"; exit 1; }
grep -q "DIALOG: Fertig!" "$W/log" || { echo "FEHLER: nicht fertig"; exit 1; }
cmp -n 1100000000 "$W/server/boskoop.iso" "$B/dev/rdisk7" || { echo "FEHLER: Stick-Inhalt"; exit 1; }
[ ! -f "$W/home/Library/Caches/Setzling/boskoop.iso" ] || { echo "FEHLER: ISO nicht aufgeraeumt"; exit 1; }
echo "OK (Rueckgabe $r)"
