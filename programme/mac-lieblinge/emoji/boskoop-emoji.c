/* boskoop-emoji: Emoji-Auswahl wie am Mac (⌃⌘ Leertaste).  Kleines Fenster beim Mauszeiger, Suche auf
 * Deutsch und Englisch, zuletzt benutzte zuerst.  Klick oder ⏎ tippt das Emoji in das Fenster, das
 * vorher vorne war (die Zwischenablage bleibt unberuehrt).  Esc schliesst.
 *   boskoop-emoji --tippen TEXT   tippt TEXT ins vordere Fenster (benutzt das Diktieren)
 * Daten: /usr/share/boskoop/emoji.tsv (aus den Unicode-Daten, siehe daten-bauen.py)
 * Bauen: cc -O2 -o boskoop-emoji boskoop-emoji.c $(pkg-config --cflags --libs gtk+-3.0 x11 xtst) */
#include <gtk/gtk.h>
#include <gdk/gdkx.h>
#include <glib/gi18n.h>
#include <locale.h>
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/extensions/XTest.h>
#include <X11/keysym.h>
#include <atspi/atspi.h>
#include "../zentrale/overlay.h"

#define ZELLE 38
#define SPALTEN 9
#define KOPF 26
#define ZULETZT_MAX 18

typedef struct { int gruppe; char *zeichen, *de, *en, *de_name, *en_name; } Emoji;

static GPtrArray *alle;            /* Emoji* */
static GPtrArray *zuletzt;         /* char* */
static GPtrArray *zeilen_inhalt;   /* gezeigte Eintraege: Emoji* oder NULL fuer Ueberschrift */
static GtkWidget *fenster, *suche, *flaeche, *rollen, *name_label;
static int gewaehlt = -1, unter_maus = -1;
static Window vorher;
static gboolean deutsch;

/* Ueberschriften: Gruppe -1 = zuletzt benutzt */
static const char *gruppen_namen[] = { N_("Smileys & Emotionen"), N_("Menschen & Körper"), N_("Tiere & Natur"),
                                       N_("Essen & Trinken"), N_("Reisen & Orte"), N_("Aktivitäten"), N_("Objekte"),
                                       N_("Symbole"), N_("Flaggen") };
static const char *gruppen_zeichen[] = { "😀", "🧑", "🐻", "🍔", "🚗", "⚽", "💡", "❤️", "🏁" };

/* Layout: Liste von Bloecken (Ueberschrift + Emoji), berechnet beim Fuellen */
typedef struct { int y, gruppe; GPtrArray *eintraege; } Block;
static GPtrArray *bloecke;

static gchar *
zuletzt_pfad (void)
{
  return g_build_filename (g_get_user_data_dir (), "boskoop", "emoji-zuletzt", NULL);
}

/* Name bis zum ersten "|", erster Buchstabe gross (wie am Mac) */
static gchar *
gross_anfang (const char *f)
{
  gchar *n = g_strndup (f, strcspn (f, "|"));
  if (!*n) return n;
  gchar *rest = g_utf8_next_char (n);
  gchar *erst = g_utf8_strup (n, rest - n);
  gchar *r = g_strconcat (erst, rest, NULL);
  g_free (erst); g_free (n);
  return r;
}

static void
daten_laden (void)
{
  const char *orte[] = { g_getenv ("BOSKOOP_EMOJI"), "/usr/share/boskoop/emoji.tsv", "emoji.tsv", NULL };
  gchar *t = NULL;
  alle = g_ptr_array_new ();
  zuletzt = g_ptr_array_new_with_free_func (g_free);
  for (int i = 0; i < 3 && !t; i++)
    if (orte[i]) g_file_get_contents (orte[i], &t, NULL, NULL);
  if (!t) return;
  gchar **z = g_strsplit (t, "\n", -1);
  for (int i = 0; z[i]; i++)
    {
      gchar **f = g_strsplit (z[i], "\t", 4);
      if (g_strv_length (f) == 4)
        {
          Emoji *e = g_new0 (Emoji, 1);
          e->gruppe = atoi (f[0]);
          e->zeichen = g_strdup (f[1]);
          e->de = g_utf8_casefold (f[2], -1);
          e->en = g_utf8_casefold (f[3], -1);
          e->de_name = gross_anfang (f[2]);
          e->en_name = gross_anfang (f[3]);
          g_ptr_array_add (alle, e);
        }
      g_strfreev (f);
    }
  g_strfreev (z);
  g_free (t);
  gchar *p = zuletzt_pfad (), *zl = NULL;
  if (g_file_get_contents (p, &zl, NULL, NULL))
    {
      gchar **zz = g_strsplit (zl, "\n", -1);
      for (int i = 0; zz[i] && zuletzt->len < ZULETZT_MAX; i++)
        if (*zz[i]) g_ptr_array_add (zuletzt, g_strdup (zz[i]));
      g_strfreev (zz);
    }
  g_free (p); g_free (zl);
}

