/* boskoop: gemeinsames Aussehen der Menues oben rechts (Ton, WLAN, Bluetooth, Akku).
 * Dunkle runde Tafel, Titel mit Pixel-Zickzack in der Akzentfarbe, Kacheln mit Pixel-Symbolen,
 * Regler aus 16 Stufen. Das Menue ist ein Popup (override-redirect) mit Grab: Klick daneben,
 * Escape oder ein zweiter Klick aufs Symbol schliesst es. */
#pragma once
#include <gtk/gtk.h>
#include <glib/gi18n.h>
#include <math.h>
#include "pixel.h"
#include "../mac-lieblinge/zentrale/overlay.h"

#define MENUE_BREITE 320

static const char *MENUE_CSS =
  "window.bm { background: transparent; }\n"
  "window.bm .tafel { background: rgba(36,34,38,0.98); border-radius: 14px; border: 1px solid rgba(255,255,255,0.10); padding: 12px 8px 6px 8px; }\n"
  "window.bm label { color: #f3efe7; }\n"
  "window.bm label.titel { font-weight: bold; font-size: 115%; }\n"
  "window.bm label.klein, window.bm label.wert { font-size: 82%; color: rgba(243,239,231,0.58); }\n"
  "window.bm label.einzelheit { font-size: 82%; }\n"
  "window.bm label.abschnitt { font-size: 82%; font-weight: bold; color: rgba(243,239,231,0.55); margin: 8px 8px 2px 8px; }\n"
  "window.bm label.haken { color: shade(@theme_selected_bg_color, 1.25); font-weight: bold; }\n"
  "window.bm button.zeile { background: none; border: none; box-shadow: none; border-radius: 9px; padding: 5px 8px; min-height: 0; }\n"
  "window.bm button.zeile:hover, window.bm button.zeile:focus { background: rgba(255,255,255,0.08); }\n"
  "window.bm button.zeile:active { background: rgba(255,255,255,0.14); }\n"
  "window.bm label.gross { font-size: 190%; font-weight: bold; }\n"
  "window.bm button.modus { background: rgba(255,255,255,0.07); border: none; box-shadow: none; border-radius: 9px; padding: 8px 2px 6px 2px; }\n"
  "window.bm button.modus:hover { background: rgba(255,255,255,0.12); }\n"
  "window.bm button.modus.an { background: alpha(@theme_selected_bg_color, 0.30); }\n"
  "window.bm entry { background: rgba(255,255,255,0.10); color: #fff; border: none; border-radius: 7px; box-shadow: none; min-height: 26px; }\n"
  "window.bm button.klein { background: @theme_selected_bg_color; color: #fff; border: none; box-shadow: none; border-radius: 7px; padding: 2px 10px; }\n"
  "window.bm button.klein label { color: #fff; }\n"
  "window.bm separator { background: rgba(255,255,255,0.08); min-height: 1px; margin: 4px 8px; }\n";

typedef struct {
  GtkWidget *fenster, *tafel, *inhalt;
  GtkWidget *anker;          /* Knopf in der Leiste */
  void (*zu) (gpointer);     /* wird beim Schliessen aufgerufen (Teil) */
  gpointer daten;
  void (*leiste_zu) (gpointer); /* danach: Leiste (Knopf zuruecksetzen) */
  gpointer leiste_daten;
  gboolean (*taste) (gpointer daten, GdkEventKey *e); /* eigene Tasten des Teils (z. B. Lautstaerke im Tonmenue) */
} Menue;

static void
menue_stil_laden (GdkScreen *s)
{
  static GdkScreen *geladen = NULL;
  if (geladen == s) return;
  geladen = s;
  GtkCssProvider *p = gtk_css_provider_new ();
  gtk_css_provider_load_from_data (p, MENUE_CSS, -1, NULL);
  gtk_style_context_add_provider_for_screen (s, GTK_STYLE_PROVIDER (p), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION + 2);
  g_object_unref (p);
}

/* Akzentfarbe des Themas (Auswahlfarbe), Ersatz: boskoop-Blau */
static void
menue_akzent (GtkWidget *w, GdkRGBA *f)
{
  GtkStyleContext *c = gtk_widget_get_style_context (w);
  if (!gtk_style_context_lookup_color (c, "theme_selected_bg_color", f))
    gdk_rgba_parse (f, "#2f7cf6");
}

