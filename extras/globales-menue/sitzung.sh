#!/bin/sh
# Teil fuer die laufende Sitzung (ohne sudo). Aufruf: sh sitzung.sh an|aus
PID=15
ids() { xfconf-query -c xfce4-panel -p /panels/panel-1/plugin-ids | grep -E '^[0-9]+$'; }
args=""
if [ "$1" = an ]; then
  xfconf-query -c xsettings -p /Gtk/ShellShowsMenubar -n -t bool -s true
  xfconf-query -c xsettings -p /Gtk/ShellShowsAppmenu -n -t bool -s true
  xfconf-query -c xsettings -p /Gtk/Modules -n -t string -s appmenu-gtk-module
  xfconf-query -c xfce4-panel -p /plugins/plugin-$PID -n -t string -s appmenu
  xfconf-query -c xfce4-panel -p /plugins/plugin-$PID/compact-mode -n -t bool -s false
  xfconf-query -c xfce4-panel -p /plugins/plugin-$PID/bold-application-name -n -t bool -s true
  for i in $(ids); do
    [ "$i" = $PID ] && continue
    args="$args -t int -s $i"; [ "$i" = 5 ] && args="$args -t int -s $PID"
  done
  echo "$args" | grep -q " $PID" || args="$args -t int -s $PID"
  # GTK-Programme, die jetzt gestartet werden, laden das Modul
  dbus-update-activation-environment --systemd GTK_MODULES="gail:atk-bridge:appmenu-gtk-module" UBUNTU_MENUPROXY=1 2>/dev/null || true
else
  xfconf-query -c xsettings -p /Gtk/ShellShowsMenubar -r 2>/dev/null
  xfconf-query -c xsettings -p /Gtk/ShellShowsAppmenu -r 2>/dev/null
  xfconf-query -c xsettings -p /Gtk/Modules -r 2>/dev/null
  for i in $(ids); do [ "$i" = $PID ] || args="$args -t int -s $i"; done
fi
xfconf-query -c xfce4-panel -p /panels/panel-1/plugin-ids -a $args
[ "$1" = aus ] && xfconf-query -c xfce4-panel -p /plugins/plugin-$PID -R -r 2>/dev/null
xfce4-panel -r
echo "Leiste: $(ids | tr '\n' ' ')"
