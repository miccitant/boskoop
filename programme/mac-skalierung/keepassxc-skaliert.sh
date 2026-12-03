#!/bin/sh
# KeePassXC (Qt) folgt der Xfce-Skalierung nicht von selbst: Faktor aus Xfce uebernehmen.
f=$(xfconf-query -c xsettings -p /Gdk/WindowScalingFactor 2>/dev/null)
case "$f" in ''|*[!0-9]*) f=1;; esac
QT_SCALE_FACTOR=$f exec keepassxc "$@"