static void
menue_klasse (GtkWidget *w, const char *k)
{
  gtk_style_context_add_class (gtk_widget_get_style_context (w), k);
}

static GtkWidget *
menue_label (const char *text, const char *klasse)
{
  GtkWidget *l = gtk_label_new (text);
  gtk_label_set_xalign (GTK_LABEL (l), 0);
  gtk_label_set_ellipsize (GTK_LABEL (l), PANGO_ELLIPSIZE_END);
  if (klasse) menue_klasse (l, klasse);
  return l;
}

/* ---------- Pixel-Zickzack unter dem Titel (Kelim-Muster in der Akzentfarbe) ---------- */
static gboolean
zickzack_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  (void) u;
  GdkRGBA a;
  menue_akzent (w, &a);
  gdk_cairo_set_source_rgba (cr, &a);
  static const int stufe[6] = { 3, 2, 1, 0, 1, 2 };
  for (int i = 0; i < 36; i++) cairo_rectangle (cr, i * 2, stufe[i % 6] * 2, 2, 2);
  cairo_fill (cr);
  return FALSE;
}

static GtkWidget *
menue_zickzack (void)
{
  GtkWidget *z = gtk_drawing_area_new ();
  gtk_widget_set_size_request (z, 72, 8);
  gtk_widget_set_halign (z, GTK_ALIGN_START);
  gtk_widget_set_margin_start (z, 8);
  gtk_widget_set_margin_top (z, 6);
  gtk_widget_set_margin_bottom (z, 6);
  g_signal_connect (z, "draw", G_CALLBACK (zickzack_malen), NULL);
  return z;
}

/* ---------- Kachel mit Pixel-Symbol ---------- */
static gboolean
kachel_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  (void) u;
  const char *sym = g_object_get_data (G_OBJECT (w), "symbol");
  gboolean an = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (w), "an"));
  double b = gtk_widget_get_allocated_width (w), h = gtk_widget_get_allocated_height (w), r = 8;
  cairo_new_sub_path (cr);
  cairo_arc (cr, b - r, r, r, -G_PI / 2, 0);
  cairo_arc (cr, b - r, h - r, r, 0, G_PI / 2);
  cairo_arc (cr, r, h - r, r, G_PI / 2, G_PI);
  cairo_arc (cr, r, r, r, G_PI, 3 * G_PI / 2);
  cairo_close_path (cr);
  if (an)
    {
      GdkRGBA a;
      menue_akzent (w, &a);
      gdk_cairo_set_source_rgba (cr, &a);
    }
  else cairo_set_source_rgba (cr, 1, 1, 1, 0.12);
  cairo_fill (cr);
  if (an) cairo_set_source_rgb (cr, 1, 1, 1);
  else cairo_set_source_rgba (cr, 0.953, 0.937, 0.906, 1);
  pixel_malen (cr, sym ? sym : "laut", 0, 0, b, h, 2);
  return FALSE;
}

static GtkWidget *
menue_kachel (const char *symbol, gboolean an)
{
  GtkWidget *k = gtk_drawing_area_new ();
  gtk_widget_set_size_request (k, 30, 30);
  gtk_widget_set_valign (k, GTK_ALIGN_CENTER);
  g_object_set_data_full (G_OBJECT (k), "symbol", g_strdup (symbol), g_free);
  g_object_set_data (G_OBJECT (k), "an", GINT_TO_POINTER (an));
  g_signal_connect (k, "draw", G_CALLBACK (kachel_malen), NULL);
  return k;
}

