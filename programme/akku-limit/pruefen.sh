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
    "$H/akku-limit-apply" > "$T/apply"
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

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
