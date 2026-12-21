/* boskoop-leiste: eigene Menues oben rechts in der Menueleiste, im boskoop-Stil.
 * Ein Xfce-Leisten-Plugin, das je nach Eintrag ein Teil ist:
 *   boskoop-leiste (Ton), boskoop-leiste-wlan, boskoop-leiste-bluetooth, boskoop-leiste-akku
 * Bauen: siehe bauen.sh. Zum Ausprobieren ohne Leiste: probe ton|wlan|bluetooth|akku */
#include <gtk/gtk.h>
#include <glib/gi18n.h>
#include <locale.h>
#include "ton.h"
#include "akku.h"
#include "bt.h"
#include "wlan.h"

static void
sprache (void)
{
  const char *dir = g_getenv ("BOSKOOP_LOCALEDIR");
  bindtextdomain ("boskoop", dir && *dir ? dir : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  textdomain ("boskoop");
}

static Teil *
teil_fuer (const char *name)
{
  if (!name) return ton_neu ();
  if (g_str_has_suffix (name, "wlan")) return wlan_neu ();
  if (g_str_has_suffix (name, "bluetooth")) return bt_neu ();
  if (g_str_has_suffix (name, "akku")) return akku_neu ();
  return ton_neu ();
}

#ifndef PROBE
#include <libxfce4panel/libxfce4panel.h>

typedef struct {
  XfcePanelPlugin *plugin;
  GtkWidget *knopf, *bild;
  Teil *teil;
  const char *symbol;
  int groesse;
  const char *schluessel;      /* wlan, bluetooth, akku, ton: Zeile in leiste.conf */
  char zeigen[16];             /* immer, aktiv (nur wenn verbunden/aktiv) oder aus */
  GFileMonitor *waechter;
} Leiste;

/* Systemeinstellungen > Menueleiste: ~/.config/boskoop/leiste.conf, z. B. "bluetooth=aktiv", "ton=aus" */
static void
zeigen_lesen (Leiste *l)
{
  char *p = g_build_filename (g_get_user_config_dir (), "boskoop", "leiste.conf", NULL), *inhalt = NULL;
  g_strlcpy (l->zeigen, "immer", sizeof l->zeigen);
  if (g_file_get_contents (p, &inhalt, NULL, NULL))
    {
      char **z = g_strsplit (inhalt, "\n", -1);
      size_t n = strlen (l->schluessel);
      for (int i = 0; z[i]; i++)
        if (strncmp (z[i], l->schluessel, n) == 0 && z[i][n] == '=')
          g_strlcpy (l->zeigen, g_strstrip (z[i] + n + 1), sizeof l->zeigen);
      g_strfreev (z);
      g_free (inhalt);
    }
  g_free (p);
}

static void
symbol_neu (gpointer u)
{
  Leiste *l = u;
  const char *s = l->teil->symbol (l->teil);
  int g = xfce_panel_plugin_get_icon_size (l->plugin);
  if (!l->symbol || !g_str_equal (l->symbol, s) || l->groesse != g)
    {
      l->symbol = g_intern_string (s);
      l->groesse = g;
      gtk_image_set_from_icon_name (GTK_IMAGE (l->bild), s, GTK_ICON_SIZE_BUTTON);
      gtk_image_set_pixel_size (GTK_IMAGE (l->bild), g);
    }
  {
    gboolean sichtbar = !l->teil->da || l->teil->da (l->teil);
    if (g_str_equal (l->zeigen, "aus")) sichtbar = FALSE;
    else if (g_str_equal (l->zeigen, "aktiv") && l->teil->aktiv && !l->teil->menue.fenster)
      sichtbar = sichtbar && l->teil->aktiv (l->teil);
    gtk_widget_set_visible (l->knopf, sichtbar);
    gtk_widget_set_visible (GTK_WIDGET (l->plugin), sichtbar);
  }
  char *tip = l->teil->menue.fenster ? NULL : l->teil->tipp (l->teil);
  gtk_widget_set_tooltip_text (l->knopf, tip);
  g_free (tip);
}

static void
menue_zu (gpointer u)
{
  Leiste *l = u;
  gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (l->knopf), FALSE);
  xfce_panel_plugin_block_autohide (l->plugin, FALSE);
  symbol_neu (l);
}

static gboolean
knopf_druck (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) w;
  Leiste *l = u;
  if (e->button != 1 || e->type != GDK_BUTTON_PRESS) return FALSE;
  if (l->teil->menue.fenster) { menue_schliessen (&l->teil->menue); return TRUE; }
  xfce_panel_plugin_block_autohide (l->plugin, TRUE);
  gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (l->knopf), TRUE);
  gtk_widget_set_tooltip_text (l->knopf, NULL);
  l->teil->menue.leiste_zu = menue_zu;
  l->teil->menue.leiste_daten = l;
  l->teil->oeffnen (l->teil, l->knopf);
  return TRUE;
}