/* Zeile: Kachel, Name (+ kleiner Untertitel), Haken wenn gewaehlt. Gibt den Knopf zurueck. */
static GtkWidget *
menue_zeile (const char *symbol, const char *name, const char *unter, gboolean an)
{
  GtkWidget *knopf = gtk_button_new ();
  menue_klasse (knopf, "zeile");
  gtk_widget_set_can_focus (knopf, TRUE);
  GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_box_pack_start (GTK_BOX (z), menue_kachel (symbol, an), FALSE, FALSE, 0);
  GtkWidget *t = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_widget_set_valign (t, GTK_ALIGN_CENTER);
  gtk_box_pack_start (GTK_BOX (t), menue_label (name, NULL), FALSE, FALSE, 0);
  if (unter && *unter) gtk_box_pack_start (GTK_BOX (t), menue_label (unter, "klein"), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (z), t, TRUE, TRUE, 0);
  if (an) gtk_box_pack_end (GTK_BOX (z), menue_label ("✓", "haken"), FALSE, FALSE, 2);
  gtk_container_add (GTK_CONTAINER (knopf), z);
  return knopf;
}

/* Textzeile unten ("Ton-Einstellungen …") */
static GtkWidget *
menue_textzeile (const char *text)
{
  GtkWidget *knopf = gtk_button_new ();
  menue_klasse (knopf, "zeile");
  gtk_container_add (GTK_CONTAINER (knopf), menue_label (text, NULL));
  return knopf;
}

/* ---------- Regler aus 16 Stufen ---------- */
typedef struct {
  double wert;               /* 0..1 */
  void (*geaendert) (double, gpointer);
  gpointer daten;
  gboolean zieht;
} Regler;

#define STUFEN 16

static gboolean
regler_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  Regler *r = u;
  double b = gtk_widget_get_allocated_width (w), h = gtk_widget_get_allocated_height (w);
  GdkRGBA a;
  menue_akzent (w, &a);
  /* Rinne */
  double rr = 7;
  cairo_new_sub_path (cr);
  cairo_arc (cr, b - rr, rr, rr, -G_PI / 2, 0);
  cairo_arc (cr, b - rr, h - rr, rr, 0, G_PI / 2);
  cairo_arc (cr, rr, h - rr, rr, G_PI / 2, G_PI);
  cairo_arc (cr, rr, rr, rr, G_PI, 3 * G_PI / 2);
  cairo_close_path (cr);
  cairo_set_source_rgba (cr, 1, 1, 1, gtk_widget_has_focus (w) ? 0.11 : 0.07);
  cairo_fill (cr);
  double pad = 4, gap = 3;
  double sb = (b - 2 * pad - (STUFEN - 1) * gap) / STUFEN, sh = h - 2 * pad;
  double voll = r->wert * STUFEN;
  for (int i = 0; i < STUFEN; i++)
    {
      double x = pad + i * (sb + gap);
      cairo_rectangle (cr, x, pad, sb, sh);
      cairo_set_source_rgba (cr, 1, 1, 1, 0.13);
      cairo_fill (cr);
      double teil = CLAMP (voll - i, 0, 1);
      if (teil > 0)
        {
          cairo_rectangle (cr, x, pad, sb * teil, sh);
          gdk_cairo_set_source_rgba (cr, &a);
          cairo_fill (cr);
        }
    }
  return FALSE;
}

static void
regler_setzen_x (GtkWidget *w, Regler *r, double x)
{
  double b = gtk_widget_get_allocated_width (w);
  double v = CLAMP ((x - 4) / (b - 8), 0, 1);
  if (v < 0.02) v = 0;
  r->wert = v;
  gtk_widget_queue_draw (w);
  if (r->geaendert) r->geaendert (v, r->daten);
}

static gboolean
regler_druck (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  Regler *r = u;
  if (e->button != 1) return FALSE;
  gtk_widget_grab_focus (w);
  r->zieht = TRUE;
  regler_setzen_x (w, r, e->x);
  return TRUE;
}

static gboolean
regler_los (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) w; (void) e;
  ((Regler *) u)->zieht = FALSE;
  return TRUE;
}

static gboolean
regler_zug (GtkWidget *w, GdkEventMotion *e, gpointer u)
{
  Regler *r = u;
  if (r->zieht) regler_setzen_x (w, r, e->x);
  return TRUE;
}

static void
regler_schritt (GtkWidget *w, Regler *r, int richtung)
{
  double v = round (r->wert * STUFEN) + richtung;
  r->wert = CLAMP (v / STUFEN, 0, 1);
  gtk_widget_queue_draw (w);
  if (r->geaendert) r->geaendert (r->wert, r->daten);
}

