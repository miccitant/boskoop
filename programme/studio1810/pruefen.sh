#!/bin/sh
# Prueft boskoop-studio1810 einrichten/entfernen, wenn der alte Treiber nicht entladen werden kann.
# Laeuft nur mit einer Kopie des Skripts (Pfade umgebogen) und Attrappen fuer modprobe, dkms, modinfo,
# loginctl, runuser, id, uname, sleep; in eigenem Netz-Namensraum. Aendert nichts am echten System.
set -u
HIER=$(cd "$(dirname "$0")" && pwd)
[ -z "${STUDIO_IM_NS:-}" ] && exec env STUDIO_IM_NS=1 unshare -rn sh "$0" "$@"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/lib/modules/7.0.14-boskoop/build" "$W/bin" "$W/sys/module/snd_usb_audio" "$W/sys/bus/usb/devices" "$W/teile"
sed -e "s|/proc/modules|$W/modules|g" -e "s|/sys/module|$W/sys/module|g" -e "s|/sys/bus|$W/sys/bus|g" \
    -e "s|/var/log/|$W/|" \
    -e "s|/lib/modules|$W/lib/modules|g" -e "s|/usr/src|$W/usr/src|g" "$HIER/boskoop-studio1810" > "$W/studio"
grep -Eq '[ "(](/proc|/sys|/var|/lib/modules|/usr/src)/' "$W/studio" && { echo "FEHLER: Pfad nicht umgebogen"; exit 1; }
touch "$W/lib/modules/7.0.14-boskoop/build/Makefile"
printf '#!/bin/sh\necho "apt-get darf im Test nicht laufen" >&2; exit 1\n' > "$W/bin/apt-get"
for c in loginctl runuser sleep; do printf '#!/bin/sh\nexit 0\n' > "$W/bin/$c"; done
printf '#!/bin/sh\necho 0\n' > "$W/bin/id"
printf '#!/bin/sh\necho 7.0.14-boskoop\n' > "$W/bin/uname"
printf '#!/bin/sh\necho "boskoop-studio1810/7.0.14.1, 7.0.14-boskoop, x86_64: installed"\n' > "$W/bin/dkms"
cat > "$W/bin/modinfo" <<M
#!/bin/sh
case "\$1" in -n) echo /lib/modules/7.0.14-boskoop/updates/dkms/snd-usb-audio.ko;; -F) echo NEU;; esac
M
# modprobe -r: belegt (Fehler), wenn $W/belegt da ist; sonst ist danach der neue Treiber geladen
cat > "$W/bin/modprobe" <<M
#!/bin/sh
if [ "\$1" = -r ]; then [ -e "$W/belegt" ] && exit 1; echo ENTLADEN > "$W/sys/module/snd_usb_audio/srcversion"; exit 0; fi
grep -q ENTLADEN "$W/sys/module/snd_usb_audio/srcversion" && echo NEU > "$W/sys/module/snd_usb_audio/srcversion"
exit 0
M
chmod +x "$W/bin/"* "$W/studio"
echo "snd_usb_audio 0 0 - Live 0" > "$W/modules"
fehler=0
lauf() { env PATH="$W/bin:/usr/bin:/bin" LANG=de_DE.UTF-8 LANGUAGE= LC_ALL= LC_MESSAGES= STUDIO_TEILE="$W/teile" sh "$W/studio" "$@" 2>&1; }
pruef() { case "$2" in *"$3"*) echo "ok: $1";; *) echo "FEHLER: $1: erwartet '$3', bekam: $2"; fehler=1;; esac; }

# 1. alter Treiber belegt -> nicht "Fertig" melden
echo ALT > "$W/sys/module/snd_usb_audio/srcversion"; touch "$W/belegt"
pruef "einrichten, Modul belegt" "$(lauf einrichten)" "wirkt nach dem naechsten Neustart"
# 2. Modul frei -> neuer Treiber laeuft, "Fertig"
rm -f "$W/belegt"
pruef "einrichten, Modul frei" "$(lauf einrichten)" "Fertig"
# 3. entfernen, Modul belegt -> neuer Treiber laeuft weiter, nicht "Wieder der normale Treiber"
touch "$W/belegt"
pruef "entfernen, Modul belegt" "$(lauf entfernen)" "wirkt nach dem naechsten Neustart"
[ $fehler = 0 ] && echo "Alles in Ordnung."
exit $fehler
