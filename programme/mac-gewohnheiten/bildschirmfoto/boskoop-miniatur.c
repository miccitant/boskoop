/* boskoop-miniatur: das kleine Vorschaubild nach dem Bildschirmfoto, wie am Mac.
 *
 * Das Foto erscheint sofort unten rechts und bleibt 10 Sekunden (solange die Maus darauf ist, laenger):
 *   ziehen           Bild woandershin ziehen (Finder, Mail, Browser, Chat ...), es wird dorthin kopiert
 *   klicken          im Markieren-Fenster oeffnen (boskoop-markieren); sonst oeffnet sich nichts
 *   wegwischen       mit zwei Fingern zur Seite wischen
 *   Rechtsklick      Text kopieren (boskoop-vorschau erkennt ihn), Markieren
 * Wenn es verschwindet (Zeit um, weggewischt, gezogen oder angeklickt), liegt das Bild als PNG im Ziel
 * (normalerweise auf dem Schreibtisch).  Ein neues Foto legt ein noch sichtbares altes sofort ab.
 * Mit "ziehen=verschieben" landet ein weggezogenes Bild nur dort (wie am Mac), sonst auch im Ziel.
 * Mit "miniatur=aus" in ~/.config/boskoop/aufnahme.conf (Schalter in der ⇧⌘5-Leiste) wird nur gespeichert.
 *
 *   boskoop-miniatur --ganz ZIEL.png           ganzen Bildschirm fotografieren
 *   boskoop-miniatur --bild QUELLE ZIEL.png    fertiges Bild nehmen (QUELLE wird danach geloescht)
 *   boskoop-miniatur --dienst                  im Hintergrund bereitstehen (Autostart)
 *
 * Sofort da, weil ein kleiner Dienst (--dienst, ca. 15 MB) mit fertig geladenem GTK wartet: die beiden
 * ersten Aufrufe schicken ihm nur den Auftrag.  Laeuft er nicht, wird er gestartet.  Das Bild bleibt im
 * Speicher, das PNG wird im Hintergrund geschrieben, waehrend die Miniatur schon zu sehen ist.
 * Bauen: cc -O2 -o boskoop-miniatur boskoop-miniatur.c $(pkg-config --cflags --libs gtk+-3.0 x11) -lm
 */
#define _GNU_SOURCE
#include <gtk/gtk.h>
#include <gdk/gdkx.h>
#include <glib-unix.h>
#include <glib/gstdio.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#define LANG_SEITE 180          /* laengste Seite der Miniatur (logische Pixel) */
#define RAND 4                  /* weisser Rand */
#define ABSTAND 20              /* Abstand zum Bildschirmrand */
#define ZEIT_MS 10000           /* so lange bleibt sie stehen */
#define NACH_MAUS_MS 4000       /* nachdem die Maus sie verlassen hat */
#define ANIM_MS 220

typedef struct {
  GdkPixbuf *bild;
  char *ziel, *zwischen;
  GThread *speicher;
  gboolean speicher_ok, abgelegt, fertig, nur_gezogen;
  GtkWidget *win, *flaeche;
  cairo_surface_t *klein;
  int bb, bh, fb, fh;
  guint uhr, anim;
  double versatz, anim_von, anim_nach;
  gint64 anim_start;
  gboolean anim_raus, gezogen, drag_fehl, gedrueckt, menue_offen;
  double druck_x, druck_y, wisch_x;
  guint32 wisch_zeit;
} Foto;

static Foto *jetzt;             /* das gerade sichtbare */
static gboolean dienst;         /* als Hintergrunddienst: nach dem Foto weiterlaufen */
static int rund;                /* Fenstereffekte an: durchsichtig, runde Ecken, Animation */
static char *cache;

static void fertig (Foto *f, gboolean markieren);
static gboolean konf_ist (const char *schluessel, const char *wert);

/* ------------------------------------------------------------------ Bildschirm fotografieren */
static GdkPixbuf *bildschirm (Display *d)
{
  XWindowAttributes a;
  XImage *im;
  GdkPixbuf *pb;
  int x, y, w, h, rs, schnell;
  guchar *p;
  XGetWindowAttributes (d, DefaultRootWindow (d), &a);
  w = a.width; h = a.height;
  im = XGetImage (d, DefaultRootWindow (d), 0, 0, (unsigned) w, (unsigned) h, AllPlanes, ZPixmap);
  if (!im) return NULL;
  pb = gdk_pixbuf_new (GDK_COLORSPACE_RGB, FALSE, 8, w, h);
  p = gdk_pixbuf_get_pixels (pb); rs = gdk_pixbuf_get_rowstride (pb);
  schnell = im->bits_per_pixel == 32 && im->byte_order == LSBFirst &&
            im->red_mask == 0xff0000 && im->green_mask == 0xff00 && im->blue_mask == 0xff;
  for (y = 0; y < h; y++)
    {
      guchar *o = p + (size_t) y * rs;
      if (schnell)
        {
          const guchar *s = (const guchar *) im->data + (size_t) y * im->bytes_per_line;
          for (x = 0; x < w; x++, s += 4, o += 3) { o[0] = s[2]; o[1] = s[1]; o[2] = s[0]; }
        }
      else
        for (x = 0; x < w; x++, o += 3)
          {
            unsigned long px = XGetPixel (im, x, y);
            o[0] = (px >> 16) & 0xff; o[1] = (px >> 8) & 0xff; o[2] = px & 0xff;
          }
    }
  XDestroyImage (im);
  return pb;
}

