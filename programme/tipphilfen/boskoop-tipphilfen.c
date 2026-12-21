/* boskoop-tipphilfen: zwei Tipp-Gewohnheiten vom Mac, in einem kleinen Hintergrundprogramm (~3 MB)
 *
 *   1. Akzente durch Gedrueckthalten: "e" etwas laenger halten, dann erscheint ueber der Schreibmarke
 *      é è ê ë … zum Auswaehlen (Zahl, Pfeiltasten + Eingabe oder Klick). Wie am Mac wiederholen
 *      diese Buchstaben dafuer nicht mehr, solange sie gehalten werden.
 *   2. Textersetzung: "mfg" und ein Leerzeichen werden zu "Mit freundlichen Grüßen ".
 *      Eigene Kuerzel in ~/.config/boskoop/textersetzung.tsv (Kuerzel TAB Ersatz), am bequemsten in
 *      Systemeinstellungen > Tastatur > Textersetzungen.
 *
 *   3. Zwischenablage-Verlauf fuer die Lupe (⌘ Leertaste, dann ⌘4): kopierte Texte der letzten 8 Stunden
 *      in $XDG_RUNTIME_DIR/boskoop-zwischenablage (nur im Arbeitsspeicher, weg nach dem Abmelden). Nichts
 *      aus Passwortverwaltungen (Hinweis x-kde-passwordManagerHint oder KeePassXC als Besitzer).
 *
 * Einstellungen: ~/.config/boskoop/tipphilfen.conf  (akzente=an|aus, ersetzen=an|aus, verlauf=an|aus)
 * Liest Tasten nur ueber XInput2 mit (wie die heissen Ecken die Maus), merkt sich dabei hoechstens das
 * gerade getippte Wort und nur im Arbeitsspeicher. Keine Ersetzung in Passwortfeldern, Terminals und
 * Spielen; kein Akzentfenster in Spielen und im Vollbild.
 *
 *   boskoop-tipphilfen            laeuft im Hintergrund (Autostart)
 *   boskoop-tipphilfen --neu      laufendes Programm liest Einstellungen neu (SIGHUP)
 *   boskoop-tipphilfen --ende     beendet das laufende Programm (gibt die Tastenwiederholung zurueck)
 *   boskoop-tipphilfen --verlauf-loeschen   Zwischenablage-Verlauf leeren
 */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/XKBlib.h>
#include <X11/keysym.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/XTest.h>
#include <X11/extensions/Xfixes.h>
#include <cairo/cairo.h>
#include <cairo/cairo-xlib.h>
#include <atspi/atspi.h>
#include <glib.h>
#include <errno.h>
#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <unistd.h>

#define HALTEN_MS 450         /* so lange halten, bis die Auswahl kommt (Mac: etwa eine halbe Sekunde) */
#define MAX_WAHL 9

/* ------------------------------------------------------------------ Akzente (wie die US-Tastatur am Mac) */
typedef struct { gunichar basis; const char *klein; const char *gross; } Akzent;
static const Akzent AKZENTE[] = {
  { 'a', "àáâäæãåā", "ÀÁÂÄÆÃÅĀ" },
  { 'c', "çćč", "ÇĆČ" },
  { 'e', "èéêëēėę", "ÈÉÊËĒĖĘ" },
  { 'i', "îïíīįì", "ÎÏÍĪĮÌ" },
  { 'l', "ł", "Ł" },
  { 'n', "ñń", "ÑŃ" },
  { 'o', "ôöòóœøōõ", "ÔÖÒÓŒØŌÕ" },
  { 's', "ßśš", "ẞŚŠ" },
  { 'u', "ûüùúū", "ÛÜÙÚŪ" },
  { 'y', "ÿ", "Ÿ" },
  { 'z', "žźż", "ŽŹŻ" },
};

static const Akzent *
akzent_fuer (gunichar c)
{
  for (size_t i = 0; i < G_N_ELEMENTS (AKZENTE); i++)
    if (AKZENTE[i].basis == c) return &AKZENTE[i];
  return NULL;
}

/* ------------------------------------------------------------------ Zustand */
static Display *dpy;
static Window root;
static int xi_op;
static volatile sig_atomic_t neu_lesen = 1, beenden = 0;
static gboolean opt_akzente = TRUE, opt_ersetzen = TRUE, opt_verlauf = TRUE;
static unsigned char wiederholung_aus[32];    /* Tasten, deren Wiederholung wir abgeschaltet haben */
static unsigned long eigene_bis;              /* Ereignisse bis zu dieser Seriennummer kamen von uns */

static int halten_kc;                         /* gerade gehaltene Akzent-Taste */
static long halten_seit;

/* Textersetzung */
typedef struct { gchar *kurz; gchar *ersatz; } Ersetzung;
static GPtrArray *ersetzungen;
static time_t ersetzungen_zeit = -1;
static GString *wort;                         /* das gerade getippte Wort, nur Arbeitsspeicher */

static long
jetzt_ms (void)
{
  struct timeval t;
  gettimeofday (&t, NULL);
  return t.tv_sec * 1000L + t.tv_usec / 1000;
}

static gchar *
konfig_pfad (const char *name)
{
  return g_build_filename (g_get_user_config_dir (), "boskoop", name, NULL);
}

static void
einstellungen_lesen (void)
{
  gchar *p = konfig_pfad ("tipphilfen.conf"), *t = NULL;
  opt_akzente = opt_ersetzen = opt_verlauf = TRUE;
  if (g_file_get_contents (p, &t, NULL, NULL))
    {
      gchar **z = g_strsplit (t, "\n", -1);
      for (int i = 0; z[i]; i++)
        {
          gchar *s = g_strstrip (z[i]);
          if (g_str_has_prefix (s, "akzente=")) opt_akzente = g_ascii_strcasecmp (s + 8, "aus") != 0;
          if (g_str_has_prefix (s, "ersetzen=")) opt_ersetzen = g_ascii_strcasecmp (s + 9, "aus") != 0;
          if (g_str_has_prefix (s, "verlauf=")) opt_verlauf = g_ascii_strcasecmp (s + 8, "aus") != 0;
        }
      g_strfreev (z);
    }
  g_free (t);
  g_free (p);
  if (getenv ("BOSKOOP_TIPP_TEST")) fprintf (stderr, "akzente=%d ersetzen=%d verlauf=%d\n", opt_akzente, opt_ersetzen, opt_verlauf);
}