static void
zuletzt_merken (const char *e)
{
  for (guint i = 0; i < zuletzt->len; i++)
    if (!strcmp (zuletzt->pdata[i], e)) { g_ptr_array_remove_index (zuletzt, i); break; }
  g_ptr_array_insert (zuletzt, 0, g_strdup (e));
  while (zuletzt->len > ZULETZT_MAX) g_ptr_array_remove_index (zuletzt, zuletzt->len - 1);
  GString *s = g_string_new (NULL);
  for (guint i = 0; i < zuletzt->len; i++) g_string_append_printf (s, "%s\n", (char *) zuletzt->pdata[i]);
  gchar *p = zuletzt_pfad (), *d = g_path_get_dirname (p);
  g_mkdir_with_parents (d, 0755);
  g_file_set_contents (p, s->str, -1, NULL);
  g_free (p); g_free (d); g_string_free (s, TRUE);
}

static const char *
name_von (Emoji *e)
{
  return deutsch ? e->de_name : e->en_name;
}

/* passt jedes Suchwort auf Namen oder Stichwort (Deutsch oder Englisch)? */
static gboolean
passt (Emoji *e, gchar **woerter)
{
  for (int i = 0; woerter[i]; i++)
    if (*woerter[i] && !strstr (e->de, woerter[i]) && !strstr (e->en, woerter[i])) return FALSE;
  return TRUE;
}

/* steht w am Wortanfang in t (bis zum Ende oder bis "ende")? */
static gboolean
wortanfang (const char *t, const char *ende, const char *w)
{
  for (const char *p = strstr (t, w); p && (!ende || p < ende); p = strstr (p + 1, w))
    if (p == t || p[-1] == ' ' || p[-1] == '|' || p[-1] == '-') return TRUE;
  return FALSE;
}

/* Rang fuer die Reihenfolge: 0 = im Namen am Wortanfang ("roter Apfel"), 1 = Stichwort beginnt so
   ("Apfelsine"), 2 = irgendwo darin. Sonst kam bei "apfel" zuerst die Mandarine. */
static int
rang (Emoji *e, const char *w)
{
  if (!w || !*w) return 2;
  const char *dn = strchr (e->de, '|'), *en = strchr (e->en, '|');
  if (wortanfang (e->de, dn, w) || wortanfang (e->en, en, w)) return 0;
  if (wortanfang (e->de, NULL, w) || wortanfang (e->en, NULL, w)) return 1;
  return 2;
}

static Emoji *
finde (const char *zeichen)
{
  for (guint i = 0; i < alle->len; i++)
    if (!strcmp (((Emoji *) alle->pdata[i])->zeichen, zeichen)) return alle->pdata[i];
  return NULL;
}