/* schnell verkleinern: erst Kaesten mitteln (ganzzahlig), den Rest macht gdk-pixbuf auf kleinem Bild */
static GdkPixbuf *verkleinern (GdkPixbuf *q, int zb, int zh)
{
  int qb = gdk_pixbuf_get_width (q), qh = gdk_pixbuf_get_height (q);
  int k = MIN (qb / zb, qh / zh), n = gdk_pixbuf_get_n_channels (q);
  GdkPixbuf *m, *e;
  int x, y, i, j, c, qrs, mrs, mb, mh;
  const guchar *qp;
  guchar *mp;
  if (k < 2) return gdk_pixbuf_scale_simple (q, zb, zh, GDK_INTERP_BILINEAR);
  mb = qb / k; mh = qh / k;
  m = gdk_pixbuf_new (GDK_COLORSPACE_RGB, gdk_pixbuf_get_has_alpha (q), 8, mb, mh);
  qp = gdk_pixbuf_read_pixels (q); qrs = gdk_pixbuf_get_rowstride (q);
  mp = gdk_pixbuf_get_pixels (m); mrs = gdk_pixbuf_get_rowstride (m);
  for (y = 0; y < mh; y++)
    for (x = 0; x < mb; x++)
      for (c = 0; c < n; c++)
        {
          unsigned s = 0;
          for (j = 0; j < k; j++)
            {
              const guchar *z = qp + (size_t) (y * k + j) * qrs + (size_t) x * k * n + c;
              for (i = 0; i < k; i++, z += n) s += *z;
            }
          mp[(size_t) y * mrs + (size_t) x * n + c] = (guchar) (s / (unsigned) (k * k));
        }
  e = gdk_pixbuf_scale_simple (m, zb, zh, GDK_INTERP_BILINEAR);
  g_object_unref (m);
  return e;
}

/* ------------------------------------------------------------------ Speichern */
static gpointer speichern (gpointer daten)
{
  Foto *f = daten;
  f->speicher_ok = gdk_pixbuf_save (f->bild, f->zwischen, "png", NULL, NULL);
  return NULL;
}

static gboolean kopieren (const char *von, const char *nach)
{
  GFile *a = g_file_new_for_path (von), *b = g_file_new_for_path (nach);
  gboolean ok = g_file_copy (a, b, G_FILE_COPY_OVERWRITE, NULL, NULL, NULL, NULL);
  g_object_unref (a); g_object_unref (b);
  return ok;
}

static void warten (Foto *f)
{
  if (f->speicher) { g_thread_join (f->speicher); f->speicher = NULL; }
}

/* Bild an sein Ziel legen (einmal).  Die Zwischendatei bleibt fuer gezogene Kopien einen Tag liegen. */
static void ablegen (Foto *f)
{
  if (f->abgelegt) return;
  f->abgelegt = TRUE;
  if (f->nur_gezogen) { warten (f); return; }   /* "ziehen=verschieben": nur dort, wo es abgelegt wurde */
  warten (f);
  if (f->speicher_ok)
    {
      g_unlink (f->ziel);
      if (link (f->zwischen, f->ziel) == 0 || kopieren (f->zwischen, f->ziel)) return;
    }
  gdk_pixbuf_save (f->bild, f->ziel, "png", NULL, NULL);
}

static void aufraeumen (void)
{
  GDir *dir = g_dir_open (cache, 0, NULL);
  const char *n;
  time_t t = time (NULL);
  if (!dir) return;
  while ((n = g_dir_read_name (dir)))
    {
      char *u = g_build_filename (cache, n, NULL);
      struct stat st;
      if (stat (u, &st) == 0 && S_ISDIR (st.st_mode) && t - st.st_mtime > 86400)
        {
          GDir *d2 = g_dir_open (u, 0, NULL);
          const char *m;
          while (d2 && (m = g_dir_read_name (d2)))
            { char *x = g_build_filename (u, m, NULL); g_unlink (x); g_free (x); }
          if (d2) g_dir_close (d2);
          g_rmdir (u);
        }
      g_free (u);
    }
  g_dir_close (dir);
}