static void
ersetzung_dazu (const char *kurz, const char *ersatz)
{
  if (!kurz || !*kurz || !ersatz || !*ersatz || strlen (kurz) > 40) return;
  Ersetzung *e = g_new0 (Ersetzung, 1);
  e->kurz = g_strdup (kurz);
  e->ersatz = g_strcompress (ersatz);     /* \n und \t erlaubt */
  g_ptr_array_add (ersetzungen, e);
}

static void
ersetzung_frei (gpointer p)
{
  Ersetzung *e = p;
  g_free (e->kurz); g_free (e->ersatz); g_free (e);
}

/* Liest die Liste neu, wenn sich die Datei geaendert hat. Ohne Datei: die Vorgaben. */
static void
ersetzungen_pruefen (void)
{
  gchar *p = konfig_pfad ("textersetzung.tsv");
  struct stat st;
  time_t zeit = stat (p, &st) == 0 ? st.st_mtime : 0;
  if (ersetzungen && zeit == ersetzungen_zeit) { g_free (p); return; }
  ersetzungen_zeit = zeit;
  if (ersetzungen) g_ptr_array_free (ersetzungen, TRUE);
  ersetzungen = g_ptr_array_new_with_free_func (ersetzung_frei);
  gchar *t = NULL;
  if (zeit && g_file_get_contents (p, &t, NULL, NULL))
    {
      gchar **z = g_strsplit (t, "\n", -1);
      for (int i = 0; z[i]; i++)
        {
          if (z[i][0] == '#') continue;
          gchar **f = g_strsplit (z[i], "\t", 2);
          if (f[0] && f[1]) ersetzung_dazu (g_strstrip (f[0]), f[1]);
          g_strfreev (f);
        }
      g_strfreev (z);
    }
  else
    {
      const char *l = getenv ("LANG");
      if (l && !strncmp (l, "de", 2))
        {
          ersetzung_dazu ("mfg", "Mit freundlichen Grüßen");
          ersetzung_dazu ("lg", "Liebe Grüße");
        }
      ersetzung_dazu ("omw", l && !strncmp (l, "de", 2) ? "Bin unterwegs!" : "On my way!");
    }
  g_free (t);
  g_free (p);
}

/* ------------------------------------------------------------------ X-Hilfen */
static Window
aktives_fenster (void)
{
  Atom t; int f; unsigned long n, r; unsigned char *p = NULL;
  Window w = None;
  if (XGetWindowProperty (dpy, root, XInternAtom (dpy, "_NET_ACTIVE_WINDOW", False), 0, 1, False, XA_WINDOW,
                          &t, &f, &n, &r, &p) == Success && p && n)
    w = *(Window *) p;
  if (p) XFree (p);
  return w;
}

static int
pid_von (Window w)
{
  Atom t; int f; unsigned long n, r; unsigned char *p = NULL;
  int pid = 0;
  if (w && XGetWindowProperty (dpy, w, XInternAtom (dpy, "_NET_WM_PID", False), 0, 1, False, XA_CARDINAL,
                               &t, &f, &n, &r, &p) == Success && p && n)
    pid = (int) *(unsigned long *) p;
  if (p) XFree (p);
  return pid;
}

static gboolean
klasse_enthaelt (Window w, const char *const *liste)
{
  XClassHint k = { 0 };
  gboolean ja = FALSE;
  if (w && XGetClassHint (dpy, w, &k))
    {
      gchar *a = g_ascii_strdown (k.res_name ? k.res_name : "", -1);
      gchar *b = g_ascii_strdown (k.res_class ? k.res_class : "", -1);
      for (int i = 0; liste[i] && !ja; i++)
        ja = strstr (a, liste[i]) || strstr (b, liste[i]);
      g_free (a); g_free (b);
      if (k.res_name) XFree (k.res_name);
      if (k.res_class) XFree (k.res_class);
    }
  return ja;
}

static const char *const SPIELE[] = { "minecraft", "steam_app", "steam", "java", "retroarch", "supertux",
                                      "minetest", "luanti", "0ad", "dosbox", "scummvm", "gamescope", NULL };
static const char *const TERMINALS[] = { "terminal", "xterm", "kitty", "alacritty", "konsole", "tilix",
                                         "terminator", "urxvt", "keepassxc", NULL };

static gboolean
vollbild (Window w)
{
  Atom t; int f; unsigned long n, r; unsigned char *p = NULL;
  gboolean ja = FALSE;
  Atom voll = XInternAtom (dpy, "_NET_WM_STATE_FULLSCREEN", False);
  if (w && XGetWindowProperty (dpy, w, XInternAtom (dpy, "_NET_WM_STATE", False), 0, 32, False, XA_ATOM,
                               &t, &f, &n, &r, &p) == Success && p)
    for (unsigned long i = 0; i < n; i++)
      if (((Atom *) p)[i] == voll) ja = TRUE;
  if (p) XFree (p);
  return ja;
}

/* Taste (Code + Zustand) -> Zeichen, 0 wenn keins */
static gunichar
zeichen_von (int kc, unsigned int zustand)
{
  KeySym ks = NoSymbol;
  unsigned int rest;
  if (!XkbLookupKeySym (dpy, kc, zustand, &rest, &ks) || ks == NoSymbol) return 0;
  if (ks >= 0x20 && ks <= 0x7e) return ks;
  if (ks >= 0xa0 && ks <= 0xff) return ks;
  if ((ks & 0xff000000) == 0x01000000) return ks & 0x00ffffff;
  return 0;
}

static unsigned int
modzustand (void)
{
  XkbStateRec s;
  XkbGetState (dpy, XkbUseCoreKbd, &s);
  return s.mods | (s.group << 13);
}