static gboolean
regler_rad (GtkWidget *w, GdkEventScroll *e, gpointer u)
{
  if (e->direction == GDK_SCROLL_UP || e->direction == GDK_SCROLL_RIGHT) regler_schritt (w, u, 1);
  else if (e->direction == GDK_SCROLL_DOWN || e->direction == GDK_SCROLL_LEFT) regler_schritt (w, u, -1);
  else if (e->direction == GDK_SCROLL_SMOOTH && fabs (e->delta_y) > 0.3) regler_schritt (w, u, e->delta_y < 0 ? 1 : -1);
  return TRUE;
}

static gboolean
regler_taste (GtkWidget *w, GdkEventKey *e, gpointer u)
{
  if (e->keyval == GDK_KEY_Right || e->keyval == GDK_KEY_Up) { regler_schritt (w, u, 1); return TRUE; }
  if (e->keyval == GDK_KEY_Left || e->keyval == GDK_KEY_Down) { regler_schritt (w, u, -1); return TRUE; }
  return FALSE;
}

static GtkWidget *
menue_regler (Regler *r)
{
  GtkWidget *w = gtk_drawing_area_new ();
  gtk_widget_set_size_request (w, -1, 22);
  gtk_widget_set_can_focus (w, TRUE);
  gtk_widget_add_events (w, GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK | GDK_BUTTON1_MOTION_MASK
                            | GDK_SCROLL_MASK | GDK_SMOOTH_SCROLL_MASK | GDK_KEY_PRESS_MASK);
  g_signal_connect (w, "draw", G_CALLBACK (regler_malen), r);
  g_signal_connect (w, "button-press-event", G_CALLBACK (regler_druck), r);
  g_signal_connect (w, "button-release-event", G_CALLBACK (regler_los), r);
  g_signal_connect (w, "motion-notify-event", G_CALLBACK (regler_zug), r);
  g_signal_connect (w, "scroll-event", G_CALLBACK (regler_rad), r);
  g_signal_connect (w, "key-press-event", G_CALLBACK (regler_taste), r);
  return w;
}

/* ---------- Fenster ---------- */
static gboolean
menue_taste (GtkWidget *w, GdkEventKey *e, gpointer u)
{
  Menue *m = u;
  if (e->keyval == GDK_KEY_Escape) { gtk_widget_destroy (w); return TRUE; }
  if (m->taste && m->taste (m->daten, e)) return TRUE;
  return overlay_sondertaste (e);
}

static void
menue_weg (GtkWidget *w, gpointer u)
{
  (void) w;
  Menue *m = u;
  m->fenster = NULL;
  m->tafel = m->inhalt = NULL;
  if (m->zu) m->zu (m->daten);
  if (m->leiste_zu) m->leiste_zu (m->leiste_daten);
}

/* Neues Menue unter dem Knopf in der Leiste. Inhalt kommt nach m->inhalt; danach menue_zeigen(). */
static void
menue_neu (Menue *m)
{
  GtkWidget *w = gtk_window_new (GTK_WINDOW_POPUP);
  m->fenster = w;
  GdkScreen *s = gtk_widget_get_screen (w);
  menue_stil_laden (s);
  GdkVisual *v = gdk_screen_get_rgba_visual (s);
  if (v && gdk_screen_is_composited (s)) gtk_widget_set_visual (w, v);
  gtk_widget_set_app_paintable (w, TRUE);
  menue_klasse (w, "bm");
  gtk_window_set_resizable (GTK_WINDOW (w), FALSE);
  gtk_window_set_type_hint (GTK_WINDOW (w), GDK_WINDOW_TYPE_HINT_POPUP_MENU);
  overlay_einrichten (w);
  g_signal_connect (w, "key-press-event", G_CALLBACK (menue_taste), m);
  g_signal_connect (w, "destroy", G_CALLBACK (menue_weg), m);
  m->tafel = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  menue_klasse (m->tafel, "tafel");
  gtk_widget_set_size_request (m->tafel, MENUE_BREITE, -1);
  /* Platz fuer den Schatten des Themas lassen wir weg: die Tafel fuellt das Fenster */
  gtk_container_add (GTK_CONTAINER (w), m->tafel);
  m->inhalt = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_box_pack_start (GTK_BOX (m->tafel), m->inhalt, TRUE, TRUE, 0);
}

