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
  int groesse;
} Leiste;

/* Pixel je Symbol-Pixel in Geraete-Pixeln: ganzzahlig, damit es scharf bleibt */
static double
einheit (Leiste *l, int *geraet)
{
  int f = gtk_widget_get_scale_factor (l->bild);
  int g = xfce_panel_plugin_get_icon_size (l->plugin);
  int d = MAX (1, (int) (g * f / 9.0 + 0.5));
  if (geraet) *geraet = d;
  return (double) d / f;
}

static gboolean
bild_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  Leiste *l = u;
  GtkStyleContext *k = gtk_widget_get_style_context (l->knopf);
  GdkRGBA c;
  gtk_style_context_get_color (k, gtk_style_context_get_state (k), &c);
  PixelFarbe f = { c.red, c.green, c.blue };
  double e = einheit (l, NULL);
  int b = l->teil->bild (l->teil, NULL, e, &f);
  int f2 = gtk_widget_get_scale_factor (w);
  /* auf ganze Geraete-Pixel runden, sonst wird es unscharf */
  double x = floor ((gtk_widget_get_allocated_width (w) - b * e) / 2 * f2) / f2;
  double y = floor ((gtk_widget_get_allocated_height (w) - 8 * e) / 2 * f2) / f2;
  cairo_translate (cr, x, y);
  cairo_set_antialias (cr, CAIRO_ANTIALIAS_NONE);
  l->teil->bild (l->teil, cr, e, &f);
  return TRUE;
}

static void
symbol_neu (gpointer u)
{
  Leiste *l = u;
  double e = einheit (l, NULL);
  PixelFarbe f = { 1, 1, 1 };
  int b = (int) ceil (l->teil->bild (l->teil, NULL, e, &f) * e);
  if (b != l->groesse)
    {
      l->groesse = b;
      gtk_widget_set_size_request (l->bild, b, (int) ceil (8 * e));
    }
  gtk_widget_queue_draw (l->bild);
  if (l->teil->da) gtk_widget_set_visible (l->knopf, l->teil->da (l->teil));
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
  /* Knopf mindestens quadratisch, breitere Symbole (Akku) duerfen ihn verbreitern */
  gtk_widget_set_size_request (l->knopf, g, g);
  l->groesse = -1;
  symbol_neu (l);
  return TRUE;
}

static void
frei (XfcePanelPlugin *p, gpointer u)
{
  (void) p;
  Leiste *l = u;
  l->teil->menue.leiste_zu = NULL;
  menue_schliessen (&l->teil->menue);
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
  l->bild = gtk_drawing_area_new ();
  gtk_widget_set_halign (l->bild, GTK_ALIGN_CENTER);
  gtk_widget_set_valign (l->bild, GTK_ALIGN_CENTER);
  g_signal_connect (l->bild, "draw", G_CALLBACK (bild_malen), l);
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