/* Wie am Mac: Buchstaben mit Akzenten wiederholen nicht, solange die Auswahl eingeschaltet ist */
static void
wiederholung_setzen (void)
{
  int min, max;
  XDisplayKeycodes (dpy, &min, &max);
  XKeyboardControl k;
  for (int kc = min; kc <= max; kc++)
    {
      gboolean akz = FALSE;
      if (opt_akzente)
        {
          KeySym ks = XkbKeycodeToKeysym (dpy, kc, 0, 0);
          akz = ks < 0x100 && akzent_fuer (g_unichar_tolower (ks)) != NULL && g_unichar_islower (ks);
        }
      gboolean war = (wiederholung_aus[kc / 8] >> (kc % 8)) & 1;
      if (akz == war && !akz) continue;
      k.key = kc;
      k.auto_repeat_mode = akz ? AutoRepeatModeOff : AutoRepeatModeOn;
      XChangeKeyboardControl (dpy, KBKey | KBAutoRepeatMode, &k);
      if (akz) wiederholung_aus[kc / 8] |= 1 << (kc % 8);
      else wiederholung_aus[kc / 8] &= ~(1 << (kc % 8));
    }
  XFlush (dpy);
}

static void
wiederholung_zurueck (void)
{
  gboolean alt = opt_akzente;
  opt_akzente = FALSE;
  wiederholung_setzen ();
  opt_akzente = alt;
}

/* Was bis hier ankam, haben wir selbst getippt. Danach noch eine Anfrage schicken: Ereignisse tragen die Nummer
   der letzten Anfrage, ohne eine neue bliebe sie unter der Grenze und alle weiteren Tasten wuerden uebergangen. */
static void
eigenes_ende (void)
{
  XSync (dpy, False);
  eigene_bis = NextRequest (dpy);
  XSync (dpy, False);
}

/* Text eintippen ueber eine freie Taste (wie boskoop-emoji), Zwischenablage bleibt unberuehrt */
static void
eintippen (const char *text, int rueck)
{
  int min, max, pro;
  XDisplayKeycodes (dpy, &min, &max);
  KeySym *map = XGetKeyboardMapping (dpy, min, max - min + 1, &pro);
  int frei = 0;
  for (int k = max; k >= min && !frei; k--)
    {
      gboolean leer = TRUE;
      for (int j = 0; j < pro; j++) if (map[(k - min) * pro + j] != NoSymbol) leer = FALSE;
      if (leer) frei = k;
    }
  XFree (map);
  int bs = XKeysymToKeycode (dpy, XK_BackSpace);
  /* gedrueckte Umschalttaste wuerde sonst mitwirken */
  for (int i = 0; i < rueck; i++)
    {
      XTestFakeKeyEvent (dpy, bs, True, CurrentTime);
      XTestFakeKeyEvent (dpy, bs, False, CurrentTime);
    }
  XSync (dpy, False);
  if (frei)
    for (const char *p = text; *p; p = g_utf8_next_char (p))
      {
        gunichar c = g_utf8_get_char (p);
        KeySym ks[2];
        ks[0] = ks[1] = c == '\n' ? XK_Return : c == '\t' ? XK_Tab : c < 0x100 ? (KeySym) c : 0x01000000 + c;
        XChangeKeyboardMapping (dpy, frei, 2, ks, 1);
        XSync (dpy, False);
        g_usleep (12000);
        XTestFakeKeyEvent (dpy, frei, True, CurrentTime);
        XTestFakeKeyEvent (dpy, frei, False, CurrentTime);
        XSync (dpy, False);
        g_usleep (12000);
      }
  if (frei)
    {
      g_usleep (60000);
      KeySym leer[2] = { NoSymbol, NoSymbol };
      XChangeKeyboardMapping (dpy, frei, 2, leer, 1);
    }
  XSync (dpy, False);
  eigenes_ende ();
}

/* ------------------------------------------------------------------ AT-SPI: Schreibmarke, Passwortfeld */
typedef struct { int ok; int x, y, h; int passwort; } Fokus;

