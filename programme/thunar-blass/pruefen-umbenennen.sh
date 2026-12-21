#!/bin/sh
# Prueft das Umbenennen direkt im Fenster (umbenennen.patch): Taucht waehrend des Tippens oberhalb eine neue
# Datei auf (fertiger Download, neues Bildschirmfoto), muss trotzdem die Datei umbenannt werden, deren Name
# bearbeitet wurde. Vorher traf es die Datei, die jetzt an der alten Zeilennummer stand.
# Nimmt die beiden Funktionen unveraendert aus dem Patch, setzt sie zwischen kleine Attrappen von Thunar und
# spielt den Fall in einer echten GTK-Liste durch. Ohne root, eigenes Xvfb im eigenen Netz-Namensraum:
#   sh programme/thunar-blass/pruefen-umbenennen.sh
H=$(cd "$(dirname "$0")" && pwd)
if [ -z "$UMBENENNEN_IM_NAMENSRAUM" ]; then
    command -v Xvfb >/dev/null && command -v unshare >/dev/null && command -v xprop >/dev/null \
        || { echo "Braucht Xvfb, unshare und xprop."; exit 2; }
    exec env UMBENENNEN_IM_NAMENSRAUM=1 unshare -rn sh "$0" "$@"
fi
T=$(mktemp -d)
PIDS=
trap 'kill $PIDS 2>/dev/null; rm -rf "$T"' EXIT
fkt() { awk -v n="$1" '$0 == "+" n " (" || index($0, "+" n " (") == 1 {a=1; print "static void"}
                       a {print substr($0, 2)} a && /^\+}/ {exit}' "$H/umbenennen.patch"; }
{ fkt thunar_standard_view_boskoop_edited; fkt thunar_standard_view_boskoop_editing_started; } > "$T/teile.c"
grep -q boskoop_editing_started "$T/teile.c" || { echo "FEHLER  Funktionen im Patch nicht gefunden"; exit 1; }
cat > "$T/test.c" <<'EOF'
#include <gtk/gtk.h>
#include <string.h>
/* Attrappen fuer das, was die beiden Funktionen von Thunar brauchen */
typedef GObject ThunarFile;
typedef void ThunarJob;
typedef struct { GtkTreeModel *model; } ThunarStandardView;
static GtkWidget *liste;
static char umbenannt[64], neuer_name[64];
#define THUNAR_IS_STANDARD_VIEW(x) ((x) != NULL)
#define _thunar_return_if_fail(x) do { if (!(x)) return; } while (0)
#define GTK_BIN(x) ((GtkBin *) (x))
#define gtk_bin_get_child(x) liste
#define THUNAR_OPERATION_LOG_OPERATIONS 0
#define EXO_JOB(x) (x)
static void exo_job_launch (void *j) { (void) j; }
static ThunarFile *thunar_list_model_get_file (GtkTreeModel *m, GtkTreeIter *it)
{ gchar *n; GObject *f = g_object_new (G_TYPE_OBJECT, NULL);
  gtk_tree_model_get (m, it, 0, &n, -1); g_object_set_data_full (f, "name", n, g_free); return f; }
static const gchar *thunar_file_get_display_name (ThunarFile *f) { return g_object_get_data (f, "name"); }
static gboolean thunar_file_is_directory (ThunarFile *f) { (void) f; return FALSE; }
static ThunarJob *thunar_io_jobs_rename_file (ThunarFile *f, const gchar *neu, int x)
{ (void) x; g_strlcpy (umbenannt, thunar_file_get_display_name (f), sizeof umbenannt);
  g_strlcpy (neuer_name, neu, sizeof neuer_name); return NULL; }
static void thunar_standard_view_boskoop_rename_error (void) { }
static void thunar_standard_view_boskoop_rename_finished (void) { }
static void thunar_standard_view_boskoop_widen (void) { }
static void thunar_standard_view_boskoop_text_changed (void) { }
static gboolean thunar_standard_view_boskoop_select_name (gpointer e) { g_object_unref (e); return FALSE; }
#include "teile.c"
static void warten (void) { for (int i = 0; i < 30; i++) { while (gtk_events_pending ()) gtk_main_iteration (); g_usleep (10000); } }
int main (int argc, char **argv)
{
  gtk_init (&argc, &argv);
  GtkListStore *store = gtk_list_store_new (1, G_TYPE_STRING);
  const char *namen[] = { "b.txt", "c.txt", "d.txt" };
  for (int i = 0; i < 3; i++) gtk_list_store_insert_with_values (store, NULL, -1, 0, namen[i], -1);
  ThunarStandardView sv = { GTK_TREE_MODEL (store) };
  liste = gtk_tree_view_new_with_model (GTK_TREE_MODEL (store));
  GtkCellRenderer *r = gtk_cell_renderer_text_new ();
  g_object_set (r, "editable", TRUE, NULL);
  g_signal_connect (r, "edited", G_CALLBACK (thunar_standard_view_boskoop_edited), &sv);
  g_signal_connect (r, "editing-started", G_CALLBACK (thunar_standard_view_boskoop_editing_started), &sv);
  GtkTreeViewColumn *spalte = gtk_tree_view_column_new_with_attributes ("Name", r, "text", 0, NULL);
  gtk_tree_view_append_column (GTK_TREE_VIEW (liste), spalte);
  GtkWidget *w = gtk_window_new (GTK_WINDOW_TOPLEVEL);
  gtk_container_add (GTK_CONTAINER (w), liste);
  gtk_widget_show_all (w); warten ();
  GtkTreePath *p = gtk_tree_path_new_from_indices (1, -1);          /* "c.txt" umbenennen */
  gtk_tree_view_set_cursor (GTK_TREE_VIEW (liste), p, spalte, TRUE); warten ();
  GtkWidget *feld = gtk_window_get_focus (GTK_WINDOW (w));
  if (!GTK_IS_ENTRY (feld)) { printf ("  FEHLER  Umbenennen startet nicht\n"); return 1; }
  gtk_list_store_insert_with_values (store, NULL, 0, 0, "a.txt", -1);   /* neue Datei taucht oben auf */
  warten ();
  gtk_entry_set_text (GTK_ENTRY (feld), "neu.txt");
  gtk_widget_activate (feld); warten ();                                 /* Eingabetaste */
  if (strcmp (umbenannt, "c.txt") == 0 && strcmp (neuer_name, "neu.txt") == 0)
    { printf ("  ok      neue Datei oberhalb waehrend des Tippens: umbenannt wird die bearbeitete Datei\n"); return 0; }
  printf ("  FEHLER  neue Datei oberhalb waehrend des Tippens: umbenannt wurde \"%s\" statt \"c.txt\"\n", umbenannt);
  return 1;
}
EOF
# shellcheck disable=SC2046
cc -w -o "$T/test" -I"$T" "$T/test.c" $(pkg-config --cflags --libs gtk+-3.0) || exit 1
Xvfb :86 -screen 0 800x600x24 -nolisten tcp -noreset >/dev/null 2>&1 & PIDS="$PIDS $!"
export DISPLAY=:86 HOME="$T" XDG_RUNTIME_DIR="$T" NO_AT_BRIDGE=1
i=0; until xprop -root >/dev/null 2>&1; do i=$((i + 1)); [ $i -gt 50 ] && { echo "Xvfb startet nicht"; exit 2; }; sleep 0.1; done
"$T/test" 2>/dev/null; rc=$?
[ $rc = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $rc