static gboolean
knopf_rad (GtkWidget *w, GdkEventScroll *e, gpointer u)
{
  (void) w;
  Leiste *l = u;
  if (!l->teil->rad) return FALSE;
  if (e->direction == GDK_SCROLL_UP) l->teil->rad (l->teil, 1);
  else if (e->direction == GDK_SCROLL_DOWN) l->teil->rad (l->teil, -1);
  else if (e->direction == GDK_SCROLL_SMOOTH && fabs (e->delta_y) > 0.5) l->teil->rad (l->teil, e->delta_y < 0 ? 1 : -1);
  return TRUE;
}

static gboolean
groesse (XfcePanelPlugin *p, gint g, gpointer u)
{
  Leiste *l = u;
  g /= xfce_panel_plugin_get_nrows (p);
  gtk_widget_set_size_request (l->knopf, g, g);
  l->groesse = -1;
  symbol_neu (l);
  return TRUE;
}

static void
conf_geaendert (GFileMonitor *m, GFile *f, GFile *f2, GFileMonitorEvent e, gpointer u)
{
  (void) m; (void) f; (void) f2;
  Leiste *l = u;
  if (e != G_FILE_MONITOR_EVENT_CHANGES_DONE_HINT && e != G_FILE_MONITOR_EVENT_DELETED
      && e != G_FILE_MONITOR_EVENT_CREATED) return;
  zeigen_lesen (l);
  symbol_neu (l);
}

static void
frei (XfcePanelPlugin *p, gpointer u)
{
  (void) p;
  Leiste *l = u;
  if (l->waechter) { g_signal_handlers_disconnect_by_data (l->waechter, l); g_object_unref (l->waechter); }
  l->teil->menue.leiste_zu = NULL;
  menue_schliessen (&l->teil->menue);
  /* WLAN, Ton, Akku melden sich weiter: nicht mehr bei diesem (gleich freigegebenen) Symbol */
  if (l->teil->symbol_daten == l) { l->teil->symbol_neu = NULL; l->teil->symbol_daten = NULL; }
  /* Teil bleibt bis Prozessende (Wrapper endet mit dem Plugin) */
  g_free (l);
}

static void
bauen (XfcePanelPlugin *p)
{
  setlocale (LC_ALL, "");
  sprache ();
  Leiste *l = g_new0 (Leiste, 1);
  l->plugin = p;
  l->knopf = xfce_panel_create_toggle_button ();
  gtk_widget_add_events (l->knopf, GDK_SCROLL_MASK | GDK_SMOOTH_SCROLL_MASK);
  l->bild = gtk_image_new ();
  gtk_container_add (GTK_CONTAINER (l->knopf), l->bild);
  gtk_container_add (GTK_CONTAINER (p), l->knopf);
  xfce_panel_plugin_add_action_widget (p, l->knopf);
  g_signal_connect (l->knopf, "button-press-event", G_CALLBACK (knopf_druck), l);
  g_signal_connect (l->knopf, "scroll-event", G_CALLBACK (knopf_rad), l);
  g_signal_connect (p, "size-changed", G_CALLBACK (groesse), l);
  g_signal_connect (p, "free-data", G_CALLBACK (frei), l);
  xfce_panel_plugin_set_small (p, TRUE);
  gtk_widget_show_all (l->knopf);
  l->teil = teil_fuer (xfce_panel_plugin_get_name (p));
  {
    const char *n = xfce_panel_plugin_get_name (p);
    l->schluessel = !n ? "ton" : g_str_has_suffix (n, "wlan") ? "wlan" : g_str_has_suffix (n, "bluetooth") ? "bluetooth"
                  : g_str_has_suffix (n, "akku") ? "akku" : "ton";
    zeigen_lesen (l);
    char *pf = g_build_filename (g_get_user_config_dir (), "boskoop", "leiste.conf", NULL);
    GFile *f = g_file_new_for_path (pf);
    l->waechter = g_file_monitor_file (f, G_FILE_MONITOR_NONE, NULL, NULL);
    if (l->waechter) g_signal_connect (l->waechter, "changed", G_CALLBACK (conf_geaendert), l);
    g_object_unref (f);
    g_free (pf);
  }
  l->teil->symbol_neu = symbol_neu;
  l->teil->symbol_daten = l;
  symbol_neu (l);
}

XFCE_PANEL_PLUGIN_REGISTER (bauen);

#else
/* ---------- Probe ohne Leiste: Menue sofort oben rechts zeigen ---------- */
static Teil *probe;

static void
probe_zu (gpointer u)
{
  (void) u;
  gtk_main_quit ();
}

static gboolean
probe_oeffnen (gpointer u)
{
  (void) u;
  probe->menue.leiste_zu = probe_zu;
  probe->oeffnen (probe, NULL);
  return G_SOURCE_REMOVE;
}

int
main (int argc, char **argv)
{
  setlocale (LC_ALL, "");
  sprache ();
  gtk_init (&argc, &argv);
  probe = teil_fuer (argc > 1 ? argv[1] : "ton");
  g_timeout_add (600, probe_oeffnen, NULL);
  gtk_main ();
  return 0;
}
#endif
