#!/bin/sh
# KeePassXC (Qt) folgt der Xfce-Skalierung nicht von selbst: Faktor aus Xfce uebernehmen.
# Liegt als /usr/local/bin/keepassxc VOR /usr/bin/keepassxc im Suchpfad, damit jeder Start
# (Dock, Menue, Autostart und das Wiederherstellen der Sitzung) skaliert ist.
f=$(xfconf-query -c xsettings -p /Gdk/WindowScalingFactor 2>/dev/null)
case "$f" in ''|*[!0-9]*) f=1;; esac
QT_SCALE_FACTOR=$f exec /usr/bin/keepassxc "$@"