static void
fuellen (void)
{
  if (bloecke) g_ptr_array_free (bloecke, TRUE);
  bloecke = g_ptr_array_new ();
  g_ptr_array_set_free_func (bloecke, NULL);
  if (zeilen_inhalt) g_ptr_array_free (zeilen_inhalt, TRUE);
  zeilen_inhalt = g_ptr_array_new ();
  const char *text = gtk_entry_get_text (GTK_ENTRY (suche));
  gchar *klein = g_utf8_casefold (text, -1);
  gchar **woerter = g_strsplit (g_strstrip (klein), " ", -1);
  int y = 0;
  if (*klein)
    {
      Block *b = g_new0 (Block, 1);
      b->gruppe = -2; b->y = y; b->eintraege = g_ptr_array_new ();
      for (int r = 0; r < 3; r++)
        for (guint i = 0; i < alle->len; i++)
          if (passt (alle->pdata[i], woerter) && rang (alle->pdata[i], woerter[0]) == r)
            g_ptr_array_add (b->eintraege, alle->pdata[i]);
      g_ptr_array_add (bloecke, b);
      y += KOPF + ((b->eintraege->len + SPALTEN - 1) / SPALTEN) * ZELLE;
    }
  else
    {
      for (int g = -1; g < 9; g++)
        {
          Block *b = g_new0 (Block, 1);
          b->gruppe = g; b->y = y; b->eintraege = g_ptr_array_new ();
          if (g == -1)
            {
              for (guint i = 0; i < zuletzt->len; i++)
                {
                  Emoji *e = finde (zuletzt->pdata[i]);
                  if (e) g_ptr_array_add (b->eintraege, e);
                }
            }
          else
            for (guint i = 0; i < alle->len; i++)
              if (((Emoji *) alle->pdata[i])->gruppe == g) g_ptr_array_add (b->eintraege, alle->pdata[i]);
          if (!b->eintraege->len) { g_ptr_array_free (b->eintraege, TRUE); g_free (b); continue; }
          g_ptr_array_add (bloecke, b);
          y += KOPF + ((b->eintraege->len + SPALTEN - 1) / SPALTEN) * ZELLE;
        }
    }
  for (guint i = 0; i < bloecke->len; i++)
    {
      Block *b = bloecke->pdata[i];
      for (guint j = 0; j < b->eintraege->len; j++) g_ptr_array_add (zeilen_inhalt, b->eintraege->pdata[j]);
    }
  g_strfreev (woerter);
  g_free (klein);
  gtk_widget_set_size_request (flaeche, SPALTEN * ZELLE, MAX (y, 10));
  gewaehlt = zeilen_inhalt->len ? 0 : -1;
  gtk_widget_queue_draw (flaeche);
}

/* Index -> Position */
static gboolean
zelle_von (int index, int *x, int *y)
{
  int n = 0;
  for (guint i = 0; bloecke && i < bloecke->len; i++)
    {
      Block *b = bloecke->pdata[i];
      if (index < n + (int) b->eintraege->len)
        {
          int k = index - n;
          *x = (k % SPALTEN) * ZELLE;
          *y = b->y + KOPF + (k / SPALTEN) * ZELLE;
          return TRUE;
        }
      n += b->eintraege->len;
    }
  return FALSE;
}

static int
index_bei (double px, double py)
{
  int n = 0;
  for (guint i = 0; bloecke && i < bloecke->len; i++)
    {
      Block *b = bloecke->pdata[i];
      int zeilen = (b->eintraege->len + SPALTEN - 1) / SPALTEN;
      if (py >= b->y + KOPF && py < b->y + KOPF + zeilen * ZELLE)
        {
          int k = ((int) (py - b->y - KOPF) / ZELLE) * SPALTEN + (int) px / ZELLE;
          if (px < SPALTEN * ZELLE && k < (int) b->eintraege->len) return n + k;
          return -1;
        }
      n += b->eintraege->len;
    }
  return -1;
}

static void
name_zeigen (int i)
{
  if (i >= 0 && i < (int) zeilen_inhalt->len) gtk_label_set_text (GTK_LABEL (name_label), name_von (zeilen_inhalt->pdata[i]));
  else gtk_label_set_text (GTK_LABEL (name_label), "");
}

