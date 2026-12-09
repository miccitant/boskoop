#!/bin/sh
# Laufende GTK-Programme lesen ~/.config/gtk-3.0/gtk.css nur beim Start.
# Neu gestartet werden nur die betroffenen Teile, NICHT die ganze Leiste
# (sonst verschwindet das globale Menue der offenen Programme).
DIR=$(cd "$(dirname "$0")" && pwd)
# WLAN-Symbol: nm-applet mit der Umgebung der Sitzung neu starten
if pgrep -u "$(id -u)" -x nm-applet >/dev/null; then
  pkill -u "$(id -u)" -x nm-applet; sleep 1
  "$DIR/mit-sitzungsumgebung.sh" nm-applet
fi
# Akku-Symbol: nur das Plugin beenden; xfce4-panel startet es selbst neu
for pid in $(pgrep -u "$(id -u)" -f libxfce4powermanager.so); do
  if tr '\0' ' ' < /proc/$pid/cmdline | grep -q libxfce4powermanager.so; then kill -USR1 "$pid"; fi
done
sleep 3