static void frei (Foto *f)
{
  warten (f);
  if (f->uhr) g_source_remove (f->uhr);
  if (f->anim) g_source_remove (f->anim);
  if (f->win) gtk_widget_destroy (f->win);
  if (f->klein) cairo_surface_destroy (f->klein);
  g_object_unref (f->bild);
  g_free (f->ziel); g_free (f->zwischen);
  g_free (f);
}

/* ------------------------------------------------------------------ Ende */
static gboolean spaeter_frei (gpointer daten)
{
  frei (daten);
  return G_SOURCE_REMOVE;
}

static void fertig (Foto *f, gboolean markieren)
{
  if (f->fertig) return;
  f->fertig = TRUE;
  if (f->uhr) { g_source_remove (f->uhr); f->uhr = 0; }
  if (f->anim) { g_source_remove (f->anim); f->anim = 0; }
  if (f->win) gtk_widget_hide (f->win);
  gdk_display_flush (gdk_display_get_default ());
  ablegen (f);
  if (markieren)
    {
      char *argv[] = { "boskoop-markieren", f->ziel, NULL };
      g_spawn_async (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                     NULL, NULL, NULL, NULL);
    }
  if (jetzt == f) jetzt = NULL;
  g_idle_add (spaeter_frei, f);          /* nicht mitten in einem Signal des Fensters zerstoeren */
  if (!dienst) gtk_main_quit ();
}

/* ------------------------------------------------------------------ Animation */
static double sanft (double t) { return 1 - pow (1 - t, 3); }

static gboolean schritt (gpointer daten)
{
  Foto *f = daten;
  double t = (g_get_monotonic_time () - f->anim_start) / (ANIM_MS * 1000.0);
  if (t >= 1) t = 1;
  f->versatz = f->anim_von + (f->anim_nach - f->anim_von) * (f->anim_raus ? t * t : sanft (t));
  gtk_widget_queue_draw (f->flaeche);
  if (t < 1) return G_SOURCE_CONTINUE;
  f->anim = 0;
  if (f->anim_raus) fertig (f, FALSE);
  return G_SOURCE_REMOVE;
}

static void bewegen (Foto *f, double nach, gboolean raus)
{
  if (f->anim) g_source_remove (f->anim);
  f->anim_von = f->versatz; f->anim_nach = nach; f->anim_raus = raus;
  f->anim_start = g_get_monotonic_time ();
  f->anim = g_timeout_add (16, schritt, f);
}

static gboolean geht_raus (Foto *f) { return f->fertig || (f->anim && f->anim_raus); }

static void raus (Foto *f)
{
  if (geht_raus (f)) return;
  if (f->uhr) { g_source_remove (f->uhr); f->uhr = 0; }
  if (rund) bewegen (f, 1, TRUE);
  else fertig (f, FALSE);
}

static gboolean zeit_um (gpointer daten)
{
  Foto *f = daten;
  f->uhr = 0;
  if (!f->gezogen) raus (f);
  return G_SOURCE_REMOVE;
}

static void uhr_stellen (Foto *f, guint ms)
{
  if (f->uhr) g_source_remove (f->uhr);
  f->uhr = ms ? g_timeout_add (ms, zeit_um, f) : 0;
}

/* ------------------------------------------------------------------ Malen */
static void abgerundet (cairo_t *cr, double x, double y, double w, double h, double r)
{
  cairo_new_sub_path (cr);
  cairo_arc (cr, x + w - r, y + r, r, -G_PI / 2, 0);
  cairo_arc (cr, x + w - r, y + h - r, r, 0, G_PI / 2);
  cairo_arc (cr, x + r, y + h - r, r, G_PI / 2, G_PI);
  cairo_arc (cr, x + r, y + r, r, G_PI, 3 * G_PI / 2);
  cairo_close_path (cr);
}

static gboolean malen (GtkWidget *w, cairo_t *cr, Foto *f)
{
  double r = rund ? 9 : 0;
  (void) w;
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba (cr, 0, 0, 0, 0);
  cairo_paint (cr);
  cairo_set_operator (cr, CAIRO_OPERATOR_OVER);
  cairo_translate (cr, f->versatz * f->fb, 0);
  abgerundet (cr, 0, 0, f->bb + 2 * RAND, f->bh + 2 * RAND, r);
  cairo_set_source_rgba (cr, 1, 1, 1, 0.96);
  cairo_fill (cr);
  cairo_save (cr);
  abgerundet (cr, RAND, RAND, f->bb, f->bh, r > 3 ? r - 3 : 0);
  cairo_clip (cr);
  cairo_set_source_surface (cr, f->klein, RAND, RAND);
  cairo_paint_with_alpha (cr, f->gezogen ? 0.45 : 1);
  cairo_restore (cr);
  abgerundet (cr, 0.5, 0.5, f->bb + 2 * RAND - 1, f->bh + 2 * RAND - 1, r);
  cairo_set_source_rgba (cr, 0, 0, 0, 0.28);
  cairo_set_line_width (cr, 1);
  cairo_stroke (cr);
  return TRUE;
}