static gboolean
zeichnen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  (void) u;
  GdkRectangle clip;
  gdk_cairo_get_clip_rectangle (cr, &clip);
  PangoLayout *pl = gtk_widget_create_pango_layout (w, NULL);
  PangoFontDescription *gross = pango_font_description_from_string ("Noto Color Emoji 19");
  PangoFontDescription *kopf = pango_font_description_from_string ("Sans Bold 9");
  GdkRGBA akzent = { 0.25, 0.5, 0.95, 1 };
  GtkStyleContext *sc = gtk_widget_get_style_context (w);
  gtk_style_context_lookup_color (sc, "theme_selected_bg_color", &akzent);
  int n = 0;
  for (guint i = 0; i < bloecke->len; i++)
    {
      Block *b = bloecke->pdata[i];
      int zeilen = (b->eintraege->len + SPALTEN - 1) / SPALTEN;
      int hoehe = KOPF + zeilen * ZELLE;
      if (b->y + hoehe < clip.y || b->y > clip.y + clip.height) { n += b->eintraege->len; continue; }
      const char *t = b->gruppe == -1 ? _("Häufig benutzt") : b->gruppe == -2 ? _("Suchergebnisse") : _(gruppen_namen[b->gruppe]);
      pango_layout_set_font_description (pl, kopf);
      pango_layout_set_text (pl, t, -1);
      cairo_set_source_rgba (cr, 1, 1, 1, 0.55);
      cairo_move_to (cr, 6, b->y + 7);
      pango_cairo_show_layout (cr, pl);
      pango_layout_set_font_description (pl, gross);
      for (guint j = 0; j < b->eintraege->len; j++, n++)
        {
          int x = (j % SPALTEN) * ZELLE, y = b->y + KOPF + (j / SPALTEN) * ZELLE;
          if (y + ZELLE < clip.y || y > clip.y + clip.height) continue;
          if (n == gewaehlt || n == unter_maus)
            {
              double r = 7;
              cairo_new_sub_path (cr);
              cairo_arc (cr, x + ZELLE - r - 1, y + r + 1, r, -G_PI / 2, 0);
              cairo_arc (cr, x + ZELLE - r - 1, y + ZELLE - r - 1, r, 0, G_PI / 2);
              cairo_arc (cr, x + r + 1, y + ZELLE - r - 1, r, G_PI / 2, G_PI);
              cairo_arc (cr, x + r + 1, y + r + 1, r, G_PI, 3 * G_PI / 2);
              cairo_close_path (cr);
              if (n == gewaehlt) gdk_cairo_set_source_rgba (cr, &akzent);
              else cairo_set_source_rgba (cr, 1, 1, 1, 0.12);
              cairo_fill (cr);
            }
          pango_layout_set_text (pl, ((Emoji *) b->eintraege->pdata[j])->zeichen, -1);
          int bw, bh;
          pango_layout_get_pixel_size (pl, &bw, &bh);
          cairo_set_source_rgb (cr, 1, 1, 1);
          cairo_move_to (cr, x + (ZELLE - bw) / 2.0, y + (ZELLE - bh) / 2.0);
          pango_cairo_show_layout (cr, pl);
        }
    }
  if (!zeilen_inhalt->len)
    {
      pango_layout_set_font_description (pl, kopf);
      pango_layout_set_text (pl, _("Keine Emoji gefunden"), -1);
      cairo_set_source_rgba (cr, 1, 1, 1, 0.6);
      cairo_move_to (cr, 8, 10);
      pango_cairo_show_layout (cr, pl);
    }
  pango_font_description_free (gross);
  pango_font_description_free (kopf);
  g_object_unref (pl);
  return FALSE;
}

static void
sichtbar_machen (int i)
{
  int x, y;
  if (!zelle_von (i, &x, &y)) return;
  GtkAdjustment *a = gtk_scrolled_window_get_vadjustment (GTK_SCROLLED_WINDOW (rollen));
  double v = gtk_adjustment_get_value (a), h = gtk_adjustment_get_page_size (a);
  if (y < v + KOPF) gtk_adjustment_set_value (a, MAX (0, y - KOPF));
  else if (y + ZELLE > v + h) gtk_adjustment_set_value (a, y + ZELLE - h);
}

/* ---------- Eintippen ins vorherige Fenster (XTest, Zwischenablage bleibt) ---------- */
static void
eintippen (Display *d, const char *text)
{
  int min, max, pro;
  XDisplayKeycodes (d, &min, &max);
  KeySym *map = XGetKeyboardMapping (d, min, max - min + 1, &pro);
  int frei = 0;
  for (int k = max; k >= min && !frei; k--)
    {
      gboolean leer = TRUE;
      for (int j = 0; j < pro; j++) if (map[(k - min) * pro + j] != NoSymbol) leer = FALSE;
      if (leer) frei = k;
    }
  XFree (map);
  if (!frei) return;
  for (const char *p = text; *p; p = g_utf8_next_char (p))
    {
      gunichar c = g_utf8_get_char (p);
      KeySym ks[2];
      ks[0] = ks[1] = c == '\n' ? XK_Return : c == '\t' ? XK_Tab : c < 0x100 ? (KeySym) c : 0x01000000 + c;
      XChangeKeyboardMapping (d, frei, 2, ks, 1);
      XSync (d, False);
      g_usleep (12000);
      XTestFakeKeyEvent (d, frei, True, CurrentTime);
      XTestFakeKeyEvent (d, frei, False, CurrentTime);
      XSync (d, False);
      g_usleep (12000);
    }
  /* Taste wieder frei machen, aber erst wenn das Programm die Eingabe gelesen hat */
  g_usleep (60000);
  KeySym leer[2] = { NoSymbol, NoSymbol };
  XChangeKeyboardMapping (d, frei, 2, leer, 1);
  XSync (d, False);
}