/* ---------- ⌥ (alt): Einzelheiten wie am Mac, auch bei schon offenem Menue ---------- */
static gboolean
menue_alt (GtkWidget *w)
{
  GdkKeymap *k = gdk_keymap_get_for_display (gtk_widget_get_display (w));
  /* links Mod1, rechts die dritte Ebene (Mod5) wie in mac-kuerzel/alt.h */
  return (gdk_keymap_get_modifier_state (k) & (GDK_MOD1_MASK | GDK_MOD5_MASK)) != 0;
}

static void
menue_alt_taste (GtkWidget *w, GdkKeymap *k)
{
  (void) k;
  gboolean an = menue_alt (w);
  if (an == GPOINTER_TO_INT (g_object_get_data (G_OBJECT (w), "alt"))) return;
  g_object_set_data (G_OBJECT (w), "alt", GINT_TO_POINTER (an));
  ((void (*) (gpointer)) g_object_get_data (G_OBJECT (w), "alt-neu")) (g_object_get_data (G_OBJECT (w), "alt-daten"));
}

/* neu (daten) wird bei jedem Druecken und Loslassen gerufen, solange das Menue offen ist */
static void
menue_alt_folgen (Menue *m, void (*neu) (gpointer), gpointer daten)
{
  g_object_set_data (G_OBJECT (m->fenster), "alt", GINT_TO_POINTER (menue_alt (m->fenster)));
  g_object_set_data (G_OBJECT (m->fenster), "alt-neu", neu);
  g_object_set_data (G_OBJECT (m->fenster), "alt-daten", daten);
  g_signal_connect_object (gdk_keymap_get_for_display (gtk_widget_get_display (m->fenster)), "state-changed",
                           G_CALLBACK (menue_alt_taste), m->fenster, G_CONNECT_SWAPPED);
}

/* Zeilen "Name   Wert"; ein fehlender Wert laesst die Zeile weg */
static GtkWidget *
menue_einzelheiten (GtkWidget *box)
{
  GtkWidget *g = gtk_grid_new ();
  gtk_grid_set_column_spacing (GTK_GRID (g), 12);
  gtk_widget_set_margin_start (g, 48);
  gtk_widget_set_margin_end (g, 8);
  gtk_widget_set_margin_bottom (g, 6);
  gtk_box_pack_start (GTK_BOX (box), g, FALSE, FALSE, 0);
  return g;
}

static void
menue_einzelheit (GtkWidget *g, const char *name, const char *wert)
{
  if (!wert || !*wert) return;
  int n = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (g), "zeilen"));
  gtk_grid_attach (GTK_GRID (g), menue_label (name, "klein"), 0, n, 1, 1);
  gtk_grid_attach (GTK_GRID (g), menue_label (wert, "einzelheit"), 1, n, 1, 1);
  g_object_set_data (G_OBJECT (g), "zeilen", GINT_TO_POINTER (n + 1));
}

/* Kopf: Titel links, rechts ein kleiner Text (z. B. "62 %"); darunter das Zickzack */
static GtkWidget *
menue_kopf (Menue *m, const char *titel, GtkWidget **rechts)
{
  GtkWidget *k = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  gtk_widget_set_margin_start (k, 8);
  gtk_widget_set_margin_end (k, 8);
  gtk_box_pack_start (GTK_BOX (k), menue_label (titel, "titel"), TRUE, TRUE, 0);
  GtkWidget *r = menue_label ("", "wert");
  gtk_label_set_xalign (GTK_LABEL (r), 1);
  gtk_box_pack_end (GTK_BOX (k), r, FALSE, FALSE, 0);
  if (rechts) *rechts = r;
  gtk_box_pack_start (GTK_BOX (m->inhalt), k, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (m->inhalt), menue_zickzack (), FALSE, FALSE, 0);
  return k;
}

