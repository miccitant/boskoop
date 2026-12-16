#!/bin/sh
# Beim Anstecken eines iPhones meldet thunar-volman für jede USB-Neuanmeldung "Kamera erkannt"
# (entsperren, vertrauen: 4-5 Mal). Das Fenster "Fotos vom iPhone importieren" reicht, also
# thunar-volman bei den Mitteilungen stumm schalten (xfce4-notifyd, Liste muted_applications).
#   mitteilung-stumm.sh [--weg]
K=xfce4-notifyd; P=/applications/muted_applications; A=thunar-volman
alt=$(xfconf-query -c $K -p $P 2>/dev/null | tail -n +3)
neu=$(printf '%s\n' "$alt" | grep -v -x "$A" | grep -v '^$')
[ "$1" = --weg ] || neu=$(printf '%s\n%s\n' "$neu" "$A" | grep -v '^$')
set --
IFS='
'
for w in $neu; do set -- "$@" -t string -s "$w"; done
unset IFS
if [ $# -eq 0 ]; then
    xfconf-query -c $K -p $P -r 2>/dev/null
else
    xfconf-query -c $K -p $P -n -a "$@"
fi
exit 0