static void
aktivieren_fenster (Display *d, Window w)
{
  XEvent e = { 0 };
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.message_type = XInternAtom (d, "_NET_ACTIVE_WINDOW", False);
  e.xclient.format = 32;
  e.xclient.data.l[0] = 2;
  e.xclient.data.l[1] = CurrentTime;
  XSendEvent (d, DefaultRootWindow (d), False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
  XFlush (d);
}

static void
waehlen (int i)
{
  if (i < 0 || i >= (int) zeilen_inhalt->len) return;
  gchar *e = g_strdup (((Emoji *) zeilen_inhalt->pdata[i])->zeichen);
  zuletzt_merken (e);
  overlay_loslassen (fenster);
  gtk_widget_hide (fenster);
  while (gtk_events_pending ()) gtk_main_iteration ();
  Display *d = XOpenDisplay (NULL);
  if (d)
    {
      if (vorher) aktivieren_fenster (d, vorher);
      g_usleep (150000);
      eintippen (d, e);
      XCloseDisplay (d);
    }
  g_free (e);
  gtk_widget_destroy (fenster);
}

static Window
aktives_fenster (void)
{
  Display *d = XOpenDisplay (NULL);
  Window w = None;
  if (!d) return None;
  Atom t; int f; unsigned long n, r; unsigned char *p = NULL;
  if (XGetWindowProperty (d, DefaultRootWindow (d), XInternAtom (d, "_NET_ACTIVE_WINDOW", False), 0, 1, False, XA_WINDOW,
                          &t, &f, &n, &r, &p) == Success && p && n)
    w = *(Window *) p;
  if (p) XFree (p);
  XCloseDisplay (d);
  return w;
}

/* ---------- Ereignisse ---------- */
static gboolean
maus_bewegt (GtkWidget *w, GdkEventMotion *e, gpointer u)
{
  (void) w; (void) u;
  int i = index_bei (e->x, e->y);
  if (i != unter_maus) { unter_maus = i; name_zeigen (i >= 0 ? i : gewaehlt); gtk_widget_queue_draw (flaeche); }
  return FALSE;
}

static gboolean
maus_klick (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) w; (void) u;
  if (e->button == 1 && e->type == GDK_BUTTON_PRESS) waehlen (index_bei (e->x, e->y));
  return TRUE;
}

static gboolean
taste (GtkWidget *w, GdkEventKey *e, gpointer u)
{
  (void) w; (void) u;
  int n = zeilen_inhalt ? zeilen_inhalt->len : 0, neu = gewaehlt;
  switch (e->keyval)
    {
    case GDK_KEY_Escape: gtk_widget_destroy (fenster); return TRUE;
    case GDK_KEY_Return: case GDK_KEY_KP_Enter: waehlen (gewaehlt); return TRUE;
    case GDK_KEY_Right: if (!gtk_entry_get_text_length (GTK_ENTRY (suche)) || gewaehlt >= 0) neu++; else return FALSE; break;
    case GDK_KEY_Left: if (!gtk_entry_get_text_length (GTK_ENTRY (suche)) || gewaehlt >= 0) neu--; else return FALSE; break;
    case GDK_KEY_Down: neu += SPALTEN; break;
    case GDK_KEY_Up: neu -= SPALTEN; break;
    default: return FALSE;
    }
  if (n) { gewaehlt = CLAMP (neu, 0, n - 1); sichtbar_machen (gewaehlt); name_zeigen (gewaehlt); gtk_widget_queue_draw (flaeche); }
  return TRUE;
}

static void
suche_geaendert (GtkEditable *e, gpointer u)
{
  (void) e; (void) u;
  fuellen ();
  gtk_adjustment_set_value (gtk_scrolled_window_get_vadjustment (GTK_SCROLLED_WINDOW (rollen)), 0);
  name_zeigen (gewaehlt);
}

static void
springen (GtkButton *b, gpointer u)
{
  (void) b;
  int g = GPOINTER_TO_INT (u);
  if (gtk_entry_get_text_length (GTK_ENTRY (suche))) gtk_entry_set_text (GTK_ENTRY (suche), "");
  for (guint i = 0; i < bloecke->len; i++)
    if (((Block *) bloecke->pdata[i])->gruppe == g)
      gtk_adjustment_set_value (gtk_scrolled_window_get_vadjustment (GTK_SCROLLED_WINDOW (rollen)), ((Block *) bloecke->pdata[i])->y);
}