/* ------------------------------------------------------------------ Rechtsklick */
static gboolean deutsch (void)
{
  const char *namen[] = { "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG" };
  guint i;
  for (i = 0; i < G_N_ELEMENTS (namen); i++)
    {
      const char *w = g_getenv (namen[i]);
      if (w && *w) return g_str_has_prefix (w, "de");
    }
  return FALSE;
}

/* Text im Bild erkennen und in die Zwischenablage legen: macht boskoop-vorschau im Hintergrund, mit Mitteilung */
static void text_kopieren (GtkMenuItem *m, Foto *f)
{
  char *argv[] = { "boskoop-vorschau", "--text-kopieren", f->zwischen, NULL };
  (void) m;
  warten (f);
  if (!f->speicher_ok) f->speicher_ok = gdk_pixbuf_save (f->bild, f->zwischen, "png", NULL, NULL);
  g_spawn_async (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                 NULL, NULL, NULL, NULL);
}

static void menue_markieren (GtkMenuItem *m, Foto *f)
{
  (void) m;
  if (!geht_raus (f)) fertig (f, TRUE);
}

static void menue_zu (GtkWidget *m, Foto *f)
{
  (void) m;
  f->menue_offen = FALSE;
  if (!geht_raus (f)) uhr_stellen (f, NACH_MAUS_MS);
}

static void menue (Foto *f, GdkEventButton *e)
{
  GtkWidget *m = gtk_menu_new (), *p;
  gboolean de = deutsch ();
  p = gtk_menu_item_new_with_label (de ? "Text kopieren" : "Copy Text");
  g_signal_connect (p, "activate", G_CALLBACK (text_kopieren), f);
  gtk_menu_shell_append (GTK_MENU_SHELL (m), p);
  p = gtk_menu_item_new_with_label (de ? "Markieren" : "Markup");
  g_signal_connect (p, "activate", G_CALLBACK (menue_markieren), f);
  gtk_menu_shell_append (GTK_MENU_SHELL (m), p);
  g_signal_connect (m, "deactivate", G_CALLBACK (menue_zu), f);
  gtk_menu_attach_to_widget (GTK_MENU (m), f->flaeche, NULL);    /* verschwindet mit der Miniatur */
  gtk_widget_show_all (m);
  f->menue_offen = TRUE;
  uhr_stellen (f, 0);
  gtk_menu_popup_at_pointer (GTK_MENU (m), (GdkEvent *) e);
}

/* ------------------------------------------------------------------ Maus und Trackpad */
static gboolean druck (GtkWidget *w, GdkEventButton *e, Foto *f)
{
  (void) w;
  if (e->type == GDK_BUTTON_PRESS && e->button == 1)
    { f->gedrueckt = TRUE; f->druck_x = e->x_root; f->druck_y = e->y_root; }
  else if (e->type == GDK_BUTTON_PRESS && e->button == 3 && !f->gezogen && !geht_raus (f))
    { menue (f, e); return TRUE; }
  return FALSE;
}

static gboolean los (GtkWidget *w, GdkEventButton *e, Foto *f)
{
  (void) w;
  /* nur ein echter Klick oeffnet das Markieren: Taste 1, kaum bewegt, nicht gezogen, nicht beim Wegfahren */
  if (e->button == 1 && f->gedrueckt && !f->gezogen && !geht_raus (f) &&
      fabs (e->x_root - f->druck_x) < 6 && fabs (e->y_root - f->druck_y) < 6)
    fertig (f, TRUE);
  else
    f->gedrueckt = FALSE;
  return FALSE;
}

static gboolean rollen (GtkWidget *w, GdkEventScroll *e, Foto *f)
{
  double dx = 0, dy = 0;
  (void) w;
  if (f->gezogen || geht_raus (f)) return TRUE;
  if (e->direction == GDK_SCROLL_SMOOTH) { dx = e->delta_x; dy = e->delta_y; }
  else if (e->direction == GDK_SCROLL_RIGHT) dx = 1;
  else if (e->direction == GDK_SCROLL_LEFT) dx = -1;
  if (e->time - f->wisch_zeit > 400) f->wisch_x = 0;     /* neue Wischbewegung */
  f->wisch_zeit = e->time;
  if (fabs (dx) < fabs (dy) * 0.6) return TRUE;         /* senkrecht: nichts tun */
  f->wisch_x += dx;
  if (fabs (f->wisch_x) > 0.6) raus (f);
  return TRUE;
}

