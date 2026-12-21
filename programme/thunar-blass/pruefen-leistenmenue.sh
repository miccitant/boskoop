#!/bin/sh
# Prueft, dass ein Eintrag in den Leisten-Menues der Spuernase (Sortieren, Teilen, Tags, Pfad) wirkt.
# Nimmt boskoop_leiste_menue_zeigen() unveraendert aus finder-ausbau.patch, zeigt damit ein Menue unter einem
# Knopf und waehlt einen Eintrag so, wie GTK es beim Klick tut (gtk_menu_shell_activate_item).
# Ohne root, eigenes Xvfb im eigenen Netz-Namensraum (beruehrt die Sitzung nicht):
#   sh programme/thunar-blass/pruefen-leistenmenue.sh
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$LEISTE_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v xprop >/dev/null \
        || { echo "Braucht Xvfb, unshare und xprop."; exit 2; }
    exec env LEISTE_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
# der Teil des Patches vom Kommentar "show a menu below a toolbar item" bis zum Ende von boskoop_leiste_menue_zeigen
awk '/^\+\/\* show a menu below a toolbar item/ {an=1}
     an {print substr($0, 2)}
     an && /^\+boskoop_leiste_menue_zeigen \(/ {fkt=1}
     fkt && /^\+}/ {exit}' "$H/finder-ausbau.patch" > "$T/zeigen.c"
grep -q boskoop_leiste_menue_zeigen "$T/zeigen.c" || { echo "FEHLER  Funktion im Patch nicht gefunden"; exit 1; }
cat > "$T/test.c" <<'EOF'
#include <gtk/gtk.h>
#include "zeigen.c"
static int gewirkt = 0;
static void gewaehlt (GtkMenuItem *m, gpointer d) { (void) m; (void) d; gewirkt = 1; }
int main (int argc, char **argv)
{
  gtk_init (&argc, &argv);
  GtkWidget *win = gtk_window_new (GTK_WINDOW_TOPLEVEL), *knopf = gtk_button_new_with_label ("Sortieren");
  gtk_container_add (GTK_CONTAINER (win), knopf);
  gtk_widget_show_all (win);
  while (gtk_events_pending ()) gtk_main_iteration ();
  GtkWidget *menu = gtk_menu_new (), *eintrag = gtk_menu_item_new_with_label ("Name");
  g_signal_connect (eintrag, "activate", G_CALLBACK (gewaehlt), NULL);
  gtk_menu_shell_append (GTK_MENU_SHELL (menu), eintrag);
  boskoop_leiste_menue_zeigen (menu, knopf);
  for (int i = 0; i < 20; i++) { while (gtk_events_pending ()) gtk_main_iteration (); g_usleep (10000); }
  gtk_menu_shell_activate_item (GTK_MENU_SHELL (menu), eintrag, TRUE);   /* = Klick auf den Eintrag */
  for (int i = 0; i < 20; i++) { while (gtk_events_pending ()) gtk_main_iteration (); g_usleep (10000); }
  if (!gewirkt) { printf ("  FEHLER  Klick auf einen Eintrag im Leisten-Menue wirkt nicht\n"); return 1; }
  printf ("  ok      Klick auf einen Eintrag im Leisten-Menue wirkt\n");
  if (gtk_widget_get_visible (gtk_widget_get_toplevel (menu))) { printf ("  FEHLER  Menue bleibt offen\n"); return 1; }
  printf ("  ok      Menue geht danach zu\n");
  return 0;
}
EOF
# shellcheck disable=SC2046
cc -o "$T/test" -I"$T" "$T/test.c" $(pkg-config --cflags --libs gtk+-3.0) || exit 1
Xvfb :79 -screen 0 800x600x24 -nolisten tcp >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:79 HOME="$T" XDG_RUNTIME_DIR="$T" NO_AT_BRIDGE=1
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/test" 2>/dev/null; rc=$?
[ $rc = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $rc
