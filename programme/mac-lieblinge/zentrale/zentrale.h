/* Gemeinsames fuer Kontrollzentrum und Mitteilungszentrale: Aussehen (dunkel, rund, halb
 * durchsichtig wie am Mac), Fenster oben rechts unter der Menueleiste, Schliessen bei Klick daneben. */
#pragma once
#include "overlay.h"
#include <gtk/gtk.h>
#include <glib/gi18n.h>
#include <locale.h>

static const char *ZENTRALE_CSS =
  "window.zentrale { background: transparent; }\n"
  ".rahmen { background: rgba(38,38,42,1.0); border-radius: 16px; border: 1px solid rgba(255,255,255,0.10); }\n"
  ".kachel { background: rgba(255,255,255,0.07); border-radius: 12px; padding: 10px; }\n"
  ".rahmen label, .kachel label { color: #f2f2f2; }\n"
  ".klein, .rahmen label.klein { font-size: 85%; color: rgba(255,255,255,0.60); }\n"
  ".titel { font-weight: bold; }\n"
  ".gross { font-size: 160%; font-weight: bold; }\n"
  "button.rund { border-radius: 999px; min-width: 30px; min-height: 30px; padding: 0; border: none;"
  "  background: rgba(255,255,255,0.16); color: #fff; box-shadow: none; }\n"
  "button.rund.an { background: @theme_selected_bg_color; }\n"
  "button.flach { background: none; border: none; box-shadow: none; padding: 2px 4px; color: #f2f2f2; }\n"
  "button.flach:hover { background: rgba(255,255,255,0.10); border-radius: 6px; }\n"
  "button.kachelknopf { background: rgba(255,255,255,0.07); border: none; border-radius: 12px; padding: 8px; box-shadow: none; color: #f2f2f2; }\n"
  "button.zeile { background: none; border: none; box-shadow: none; padding: 2px 6px; border-radius: 8px; min-height: 0; }\n"
  "button.zeile:hover { background: rgba(255,255,255,0.08); }\n"
  "button.zeile:active { background: rgba(255,255,255,0.14); }\n"
  "button.zeile:disabled label { color: #f2f2f2; }\n"
  "button.kachelknopf:hover { background: rgba(255,255,255,0.12); }\n"
  "scale trough { min-height: 22px; border-radius: 11px; background: rgba(255,255,255,0.14); border: none; }\n"
  "scale highlight { min-height: 22px; border-radius: 11px; background: rgba(255,255,255,0.90); border: none; }\n"
  "scale slider { min-width: 22px; min-height: 22px; margin: -0px; background: #fff; border-radius: 11px; box-shadow: 0 0 3px rgba(0,0,0,0.4); border: none; }\n"
  ".mitteilung { background: rgba(255,255,255,0.08); border-radius: 12px; padding: 8px 10px; }\n"
  "calendar { background: transparent; color: #f2f2f2; border: none; }\n"
  "calendar:selected { background: @theme_selected_bg_color; border-radius: 6px; color: #fff; }\n"
  "calendar.header { background: transparent; border: none; }\n"
  "entry.zentrale { background: rgba(255,255,255,0.10); color: #fff; border: none; border-radius: 8px; }\n"
  "checkbutton label { color: #f2f2f2; }\n"
  "scrolledwindow, viewport { background: transparent; border: none; }\n";

static void
zentrale_stil (GtkWidget *fenster)
{
  GtkCssProvider *p = gtk_css_provider_new ();
  GdkScreen *s = gtk_widget_get_screen (fenster);
  GdkVisual *v = gdk_screen_get_rgba_visual (s);
  gtk_css_provider_load_from_data (p, ZENTRALE_CSS, -1, NULL);
  gtk_style_context_add_provider_for_screen (s, GTK_STYLE_PROVIDER (p), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION + 1);
  g_object_unref (p);
  if (v && gdk_screen_is_composited (s))
    gtk_widget_set_visual (fenster, v);
  gtk_style_context_add_class (gtk_widget_get_style_context (fenster), "zentrale");
  gtk_widget_set_app_paintable (fenster, TRUE);
}

/* Bildschirm unter dem Mauszeiger, Arbeitsflaeche ohne Menueleiste */
static void
zentrale_flaeche (GdkRectangle *r, int *zeiger_x)
{
  GdkDisplay *d = gdk_display_get_default ();
  GdkSeat *seat = gdk_display_get_default_seat (d);
  int x = 0, y = 0;
  gdk_device_get_position (gdk_seat_get_pointer (seat), NULL, &x, &y);
  GdkMonitor *m = gdk_display_get_monitor_at_point (d, x, y);
  gdk_monitor_get_workarea (m, r);
  if (zeiger_x) *zeiger_x = x;
}

static gboolean
zentrale_taste (GtkWidget *w, GdkEventKey *e, gpointer u)
{
  (void) u;
  if (e->keyval == GDK_KEY_Escape) { gtk_widget_destroy (w); return TRUE; }
  if (g_object_get_data (G_OBJECT (w), "tasten-selbst")) return FALSE;  /* das Programm macht es selbst */
  return overlay_sondertaste (e);
}

static GtkWidget *
zentrale_fenster (GtkApplication *app)
{
  /* Overlay statt App-Fenster: kein Name im Menue oben, kein Eintrag bei Cmd+Tab */
  GtkWidget *w = overlay_neu (app);
  gtk_window_set_resizable (GTK_WINDOW (w), FALSE);
  zentrale_stil (w);
  overlay_einrichten (w);
  g_signal_connect (w, "key-press-event", G_CALLBACK (zentrale_taste), NULL);
  return w;
}

/* Text eines Befehls (kurz, synchron) */
static gchar *
zentrale_befehl (const char *befehl)
{
  gchar *aus = NULL;
  if (!g_spawn_command_line_sync (befehl, &aus, NULL, NULL, NULL)) return NULL;
  if (aus) g_strstrip (aus);
  return aus;
}

static void
zentrale_starten (const char *befehl)
{
  g_spawn_command_line_async (befehl, NULL);
}

/* Programm oeffnen, dessen Fenster man danach vor sich haben will (Einstellungen, LocalSend …). boskoop-nach-vorn
 * holt das Fenster nach vorn, auch wenn das Programm schon laeuft, und zeigt bis dahin den Zeiger "beschaeftigt".
 * wahl: Schalter fuer boskoop-nach-vorn (z. B. "-e -k KLASSE") oder NULL. Das eigene Overlay vorher schliessen. */
static void
zentrale_oeffnen (const char *wahl, const char *befehl)
{
  gchar *h = g_find_program_in_path ("boskoop-nach-vorn");
  if (h)
    {
      gchar *b = g_strdup_printf ("boskoop-nach-vorn %s -- %s", wahl ? wahl : "", befehl);
      g_spawn_command_line_async (b, NULL);
      g_free (b);
    }
  else
    g_spawn_command_line_async (befehl, NULL);
  g_free (h);
}

static void
zentrale_sprache (void)
{
  setlocale (LC_ALL, "");
  const char *dir = g_getenv ("BOSKOOP_LOCALEDIR");
  bindtextdomain ("boskoop", dir && *dir ? dir : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  textdomain ("boskoop");
}