static gboolean rein_maus (GtkWidget *w, GdkEventCrossing *e, Foto *f)
{
  (void) w; (void) e;
  if (!f->gezogen && !geht_raus (f)) uhr_stellen (f, 0);
  return FALSE;
}

static gboolean raus_maus (GtkWidget *w, GdkEventCrossing *e, Foto *f)
{
  (void) w;
  if (e->detail == GDK_NOTIFY_INFERIOR || f->menue_offen) return FALSE;
  if (!f->gezogen && !geht_raus (f)) uhr_stellen (f, NACH_MAUS_MS);
  return FALSE;
}

/* ------------------------------------------------------------------ Ziehen */
enum { ZIEL_URI, ZIEL_BILD };

static void zieh_anfang (GtkWidget *w, GdkDragContext *c, Foto *f)
{
  int s = gtk_widget_get_scale_factor (w);
  GdkPixbuf *ik = verkleinern (f->bild, MAX (f->bb * s / 2, 8), MAX (f->bh * s / 2, 8));
  cairo_surface_t *fl = gdk_cairo_surface_create_from_pixbuf (ik, s, NULL);
  cairo_surface_set_device_offset (fl, -f->bb / 4.0 * s, -f->bh / 4.0 * s);
  gtk_drag_set_icon_surface (c, fl);
  cairo_surface_destroy (fl);
  g_object_unref (ik);
  f->gezogen = TRUE; f->drag_fehl = FALSE; f->gedrueckt = FALSE;
  uhr_stellen (f, 0);
  gtk_widget_queue_draw (f->flaeche);
}

static void zieh_daten (GtkWidget *w, GdkDragContext *c, GtkSelectionData *sel, guint info, guint t, Foto *f)
{
  char *uri, *uris[2];
  (void) w; (void) c; (void) t;
  if (info == ZIEL_BILD) { gtk_selection_data_set_pixbuf (sel, f->bild); return; }
  warten (f);
  if (!f->speicher_ok) f->speicher_ok = gdk_pixbuf_save (f->bild, f->zwischen, "png", NULL, NULL);
  uri = g_filename_to_uri (f->zwischen, NULL, NULL);
  uris[0] = uri; uris[1] = NULL;
  gtk_selection_data_set_uris (sel, uris);
  g_free (uri);
}

static gboolean zieh_fehl (GtkWidget *w, GdkDragContext *c, GtkDragResult r, Foto *f)
{
  (void) w; (void) c; (void) r;
  f->drag_fehl = TRUE;
  return TRUE;               /* kein Zurueckfliegen-Bild von GTK */
}

static void zieh_ende (GtkWidget *w, GdkDragContext *c, Foto *f)
{
  (void) w; (void) c;
  if (f->drag_fehl && !f->fertig)    /* nirgends abgelegt: Miniatur bleibt */
    {
      f->gezogen = FALSE;
      gtk_widget_queue_draw (f->flaeche);
      uhr_stellen (f, NACH_MAUS_MS);
      return;
    }
  /* kopiert: jetzt auch auf den Schreibtisch legen, ausser "Beim Wegziehen nicht behalten" (wie am Mac) */
  f->nur_gezogen = konf_ist ("ziehen", "verschieben");
  fertig (f, FALSE);
}