static void
menue_abschnitt (GtkWidget *box, const char *text)
{
  gtk_box_pack_start (GTK_BOX (box), menue_label (text, "abschnitt"), FALSE, FALSE, 0);
}

static void
menue_trenner (GtkWidget *box)
{
  gtk_box_pack_start (GTK_BOX (box), gtk_separator_new (GTK_ORIENTATION_HORIZONTAL), FALSE, FALSE, 0);
}

/* Unter dem Anker zeigen: linke Kante wie das Symbol, aber ganz auf dem Bildschirm */
static void
menue_platzieren (Menue *m)
{
  GtkWidget *w = m->fenster;
  GtkRequisition nat;
  gtk_widget_get_preferred_size (w, NULL, &nat);
  GdkDisplay *d = gtk_widget_get_display (w);
  int ax = 0, ay = 0, ab = 0, ah = 0;
  GdkMonitor *mon = NULL;
  if (m->anker && gtk_widget_get_window (m->anker))
    {
      GtkAllocation al;
      gtk_widget_get_allocation (m->anker, &al);
      gdk_window_get_origin (gtk_widget_get_window (m->anker), &ax, &ay);
      if (!gtk_widget_get_has_window (m->anker)) { ax += al.x; ay += al.y; }
      ab = al.width; ah = al.height;
      mon = gdk_display_get_monitor_at_window (d, gtk_widget_get_window (m->anker));
    }
  if (!mon) mon = gdk_display_get_primary_monitor (d);
  if (!mon) mon = gdk_display_get_monitor (d, 0);
  GdkRectangle g;
  gdk_monitor_get_geometry (mon, &g);
  int x = ax - 6, y = ay + ah + 4;
  if (!m->anker) { x = g.x + g.width - nat.width - 8; y = g.y + 34; }
  if (x + nat.width > g.x + g.width - 6) x = g.x + g.width - 6 - nat.width;
  if (x < g.x + 6) x = g.x + 6;
  (void) ab;
  gtk_window_move (GTK_WINDOW (w), x, y);
}

static void
menue_zeigen (Menue *m)
{
  gtk_widget_show_all (m->tafel);
  menue_platzieren (m);
  gtk_widget_show_all (m->fenster);
  /* keine Zeile vorausgewaehlt (sieht sonst aus wie unter der Maus); Tab waehlt aus */
  gtk_window_set_focus (GTK_WINDOW (m->fenster), NULL);
}

static void
menue_schliessen (Menue *m)
{
  if (m->fenster) gtk_widget_destroy (m->fenster);
}

/* Programm starten und Menue schliessen. boskoop-nach-vorn holt das Fenster nach vorn, auch wenn das Programm
 * schon laeuft (z. B. die Einstellungen hinter anderen Fenstern), und zeigt bis dahin den Zeiger "beschaeftigt". */
static void
menue_starten (Menue *m, const char *befehl)
{
  gchar *h = g_find_program_in_path ("boskoop-nach-vorn");
  gchar *b = h ? g_strdup_printf ("boskoop-nach-vorn -- %s", befehl) : NULL;
  menue_schliessen (m);
  g_spawn_command_line_async (b ? b : befehl, NULL);
  g_free (b);
  g_free (h);
}

/* ---------- Teil der Leiste (Ton, WLAN, Bluetooth, Akku): gemeinsame Schnittstelle ---------- */
typedef struct Teil Teil;
struct Teil {
  Menue menue;
  void (*symbol_neu) (gpointer);          /* Leiste: Symbol/Tooltip neu zeigen */
  gpointer symbol_daten;
  const char *(*symbol) (Teil *);         /* Name des Symbols (Symbolthema) */
  char *(*tipp) (Teil *);                 /* Tooltip */
  void (*oeffnen) (Teil *, GtkWidget *);  /* Menue unter dem Anker oeffnen */
  void (*rad) (Teil *, int);              /* Mausrad auf dem Symbol (darf NULL sein) */
  gboolean (*da) (Teil *);                /* gibt es das Geraet? sonst Symbol verstecken */
  gboolean (*aktiv) (Teil *);             /* fuer "Wenn aktiv anzeigen" (darf NULL sein) */
};