/* ---------- Schreibmarke ueber AT-SPI (Barrierefreiheit) finden ---------- */
/* Fenster-PID des aktiven Fensters (vorher) */
static int
pid_von (Window w)
{
  Display *d = XOpenDisplay (NULL);
  int pid = 0;
  if (!d || w == None) { if (d) XCloseDisplay (d); return 0; }
  Atom a = XInternAtom (d, "_NET_WM_PID", True), t;
  int f; unsigned long n, rest; unsigned char *p = NULL;
  if (a != None && XGetWindowProperty (d, w, a, 0, 1, False, XA_CARDINAL, &t, &f, &n, &rest, &p) == Success && p && n)
    pid = (int) *(unsigned long *) p;
  if (p) XFree (p);
  XCloseDisplay (d);
  return pid;
}

static gboolean
marke_im (AtspiAccessible *fokus, GdkRectangle *m)
{
  gboolean ok = FALSE;
  AtspiText *t = atspi_accessible_get_text_iface (fokus);
  if (t)
    {
      gint o = atspi_text_get_caret_offset (t, NULL);
      for (int v = 0; v < 2 && !ok && o - v >= 0; v++)
        {
          AtspiRect *e = atspi_text_get_character_extents (t, o - v, ATSPI_COORD_TYPE_SCREEN, NULL);
          if (e && e->height > 0 && (e->x || e->y))
            {
              m->x = e->x + (v ? e->width : 0); m->y = e->y; m->width = 2; m->height = e->height;
              ok = TRUE;
            }
          g_free (e);
        }
      g_object_unref (t);
    }
  if (!ok)        /* Feld ohne Zeichen: das ganze Feld */
    {
      AtspiComponent *c = atspi_accessible_get_component_iface (fokus);
      if (c)
        {
          AtspiRect *e = atspi_component_get_extents (c, ATSPI_COORD_TYPE_SCREEN, NULL);
          if (e && e->width > 0 && e->height > 0 && e->height < 200)
            { m->x = e->x + 4; m->y = e->y; m->width = 2; m->height = e->height; ok = TRUE; }
          g_free (e);
          g_object_unref (c);
        }
    }
  return ok;
}

static gboolean
schreibmarke (GdkRectangle *m)
{
  int pid = pid_von (vorher);
  if (!pid || atspi_init () < 0) return FALSE;
  atspi_set_timeout (250, 1000);
  gboolean ok = FALSE;
  AtspiAccessible *desk = atspi_get_desktop (0);
  gint n = desk ? atspi_accessible_get_child_count (desk, NULL) : 0;
  for (gint i = 0; i < n && !ok; i++)
    {
      AtspiAccessible *app = atspi_accessible_get_child_at_index (desk, i, NULL);
      if (!app) continue;
      if ((int) atspi_accessible_get_process_id (app, NULL) == pid)
        {
          AtspiStateSet *zust = atspi_state_set_new (NULL);
          atspi_state_set_add (zust, ATSPI_STATE_FOCUSED);
          AtspiMatchRule *regel = atspi_match_rule_new (zust, ATSPI_Collection_MATCH_ALL, NULL, ATSPI_Collection_MATCH_NONE,
                                                        NULL, ATSPI_Collection_MATCH_NONE, NULL, ATSPI_Collection_MATCH_NONE, FALSE);
          gint k = atspi_accessible_get_child_count (app, NULL);
          for (gint j = 0; j < k && !ok; j++)
            {
              AtspiAccessible *rahmen = atspi_accessible_get_child_at_index (app, j, NULL);
              if (!rahmen) continue;
              AtspiStateSet *rs = atspi_accessible_get_state_set (rahmen);
              if (rs && atspi_state_set_contains (rs, ATSPI_STATE_ACTIVE))
                {
                  AtspiCollection *c = atspi_accessible_get_collection_iface (rahmen);
                  GArray *treffer = c ? atspi_collection_get_matches (c, regel, ATSPI_Collection_SORT_ORDER_CANONICAL, 1, TRUE, NULL) : NULL;
                  if (treffer && treffer->len) ok = marke_im (g_array_index (treffer, AtspiAccessible *, 0), m);
                  if (treffer) { for (guint q = 0; q < treffer->len; q++) g_object_unref (g_array_index (treffer, AtspiAccessible *, q)); g_array_free (treffer, TRUE); }
                  if (c) g_object_unref (c);
                }
              if (rs) g_object_unref (rs);
              g_object_unref (rahmen);
            }
          g_object_unref (regel);
          g_object_unref (zust);
        }
      g_object_unref (app);
    }
  if (desk) g_object_unref (desk);
  /* manche Programme melden Geraetepixel statt GTK-Pixel (Skalierung 2) */
  if (ok)
    {
      GdkScreen *s = gdk_screen_get_default ();
      int f = gdk_window_get_scale_factor (gdk_screen_get_root_window (s));
      G_GNUC_BEGIN_IGNORE_DEPRECATIONS
      int sw = gdk_screen_get_width (s), sh = gdk_screen_get_height (s);
      G_GNUC_END_IGNORE_DEPRECATIONS
      if (f > 1 && (m->x > sw || m->y > sh))
        { m->x /= f; m->y /= f; m->height /= f; }
    }
  return ok;
}