/* ------------------------------------------------------------------ Fenster */
static void zeigen (Foto *f)
{
  GdkScreen *sc;
  GdkDisplay *anz = gdk_display_get_default ();
  GdkMonitor *mon = gdk_display_get_primary_monitor (anz);
  GdkRectangle g;
  GdkPixbuf *kl;
  GtkTargetList *ziele;
  GtkWidget *win;
  cairo_rectangle_int_t ein;
  cairo_region_t *reg;
  int s;
  double m;

  win = f->win = gtk_window_new (GTK_WINDOW_TOPLEVEL);
  gtk_window_set_title (GTK_WINDOW (win), "Bildschirmfoto");
  gtk_window_set_decorated (GTK_WINDOW (win), FALSE);
  gtk_window_set_keep_above (GTK_WINDOW (win), TRUE);
  gtk_window_set_skip_taskbar_hint (GTK_WINDOW (win), TRUE);
  gtk_window_set_skip_pager_hint (GTK_WINDOW (win), TRUE);
  gtk_window_set_accept_focus (GTK_WINDOW (win), FALSE);
  gtk_window_set_focus_on_map (GTK_WINDOW (win), FALSE);
  gtk_window_set_type_hint (GTK_WINDOW (win), GDK_WINDOW_TYPE_HINT_NOTIFICATION);
  gtk_window_stick (GTK_WINDOW (win));
  sc = gtk_widget_get_screen (win);
  rund = gdk_screen_get_rgba_visual (sc) && gdk_screen_is_composited (sc);
  if (rund) gtk_widget_set_visual (win, gdk_screen_get_rgba_visual (sc));
  gtk_widget_set_app_paintable (win, TRUE);

  if (!mon) mon = gdk_display_get_monitor (anz, 0);
  gdk_monitor_get_workarea (mon, &g);
  s = gdk_monitor_get_scale_factor (mon);
  m = (double) LANG_SEITE / MAX (gdk_pixbuf_get_width (f->bild), gdk_pixbuf_get_height (f->bild));
  f->bb = MAX ((int) (gdk_pixbuf_get_width (f->bild) * m), 40);
  f->bh = MAX ((int) (gdk_pixbuf_get_height (f->bild) * m), 40);
  kl = verkleinern (f->bild, f->bb * s, f->bh * s);
  f->klein = gdk_cairo_surface_create_from_pixbuf (kl, s, NULL);
  g_object_unref (kl);

  /* mit Fenstereffekten reicht das Fenster bis zum rechten Rand: dorthin faehrt die Miniatur raus */
  f->fb = f->bb + 2 * RAND + (rund ? ABSTAND : 0);
  f->fh = f->bh + 2 * RAND;
  gtk_window_set_default_size (GTK_WINDOW (win), f->fb, f->fh);
  gtk_window_set_resizable (GTK_WINDOW (win), FALSE);
  gtk_widget_set_size_request (win, f->fb, f->fh);
  gtk_window_move (GTK_WINDOW (win), g.x + g.width - f->bb - 2 * RAND - ABSTAND, g.y + g.height - f->fh - ABSTAND);

  f->flaeche = gtk_drawing_area_new ();
  gtk_widget_add_events (f->flaeche, GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK | GDK_ENTER_NOTIFY_MASK |
                         GDK_LEAVE_NOTIFY_MASK | GDK_SCROLL_MASK | GDK_SMOOTH_SCROLL_MASK);
  g_signal_connect (f->flaeche, "draw", G_CALLBACK (malen), f);
  g_signal_connect (f->flaeche, "button-press-event", G_CALLBACK (druck), f);
  g_signal_connect (f->flaeche, "button-release-event", G_CALLBACK (los), f);
  g_signal_connect (f->flaeche, "scroll-event", G_CALLBACK (rollen), f);
  g_signal_connect (f->flaeche, "enter-notify-event", G_CALLBACK (rein_maus), f);
  g_signal_connect (f->flaeche, "leave-notify-event", G_CALLBACK (raus_maus), f);
  gtk_drag_source_set (f->flaeche, GDK_BUTTON1_MASK, NULL, 0, GDK_ACTION_COPY);
  ziele = gtk_target_list_new (NULL, 0);
  gtk_target_list_add_uri_targets (ziele, ZIEL_URI);
  /* Nur PNG anbieten, wie der Mac (Datei + PNG). Mit allen schreibbaren
     Bildformaten (gtk_target_list_add_image_targets: bmp, ico, jpeg, tiff,
     webp, audio/x-riff ... 15 Stueck) holt Chromium/Electron beim Drueberziehen
     JEDES Format ab, und die Claude-App (Electron 45) stuerzt dabei ab. */
  gtk_target_list_add (ziele, gdk_atom_intern_static_string ("image/png"), 0, ZIEL_BILD);
  gtk_drag_source_set_target_list (f->flaeche, ziele);
  gtk_target_list_unref (ziele);
  g_signal_connect (f->flaeche, "drag-begin", G_CALLBACK (zieh_anfang), f);
  g_signal_connect (f->flaeche, "drag-data-get", G_CALLBACK (zieh_daten), f);
  g_signal_connect (f->flaeche, "drag-failed", G_CALLBACK (zieh_fehl), f);
  g_signal_connect (f->flaeche, "drag-end", G_CALLBACK (zieh_ende), f);
  gtk_container_add (GTK_CONTAINER (win), f->flaeche);
  g_signal_connect (win, "delete-event", G_CALLBACK (gtk_true), NULL);

  gtk_widget_realize (win);
  ein.x = 0; ein.y = 0; ein.width = f->bb + 2 * RAND; ein.height = f->fh;   /* rechter Streifen laesst Klicks durch */
  reg = cairo_region_create_rectangle (&ein);
  gdk_window_input_shape_combine_region (gtk_widget_get_window (win), reg, 0, 0);
  cairo_region_destroy (reg);
  f->versatz = rund ? 1 : 0;
  gtk_widget_show_all (win);
  if (rund) bewegen (f, 0, FALSE);
  uhr_stellen (f, ZEIT_MS);
}