static void
teil_neu (Teil *t)
{
  if (t->symbol_neu) t->symbol_neu (t->symbol_daten);
}

/* ---------- Schalter im Kopf (eckig-rund, Akzentfarbe) ---------- */
static gboolean
schalter_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  (void) u;
  gboolean an = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (w), "an"));
  double b = 36, h = 20, x = gtk_widget_get_allocated_width (w) - b, y = (gtk_widget_get_allocated_height (w) - h) / 2, r = 6;
  cairo_new_sub_path (cr);
  cairo_arc (cr, x + b - r, y + r, r, -G_PI / 2, 0);
  cairo_arc (cr, x + b - r, y + h - r, r, 0, G_PI / 2);
  cairo_arc (cr, x + r, y + h - r, r, G_PI / 2, G_PI);
  cairo_arc (cr, x + r, y + r, r, G_PI, 3 * G_PI / 2);
  cairo_close_path (cr);
  if (an) { GdkRGBA a; menue_akzent (w, &a); gdk_cairo_set_source_rgba (cr, &a); }
  else cairo_set_source_rgba (cr, 1, 1, 1, 0.18);
  cairo_fill (cr);
  double k = h - 6, kx = an ? x + b - 3 - k : x + 3, ky = y + 3, kr = 4;
  cairo_new_sub_path (cr);
  cairo_arc (cr, kx + k - kr, ky + kr, kr, -G_PI / 2, 0);
  cairo_arc (cr, kx + k - kr, ky + k - kr, kr, 0, G_PI / 2);
  cairo_arc (cr, kx + kr, ky + k - kr, kr, G_PI / 2, G_PI);
  cairo_arc (cr, kx + kr, ky + kr, kr, G_PI, 3 * G_PI / 2);
  cairo_close_path (cr);
  cairo_set_source_rgb (cr, 1, 1, 1);
  cairo_fill (cr);
  return FALSE;
}

/* Schalter: Klick ruft geklickt (GtkWidget*, GdkEventButton*, daten) */
static GtkWidget *
menue_schalter (gboolean an, GCallback geklickt, gpointer daten)
{
  GtkWidget *d = gtk_drawing_area_new ();
  gtk_widget_set_size_request (d, 40, 22);
  gtk_widget_set_valign (d, GTK_ALIGN_CENTER);
  g_object_set_data (G_OBJECT (d), "an", GINT_TO_POINTER (an));
  g_signal_connect (d, "draw", G_CALLBACK (schalter_malen), NULL);
  gtk_widget_add_events (d, GDK_BUTTON_PRESS_MASK);
  g_signal_connect (d, "button-press-event", geklickt, daten);
  return d;
}

static void
menue_schalter_setzen (GtkWidget *d, gboolean an)
{
  g_object_set_data (G_OBJECT (d), "an", GINT_TO_POINTER (an));
  gtk_widget_queue_draw (d);
}

/* Liste leeren (Kinder einer Box) */
static void
menue_leeren (GtkWidget *box)
{
  GList *alt = gtk_container_get_children (GTK_CONTAINER (box));
  for (GList *l = alt; l; l = l->next) gtk_widget_destroy (l->data);
  g_list_free (alt);
}

/* nach Aenderung der Groesse neu einpassen */
static void
menue_einpassen (Menue *m)
{
  if (!m->fenster) return;
  gtk_window_resize (GTK_WINDOW (m->fenster), 1, 1);
  menue_platzieren (m);
}

/* kleiner grauer Hinweis */
static void
menue_hinweis (GtkWidget *box, const char *text)
{
  GtkWidget *l = menue_label (text, "klein");
  gtk_label_set_line_wrap (GTK_LABEL (l), TRUE);
  gtk_label_set_ellipsize (GTK_LABEL (l), PANGO_ELLIPSIZE_NONE);
  gtk_label_set_max_width_chars (GTK_LABEL (l), 40);
  gtk_widget_set_margin_start (l, 8);
  gtk_widget_set_margin_end (l, 8);
  gtk_widget_set_margin_top (l, 2);
  gtk_widget_set_margin_bottom (l, 4);
  gtk_box_pack_start (GTK_BOX (box), l, FALSE, FALSE, 0);
}
