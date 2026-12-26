#!/bin/sh
# Prueft akku-limit-apply ohne root und ohne SMC: Kopie mit umgebogenen Pfaden, smc-akku und systemctl als Attrappen.
#   sh programme/akku-limit/pruefen.sh
H=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }
mkdir -p "$T/bin"
printf '#!/bin/sh\nexit 3\n' > "$T/bin/systemctl"            # "is-active": nichts laeuft
chmod +x "$T/bin/systemctl"
sed -e "s|^CONF=.*|CONF=$T/akku-limit.conf|" -e "s|^STATUS=.*|STATUS=$T/run|" -e "s|/usr/local/bin/smc-akku|$T/smc-akku|" \
    -e "s|/usr/local/sbin/akku-limit-sbs|$T/akku-limit-sbs|" "$H/akku-limit-apply" > "$T/apply"
smc() { printf '#!/bin/sh\necho "$*" >> %s/smc.log\nexit %s\n' "$T" "$1" > "$T/smc-akku"; chmod +x "$T/smc-akku"; }

echo 80 > "$T/akku-limit.conf"
smc 2                                                          # Mac ohne Ladelimit im SMC
PATH="$T/bin:$PATH" sh "$T/apply" 70; rc=$?
[ $rc = 2 ] && [ "$(cat "$T/akku-limit.conf")" = 80 ] && ok "SMC kann es nicht: Fehler gemeldet, alter Wert bleibt gespeichert" \
    || fehler "SMC kann es nicht: Code $rc, gespeichert $(cat "$T/akku-limit.conf")"
[ "$(cat "$T/run/status")" = nein ] && [ "$(cat "$T/run/grund")" = kein-ladelimit ] && ok "SMC kann es nicht: vermerkt" \
    || fehler "SMC kann es nicht: Status $(cat "$T/run/status" 2>&1) Grund $(cat "$T/run/grund" 2>&1)"
PATH="$T/bin:$PATH" sh "$T/apply"; rc=$?
[ $rc = 0 ] && ok "beim Start auf einem Mac ohne Ladelimit: kein Fehler" || fehler "beim Start ohne Ladelimit: Code $rc"
smc 3                                                          # Schreiben schiefgegangen: echter Fehler
PATH="$T/bin:$PATH" sh "$T/apply"; rc=$?
[ $rc = 3 ] && [ ! -e "$T/run/grund" ] && ok "Schreibfehler beim Start bleibt ein Fehler" \
    || fehler "Schreibfehler: Code $rc"
smc 0
PATH="$T/bin:$PATH" sh "$T/apply" 70; rc=$?
[ $rc = 0 ] && [ "$(cat "$T/akku-limit.conf")" = 70 ] && [ "$(cat "$T/run/status")" = ok ] && ok "geklappt: neuer Wert gespeichert" \
    || fehler "geklappt: Code $rc, gespeichert $(cat "$T/akku-limit.conf")"
PATH="$T/bin:$PATH" sh "$T/apply"; rc=$?
[ $rc = 0 ] && [ "$(tail -1 "$T/smc.log")" = "set 70" ] && ok "ohne Zahl: gespeicherten Wert setzen" \
    || fehler "ohne Zahl: $(tail -1 "$T/smc.log")"
PATH="$T/bin:$PATH" sh "$T/apply" 30 2>/dev/null && fehler "30 % angenommen" || ok "30 % abgelehnt"
for unsinn in 99999999999999999999999999 1000 080 "80 90" 8x ""; do
    [ -n "$unsinn" ] || continue
    PATH="$T/bin:$PATH" sh "$T/apply" "$unsinn" 2>/dev/null && fehler "\"$unsinn\" angenommen"
