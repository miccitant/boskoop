#!/bin/sh
# Prueft Teile der boskoop-Wache ohne root und ohne Paketverwaltung: die Funktionen der Wache laufen in einem
# Wegwerf-Ordner, alle Paket-Werkzeuge sind Attrappen (merken sich nur ihre Aufrufe).
#   sh programme/updatefest/pruefen-wache.sh
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }

# Attrappen: nichts davon fasst das System an
mkdir -p "$T/bin" "$T/b" "$T/s"
for w in apt-get apt-mark loginctl runuser notify-send systemctl; do
    printf '#!/bin/sh\necho "%s $*" >> "%s/aufrufe"\n[ %s = runuser ] && exit 1\nexit 0\n' "$w" "$T" "$w" > "$T/bin/$w"
done
cat > "$T/bin/dpkg-query" <<'X'
#!/bin/sh
case "$*" in
  *'db:Status-Status} ${Package}'*) [ -n "$BINAER" ] && echo "installed $BINAER testpaket";;
  *Status-Status*) echo installed;;
  *Version*) echo "${VERSION:-1.0-1}";;
  *source:Package*) echo testpaket;;
esac
X
cat > "$T/bin/apt-cache" <<'X'
#!/bin/sh
[ "$1" = madison ] && [ -n "$QUELLE" ] && for v in ${FASSUNGEN:-1.0-1+test1}; do
    echo " $2 | $v | http://boskoop main amd64 Packages"; done
exit 0
X
printf '#!/bin/sh\nexit 0\n' > "$T/b/bau.sh"          # Bau "gelingt", legt aber kein Paket ab
chmod +x "$T/bin/"*
export PATH="$T/bin:$PATH"

# nur die Funktionen der Wache (von "an()" bis vor die Liste der bewachten Pakete)
sed -n '/^an() {/,/^AUS_PAKETE=/p' "$H/boskoop-wache" | sed '$d' > "$T/funktionen"
lauf() {   # lauf FALL: neu_bauen in einer eigenen Shell, Protokoll nach $T/log.FALL
    rm -f "$T/aufrufe" "$T/s/gemeldet"
    ( S=$T/s B=$T/b LOG=$T/log.$1 NUR_SCHAUEN=; . "$T/funktionen"
      neu_bauen "Testpaket" testpaket "${KENNUNG:-test}" bau.sh ) >/dev/null 2>&1
}

# 1. Paketquelle kennt die Fassung, aber keins der installierten Pakete passt: kein "wiederhergestellt"
QUELLE=1 BINAER= lauf quelle
if grep -q "aus der boskoop-Paketquelle wiederhergestellt" "$T/log.quelle"; then
    fehler "leere Paketliste aus der Paketquelle gilt als wiederhergestellt"
else ok "leere Paketliste aus der Paketquelle: nicht als Erfolg gemeldet"; fi

# 2. Bau endet ohne Fehler, legt aber kein Paket ab: Meldung statt "wiederhergestellt"
QUELLE= BINAER= lauf bau
if grep -q "MELDUNG: .*keine passenden Pakete" "$T/log.bau" && ! grep -q "wiederhergestellt" "$T/log.bau"; then
    ok "Bau ohne Pakete: gemeldet, nicht als wiederhergestellt"
else fehler "Bau ohne Pakete: $(tail -2 "$T/log.bau" | tr '\n' ' ')"; fi

# 3. apt-Haken: Aktualisierung durch jemand anderen legt die Marke "nochmal" an, die eigenen der Wache nicht
mkdir -p "$T/sd"; printf '#!/bin/sh\n' > "$T/wache"; chmod +x "$T/wache"
haken=$(sed -n 's/^DPkg::Post-Invoke { "\(.*\)"; };$/\1/p' "$H/99boskoop-wache" \
        | sed "s#/run/systemd/system#$T/sd#; s#/usr/local/sbin/boskoop-wache#$T/wache#; s#/run/boskoop-wache.nochmal#$T/nochmal#")
case "$haken" in *"$T/nochmal"*) ;; *) fehler "apt-Haken legt keine Marke an"; haken=;; esac
if [ -n "$haken" ]; then
    rm -f "$T/nochmal"; env -u BOSKOOP_WACHE_LAEUFT sh -c "$haken"
    [ -e "$T/nochmal" ] && ok "apt-Haken: fremde Aktualisierung merkt 'nochmal pruefen'" || fehler "apt-Haken: keine Marke"
    rm -f "$T/nochmal"; BOSKOOP_WACHE_LAEUFT=1 sh -c "$haken"
    [ ! -e "$T/nochmal" ] && ok "apt-Haken: eigene apt-Aufrufe der Wache loesen keinen zweiten Lauf aus" || fehler "apt-Haken: Endlosschleife"
fi
grep -q 'exec "\$0" "\$@"' "$H/boskoop-wache" && grep -q 'export BOSKOOP_WACHE_LAEUFT=1' "$H/boskoop-wache" \
    && ok "Wache laeuft bei Marke am Ende noch einmal" || fehler "Wache prueft die Marke nicht"

# 4. Neuere boskoop-Fassung als erwartet: in Ruhe lassen (sonst Endlosschleife mit dem Softwareupdate)
export VERSION KENNUNG FASSUNGEN QUELLE BINAER
QUELLE=1 BINAER=testpaket FASSUNGEN="1.0-1+test9 1.0-1+test20 1.0-1+test21"
fall() {   # fall NAME INSTALLIERT KENNUNG ERWARTET ("" = nichts installieren)
    VERSION=$2 KENNUNG=$3; lauf "$1"
    ist=$(sed -n 's/^apt-get .* testpaket=//p' "$T/aufrufe" 2>/dev/null)
    [ "$ist" = "$4" ] && ok "$2, erwartet $3: ${4:-bleibt}" || fehler "$2, erwartet $3: installiert '$ist' statt '$4'"
}
fall neuer  1.0-1+test21 test20 ""
fall gleich 1.0-1+test20 test20 ""
fall ohnenr 1.0-1+test1  test   ""
fall alt    1.0-1+test9  test20 1.0-1+test21
fall mint   1.0-1        test20 1.0-1+test21

# 5. Kennung in der Wache = Kennung im Bauskript (beim Erhoehen wird leicht eine der beiden Stellen vergessen)
C=$(cd "$H/../.." && pwd); n=0
for z in $(sed -e ':a' -e '/\\$/N; s/\\\n//; ta' "$H/boskoop-wache" | grep -E '^bewachen [a-z0-9_]+ "' \
           | sed -E 's/^bewachen [a-z0-9_]+ "[^"]*" +//' | awk '{print $2 ":" $3}'); do
    w=${z%%:*} skript=${z#*:} n=$((n+1))
    b=$(sed -n 's/^NEU=\$V+//p' "$C/programme/$skript")
    case "$w" in *[0-9]) soll=$b;; *) soll=${b%%[0-9]*};; esac
    [ -n "$b" ] && [ "$w" = "$soll" ] && ok "$skript: $w" || fehler "$skript baut '$b', die Wache erwartet '$w'"
done
[ $n -gt 0 ] || fehler "keine bewachen-Zeilen gefunden"

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