static AtspiAccessible *
fokus_suchen (int pid)
{
  static int bereit = -1;
  if (bereit < 0) bereit = atspi_init () >= 0;
  if (!bereit || !pid) return NULL;
  atspi_set_timeout (150, 600);
  AtspiAccessible *gefunden = NULL;
  AtspiAccessible *desk = atspi_get_desktop (0);
  gint n = desk ? atspi_accessible_get_child_count (desk, NULL) : 0;
  for (gint i = 0; i < n && !gefunden; i++)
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
          for (gint j = 0; j < k && !gefunden; j++)
            {
              AtspiAccessible *rahmen = atspi_accessible_get_child_at_index (app, j, NULL);
              if (!rahmen) continue;
              AtspiStateSet *rs = atspi_accessible_get_state_set (rahmen);
              if (rs && atspi_state_set_contains (rs, ATSPI_STATE_ACTIVE))
                {
                  AtspiCollection *c = atspi_accessible_get_collection_iface (rahmen);
                  GArray *treffer = c ? atspi_collection_get_matches (c, regel, ATSPI_Collection_SORT_ORDER_CANONICAL, 1, TRUE, NULL) : NULL;
                  if (treffer && treffer->len) gefunden = g_object_ref (g_array_index (treffer, AtspiAccessible *, 0));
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
  return gefunden;
}

static Fokus
fokus_lesen (Window aktiv, gboolean marke)
{
  Fokus f = { 0 };
  AtspiAccessible *a = fokus_suchen (pid_von (aktiv));
  if (!a) return f;
  f.passwort = atspi_accessible_get_role (a, NULL) == ATSPI_ROLE_PASSWORD_TEXT;
  AtspiText *t = marke ? atspi_accessible_get_text_iface (a) : NULL;
  if (t)
    {
      gint o = atspi_text_get_caret_offset (t, NULL);
      for (int v = 1; v >= 0 && !f.ok; v--)      /* Zeichen links der Marke (der gehaltene Buchstabe) */
        {
          if (o - v < 0) continue;
          AtspiRect *e = atspi_text_get_character_extents (t, o - v, ATSPI_COORD_TYPE_SCREEN, NULL);
          if (e && e->height > 0 && (e->x || e->y))
            { f.x = e->x + (v ? e->width / 2 : 0); f.y = e->y; f.h = e->height; f.ok = 1; }
          g_free (e);
        }
      g_object_unref (t);
    }
  g_object_unref (a);
  return f;
}

/* ------------------------------------------------------------------ Aussehen wie in boskoop-hud */
static int
fensterfaktor (void)
{
  const char *e = g_getenv ("GDK_SCALE");
  if (e && atoi (e) >= 1) return atoi (e);
  gchar *f = g_build_filename (g_get_user_config_dir (), "xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", NULL), *t = NULL;
  int w = 1;
  if (g_file_get_contents (f, &t, NULL, NULL))
    {
      char *p = strstr (t, "name=\"WindowScalingFactor\"");
      if (p)
        {
          char *v = strstr (p, "value=\"");
          char *ende = strchr (p, '>');
          if (v && ende && v < ende && atoi (v + 7) >= 1) w = atoi (v + 7);
        }
    }
  g_free (t); g_free (f);
  return w;
}

static double
skala (void)
{
  double dpi = 96;
  char *rm = XResourceManagerString (dpy);
  if (rm)
    {
      char *p = strstr (rm, "Xft.dpi:");
      if (p && atof (p + 8) >= 96) dpi = atof (p + 8);
    }
  return fensterfaktor () * dpi / 96.0;
}

static int
dunkel (void)
{
  gchar *f = g_build_filename (g_get_user_config_dir (), "xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", NULL), *t = NULL;
  int d = 0;
  if (g_file_get_contents (f, &t, NULL, NULL))
    {
      char *p = strstr (t, "name=\"ThemeName\"");
      if (p)
        {
          char *e = strstr (p, "/>");
          gchar *z = g_ascii_strdown (p, e ? e - p : 120);
          d = strstr (z, "dark") != NULL;
          g_free (z);
        }
    }
  g_free (f); g_free (t);
  return d;
}

/* ------------------------------------------------------------------ Auswahlfenster */
typedef struct {
  Window win;
  Visual *visual;
  int argb, breite, hoehe, n, wahl, dunkel;
  double s;
  gunichar zeichen[MAX_WAHL];
} Auswahl;

static void
rund (cairo_t *cr, double x, double y, double w, double h, double r)
{
  cairo_new_sub_path (cr);
  cairo_arc (cr, x + w - r, y + r, r, -M_PI / 2, 0);
  cairo_arc (cr, x + w - r, y + h - r, r, 0, M_PI / 2);
  cairo_arc (cr, x + r, y + h - r, r, M_PI / 2, M_PI);
  cairo_arc (cr, x + r, y + r, r, M_PI, 3 * M_PI / 2);
  cairo_close_path (cr);
}

#define ZELLE 34
#define RAND 5

static void
auswahl_zeichnen (Auswahl *a)
{
  cairo_surface_t *sf = cairo_xlib_surface_create (dpy, a->win, a->visual, a->breite, a->hoehe);
  cairo_t *cr = cairo_create (sf);
  double s = a->s;
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba (cr, 0, 0, 0, 0);
  cairo_paint (cr);
  cairo_set_operator (cr, CAIRO_OPERATOR_OVER);
  double r = a->argb ? 9 * s : 0;
  rund (cr, 0.5, 0.5, a->breite - 1, a->hoehe - 1, r);
  if (a->dunkel) cairo_set_source_rgba (cr, 0.17, 0.17, 0.18, 0.98);
  else cairo_set_source_rgba (cr, 0.97, 0.97, 0.97, 0.98);
  cairo_fill_preserve (cr);
  cairo_set_line_width (cr, 1);
  cairo_set_source_rgba (cr, a->dunkel ? 1 : 0, a->dunkel ? 1 : 0, a->dunkel ? 1 : 0, a->dunkel ? 0.18 : 0.16);
  cairo_stroke (cr);
  cairo_select_font_face (cr, "Inter", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_NORMAL);
  for (int i = 0; i < a->n; i++)
    {
      double x = (RAND + i * ZELLE) * s, y = RAND * s, w = ZELLE * s, h = a->hoehe - 2 * RAND * s;
      gboolean an = i == a->wahl;
      if (an)
        {
          rund (cr, x + 1 * s, y, w - 2 * s, h, 6 * s);
          cairo_set_source_rgb (cr, 0.04, 0.52, 1.0);
          cairo_fill (cr);
        }
      char buf[8] = { 0 };
      g_unichar_to_utf8 (a->zeichen[i], buf);
      cairo_text_extents_t te;
      cairo_set_font_size (cr, 19 * s);
      cairo_text_extents (cr, buf, &te);
      double f = an || a->dunkel ? 1 : 0.1;
      cairo_set_source_rgb (cr, f, f, f);
      cairo_move_to (cr, x + (w - te.width) / 2 - te.x_bearing, y + 24 * s);
      cairo_show_text (cr, buf);
      buf[0] = (char) ('1' + i); buf[1] = 0;
      cairo_set_font_size (cr, 10 * s);
      cairo_text_extents (cr, buf, &te);
      cairo_set_source_rgba (cr, f, f, f, an ? 0.9 : 0.55);
      cairo_move_to (cr, x + (w - te.width) / 2 - te.x_bearing, y + h - 5 * s);
      cairo_show_text (cr, buf);
    }
  cairo_destroy (cr);
  cairo_surface_flush (sf);
  cairo_surface_destroy (sf);
  XFlush (dpy);
}

/* Bildschirmrechteck (Monitor) um einen Punkt: einfach der ganze Bildschirm reicht fuer die Begrenzung */
static void
auswahl_oeffnen (Auswahl *a, const Akzent *akz, gboolean gross, Fokus *f)
{
  int scr = DefaultScreen (dpy);
  const char *z = gross ? akz->gross : akz->klein;
  a->n = 0;
  for (const char *p = z; *p && a->n < MAX_WAHL; p = g_utf8_next_char (p))
    a->zeichen[a->n++] = g_utf8_get_char (p);
  a->wahl = -1;
  a->s = skala ();
  a->dunkel = dunkel ();
  a->breite = (int) lround ((2 * RAND + a->n * ZELLE) * a->s);
  a->hoehe = (int) lround (52 * a->s);
  int x, y;
  if (f->ok)
    { x = f->x - a->breite / 2; y = f->y - a->hoehe - (int) lround (6 * a->s); }
  else
    {     /* Schreibmarke unbekannt: unter dem Mauszeiger wuerde stoeren, also Mitte oben im Fenster */
      Window w = aktives_fenster (), k;
      XWindowAttributes wa;
      int wx = 0, wy = 0;
      if (w && XGetWindowAttributes (dpy, w, &wa))
        {
          XTranslateCoordinates (dpy, w, root, 0, 0, &wx, &wy, &k);
          x = wx + wa.width / 2 - a->breite / 2; y = wy + wa.height / 3;
        }
      else { x = DisplayWidth (dpy, scr) / 2 - a->breite / 2; y = DisplayHeight (dpy, scr) / 3; }
    }
  if (y < 0) y = f->ok ? f->y + f->h + (int) lround (6 * a->s) : 0;
  if (x < 4) x = 4;
  if (x + a->breite > DisplayWidth (dpy, scr) - 4) x = DisplayWidth (dpy, scr) - 4 - a->breite;

  char sel[32];
  snprintf (sel, sizeof sel, "_NET_WM_CM_S%d", scr);
  int compositor = XGetSelectionOwner (dpy, XInternAtom (dpy, sel, False)) != None;
  XVisualInfo vi;
  XSetWindowAttributes at = { 0 };
  unsigned long maske = CWOverrideRedirect | CWBackPixel | CWBorderPixel;
  int tiefe;
  at.override_redirect = True;
  if (compositor && XMatchVisualInfo (dpy, scr, 32, TrueColor, &vi))
    {
      a->visual = vi.visual; tiefe = 32; a->argb = 1;
      at.colormap = XCreateColormap (dpy, root, vi.visual, AllocNone);
      maske |= CWColormap;
    }
  else { a->visual = DefaultVisual (dpy, scr); tiefe = DefaultDepth (dpy, scr); a->argb = 0; }
  a->win = XCreateWindow (dpy, root, x, y, a->breite, a->hoehe, 0, tiefe, InputOutput, a->visual, maske, &at);
  Atom typ = XInternAtom (dpy, "_NET_WM_WINDOW_TYPE", False), pm = XInternAtom (dpy, "_NET_WM_WINDOW_TYPE_POPUP_MENU", False);
  XChangeProperty (dpy, a->win, typ, XA_ATOM, 32, PropModeReplace, (unsigned char *) &pm, 1);
  XStoreName (dpy, a->win, "boskoop-akzente");
  XSelectInput (dpy, a->win, ExposureMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask | KeyPressMask);
  XMapRaised (dpy, a->win);
  XSync (dpy, False);
  auswahl_zeichnen (a);
}

static int
zelle_bei (Auswahl *a, int px)
{
  int i = (int) floor ((px / a->s - RAND) / ZELLE);
  return i >= 0 && i < a->n ? i : -1;
}

/* Zeigt die Auswahl und wartet auf die Wahl. Gibt das Zeichen zurueck (0 = nichts),
   *nachholen = Tastencode, der nicht zur Auswahl gehoerte und weitergegeben werden muss. */
static gunichar
auswahl_laufen (Auswahl *a, int basis_kc, int *nachholen, unsigned int *nachholen_zustand)
{
  *nachholen = 0;
  gboolean gegriffen = FALSE;
  for (int v = 0; v < 20 && !gegriffen; v++)
    {
      gegriffen = XGrabKeyboard (dpy, a->win, False, GrabModeAsync, GrabModeAsync, CurrentTime) == GrabSuccess;
      if (!gegriffen) g_usleep (10000);
    }
  if (!gegriffen)
    {     /* ein anderes Programm hat die Tastatur (Menue, Sperrbild): Auswahl nicht stehen lassen */
      XDestroyWindow (dpy, a->win);
      XSync (dpy, False);
      return 0;
    }
  gunichar wahl = 0;
  gboolean fertig = FALSE;
  while (!fertig && !beenden)
    {
      XEvent e;
      XNextEvent (dpy, &e);
      if (e.type == Expose) auswahl_zeichnen (a);
      else if (e.type == MotionNotify && e.xmotion.window == a->win)
        {
          int i = zelle_bei (a, e.xmotion.x);
          if (i != a->wahl && i >= 0) { a->wahl = i; auswahl_zeichnen (a); }
        }
      else if (e.type == ButtonRelease && e.xbutton.window == a->win && e.xbutton.button == 1)
        {
          int i = zelle_bei (a, e.xbutton.x);
          if (i >= 0) { wahl = a->zeichen[i]; fertig = TRUE; }
        }
      else if (e.type == KeyPress)
        {
          KeySym ks = XkbKeycodeToKeysym (dpy, e.xkey.keycode, 0, 0);
          if (e.xkey.keycode == (unsigned) basis_kc) continue;      /* nochmal dieselbe Taste */
          if (ks >= XK_1 && ks <= XK_9 && (int) (ks - XK_1) < a->n) { wahl = a->zeichen[ks - XK_1]; fertig = TRUE; }
          else if (ks >= XK_KP_1 && ks <= XK_KP_9 && (int) (ks - XK_KP_1) < a->n) { wahl = a->zeichen[ks - XK_KP_1]; fertig = TRUE; }
          else if (ks == XK_Right || ks == XK_Tab) { a->wahl = (a->wahl + 1) % a->n; auswahl_zeichnen (a); }
          else if (ks == XK_Left) { a->wahl = a->wahl <= 0 ? a->n - 1 : a->wahl - 1; auswahl_zeichnen (a); }
          else if ((ks == XK_Return || ks == XK_KP_Enter) && a->wahl >= 0) { wahl = a->zeichen[a->wahl]; fertig = TRUE; }
          else if (ks == XK_Escape) fertig = TRUE;
          else if (IsModifierKey (ks) || ks == XK_ISO_Level3_Shift || ks == XK_Mode_switch) continue;
          else { *nachholen = e.xkey.keycode; *nachholen_zustand = e.xkey.state; fertig = TRUE; }
        }
      else if (e.type == GenericEvent && e.xcookie.extension == xi_op && XGetEventData (dpy, &e.xcookie))
        {
          /* Klick ausserhalb schliesst */
          if (e.xcookie.evtype == XI_RawButtonPress)
            {
              Window w1, w2; int rx, ry, wx, wy; unsigned int m;
              XQueryPointer (dpy, a->win, &w1, &w2, &rx, &ry, &wx, &wy, &m);
              if (wx < 0 || wy < 0 || wx >= a->breite || wy >= a->hoehe) fertig = TRUE;
            }
          XFreeEventData (dpy, &e.xcookie);
        }
    }
  XUngrabKeyboard (dpy, CurrentTime);
  XDestroyWindow (dpy, a->win);
  XSync (dpy, False);
  return wahl;
}

static void
akzente_zeigen (int kc)
{
  Window aktiv = aktives_fenster ();
  if (klasse_enthaelt (aktiv, SPIELE) || vollbild (aktiv)) return;
  unsigned int zustand = modzustand ();
  gboolean gross = (zustand & ShiftMask) != 0 || (zustand & LockMask) != 0;
  gunichar c = zeichen_von (kc, zustand & ~(ShiftMask | LockMask));
  const Akzent *akz = akzent_fuer (c);
  if (!akz) return;
  Fokus f = fokus_lesen (aktiv, TRUE);
  if (f.passwort) return;
  Auswahl a = { 0 };
  auswahl_oeffnen (&a, akz, gross, &f);
  if (getenv ("BOSKOOP_TIPP_TEST"))
    fprintf (stderr, "Auswahl nach %ld ms, Marke %d (%d,%d)\n", jetzt_ms () - halten_seit, f.ok, f.x, f.y);
  int nach = 0; unsigned int nach_zustand = 0;
  gunichar wahl = auswahl_laufen (&a, kc, &nach, &nach_zustand);
  if (wahl)
    {
      char buf[8] = { 0 };
      g_unichar_to_utf8 (wahl, buf);
      eintippen (buf, 1);
      if (wort) g_string_truncate (wort, 0);
    }
  else if (nach)
    {     /* andere Taste: einfach weitergeben (Loslassen kommt dann ganz normal beim Programm an) */
      g_usleep (30000);           /* Programm hat den Fokus nach dem Loslassen der Tastatur wieder */
      XTestFakeKeyEvent (dpy, nach, True, CurrentTime);
      /* schon losgelassen? Dann auch loslassen, sonst wiederholt sie */
      char tasten[32];
      XQueryKeymap (dpy, tasten);
      if (!((tasten[nach / 8] >> (nach % 8)) & 1)) XTestFakeKeyEvent (dpy, nach, False, CurrentTime);
      XSync (dpy, False);
      if (getenv ("BOSKOOP_TIPP_TEST")) fprintf (stderr, "nachgeholt %d\n", nach);
      if (wort) g_string_truncate (wort, 0);
    }
  eigenes_ende ();
}

/* ------------------------------------------------------------------ Textersetzung */
static gboolean
wortgrenze (gunichar c)
{
  return c == ' ' || c == '.' || c == ',' || c == '!' || c == '?' || c == ';' || c == ':' || c == ')';
}

static void
ersetzen_pruefen (gunichar grenze)
{
  if (!wort->len) return;
  ersetzungen_pruefen ();
  Ersetzung *treffer = NULL;
  for (guint i = 0; i < ersetzungen->len && !treffer; i++)
    {
      Ersetzung *e = g_ptr_array_index (ersetzungen, i);
      if (!strcmp (e->kurz, wort->str)) treffer = e;
    }
  if (!treffer) return;
  Window aktiv = aktives_fenster ();
  if (klasse_enthaelt (aktiv, TERMINALS) || klasse_enthaelt (aktiv, SPIELE)) return;
  Fokus f = fokus_lesen (aktiv, FALSE);
  if (f.passwort) return;
  /* Grenzzeichen bleibt hinten dran, wie am Mac */
  char g[8] = { 0 };
  g_unichar_to_utf8 (grenze, g);
  gchar *neu = g_strconcat (treffer->ersatz, g, NULL);
  /* gehaltene Umschalttaste (z.B. fuer "!") erst loslassen lassen, sonst wird der Ersatz gross */
  for (int v = 0; v < 50 && (modzustand () & ShiftMask); v++) g_usleep (10000);
  eintippen (neu, (int) g_utf8_strlen (wort->str, -1) + 1);
  g_free (neu);
}

static void
taste_gedrueckt (int kc)
{
  unsigned int zustand = modzustand ();
  KeySym ks = XkbKeycodeToKeysym (dpy, kc, 0, 0);
  if (IsModifierKey (ks) || ks == XK_ISO_Level3_Shift || ks == XK_Mode_switch) return;
  gboolean befehl = (zustand & (ControlMask | Mod1Mask | Mod4Mask)) != 0;

  /* Akzente: nur ein Buchstabe ohne Befehlstasten (Option/AltGr gibt eigene Zeichen) */
  halten_kc = 0;
  if (opt_akzente && !befehl && !(zustand & Mod5Mask))
    {
      gunichar c = zeichen_von (kc, zustand & ~(ShiftMask | LockMask));
      if (akzent_fuer (c)) { halten_kc = kc; halten_seit = jetzt_ms (); }
    }

  /* Textersetzung: nur das aktuelle Wort merken */
  if (!opt_ersetzen) return;
  if (befehl) { g_string_truncate (wort, 0); return; }
  if (ks == XK_BackSpace)
    {
      if (wort->len)
        {
          const char *p = g_utf8_find_prev_char (wort->str, wort->str + wort->len);
          g_string_truncate (wort, p ? (gsize) (p - wort->str) : 0);
        }
      return;
    }
  gunichar c = zeichen_von (kc, zustand);
  if (!c) { g_string_truncate (wort, 0); return; }     /* Pfeile, Eingabe, Tab usw. */
  if (wortgrenze (c))
    {
      ersetzen_pruefen (c);
      g_string_truncate (wort, 0);
      return;
    }
  if (g_unichar_isspace (c)) { g_string_truncate (wort, 0); return; }
  if (wort->len < 64) g_string_append_unichar (wort, c);
  else g_string_truncate (wort, 0);
}


/* ------------------------------------------------------------------ Zwischenablage-Verlauf */
#define VERLAUF_MAX 60
#define VERLAUF_SEK (8 * 3600)
#define VERLAUF_TEXT_MAX (64 * 1024)
static Window ablage_fenster;
static Atom A_CLIPBOARD, A_TARGETS, A_UTF8, A_ZIEL, A_PW_HINWEIS;
static int fixes_ereignis;
static int ablage_schritt;            /* 0 = nichts, 1 = TARGETS angefragt, 2 = Text angefragt */

static gchar *
verlauf_pfad (void)
{
  const char *r = g_getenv ("XDG_RUNTIME_DIR");
  gchar *d = g_build_filename (r && *r ? r : g_get_tmp_dir (), "boskoop-zwischenablage", NULL);
  g_mkdir_with_parents (d, 0700);
  gchar *p = g_build_filename (d, "verlauf", NULL);
  g_free (d);
  return p;
}

/* Datei: Eintraege "Sekunden<TAB>Text" getrennt durch ein Nullzeichen, neuester zuerst */
static void
verlauf_merken (const char *text)
{
  if (!text || !*text || strlen (text) > VERLAUF_TEXT_MAX || !g_utf8_validate (text, -1, NULL)) return;
  gchar *leer = g_strstrip (g_strdup (text));
  gboolean nur_leer = !*leer;
  g_free (leer);
  if (nur_leer) return;
  gchar *p = verlauf_pfad (), *alt = NULL;
  gsize n = 0;
  GString *neu = g_string_new (NULL);
  long jetzt = (long) time (NULL);
  g_string_append_printf (neu, "%ld\t%s", jetzt, text);
  g_string_append_c (neu, 0);
  int zahl = 1;
  if (g_file_get_contents (p, &alt, &n, NULL))
    for (gsize i = 0; i < n && zahl < VERLAUF_MAX;)
      {
        const char *e = alt + i;
        gsize l = strnlen (e, n - i);
        const char *tab = memchr (e, '\t', l);
        if (tab && jetzt - atol (e) < VERLAUF_SEK && strcmp (tab + 1, text) != 0)
          { g_string_append_len (neu, e, l); g_string_append_c (neu, 0); zahl++; }
        i += l + 1;
      }
  gchar *tmp = g_strconcat (p, ".neu", NULL);
  if (g_file_set_contents (tmp, neu->str, neu->len, NULL))
    {
      chmod (tmp, 0600);
      rename (tmp, p);
    }
  g_free (tmp);
  g_string_free (neu, TRUE);
  g_free (alt);
  g_free (p);
}

static void
verlauf_loeschen (void)
{
  gchar *p = verlauf_pfad ();
  unlink (p);
  g_free (p);
}

static void
ablage_beobachten (void)
{
  int fehler;
  if (!XFixesQueryExtension (dpy, &fixes_ereignis, &fehler)) { fixes_ereignis = -1; return; }
  A_CLIPBOARD = XInternAtom (dpy, "CLIPBOARD", False);
  A_TARGETS = XInternAtom (dpy, "TARGETS", False);
  A_UTF8 = XInternAtom (dpy, "UTF8_STRING", False);
  A_ZIEL = XInternAtom (dpy, "_BOSKOOP_ABLAGE", False);
  A_PW_HINWEIS = XInternAtom (dpy, "x-kde-passwordManagerHint", False);
  ablage_fenster = XCreateSimpleWindow (dpy, root, -10, -10, 1, 1, 0, 0, 0);
  XFixesSelectSelectionInput (dpy, ablage_fenster, A_CLIPBOARD, XFixesSetSelectionOwnerNotifyMask);
}

static const char *const PASSWORT_PROGRAMME[] = { "keepass", "bitwarden", "1password", "seahorse", "enpass",
                                                  "lastpass", "proton pass", "protonpass", NULL };

static void
ablage_ereignis (XEvent *e)
{
  if (fixes_ereignis >= 0 && e->type == fixes_ereignis + XFixesSelectionNotify)
    {
      XFixesSelectionNotifyEvent *f = (XFixesSelectionNotifyEvent *) e;
      if (!opt_verlauf || f->owner == None || f->owner == ablage_fenster) return;
      if (klasse_enthaelt (f->owner, PASSWORT_PROGRAMME)) return;
      ablage_schritt = 1;
      XConvertSelection (dpy, A_CLIPBOARD, A_TARGETS, A_ZIEL, ablage_fenster, f->selection_timestamp);
      return;
    }
  if (e->type != SelectionNotify || e->xselection.requestor != ablage_fenster) return;
  int schritt = ablage_schritt;
  ablage_schritt = 0;
  if (e->xselection.property == None) return;
  Atom t; int fmt; unsigned long n, rest; unsigned char *d = NULL;
  if (XGetWindowProperty (dpy, ablage_fenster, A_ZIEL, 0, VERLAUF_TEXT_MAX / 4 + 1, True, AnyPropertyType,
                          &t, &fmt, &n, &rest, &d) != Success)
    return;
  if (schritt == 1 && t == XA_ATOM && fmt == 32)
    {
      gboolean text = FALSE, geheim = FALSE;
      for (unsigned long i = 0; i < n; i++)
        {
          Atom a = ((Atom *) d)[i];
          if (a == A_UTF8) text = TRUE;
          if (a == A_PW_HINWEIS) geheim = TRUE;
        }
      if (text && !geheim)
        {
          ablage_schritt = 2;
          XConvertSelection (dpy, A_CLIPBOARD, A_UTF8, A_ZIEL, ablage_fenster, e->xselection.time);
        }
    }
  else if (schritt == 2 && fmt == 8 && rest == 0 && t != XInternAtom (dpy, "INCR", False))
    {
      gchar *text = g_strndup ((char *) d, n);
      verlauf_merken (text);
      g_free (text);
    }
  if (d) XFree (d);
}

/* ------------------------------------------------------------------ Hauptschleife */
static void
bei_signal (int s)
{
  if (s == SIGHUP) neu_lesen = 1;
  else beenden = 1;
}

static gchar *
pid_datei (void)
{
  const char *r = g_getenv ("XDG_RUNTIME_DIR");
  gchar *d = g_strdup_printf ("%s", r && *r ? r : g_get_tmp_dir ());
  const char *disp = getenv ("DISPLAY");
  gchar *p = g_strdup_printf ("%s/boskoop-tipphilfen-%d%s.pid", d, (int) getuid (),
                              disp ? strchr (disp, ':') ? strchr (disp, ':') : "" : "");
  g_free (d);
  return p;
}

static int
laufendes_signal (int s)
{
  gchar *p = pid_datei (), *t = NULL;
  int ok = 0;
  if (g_file_get_contents (p, &t, NULL, NULL) && atoi (t) > 0)
    ok = kill (atoi (t), s) == 0;
  g_free (t); g_free (p);
  return ok;
}

static int
x_fehler (Display *d, XErrorEvent *e)
{
  (void) d; (void) e;
  return 0;
}

int
main (int argc, char **argv)
{
  if (argc > 1 && !strcmp (argv[1], "--neu")) return laufendes_signal (SIGHUP) ? 0 : 1;
  if (argc > 1 && !strcmp (argv[1], "--ende")) return laufendes_signal (SIGTERM) ? 0 : 1;
  if (argc > 1 && !strcmp (argv[1], "--verlauf-loeschen")) { verlauf_loeschen (); return 0; }
  if (laufendes_signal (0)) return 0;          /* laeuft schon */

  dpy = XOpenDisplay (NULL);
  if (!dpy) return 1;
  XSetErrorHandler (x_fehler);
  root = DefaultRootWindow (dpy);
  int ev, err, maj = 2, min = 0;
  if (!XQueryExtension (dpy, "XInputExtension", &xi_op, &ev, &err) || XIQueryVersion (dpy, &maj, &min) != Success)
    return 1;
  if (!XTestQueryExtension (dpy, &ev, &err, &maj, &min)) return 1;
  XkbQueryExtension (dpy, NULL, NULL, NULL, NULL, NULL);
  unsigned char bits[XIMaskLen (XI_LASTEVENT)] = { 0 };
  XIEventMask m = { XIAllMasterDevices, sizeof bits, bits };
  XISetMask (bits, XI_RawKeyPress);
  XISetMask (bits, XI_RawKeyRelease);
  XISetMask (bits, XI_RawButtonPress);
  XISelectEvents (dpy, root, &m, 1);
  unsigned char hb[XIMaskLen (XI_LASTEVENT)] = { 0 };
  XIEventMask hm = { XIAllDevices, sizeof hb, hb };
  XISetMask (hb, XI_HierarchyChanged);
  XISelectEvents (dpy, root, &hm, 1);
  XSync (dpy, False);

  gchar *pd = pid_datei ();
  gchar *pt = g_strdup_printf ("%d\n", (int) getpid ());
  g_file_set_contents (pd, pt, -1, NULL);
  g_free (pt);
  signal (SIGHUP, bei_signal);
  signal (SIGTERM, bei_signal);
  signal (SIGINT, bei_signal);
  wort = g_string_new (NULL);
  ersetzungen_pruefen ();
  ablage_beobachten ();

  int fd = ConnectionNumber (dpy);
  while (!beenden)
    {
      if (neu_lesen)
        {
          neu_lesen = 0;
          einstellungen_lesen ();
          if (!opt_verlauf) verlauf_loeschen ();
          wiederholung_setzen ();
          ersetzungen_zeit = -1;
          ersetzungen_pruefen ();
          g_string_truncate (wort, 0);
          halten_kc = 0;
        }
      if (!XPending (dpy))
        {
          fd_set f;
          FD_ZERO (&f);
          FD_SET (fd, &f);
          struct timeval tv = { 1, 0 };
          if (halten_kc)
            {
              long rest = halten_seit + HALTEN_MS - jetzt_ms ();
              if (rest < 0) rest = 0;
              tv.tv_sec = rest / 1000; tv.tv_usec = (rest % 1000) * 1000;
            }
          int r = select (fd + 1, &f, NULL, NULL, &tv);
          if (r < 0 && errno != EINTR) break;
          if (halten_kc && jetzt_ms () - halten_seit >= HALTEN_MS)
            {
              /* noch gehalten? (sicher ist sicher: Tastenzustand fragen) */
              char tasten[32];
              XQueryKeymap (dpy, tasten);
              if ((tasten[halten_kc / 8] >> (halten_kc % 8)) & 1) { int kc = halten_kc; akzente_zeigen (kc); }
              halten_kc = 0;
            }
          if (!XPending (dpy)) continue;
        }
      XEvent e;
      XNextEvent (dpy, &e);
      if (e.type == SelectionNotify || (fixes_ereignis >= 0 && e.type == fixes_ereignis + XFixesSelectionNotify))
        {
          ablage_ereignis (&e);
          continue;
        }
      if (e.type == MappingNotify)
        {
          XRefreshKeyboardMapping (&e.xmapping);
          if (e.xmapping.request != MappingPointer && e.xmapping.serial >= eigene_bis) wiederholung_setzen ();
          continue;
        }
      if (e.type != GenericEvent || e.xcookie.extension != xi_op || !XGetEventData (dpy, &e.xcookie)) continue;
      int typ = e.xcookie.evtype;
      if (typ == XI_HierarchyChanged)
        wiederholung_setzen ();           /* neue Tastatur angesteckt */
      else if (e.xany.serial < eigene_bis)
        ;                                 /* das waren wir selbst (eingetippt) */
      else if (typ == XI_RawKeyPress)
        taste_gedrueckt (((XIRawEvent *) e.xcookie.data)->detail);
      else if (typ == XI_RawKeyRelease)
        {
          if (((XIRawEvent *) e.xcookie.data)->detail == halten_kc) halten_kc = 0;
        }
      else if (typ == XI_RawButtonPress)
        {
          g_string_truncate (wort, 0);      /* Klick: Schreibmarke woanders */
          halten_kc = 0;
        }
      XFreeEventData (dpy, &e.xcookie);
    }
  wiederholung_zurueck ();
  XSync (dpy, False);
  unlink (pd);
  g_free (pd);
  return 0;
}