done
[ "$(cat "$T/akku-limit.conf")" = 70 ] && [ "$(tail -1 "$T/smc.log")" = "set 70" ] \
    && ok "unsinnige Werte (sehr lange Zahl, 1000, 080 ...) abgelehnt, gespeichert bleibt 70" \
    || fehler "unsinnige Werte: gespeichert $(cat "$T/akku-limit.conf"), zuletzt $(tail -1 "$T/smc.log")"
for unsinn in 99999999999999999999999999 30 abc; do
    echo "$unsinn" > "$T/akku-limit.conf"; PATH="$T/bin:$PATH" sh "$T/apply"
    [ "$(tail -1 "$T/smc.log")" = "set 80" ] || fehler "gespeichert \"$unsinn\": gesetzt wurde $(tail -1 "$T/smc.log")"
done
ok "steht Unsinn in der Einstellungsdatei, gilt beim Start 80 %"
echo 70 > "$T/akku-limit.conf"


# boskoop-akku-sbs: nur auf Macs mit Smart-Battery-Treiber (sbshc)
S="$H/boskoop-akku-sbs"; W="$T/w"; mkdir -p "$W/etc/UPower"
printf '[UPower]\nEnableWattsUpPro=false\nNoPollBatteries=false\nIgnoreLid=false\n' > "$W/etc/UPower/UPower.conf"
cp "$W/etc/UPower/UPower.conf" "$T/upower.orig"
AKKU_SBS_WURZEL="$W" sh "$S"
cmp -s "$W/etc/UPower/UPower.conf" "$T/upower.orig" && [ "$(AKKU_SBS_WURZEL="$W" sh "$S" status)" = nicht-noetig ] \
    && ok "sbs: Mac ohne Smart Battery bleibt unveraendert" || fehler "sbs: Mac ohne Smart Battery wurde veraendert"
mkdir -p "$W/sys/module/sbshc"
[ "$(AKKU_SBS_WURZEL="$W" sh "$S" status)" = aus ] && ok "sbs: Status vorher aus" || fehler "sbs: Status vorher"
AKKU_SBS_WURZEL="$W" sh "$S"; AKKU_SBS_WURZEL="$W" sh "$S"
[ "$(grep -c '^NoPollBatteries=' "$W/etc/UPower/UPower.conf")" = 1 ] && grep -q '^NoPollBatteries=true' "$W/etc/UPower/UPower.conf" \
    && grep -q '^IgnoreLid=false' "$W/etc/UPower/UPower.conf" && [ "$(AKKU_SBS_WURZEL="$W" sh "$S" status)" = gilt ] \
    && ok "sbs: NoPollBatteries=true, einmal, Rest bleibt" || fehler "sbs: $(cat "$W/etc/UPower/UPower.conf")"
printf '[UPower]\nIgnoreLid=false\n' > "$W/etc/UPower/UPower.conf"
AKKU_SBS_WURZEL="$W" sh "$S"
grep -q '^NoPollBatteries=true' "$W/etc/UPower/UPower.conf" && ok "sbs: fehlende Zeile wird angehaengt" || fehler "sbs: Zeile fehlt"

# akku-limit-sbs: Ladelimit ueber den Akku-Bus (MacBooks 2006-2008)
A="$H/akku-limit-sbs"; V="$T/v"
mkdir -p "$V/sys/class/power_supply/BAT0" "$V/sys/class/power_supply/ADP1" "$V/etc"
echo Battery > "$V/sys/class/power_supply/BAT0/type"; echo 1 > "$V/sys/class/power_supply/BAT0/present"
echo Mains > "$V/sys/class/power_supply/ADP1/type"; echo 1 > "$V/sys/class/power_supply/ADP1/online"
AKKU_SBS_WURZEL="$V" sh "$A" kann && fehler "sbs-limit: ohne Treiber 1.2 'kann'" || ok "sbs-limit: ohne Treiber 1.2 nicht moeglich"
mkdir -p "$V/sys/module/sbshc/parameters"; echo N > "$V/sys/module/sbshc/parameters/lader_sperre"
S1() { echo "$1" > "$V/sys/class/power_supply/BAT0/capacity"; AKKU_SBS_WURZEL="$V" sh "$A" einmal; cat "$V/sys/module/sbshc/parameters/lader_sperre"; }
echo 80 > "$V/etc/akku-limit.conf"
[ "$(S1 70)" = N ] && [ "$(S1 79)" = N ] && [ "$(S1 80)" = Y ] && [ "$(S1 78)" = Y ] && [ "$(S1 76)" = Y ] && [ "$(S1 75)" = N ] \
    && [ "$(S1 78)" = N ] && [ "$(S1 81)" = Y ] && ok "sbs-limit: Sperre ab 80 %, frei ab 75 %, dazwischen bleibt es" \
    || fehler "sbs-limit: Spanne falsch"
