#!/bin/sh
# Prueft boskoop-studio1810 einrichten/entfernen, wenn der alte Treiber nicht entladen werden kann.
# Laeuft nur mit einer Kopie des Skripts (Pfade umgebogen) und Attrappen fuer modprobe, dkms, modinfo,
# loginctl, runuser, id, uname, sleep; in eigenem Netz-Namensraum. Aendert nichts am echten System.
set -u
HIER=$(cd "$(dirname "$0")" && pwd)
[ -z "${STUDIO_IM_NS:-}" ] && exec env STUDIO_IM_NS=1 unshare -rn sh "$0" "$@"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/lib/modules/7.0.0-boskoop/build" "$W/bin" "$W/sys/module/snd_usb_audio" "$W/sys/bus/usb/devices" "$W/teile"
sed -e "s|/proc/modules|$W/modules|g" -e "s|/sys/module|$W/sys/module|g" -e "s|/sys/bus|$W/sys/bus|g" \
    -e "s|/var/log/|$W/|" \
    -e "s|/lib/modules|$W/lib/modules|g" -e "s|/usr/src|$W/usr/src|g" "$HIER/boskoop-studio1810" > "$W/studio"
grep -Eq '[ "(](/proc|/sys|/var|/lib/modules|/usr/src)/' "$W/studio" && { echo "FEHLER: Pfad nicht umgebogen"; exit 1; }
touch "$W/lib/modules/7.0.0-boskoop/build/Makefile"
printf '#!/bin/sh\necho "apt-get darf im Test nicht laufen" >&2; exit 1\n' > "$W/bin/apt-get"
for c in loginctl runuser sleep; do printf '#!/bin/sh\nexit 0\n' > "$W/bin/$c"; done
printf '#!/bin/sh\necho 0\n' > "$W/bin/id"
printf '#!/bin/sh\necho 7.0.0-boskoop\n' > "$W/bin/uname"
V=$(sed -n 's/^V=//p' "$HIER/boskoop-studio1810")
printf '#!/bin/sh\n[ -e "%s/kein-dkms" ] && exit 0\necho "boskoop-studio1810/%s, 7.0.0-boskoop, x86_64: installed"\n' "$W" "$V" > "$W/bin/dkms"
cat > "$W/bin/modinfo" <<M
#!/bin/sh
case "\$1" in -n) echo /lib/modules/7.0.0-boskoop/updates/dkms/snd-usb-audio.ko;; -F) echo NEU;; esac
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
# 4. von selbst (Update), Geraet nicht da, Treiber nie eingerichtet -> nichts tun
rm -f "$W/belegt"; touch "$W/kein-dkms"; echo ALT > "$W/sys/module/snd_usb_audio/srcversion"
aus=$(lauf einrichten --wenn-da); rc=$?
pruef "von selbst, nie eingerichtet: nichts" "rc=$rc aus=[$aus] $(cat "$W/sys/module/snd_usb_audio/srcversion")" "rc=0 aus=[] ALT"
# 5. von selbst (Update), Geraet nicht da, Treiber war eingerichtet -> frisch halten, aber den Ton nicht neu starten
rm -f "$W/kein-dkms"
pruef "von selbst, schon eingerichtet: kein Neustart des Tons" "$(lauf einrichten --wenn-da) $(cat "$W/sys/module/snd_usb_audio/srcversion")" "naechsten Anstecken oder Neustart. ALT"
# 6. von selbst, Geraet angesteckt -> wie bisher: Treiber tauschen
mkdir -p "$W/sys/bus/usb/devices/1-1"; echo 194f > "$W/sys/bus/usb/devices/1-1/idVendor"; echo 0106 > "$W/sys/bus/usb/devices/1-1/idProduct"
pruef "von selbst, Geraet angesteckt: Treiber getauscht" "$(lauf einrichten --wenn-da) $(cat "$W/sys/module/snd_usb_audio/srcversion")" "Fertig: Das Studio 1810 hat seinen Treiber. NEU"
[ $fehler = 0 ] && echo "Alles in Ordnung."
exit $fehler
