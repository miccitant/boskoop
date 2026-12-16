#!/bin/sh
# Messlauf fuer "Alte Sorten" am Geraet (nur zum Entwickeln): je Lauf 20 s, Ausgabe in messung.log
cd "$(dirname "$0")"
export DISPLAY=${DISPLAY:-:0}
lauf() {
    echo "== $*" >> messung.log
    python3 -u ./boskoop-alte-sorten --zeigen "$@" >> messung.log 2>&1 &
    P=$!
    sleep 8; top -b -d 5 -n 3 | grep -E 'python|Xorg|xfwm' >> messung.log
    kill $P 2>/dev/null; wait $P 2>/dev/null
}
: > messung.log
lauf --fenster --vollbild --bilder 60
lauf --fenster --vollbild --bilder 30
# wie xfce4-screensaver: in ein fremdes Fenster
python3 -c "import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk,GLib;w=Gtk.Window();w.fullscreen();w.show_all();print(w.get_window().get_xid(),flush=True);GLib.timeout_add(26000,Gtk.main_quit);Gtk.main()" > fenster.id &
sleep 2
XSCREENSAVER_WINDOW=$(cat fenster.id) lauf --bilder 60
wait
lauf --fenster --vollbild --standbild
echo fertig >> messung.log