echo N > "$V/sys/module/sbshc/parameters/lader_sperre"        # Netzteil neu eingesteckt: SMC vergisst die Sperre
[ "$(S1 81)" = Y ] && ok "sbs-limit: vergessene Sperre wird neu gesetzt" || fehler "sbs-limit: Sperre nicht neu gesetzt"
echo 0 > "$V/sys/class/power_supply/ADP1/online"; echo N > "$V/sys/module/sbshc/parameters/lader_sperre"
[ "$(S1 85)" = N ] && ok "sbs-limit: ohne Netzteil nichts geschrieben" || fehler "sbs-limit: ohne Netzteil geschrieben"
echo 1 > "$V/sys/class/power_supply/ADP1/online"
[ "$(S1 85)" = Y ] && echo 100 > "$V/etc/akku-limit.conf" && [ "$(S1 85)" = N ] && ok "sbs-limit: Limit 100 % gibt frei" \
    || fehler "sbs-limit: 100 % gibt nicht frei"
rm -f "$V/etc/akku-limit.conf"
[ "$(S1 95)" = N ] && ok "sbs-limit: ohne Einstellung laedt er normal" || fehler "sbs-limit: ohne Einstellung gesperrt"
echo Y > "$V/sys/module/sbshc/parameters/lader_sperre"; echo 99999999999999999999999999 > "$V/etc/akku-limit.conf"
[ "$(S1 95 2>&1)" = N ] && ok "sbs-limit: sehr lange Zahl in der Einstellung gilt als kein Limit" || fehler "sbs-limit: sehr lange Zahl"
rm -f "$V/etc/akku-limit.conf"
printf '#!/bin/sh\n[ "$1" = kann ]\n' > "$T/akku-limit-sbs"; chmod +x "$T/akku-limit-sbs"
rm -rf "$T/run"; echo kein > "$T/smc.log"
PATH="$T/bin:$PATH" sh "$T/apply" 85; rc=$?
[ $rc = 0 ] && [ "$(cat "$T/akku-limit.conf")" = 85 ] && [ "$(cat "$T/run/status")" = ok ] && [ ! -e "$T/run/grund" ] \
    && [ "$(cat "$T/smc.log")" = kein ] && ok "apply: Smart-Battery-Mac speichert, SMC unberuehrt" || fehler "apply sbs: Code $rc"
rm -f "$T/akku-limit.conf"; PATH="$T/bin:$PATH" sh "$T/apply"
[ "$(cat "$T/akku-limit.conf")" = 80 ] && ok "apply: Smart-Battery-Mac beim Start ohne Einstellung 80 %" || fehler "apply sbs: Standard fehlt"
PATH="$T/bin:$PATH" sh "$T/apply" 99999999999999999999999999 2>/dev/null; rc=$?
[ $rc != 0 ] && [ "$(cat "$T/akku-limit.conf")" = 80 ] && ok "apply: Smart-Battery-Mac nimmt keine sehr lange Zahl an" \
    || fehler "apply sbs: sehr lange Zahl, Code $rc, gespeichert $(cat "$T/akku-limit.conf")"

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
