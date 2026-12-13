/* boskoop-leiste: eigene Menues oben rechts in der Menueleiste, im boskoop-Stil.
 * Ein Xfce-Leisten-Plugin; zuerst das Ton-Menue (ersetzt das PulseAudio-Plugin).
 * Bauen: siehe bauen.sh. Zum Ausprobieren ohne Leiste: boskoop-leiste-probe ton */
#include <gtk/gtk.h>
#include <glib/gi18n.h>
#include <locale.h>
#include "ton.h"

static void
sprache (void)
{
  const char *dir = g_getenv ("BOSKOOP_LOCALEDIR");
  bindtextdomain ("boskoop", dir && *dir ? dir : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  textdomain ("boskoop");
}

#ifndef PROBE
#include <libxfce4panel/libxfce4panel.h>

typedef struct {
  XfcePanelPlugin *plugin;
  GtkWidget *knopf, *bild;
  Ton ton;
  const char *symbol;
} Leiste;

static void
symbol_neu (gpointer u)
{
  Leiste *l = u;
  const char *s = ton_symbolname (&l->ton);
  if (l->symbol != s)
    {
      l->symbol = s;
      int g = xfce_panel_plugin_get_icon_size (l->plugin);
      gtk_image_set_from_icon_name (GTK_IMAGE (l->bild), s, GTK_ICON_SIZE_BUTTON);
      gtk_image_set_pixel_size (GTK_IMAGE (l->bild), g);
    }
  char tip[64];
  g_snprintf (tip, sizeof tip, "%s: %d %%", _("Ton"), (int) lround ((l->ton.stumm ? 0 : l->ton.wert) * 100));
  gtk_widget_set_tooltip_text (l->knopf, l->ton.menue.fenster ? NULL : tip);
}

static void
menue_zu (gpointer u)
{
  Leiste *l = u;
  ton_menue_zu (&l->ton);
  gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (l->knopf), FALSE);
  xfce_panel_plugin_block_autohide (l->plugin, FALSE);
}

static gboolean
knopf_druck (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) w;
  Leiste *l = u;
  if (e->button != 1 || e->type != GDK_BUTTON_PRESS) return FALSE;
  if (l->ton.menue.fenster) { menue_schliessen (&l->ton.menue); return TRUE; }
  xfce_panel_plugin_block_autohide (l->plugin, TRUE);
  gtk_toggle_button_set_active (GTK_TOGGLE_BUTTON (l->knopf), TRUE);
  gtk_widget_set_tooltip_text (l->knopf, NULL);
  ton_menue_oeffnen (&l->ton, l->knopf);
  l->ton.menue.zu = menue_zu;
  l->ton.menue.daten = l;
  return TRUE;
}

static gboolean
knopf_rad (GtkWidget *w, GdkEventScroll *e, gpointer u)
{
  (void) w;
  Leiste *l = u;
  if (e->direction == GDK_SCROLL_UP) ton_schritt (&l->ton, 1);
  else if (e->direction == GDK_SCROLL_DOWN) ton_schritt (&l->ton, -1);
  else if (e->direction == GDK_SCROLL_SMOOTH && fabs (e->delta_y) > 0.5) ton_schritt (&l->ton, e->delta_y < 0 ? 1 : -1);
  return TRUE;
}

static gboolean
groesse (XfcePanelPlugin *p, gint g, gpointer u)
{
  Leiste *l = u;
  g /= xfce_panel_plugin_get_nrows (p);
  gtk_widget_set_size_request (l->knopf, g, g);
  l->symbol = NULL;
  symbol_neu (l);
  return TRUE;
}

static void
frei (XfcePanelPlugin *p, gpointer u)
{
  (void) p;
  Leiste *l = u;
  menue_schliessen (&l->ton.menue);
  if (l->ton.ctx) { pa_context_disconnect (l->ton.ctx); pa_context_unref (l->ton.ctx); }
  if (l->ton.schleife) pa_glib_mainloop_free (l->ton.schleife);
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
  l->ton.symbol_neu = symbol_neu;
  l->ton.symbol_daten = l;
  ton_start (&l->ton);
  symbol_neu (l);
  gtk_widget_show_all (l->knopf);
}

XFCE_PANEL_PLUGIN_REGISTER (bauen);

#else
/* ---------- Probe ohne Leiste: Menue sofort oben rechts zeigen ---------- */
static Ton probe;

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
  ton_menue_oeffnen (&probe, NULL);
  probe.menue.zu = probe_zu;
  return G_SOURCE_REMOVE;
}

int
main (int argc, char **argv)
{
  setlocale (LC_ALL, "");
  sprache ();
  gtk_init (&argc, &argv);
  ton_start (&probe);
  g_timeout_add (400, probe_oeffnen, NULL);
  gtk_main ();
  return 0;
}
#endif
