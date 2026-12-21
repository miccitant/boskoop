#!/bin/sh
# Prueft die Listen-Ansicht eines Stapels (stapel.patch, show_stack_list) bei blockierter Maus: Haelt ein anderes
# Programm die Maus fest (offenes Menue, Bildschirmsperre ...), kann GTK das Menue nicht zeigen und gibt still
# auf. Vorher blieb der Stapel dann fuer das Dock "offen" und das Dock blendete sich nie mehr aus.
# Nimmt show_stack_list unveraendert aus stapel.patch und setzt es zwischen kleine Attrappen des Docks.
# Ohne root, eigenes Xvfb im eigenen Netz-Namensraum (beruehrt die Sitzung nicht):
#   sh programme/plank-stapel/pruefen-stapel.sh
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$STAPEL_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v valac >/dev/null \
        && command -v xprop >/dev/null || { echo "Braucht Xvfb, unshare, xprop und valac."; exit 2; }
    exec env STAPEL_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
awk '/^\+\t\tvoid show_stack_list \(/ {an=1}
     an {print substr($0, 2)}
     an && /^\+\t\t}$/ {exit}' "$H/stapel.patch" > "$T/liste.vala"
grep -q show_stack_list "$T/liste.vala" || { echo "FEHLER  show_stack_list im Patch nicht gefunden"; exit 1; }
{ cat <<'EOF'
class PositionManager { public void get_menu_position (Object o, Gtk.Requisition r, out int x, out int y) { x = 10; y = 10; } }
class DockController { public Gtk.Window window; public PositionManager position_manager = new PositionManager (); }
class StackEntry { }
class Stack {
	public static int open_count = 0;
	public static void opened (DockController c) { open_count++; }
	public static void closed (DockController c) { if (open_count > 0) open_count--; }
}
class Probe : Object {
	public File OwnedFile = File.new_for_path ("/tmp");
	Gtk.Menu build_list_menu (Gee.ArrayList<StackEntry> entries, File dir) {
		var m = new Gtk.Menu ();
		m.append (new Gtk.MenuItem.with_label ("Datei"));
		return m;
	}
EOF
  cat "$T/liste.vala"
  cat <<'EOF'
	public void zeigen (DockController c) { show_stack_list (c, new Gee.ArrayList<StackEntry> (), Gdk.CURRENT_TIME); }
}
int main (string[] args) {
	Gtk.init (ref args);
	var c = new DockController ();
	c.window = new Gtk.Window ();
	c.window.show_all ();
	for (int i = 0; i < 20; i++) { while (Gtk.events_pending ()) Gtk.main_iteration (); Thread.usleep (10000); }
	new Probe ().zeigen (c);
	for (int i = 0; i < 50; i++) { while (Gtk.events_pending ()) Gtk.main_iteration (); Thread.usleep (10000); }
	if (Stack.open_count != 0) {
		print ("  FEHLER  Liste konnte sich nicht zeigen, Stapel gilt aber als offen: Dock blendet nie mehr aus\n");
		return 1;
	}
	print ("  ok      Liste konnte sich nicht zeigen, Stapel gilt nicht als offen\n");
	return 0;
}
EOF
} > "$T/test.vala"
valac -q --pkg gtk+-3.0 --pkg gee-0.8 -X -w "$T/test.vala" -o "$T/test" >"$T/valac.log" 2>&1 \
    || { cat "$T/valac.log"; echo "FEHLER  Test laesst sich nicht bauen"; exit 1; }
# haelt Maus und Tastatur fest wie ein anderes offenes Menue
cat > "$T/greifer.c" <<'EOF'
#include <X11/Xlib.h>
#include <stdio.h>
#include <unistd.h>
int main (void) { Display *d = XOpenDisplay (NULL); if (!d) return 1;
  Window r = DefaultRootWindow (d);
  if (XGrabPointer (d, r, False, ButtonPressMask, GrabModeAsync, GrabModeAsync, None, None, CurrentTime) != GrabSuccess
      || XGrabKeyboard (d, r, False, GrabModeAsync, GrabModeAsync, CurrentTime) != GrabSuccess) return 1;
  XSync (d, False); printf ("bereit\n"); fflush (stdout); for (;;) pause (); }
EOF
cc -o "$T/greifer" "$T/greifer.c" -lX11 || exit 1
Xvfb :80 -screen 0 800x600x24 -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:80 HOME="$T" XDG_RUNTIME_DIR="$T" NO_AT_BRIDGE=1
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/greifer" > "$T/g.out" & PIDS="$PIDS $!"
i=0; until grep -q bereit "$T/g.out" 2>/dev/null; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Greifer startet nicht"; exit 2; }; sleep 0.1; done
"$T/test" 2>/dev/null; rc=$?
[ $rc = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $rc
