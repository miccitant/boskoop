#!/bin/sh
# KeePassXC (Qt) folgt der Xfce-Skalierung nicht von selbst: Faktor aus Xfce uebernehmen.
# Liegt als /usr/local/bin/keepassxc VOR /usr/bin/keepassxc im Suchpfad, damit jeder Start
# (Dock, Menue, Autostart) skaliert ist.
# SESSION_MANAGER weg: sonst merkt sich die Xfce-Sitzung "/usr/bin/keepassxc" und startet es
# nach einem Neustart an diesem Skript vorbei, also ohne Skalierung (klein).
unset SESSION_MANAGER
f=$(xfconf-query -c xsettings -p /Gdk/WindowScalingFactor 2>/dev/null)
case "$f" in ''|*[!0-9]*) f=1;; esac
export QT_SCALE_FACTOR=$f
# Tresor-Passwort im Anmelde-Schluesselbund abgelegt (keepassxc-schluessel einrichten)?
# Dann oeffnet sich der Tresor beim Start gleich, wie der Schluesselbund am Mac.
s=$(command -v keepassxc-schluessel)
[ -n "$s" ] && exec "$s" starten "$@"
exec /usr/bin/keepassxc "$@"