static void weg (GtkWidget *w, gpointer u);

static void
aufbauen (GtkApplication *app)
{
  /* Overlay: das Programm mit dem Eingabefeld bleibt aktiv, kein Name im Menue oben */
  fenster = overlay_neu (app);
  overlay_einrichten (fenster);
  GtkCssProvider *css = gtk_css_provider_new ();
  gtk_css_provider_load_from_data (css,
    "window.emoji { background: transparent; }"
    ".rahmen { background: rgba(38,38,42,1.0); border-radius: 12px; border: 1px solid rgba(255,255,255,0.12); }"
    "entry { background: rgba(255,255,255,0.10); color: #fff; border: none; border-radius: 7px; box-shadow: none; }"
    ".name { color: rgba(255,255,255,0.65); font-size: 85%; }"
    "button.gruppe { background: none; border: none; box-shadow: none; padding: 2px; min-width: 0; font-size: 120%; }"
    "button.gruppe:hover { background: rgba(255,255,255,0.12); border-radius: 6px; }"
    "scrolledwindow, viewport { background: transparent; border: none; }", -1, NULL);
  gtk_style_context_add_provider_for_screen (gdk_screen_get_default (), GTK_STYLE_PROVIDER (css), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
  GdkVisual *v = gdk_screen_get_rgba_visual (gdk_screen_get_default ());
  if (v && gdk_screen_is_composited (gdk_screen_get_default ())) gtk_widget_set_visual (fenster, v);
  gtk_widget_set_app_paintable (fenster, TRUE);
  gtk_style_context_add_class (gtk_widget_get_style_context (fenster), "emoji");

  GtkWidget *rahmen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_style_context_add_class (gtk_widget_get_style_context (rahmen), "rahmen");
  gtk_container_set_border_width (GTK_CONTAINER (rahmen), 0);
  g_object_set (rahmen, "margin", 6, NULL);
  GtkWidget *innen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_container_set_border_width (GTK_CONTAINER (innen), 8);
  gtk_box_pack_start (GTK_BOX (rahmen), innen, TRUE, TRUE, 0);
  gtk_container_add (GTK_CONTAINER (fenster), rahmen);

  suche = gtk_search_entry_new ();
  gtk_entry_set_placeholder_text (GTK_ENTRY (suche), _("Suchen"));
  gtk_box_pack_start (GTK_BOX (innen), suche, FALSE, FALSE, 0);
  rollen = gtk_scrolled_window_new (NULL, NULL);
  gtk_scrolled_window_set_policy (GTK_SCROLLED_WINDOW (rollen), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
  gtk_widget_set_size_request (rollen, SPALTEN * ZELLE + 14, 6 * ZELLE + KOPF);
  flaeche = gtk_drawing_area_new ();
  gtk_widget_add_events (flaeche, GDK_POINTER_MOTION_MASK | GDK_BUTTON_PRESS_MASK | GDK_LEAVE_NOTIFY_MASK);
  g_signal_connect (flaeche, "draw", G_CALLBACK (zeichnen), NULL);
  g_signal_connect (flaeche, "motion-notify-event", G_CALLBACK (maus_bewegt), NULL);
  g_signal_connect (flaeche, "button-press-event", G_CALLBACK (maus_klick), NULL);
  gtk_container_add (GTK_CONTAINER (rollen), flaeche);
  gtk_box_pack_start (GTK_BOX (innen), rollen, TRUE, TRUE, 0);
  name_label = gtk_label_new ("");
  gtk_style_context_add_class (gtk_widget_get_style_context (name_label), "name");
  gtk_label_set_xalign (GTK_LABEL (name_label), 0);
  gtk_label_set_ellipsize (GTK_LABEL (name_label), PANGO_ELLIPSIZE_END);
  gtk_box_pack_start (GTK_BOX (innen), name_label, FALSE, FALSE, 0);
  GtkWidget *leiste = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_box_set_homogeneous (GTK_BOX (leiste), TRUE);
  GtkWidget *b = gtk_button_new_with_label ("🕘");
  gtk_style_context_add_class (gtk_widget_get_style_context (b), "gruppe");
  gtk_widget_set_tooltip_text (b, _("Häufig benutzt"));
  g_signal_connect (b, "clicked", G_CALLBACK (springen), GINT_TO_POINTER (-1));
  gtk_box_pack_start (GTK_BOX (leiste), b, TRUE, TRUE, 0);
  for (int g = 0; g < 9; g++)
    {
      b = gtk_button_new_with_label (gruppen_zeichen[g]);
      gtk_style_context_add_class (gtk_widget_get_style_context (b), "gruppe");
      gtk_widget_set_tooltip_text (b, _(gruppen_namen[g]));
      gtk_widget_set_can_focus (b, FALSE);
      g_signal_connect (b, "clicked", G_CALLBACK (springen), GINT_TO_POINTER (g));
      gtk_box_pack_start (GTK_BOX (leiste), b, TRUE, TRUE, 0);
    }
  gtk_box_pack_start (GTK_BOX (innen), leiste, FALSE, FALSE, 0);

  g_signal_connect (suche, "changed", G_CALLBACK (suche_geaendert), NULL);
  g_signal_connect (fenster, "key-press-event", G_CALLBACK (taste), NULL);
  g_signal_connect (fenster, "destroy", G_CALLBACK (weg), NULL);
  fuellen ();
  name_zeigen (gewaehlt);

  /* wie am Mac: direkt unter der Schreibmarke, ohne das Eingabefeld zu verdecken;
     ist unten kein Platz, darueber. Ohne Schreibmarke: unter dem Mauszeiger. */
  GdkDisplay *dp = gdk_display_get_default ();
  GdkRectangle m;
  int x, y;
  gboolean marke = schreibmarke (&m);
  if (marke) { x = m.x + m.width / 2; y = m.y + m.height / 2; }
  else
    {
      gdk_device_get_position (gdk_seat_get_pointer (gdk_display_get_default_seat (dp)), NULL, &x, &y);
      m.x = x - 1; m.y = y - 14; m.width = 2; m.height = 28;
    }
  GdkRectangle r;
  gdk_monitor_get_workarea (gdk_display_get_monitor_at_point (dp, x, y), &r);
  gtk_widget_show_all (fenster);
  int bw, bh;
  gtk_window_get_size (GTK_WINDOW (fenster), &bw, &bh);
  int nx = m.x - 28, ny = m.y + m.height + 4;           /* Rahmen hat 6 px Rand */
  if (ny + bh > r.y + r.height) ny = m.y - bh - 4;      /* unten kein Platz: darueber */
  gtk_window_move (GTK_WINDOW (fenster), CLAMP (nx, r.x, r.x + r.width - bw), CLAMP (ny, r.y, r.y + r.height - bh));
  gtk_widget_grab_focus (suche);
}

static void
aktiv (GtkApplication *app, gpointer u)
{
  (void) u;
  if (fenster) { gtk_widget_destroy (fenster); return; }
  aufbauen (app);
}

static void
weg (GtkWidget *w, gpointer u) { (void) w; (void) u; fenster = NULL; }

int
main (int argc, char **argv)
{
  setlocale (LC_ALL, "");
  const char *dir = g_getenv ("BOSKOOP_LOCALEDIR");
  bindtextdomain ("boskoop", dir && *dir ? dir : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  textdomain ("boskoop");
  const char *m = setlocale (LC_MESSAGES, NULL);
  deutsch = m && g_str_has_prefix (m, "de");
  /* boskoop-emoji --tippen TEXT: Text ins vordere Fenster tippen (fuer das Diktieren) */
  if (argc > 2 && !strcmp (argv[1], "--tippen"))
    {
      Display *d = XOpenDisplay (NULL);
      if (!d) return 1;
      eintippen (d, argv[2]);
      XCloseDisplay (d);
      return 0;
    }
  vorher = aktives_fenster ();
  daten_laden ();
  GtkApplication *app = gtk_application_new ("at.macfixer.boskoop.Emoji", G_APPLICATION_DEFAULT_FLAGS);
  g_signal_connect (app, "activate", G_CALLBACK (aktiv), NULL);
  int r = g_application_run (G_APPLICATION (app), argc, argv);
  g_object_unref (app);
  return r;
}