/* ------------------------------------------------------------------ ein Foto */
static gboolean konf_ist (const char *schluessel, const char *wert);
static gboolean miniatur_aus (void) { return konf_ist ("miniatur", "aus"); }

static gboolean konf_ist (const char *schluessel, const char *wert)
{
  char *pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "aufnahme.conf", NULL), *inhalt = NULL;
  gboolean aus = FALSE;
  if (g_file_get_contents (pfad, &inhalt, NULL, NULL))
    {
      char **zeilen = g_strsplit (inhalt, "\n", -1), **z;
      for (z = zeilen; *z; z++)
        {
          char *k = g_strconcat (schluessel, "=", NULL);
          if (g_str_has_prefix (g_strstrip (*z), k)) aus = strcmp (*z + strlen (k), wert) == 0;
          g_free (k);
        }
      g_strfreev (zeilen);
    }
  g_free (inhalt); g_free (pfad);
  return aus;
}

static void ton (void)
{
  char *argv[] = { "boskoop-ton", "screen-capture", NULL };
  g_spawn_async (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                 NULL, NULL, NULL, NULL);
}

/* quelle == NULL: ganzen Bildschirm fotografieren.  Gibt FALSE zurueck, wenn es kein Bild gab. */
static gboolean foto (const char *quelle, const char *ziel)
{
  static int nr;
  Foto *f;
  GdkPixbuf *pb;
  char *ordner, *b, *name;
  if (jetzt)                     /* altes Vorschaubild sofort ablegen: sonst waere es mit auf dem Bild */
    {
      fertig (jetzt, FALSE);
      if (!quelle)
        {
          gdk_display_sync (gdk_display_get_default ());
          g_usleep (90000);      /* Fenstermanager malt ohne die alte Miniatur neu */
        }
    }
  if (quelle)
    {
      pb = gdk_pixbuf_new_from_file (quelle, NULL);
      if (pb) g_unlink (quelle);
    }
  else
    pb = bildschirm (GDK_DISPLAY_XDISPLAY (gdk_display_get_default ()));
  if (!pb) return FALSE;
  ton ();
  f = g_new0 (Foto, 1);
  f->bild = pb;
  f->ziel = g_canonicalize_filename (ziel, NULL);
  name = g_strdup_printf ("%d-%ld-%d", (int) getpid (), (long) time (NULL), nr++);
  ordner = g_build_filename (cache, name, NULL);
  g_mkdir_with_parents (ordner, 0700);
  b = g_path_get_basename (f->ziel);
  f->zwischen = g_build_filename (ordner, b, NULL);
  g_free (b); g_free (ordner); g_free (name);

  if (miniatur_aus ())
    {
      speichern (f);
      ablegen (f);
      f->fertig = TRUE;
      frei (f);
      if (!dienst) gtk_main_quit ();
      return TRUE;
    }
  f->speicher = g_thread_new ("speichern", speichern, f);
  jetzt = f;
  zeigen (f);
  return TRUE;
}

/* ------------------------------------------------------------------ Dienst und Auftraege */
static char *sockelpfad (void)
{
  char *ordner = g_build_filename (g_get_user_runtime_dir (), "boskoop", NULL);
  char *p;
  g_mkdir_with_parents (ordner, 0700);
  p = g_build_filename (ordner, "miniatur.sock", NULL);
  g_free (ordner);
  return p;
}

static int verbinden (const char *pfad)
{
  struct sockaddr_un a;
  int s = socket (AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
  if (s < 0) return -1;
  memset (&a, 0, sizeof a);
  a.sun_family = AF_UNIX;
  g_strlcpy (a.sun_path, pfad, sizeof a.sun_path);
  if (connect (s, (struct sockaddr *) &a, sizeof a) < 0) { close (s); return -1; }
  return s;
}

/* Auftrag: "ganz\tZIEL\n" oder "bild\tQUELLE\tZIEL\n"; Antwort "ok\n" oder "nein\n" */
static gboolean auftrag (gint fd, GIOCondition c, gpointer _u)
{
  char puffer[8192];
  size_t n = 0;
  ssize_t r;
  gboolean ok = FALSE;
  int k = accept4 (fd, NULL, NULL, SOCK_CLOEXEC);
  (void) c; (void) _u;
  if (k < 0) return G_SOURCE_CONTINUE;
  while (n < sizeof puffer - 1 && (r = read (k, puffer + n, sizeof puffer - 1 - n)) > 0)
    {
      n += (size_t) r;
      if (memchr (puffer, '\n', n)) break;
    }
  puffer[n] = 0;
  {
    char **t = g_strsplit (g_strchomp (puffer), "\t", -1);
    guint z = g_strv_length (t);
    if (z == 2 && strcmp (t[0], "ganz") == 0) ok = foto (NULL, t[1]);
    else if (z == 3 && strcmp (t[0], "bild") == 0) ok = foto (t[1], t[2]);
    g_strfreev (t);
  }
  if (write (k, ok ? "ok\n" : "nein\n", ok ? 3 : 5) < 0) { /* Auftraggeber schon weg: egal */ }
  close (k);
  return G_SOURCE_CONTINUE;
}

static int dienst_starten (void)
{
  char *pfad = sockelpfad ();
  struct sockaddr_un a;
  int s = verbinden (pfad);
  if (s >= 0) { close (s); g_free (pfad); return 1; }          /* laeuft schon */
  s = socket (AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
  memset (&a, 0, sizeof a);
  a.sun_family = AF_UNIX;
  g_strlcpy (a.sun_path, pfad, sizeof a.sun_path);
  g_unlink (pfad);
  if (s < 0 || bind (s, (struct sockaddr *) &a, sizeof a) < 0 || listen (s, 4) < 0)
    { g_free (pfad); return 2; }
  g_unix_fd_add (s, G_IO_IN, auftrag, NULL);
  g_free (pfad);
  return 0;
}

/* Auftrag an den Dienst schicken; laeuft keiner, einen starten.  TRUE = erledigt. */
static gboolean schicken (char **argv, int argc)
{
  char *pfad = sockelpfad (), *zeile, antwort[8] = "";
  int s = verbinden (pfad), i;
  ssize_t r;
  if (s < 0)
    {
      char *self = g_file_read_link ("/proc/self/exe", NULL);
      char *dargv[] = { self ? self : "boskoop-miniatur", "--dienst", NULL };
      g_spawn_async (NULL, dargv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                     NULL, NULL, NULL, NULL);
      g_free (self);
      for (i = 0; i < 150 && (s = verbinden (pfad)) < 0; i++) g_usleep (20000);   /* bis 3 s */
    }
  g_free (pfad);
  if (s < 0) return FALSE;
  {
    char *z = g_canonicalize_filename (argc == 3 ? argv[2] : argv[3], NULL);
    if (argc == 3) zeile = g_strdup_printf ("ganz\t%s\n", z);
    else
      {
        char *q = g_canonicalize_filename (argv[2], NULL);
        zeile = g_strdup_printf ("bild\t%s\t%s\n", q, z);
        g_free (q);
      }
    g_free (z);
  }
  r = write (s, zeile, strlen (zeile));
  g_free (zeile);
  if (r > 0) r = read (s, antwort, sizeof antwort - 1);
  close (s);
  return r > 0 && strncmp (antwort, "ok", 2) == 0;
}

int main (int argc, char **argv)
{
  gboolean ganz = argc == 3 && strcmp (argv[1], "--ganz") == 0;
  gboolean datei = argc == 4 && strcmp (argv[1], "--bild") == 0;
  dienst = argc == 2 && strcmp (argv[1], "--dienst") == 0;
  if (!ganz && !datei && !dienst)
    {
      fprintf (stderr, "Aufruf: boskoop-miniatur --ganz ZIEL.png | --bild QUELLE ZIEL.png | --dienst\n");
      return 1;
    }
  signal (SIGPIPE, SIG_IGN);
  if (!dienst)
    {
      if (strchr (argv[argc - 1], '\t') || strchr (argv[argc - 1], '\n') || (datei && (strchr (argv[2], '\t') || strchr (argv[2], '\n'))))
        return 1;
      return schicken (argv, argc) ? 0 : 2;
    }

  gtk_init (&argc, &argv);
  cache = g_build_filename (g_get_user_cache_dir (), "boskoop", "bildschirmfoto", NULL);
  g_mkdir_with_parents (cache, 0700);
  aufraeumen ();
  switch (dienst_starten ())
    {
    case 1: return 0;            /* es laeuft schon einer */
    case 2: return 2;
    }
  g_unix_signal_add (SIGTERM, (GSourceFunc) gtk_main_quit, NULL);
  g_unix_signal_add (SIGINT, (GSourceFunc) gtk_main_quit, NULL);
  gtk_main ();
  if (jetzt) ablegen (jetzt);    /* beim Abmelden: das Bild nicht verlieren */
  {
    char *p = sockelpfad ();
    g_unlink (p);
    g_free (p);
  }
  return 0;
}
