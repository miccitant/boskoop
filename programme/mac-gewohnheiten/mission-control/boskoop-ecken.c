/* boskoop-ecken: aktive Ecken wie am Mac.  Bleibt der Mauszeiger kurz in einer Bildschirmecke,
 * startet die eingestellte Aktion (Mission Control, Schreibtisch, Programme, Bildschirmschoner ...).
 * Einstellung: ~/.config/boskoop/ecken.conf, sonst /etc/xdg/boskoop/ecken.conf  (Zeilen oben-links=, oben-rechts=, unten-links=, unten-rechts=;
 * Werte siehe boskoop-mission-control), aendern mit dem Programm "Aktive Ecken".
 * Ausserdem: Menueleiste im Vollbild oben am Rand hervorholen wie am Mac, ebenso das Dock unten (siehe unten).
 * Wartet nur auf Mausbewegungen (XInput2), braucht im Ruhezustand keine Rechenzeit.
 * Bauen: cc -O2 -o boskoop-ecken boskoop-ecken.c $(pkg-config --cflags --libs cairo) -lX11 -lXi -lXrandr -lXfixes -lm */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <cairo/cairo.h>
#include <cairo/cairo-xlib.h>
#include <math.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/Xfixes.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>
#include <sys/wait.h>

#define WARTEN_MS 180      /* so lange muss der Zeiger in der Ecke bleiben */
#define WARTEN_ZIEHEN_MS 350 /* ... beim Ziehen mit gedrueckter Maustaste */
#define RAND 2             /* Pixel Spielraum in der Ecke */
#define WEG 40             /* erst so weit weg darf die Ecke wieder ausloesen */

static const char *namen[4] = { "oben-links", "oben-rechts", "unten-links", "unten-rechts" };

static long jetzt_ms (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

/* Aktion fuer eine Ecke aus der Einstellung lesen (bei jedem Ausloesen neu, so wirken Aenderungen sofort) */
static int aktion (int ecke, char *aus, size_t n)
{
  char pfad[1024], zeile[256];
  const char *cfg = getenv ("XDG_CONFIG_HOME");
  FILE *f;
  size_t l = strlen (namen[ecke]);

  aus[0] = 0;
  if (cfg && *cfg)
    snprintf (pfad, sizeof pfad, "%s/boskoop/ecken.conf", cfg);
  else
    snprintf (pfad, sizeof pfad, "%s/.config/boskoop/ecken.conf", getenv ("HOME") ? getenv ("HOME") : "");
  if (!(f = fopen (pfad, "r")) && !(f = fopen ("/etc/xdg/boskoop/ecken.conf", "r")))
    return 0;   /* eigene Einstellung, sonst die Voreinstellung von boskoop */
  while (fgets (zeile, sizeof zeile, f))
    if (strncmp (zeile, namen[ecke], l) == 0 && zeile[l] == '=')
      {
        snprintf (aus, n, "%s", zeile + l + 1);
        aus[strcspn (aus, "\r\n \t")] = 0;
      }
  fclose (f);
  return aus[0] && strcmp (aus, "nichts") != 0;
}

/* Ruhen die Ecken gerade?  Waehrend man fuer ein Bildschirmfoto (⇧⌘4, ⇧⌘5) mit dem Kreuz auswaehlt, legt
 * boskoop-bildschirmfoto bzw. boskoop-aufnahme $XDG_RUNTIME_DIR/boskoop-ecken-pause mit seiner Prozessnummer an.
 * Lebt dieser Prozess nicht mehr (abgestuerzt, Datei liegen geblieben), wirken die Ecken wieder. */
static int pausiert (void)
{
  char pfad[512], proc[64];
  const char *rt = getenv ("XDG_RUNTIME_DIR");
  FILE *f;
  long pid = 0;
  if (rt && *rt) snprintf (pfad, sizeof pfad, "%s/boskoop-ecken-pause", rt);
  else snprintf (pfad, sizeof pfad, "/run/user/%u/boskoop-ecken-pause", (unsigned) getuid ());
  if (!(f = fopen (pfad, "r"))) return 0;
  if (fscanf (f, "%ld", &pid) != 1) pid = 0;
  fclose (f);
  if (pid <= 0) return 0;
  snprintf (proc, sizeof proc, "/proc/%ld", pid);
  return access (proc, F_OK) == 0;
}

static void starten (const char *was)
{
  pid_t p = fork ();
  if (p == 0)
    {
      setsid ();
      execlp ("boskoop-mission-control", "boskoop-mission-control", was, (char *) NULL);
      _exit (127);
    }
}

/* Bildschirm-Anordnung nur bei Aenderung neu holen (nicht bei jeder Mausbewegung) */
static XRRMonitorInfo *mon = NULL;
static int anz_mon = 0;

static void monitore_holen (Display *d, Window root)
{
  if (mon) XRRFreeMonitors (mon);
  anz_mon = 0;
  mon = XRRGetMonitors (d, root, True, &anz_mon);
  if (!mon) anz_mon = 0;
}

/* In welcher Ecke welches Bildschirms steht der Zeiger? -1 = keine */
static int ecke_bei (int x, int y, int *weit)
{
  int i, e = -1, best = 1 << 30;
  for (i = 0; i < anz_mon; i++)
    {
      XRRMonitorInfo *m = &mon[i];
      int l = m->x, o = m->y, r = m->x + m->width - 1, u = m->y + m->height - 1;
      int cx[4] = { l, r, l, r }, cy[4] = { o, o, u, u }, k;
      if (x < l || x > r || y < o || y > u)
        continue;
      for (k = 0; k < 4; k++)
        {
          int dx = abs (x - cx[k]), dy = abs (y - cy[k]), dist = dx > dy ? dx : dy;
          if (dist < best) { best = dist; if (dist <= RAND) e = k; }
        }
    }
  *weit = best;
  return e;
}

/* ------------------------------------------------------------------ Menueleiste im Vollbild
 * Wie am Mac: ist das Fenster vorne im Vollbild (z.B. Spotify, ein Film), deckt es die Menueleiste zu.  Stoesst
 * der Zeiger oben an den Bildschirmrand, kommt die Leiste ueber das Vollbild (weich eingeblendet) und bleibt, bis
 * der Zeiger sie wieder verlaesst und kein Menue mehr offen ist.  Darunter erscheint wie am Mac die Titelleiste des
 * Vollbild-Fensters mit den drei Knoepfen: rot schliesst, gelb legt ins Dock, gruen beendet das Vollbild.  Dafuer bekommt das Leisten-Fenster kurz den
 * Zustand "immer oben" (_NET_WM_STATE_ABOVE): xfwm4 stellt Leisten damit ueber Vollbild-Fenster.
 * Abschalten pro Konto: ~/.config/boskoop/keine-vollbild-leiste.  Bei "Bewegung reduzieren"
 * (~/.config/boskoop/kein-genie) ohne Einblenden. */

#define LEISTE_WARTEN_MS 90    /* so lange muss der Zeiger oben anstossen (Mac: kurz, nicht beim Vorbeiflitzen) */
#define LEISTE_WEG_MS 300      /* so lange darf der Zeiger unter der Leiste sein, bevor sie wieder geht */
#define LEISTE_RAND 8          /* Pixel Spielraum unter der Leiste */
#define LEISTE_BLENDE_MS 140   /* Ein- und Ausblenden */
#define LEISTE_MAX 8

static Atom a_stapel, a_schreibtisch, a_zustand, a_vollbild, a_oben, a_liste, a_typ, a_dock, a_deckkraft,
            a_menue[4];
static Window leiste[LEISTE_MAX];
static int anz_leiste = 0;
static int leiste_da = 0;          /* 1 = Leiste steht ueber dem Vollbild */
static long leiste_rand_seit = 0;  /* seit wann stoesst der Zeiger oben an (0 = nicht) */
static long leiste_weg_seit = 0;   /* seit wann ist der Zeiger unter der Leiste (0 = nicht) */
static long blende_start = 0;      /* laufendes Ein- (blende_rein=1) oder Ausblenden */
static int blende_rein = 0;
static XRRMonitorInfo leiste_m;    /* Bildschirm, auf dem sie steht */
static long leiste_da_seit = 0;
static int leiste_unten = 0;       /* Unterkante der hochgeholten Leiste (Bildschirm-Pixel) */
static Window titel = None;         /* Titelleiste mit den drei Knoepfen (eigenes Fenster, ueber allem) */
static Visual *titel_vis = NULL;
static int titel_x, titel_y, titel_w, titel_h, titel_skala = 1, titel_hover = 0, titel_druck = -1;
static Window vollbild_fenster = None;
static Atom a_name, a_utf8, a_schliessen;
static Window offene_menues[16];
static int anz_menues = 0;
/* Bildschirm ohne eigene Menueleiste (z.B. Fernseher): die Leiste wird fuer die Zeit hinueber geliehen */
static int geliehen = 0, leih_x[LEISTE_MAX], leih_y[LEISTE_MAX];

static int datei_da (const char *name)
{
  char pfad[1024];
  const char *cfg = getenv ("XDG_CONFIG_HOME");
  if (cfg && *cfg)
    snprintf (pfad, sizeof pfad, "%s/boskoop/%s", cfg, name);
  else
    snprintf (pfad, sizeof pfad, "%s/.config/boskoop/%s", getenv ("HOME") ? getenv ("HOME") : "", name);
  return access (pfad, F_OK) == 0;
}

static void leiste_atome (Display *d)
{
  a_stapel = XInternAtom (d, "_NET_CLIENT_LIST_STACKING", False);
  a_schreibtisch = XInternAtom (d, "_NET_WM_WINDOW_TYPE_DESKTOP", False);
  a_zustand = XInternAtom (d, "_NET_WM_STATE", False);
  a_vollbild = XInternAtom (d, "_NET_WM_STATE_FULLSCREEN", False);
  a_oben = XInternAtom (d, "_NET_WM_STATE_ABOVE", False);
  a_liste = XInternAtom (d, "_NET_CLIENT_LIST", False);
  a_typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE", False);
  a_dock = XInternAtom (d, "_NET_WM_WINDOW_TYPE_DOCK", False);
  a_deckkraft = XInternAtom (d, "_NET_WM_WINDOW_OPACITY", False);
  a_name = XInternAtom (d, "_NET_WM_NAME", False);
  a_utf8 = XInternAtom (d, "UTF8_STRING", False);
  a_schliessen = XInternAtom (d, "_NET_CLOSE_WINDOW", False);
  a_menue[0] = XInternAtom (d, "_NET_WM_WINDOW_TYPE_DROPDOWN_MENU", False);
  a_menue[1] = XInternAtom (d, "_NET_WM_WINDOW_TYPE_POPUP_MENU", False);
  a_menue[2] = XInternAtom (d, "_NET_WM_WINDOW_TYPE_MENU", False);
  a_menue[3] = XInternAtom (d, "_NET_WM_WINDOW_TYPE_COMBO", False);
}

/* Liste von Atomen/Fenstern einer Eigenschaft holen; Aufrufer gibt mit XFree frei */
static unsigned long eigenschaft (Display *d, Window w, Atom name, Atom typ, unsigned long **aus)
{
  Atom t; int f; unsigned long n = 0, rest; unsigned char *daten = NULL;
  *aus = NULL;
  if (XGetWindowProperty (d, w, name, 0, 1024, False, typ, &t, &f, &n, &rest, &daten) != Success || !daten)
    return 0;
  if (f != 32) { XFree (daten); return 0; }
  *aus = (unsigned long *) daten;
  return n;
}

static int hat_atom (Display *d, Window w, Atom name, Atom gesucht)
{
  unsigned long *a, n, i; int ja = 0;
  n = eigenschaft (d, w, name, XA_ATOM, &a);
  for (i = 0; i < n; i++) if (a[i] == gesucht) ja = 1;
  if (a) XFree (a);
  return ja;
}

/* Ist auf diesem Bildschirm (m) das oberste Fenster im Vollbild?  Es muss nicht das aktive sein: wie am Mac kommt
 * die Leiste auch, waehrend auf dem anderen Bildschirm gearbeitet wird. */
static int vollbild_vorne (Display *d, Window root, XRRMonitorInfo *m)
{
  unsigned long *a, n;
  int da = 0, fertig = 0;
  n = eigenschaft (d, root, a_stapel, XA_WINDOW, &a);
  while (n > 0 && !fertig)
    {
      Window w = a[--n], kind; int x, y, mx, my; XWindowAttributes at;
      if (!XGetWindowAttributes (d, w, &at) || at.map_state != IsViewable
          || !XTranslateCoordinates (d, w, root, 0, 0, &x, &y, &kind)) continue;
      mx = x + at.width / 2; my = y + at.height / 2;
      if (mx < m->x || mx >= m->x + m->width || my < m->y || my >= m->y + m->height) continue;
      if (hat_atom (d, w, a_typ, a_dock) || hat_atom (d, w, a_typ, a_schreibtisch)) continue;
      fertig = 1;
      if (hat_atom (d, w, a_zustand, a_vollbild) && x <= m->x && y <= m->y && x + at.width >= m->x + m->width)
        { vollbild_fenster = w; da = 1; }
    }
  if (a) XFree (a);
  return da;
}

/* die Xfce-Leisten oben an diesem Bildschirm finden */
static void leisten_finden (Display *d, Window root, XRRMonitorInfo *m)
{
  unsigned long *a, n, i;
  anz_leiste = 0; leiste_unten = m->y;
  n = eigenschaft (d, root, a_liste, XA_WINDOW, &a);
  for (i = 0; i < n && anz_leiste < LEISTE_MAX; i++)
    {
      XClassHint k = { 0 }; XWindowAttributes at; Window kind; int x, y, passt;
      if (!hat_atom (d, a[i], a_typ, a_dock) || !XGetClassHint (d, a[i], &k)) continue;
      passt = k.res_class && strcmp (k.res_class, "Xfce4-panel") == 0;
      if (k.res_name) XFree (k.res_name);
      if (k.res_class) XFree (k.res_class);
      if (!passt || !XGetWindowAttributes (d, a[i], &at) || at.map_state != IsViewable
          || !XTranslateCoordinates (d, a[i], root, 0, 0, &x, &y, &kind))
        continue;
      if (y != m->y || x + at.width <= m->x || x >= m->x + m->width) continue;   /* nur oben an diesem Bildschirm */
      leiste[anz_leiste++] = a[i];
      if (y + at.height > leiste_unten) leiste_unten = y + at.height;
    }
  if (a) XFree (a);
}

/* Hat dieser Bildschirm keine eigene Leiste (zweiter Bildschirm, Fernseher), die Leiste vom Hauptbildschirm
 * fuer die Zeit herueberholen, wie am Mac, wo jeder Bildschirm oben seine Menueleiste hat. */
static void leiste_leihen (Display *d, Window root, XRRMonitorInfo *m)
{
  int i, k;
  XRRMonitorInfo *q = NULL;
  geliehen = 0;
  for (i = 0; i < anz_mon && !q; i++)
    if (mon[i].primary && &mon[i] != m) q = &mon[i];
  for (i = 0; i < anz_mon && !q; i++)
    if (&mon[i] != m) q = &mon[i];
  if (!q) return;
  leisten_finden (d, root, q);
  if (!anz_leiste) return;
  leiste_unten = m->y;
  for (k = 0; k < anz_leiste; k++)
    {
      XWindowAttributes at; Window kind; int x, y;
      if (!XGetWindowAttributes (d, leiste[k], &at) || !XTranslateCoordinates (d, leiste[k], root, 0, 0, &x, &y, &kind))
        { x = q->x; y = q->y; at.height = 0; }
      leih_x[k] = x; leih_y[k] = y;
      XMoveWindow (d, leiste[k], m->x + (x - q->x), m->y + (y - q->y));
      if (m->y + (y - q->y) + at.height > leiste_unten) leiste_unten = m->y + (y - q->y) + at.height;
    }
  geliehen = 1;
}

static void leiste_zurueckgeben (Display *d)
{
  int k;
  if (!geliehen) return;
  for (k = 0; k < anz_leiste; k++)
    XMoveWindow (d, leiste[k], leih_x[k], leih_y[k]);
  geliehen = 0;
}

static void deckkraft (Display *d, double wert)
{
  int i;
  for (i = 0; i <= anz_leiste; i++)
    {
      Window w = i < anz_leiste ? leiste[i] : titel;
      if (w == None) continue;
      if (wert >= 1.0)
        XDeleteProperty (d, w, a_deckkraft);
      else
        {
          unsigned long v = (unsigned long) (wert * 0xffffffffUL);
          XChangeProperty (d, w, a_deckkraft, XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &v, 1);
        }
    }
}

static void ganz_oben (Display *d, Window root, int ja)
{
  int i;
  for (i = 0; i < anz_leiste; i++)
    {
      XEvent e = { 0 };
      e.xclient.type = ClientMessage;
      e.xclient.window = leiste[i];
      e.xclient.message_type = a_zustand;
      e.xclient.format = 32;
      e.xclient.data.l[0] = ja ? 1 : 0;      /* _NET_WM_STATE_ADD / _REMOVE */
      e.xclient.data.l[1] = a_oben;
      e.xclient.data.l[3] = 2;               /* wie ein Pager: Wunsch des Benutzers */
      XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
    }
}

/* Einstellungen aus xsettings.xml: Skalierung (2 = Retina) und ob das Thema dunkel ist */
static int xsetting (const char *name, char *aus, size_t n)
{
  char pfad[1024], zeile[512], such[96];
  const char *cfg = getenv ("XDG_CONFIG_HOME");
  FILE *f; int ok = 0;
  if (cfg && *cfg) snprintf (pfad, sizeof pfad, "%s/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", cfg);
  else snprintf (pfad, sizeof pfad, "%s/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", getenv ("HOME") ? getenv ("HOME") : "");
  snprintf (such, sizeof such, "name=\"%s\"", name);
  if (!(f = fopen (pfad, "r"))) return 0;
  while (!ok && fgets (zeile, sizeof zeile, f))
    {
      char *p = strstr (zeile, such), *v;
      if (p && (v = strstr (p, "value=\"")))
        {
          v += 7;
          snprintf (aus, n, "%s", v);
          aus[strcspn (aus, "\"")] = 0;
          ok = 1;
        }
    }
  fclose (f);
  return ok;
}

static void titel_text (Display *d, Window w, char *aus, size_t n)
{
  Atom t; int f; unsigned long anz = 0, rest; unsigned char *daten = NULL;
  aus[0] = 0;
  if (XGetWindowProperty (d, w, a_name, 0, 256, False, a_utf8, &t, &f, &anz, &rest, &daten) == Success && daten)
    { snprintf (aus, n, "%s", (char *) daten); XFree (daten); }
  else
    {
      char *alt = NULL;
      if (XFetchName (d, w, &alt) && alt) { snprintf (aus, n, "%s", alt); XFree (alt); }
    }
}

/* Mac-Knoepfe: Durchmesser 12, Abstand 20, erster Mittelpunkt 13 + 6 vom Rand (alles mal Skalierung) */
static int knopf_bei (int x, int y)
{
  int k, s = titel_skala;
  for (k = 0; k < 3; k++)
    {
      int cx = (19 + 20 * k) * s, cy = titel_h / 2;
      if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= (9 * s) * (9 * s)) return k;
    }
  return -1;
}

static void titel_malen (Display *d)
{
  static const double farbe[3][3] = { { 1.0, 0.373, 0.341 }, { 0.996, 0.737, 0.180 }, { 0.157, 0.784, 0.251 } };
  char thema[128] = "", text[512];
  int dunkel, k, s = titel_skala;
  cairo_surface_t *fl;
  cairo_t *cr;
  if (titel == None) return;
  xsetting ("ThemeName", thema, sizeof thema);
  dunkel = strstr (thema, "Dark") || strstr (thema, "dark");
  fl = cairo_xlib_surface_create (d, titel, titel_vis, titel_w, titel_h);
  cr = cairo_create (fl);
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  if (dunkel) cairo_set_source_rgba (cr, 0.17, 0.17, 0.18, 0.97);
  else cairo_set_source_rgba (cr, 0.93, 0.93, 0.93, 0.97);
  cairo_paint (cr);
  cairo_set_operator (cr, CAIRO_OPERATOR_OVER);
  /* feine Linie unten */
  cairo_set_source_rgba (cr, 0, 0, 0, dunkel ? 0.6 : 0.15);
  cairo_rectangle (cr, 0, titel_h - s, titel_w, s);
  cairo_fill (cr);
  for (k = 0; k < 3; k++)
    {
      double cx = (19 + 20 * k) * s, cy = titel_h / 2.0, r = 6.0 * s;
      double dk = (titel_druck == k) ? 0.8 : 1.0;
      cairo_arc (cr, cx, cy, r, 0, 2 * M_PI);
      cairo_set_source_rgb (cr, farbe[k][0] * dk, farbe[k][1] * dk, farbe[k][2] * dk);
      cairo_fill_preserve (cr);
      cairo_set_source_rgba (cr, 0, 0, 0, 0.12);
      cairo_set_line_width (cr, 0.5 * s);
      cairo_stroke (cr);
      if (titel_hover)
        {
          /* Zeichen wie am Mac: x, -, zwei Dreiecke (Vollbild beenden) */
          cairo_set_source_rgba (cr, 0, 0, 0, 0.55);
          cairo_set_line_width (cr, 1.1 * s);
          cairo_set_line_cap (cr, CAIRO_LINE_CAP_ROUND);
          if (k == 0)
            {
              double a = 2.6 * s;
              cairo_move_to (cr, cx - a, cy - a); cairo_line_to (cr, cx + a, cy + a);
              cairo_move_to (cr, cx + a, cy - a); cairo_line_to (cr, cx - a, cy + a);
              cairo_stroke (cr);
            }
          else if (k == 1)
            {
              cairo_move_to (cr, cx - 3.2 * s, cy); cairo_line_to (cr, cx + 3.2 * s, cy);
              cairo_stroke (cr);
            }
          else
            {
              double a = 3.4 * s, b = 0.4 * s;
              cairo_move_to (cr, cx - b, cy - b); cairo_line_to (cr, cx - b, cy - a); cairo_line_to (cr, cx - a, cy - b);
              cairo_close_path (cr);
              cairo_move_to (cr, cx + b, cy + b); cairo_line_to (cr, cx + b, cy + a); cairo_line_to (cr, cx + a, cy + b);
              cairo_close_path (cr);
              cairo_fill (cr);
            }
        }
    }
  if (vollbild_fenster != None)
    {
      cairo_text_extents_t e;
      titel_text (d, vollbild_fenster, text, sizeof text);
      cairo_select_font_face (cr, "Sans", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_BOLD);
      cairo_set_font_size (cr, 13.0 * s);
      cairo_text_extents (cr, text, &e);
      if (dunkel) cairo_set_source_rgba (cr, 1, 1, 1, 0.85);
      else cairo_set_source_rgba (cr, 0, 0, 0, 0.85);
      cairo_move_to (cr, (titel_w - e.width) / 2.0 - e.x_bearing, titel_h / 2.0 - e.height / 2.0 - e.y_bearing);
      cairo_show_text (cr, text);
    }
  cairo_destroy (cr);
  cairo_surface_flush (fl);
  cairo_surface_destroy (fl);
  XFlush (d);
}

static void titel_zeigen (Display *d, Window root, XRRMonitorInfo *m)
{
  char wert[32];
  titel_skala = xsetting ("WindowScalingFactor", wert, sizeof wert) && atoi (wert) > 0 ? atoi (wert) : 1;
  titel_x = m->x; titel_y = leiste_unten; titel_w = m->width; titel_h = 28 * titel_skala;
  titel_hover = 0; titel_druck = -1;
  if (titel == None)
    {
      XVisualInfo vi;
      XSetWindowAttributes at;
      if (!XMatchVisualInfo (d, DefaultScreen (d), 32, TrueColor, &vi)) return;
      titel_vis = vi.visual;
      at.override_redirect = True;
      at.colormap = XCreateColormap (d, root, vi.visual, AllocNone);
      at.border_pixel = 0;
      at.background_pixel = 0;
      at.event_mask = ExposureMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask | LeaveWindowMask;
      titel = XCreateWindow (d, root, titel_x, titel_y, titel_w, titel_h, 0, 32, InputOutput, vi.visual,
                             CWOverrideRedirect | CWColormap | CWBorderPixel | CWBackPixel | CWEventMask, &at);
      {
        Atom typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE_DOCK", False);
        XChangeProperty (d, titel, a_typ, XA_ATOM, 32, PropModeReplace, (unsigned char *) &typ, 1);
        XStoreName (d, titel, "boskoop-titelleiste");
      }
    }
  XMoveResizeWindow (d, titel, titel_x, titel_y, titel_w, titel_h);
  XMapRaised (d, titel);
  leiste_unten += titel_h;
}

static void titel_weg (Display *d)
{
  if (titel != None) XUnmapWindow (d, titel);
}

static void knopf_wirkt (Display *d, Window root, int k)
{
  Window w = vollbild_fenster;
  XEvent e = { 0 };
  if (w == None) return;
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.format = 32;
  if (k == 0)
    {
      e.xclient.message_type = a_schliessen;
      e.xclient.data.l[0] = CurrentTime;
      e.xclient.data.l[1] = 2;
    }
  else if (k == 1)
    {
      XIconifyWindow (d, w, DefaultScreen (d));
      XFlush (d);
      return;
    }
  else
    {
      e.xclient.message_type = a_zustand;
      e.xclient.data.l[0] = 0;               /* _NET_WM_STATE_REMOVE */
      e.xclient.data.l[1] = a_vollbild;
      e.xclient.data.l[3] = 2;
    }
  XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
  XFlush (d);
}

static void leiste_zeigen (Display *d, Window root, XRRMonitorInfo *m)
{
  leisten_finden (d, root, m);
  if (!anz_leiste) leiste_leihen (d, root, m);
  if (!anz_leiste) return;
  leiste_da = 1; leiste_weg_seit = 0; anz_menues = 0;
  leiste_m = *m; leiste_da_seit = jetzt_ms ();
  XSelectInput (d, root, SubstructureNotifyMask);   /* Menues der Leiste mitbekommen */
  if (datei_da ("kein-genie"))
    blende_start = 0;
  else
    {
      deckkraft (d, 0.0);
      blende_start = jetzt_ms (); blende_rein = 1;
    }
  ganz_oben (d, root, 1);
  titel_zeigen (d, root, m);
  if (blende_start) deckkraft (d, 0.0);
  titel_malen (d);
  XFlush (d);
}

static void leiste_fertig_weg (Display *d, Window root)
{
  titel_weg (d);
  leiste_zurueckgeben (d);
  ganz_oben (d, root, 0);
  XSync (d, False);
  deckkraft (d, 1.0);
  XSelectInput (d, root, NoEventMask);
  leiste_da = 0; blende_start = 0; anz_leiste = 0; anz_menues = 0; leiste_weg_seit = 0;
  XFlush (d);
}

static void leiste_verstecken (Display *d, Window root, int sofort)
{
  if (sofort || datei_da ("kein-genie"))
    leiste_fertig_weg (d, root);
  else if (!(blende_start && !blende_rein))
    {
      /* aus dem aktuellen Stand heraus ausblenden */
      long schon = blende_start && blende_rein ? jetzt_ms () - blende_start : LEISTE_BLENDE_MS;
      if (schon > LEISTE_BLENDE_MS) schon = LEISTE_BLENDE_MS;
      blende_start = jetzt_ms () - (LEISTE_BLENDE_MS - schon); blende_rein = 0;
    }
}

/* Einblenden weiterfuehren; gibt die Wartezeit bis zum naechsten Schritt zurueck (-1 = nichts zu tun) */
static int blende_schritt (Display *d, Window root)
{
  long t;
  double w;
  if (!blende_start) return -1;
  t = jetzt_ms () - blende_start;
  if (t >= LEISTE_BLENDE_MS)
    {
      blende_start = 0;
      if (blende_rein) { deckkraft (d, 1.0); XFlush (d); }
      else leiste_fertig_weg (d, root);
      return -1;
    }
  w = (double) t / LEISTE_BLENDE_MS;
  w = 1.0 - (1.0 - w) * (1.0 - w);        /* weich auslaufend */
  deckkraft (d, blende_rein ? w : 1.0 - w);
  XFlush (d);
  return 16;
}

/* Menue-Fenster auf- und zugehen sehen, solange die Leiste da ist */
static void leiste_ereignis (Display *d, Window root, XEvent *e)
{
  int i, k;
  if (titel != None && e->xany.window == titel)
    {
      if (e->type == Expose && e->xexpose.count == 0) titel_malen (d);
      else if (e->type == MotionNotify || e->type == LeaveNotify)
        {
          int h = e->type == MotionNotify && e->xmotion.y < titel_h && e->xmotion.x < 70 * titel_skala;
          if (h != titel_hover) { titel_hover = h; titel_malen (d); }
        }
      else if (e->type == ButtonPress && e->xbutton.button == Button1)
        { titel_druck = knopf_bei (e->xbutton.x, e->xbutton.y); titel_malen (d); }
      else if (e->type == ButtonRelease && e->xbutton.button == Button1)
        {
          k = knopf_bei (e->xbutton.x, e->xbutton.y);
          if (k >= 0 && k == titel_druck)
            {
              titel_druck = -1;
              knopf_wirkt (d, root, k);
              leiste_fertig_weg (d, root);   /* Fenster ist nicht mehr im Vollbild oder weg: Leiste geht mit */
              return;
            }
          titel_druck = -1;
          titel_malen (d);
        }
      return;
    }
  if (!leiste_da) return;
  if (e->type == MapNotify && e->xmap.override_redirect && anz_menues < 16)
    {
      for (k = 0; k < 4; k++)
        if (hat_atom (d, e->xmap.window, a_typ, a_menue[k]))
          { offene_menues[anz_menues++] = e->xmap.window; break; }
    }
  else if (e->type == UnmapNotify || e->type == DestroyNotify)
    {
      Window w = e->type == UnmapNotify ? e->xunmap.window : e->xdestroywindow.window;
      for (i = 0; i < anz_menues; i++)
        if (offene_menues[i] == w) { offene_menues[i] = offene_menues[--anz_menues]; break; }
    }
}

/* Bremse oben: liegt ueber dem Bildschirm mit dem Vollbild noch ein anderer (Fernseher unter dem MacBook), wuerde
 * der Zeiger oben einfach hinueber rutschen und die Leiste nie holen.  Deshalb haelt ihn dort eine unsichtbare
 * Kante (XFixes-Barriere) fest wie an einem echten Rand, und die Leiste kommt sofort.  Wer weiter nach oben will,
 * schiebt einfach weiter: nach OBEN_HALT_MS geht es durch.  Zeit statt Strecke, sonst rutscht ein schneller Schwung
 * durch, bevor die Leiste da ist. */
#define OBEN_HALT_MS 350       /* so lange haelt sie sicher (ein Schwung ist dann vorbei) */
#define OBEN_DRUCK 120         /* ... danach so weit schieben, dann durch */
#define OBEN_PAUSE_MS 300      /* nach so langer Ruhe zaehlt das Schieben von vorn */
static int bremse_ok = 0, anz_oben = 0, oben_mon = -1;
static PointerBarrier oben[4];
static double oben_druck = 0;
static long oben_druck_seit = 0, oben_druck_zuletzt = 0, oben_geprueft = 0;

static void oben_weg (Display *d)
{
  int i;
  for (i = 0; i < anz_oben; i++) XFixesDestroyPointerBarrier (d, oben[i]);
  anz_oben = 0; oben_mon = -1; oben_druck = 0;
}

static void oben_pruefen (Display *d, Window root, int x, int y)
{
  int i, k, mi = -1, darueber = 0;
  if (!bremse_ok) return;
  for (i = 0; i < anz_mon; i++)
    if (x >= mon[i].x && x < mon[i].x + mon[i].width && y >= mon[i].y && y < mon[i].y + mon[i].height)
      mi = i;
  if (mi >= 0)
    for (k = 0; k < anz_mon; k++)
      if (k != mi && mon[k].y + mon[k].height == mon[mi].y
          && mon[k].x < mon[mi].x + mon[mi].width && mon[k].x + mon[k].width > mon[mi].x)
        darueber = 1;
  if (mi < 0 || !darueber || datei_da ("keine-vollbild-leiste"))
    {
      if (anz_oben) { oben_weg (d); XFlush (d); }
      return;
    }
  if (oben_mon == mi && jetzt_ms () - oben_geprueft < 500) return;
  oben_geprueft = jetzt_ms ();
  if (!vollbild_vorne (d, root, &mon[mi]))
    {
      if (anz_oben) { oben_weg (d); XFlush (d); }
      return;
    }
  if (oben_mon == mi) return;
  oben_weg (d);
  oben_mon = mi;
  for (k = 0; k < anz_mon && anz_oben < 4; k++)
    {
      XRRMonitorInfo *m = &mon[mi], *n = &mon[k];
      int l, r;
      if (k == mi || n->y + n->height != m->y) continue;
      l = m->x > n->x ? m->x : n->x;
      r = (m->x + m->width < n->x + n->width ? m->x + m->width : n->x + n->width) - 1;
      if (l >= r) continue;
      /* nur nach unten durchlaessig: nach oben haelt sie den Zeiger */
      oben[anz_oben++] = XFixesCreatePointerBarrier (d, root, l, m->y, r, m->y, BarrierPositiveY, 0, NULL);
    }
  XFlush (d);
}

static void oben_druck_ereignis (Display *d, XIBarrierEvent *b)
{
  long t = jetzt_ms ();
  int i, unsere = 0, gezogen, x, y, wx, wy;
  unsigned int knoepfe = 0;
  Window r, c;
  for (i = 0; i < anz_oben; i++) if (oben[i] == b->barrier) unsere = 1;
  if (!unsere) return;
  if (b->evtype != XI_BarrierHit)
    { oben_druck = 0; oben_druck_seit = 0; return; }
  if (!oben_druck_seit || t - oben_druck_zuletzt > OBEN_PAUSE_MS) { oben_druck_seit = t; oben_druck = 0; }
  oben_druck_zuletzt = t;
  leiste_rand_seit = t - LEISTE_WARTEN_MS;      /* angestossen: Leiste gleich zeigen */
  XQueryPointer (d, DefaultRootWindow (d), &r, &c, &x, &y, &wx, &wy, &knoepfe);
  gezogen = (knoepfe & (Button1Mask | Button2Mask | Button3Mask)) != 0;
  if (t - (leiste_da ? leiste_da_seit : oben_druck_seit) >= OBEN_HALT_MS && b->dy < 0) oben_druck -= b->dy;
  if (oben_druck >= OBEN_DRUCK || gezogen)
    {
      XIBarrierReleasePointer (d, b->deviceid, b->barrier, b->eventid);
      XFlush (d);
      oben_druck = 0; oben_druck_seit = 0; leiste_rand_seit = 0;
    }
}

/* bei jeder Mausbewegung und jedem Zeitschritt: gibt Wartezeit bis zum naechsten Blick zurueck (-1 = keine) */
static int leiste_pruefen (Display *d, Window root, int x, int y, unsigned int knoepfe)
{
  long t = jetzt_ms ();
  int i, hier;
  XRRMonitorInfo *m = NULL;
  for (i = 0; i < anz_mon; i++)
    if (x >= mon[i].x && x < mon[i].x + mon[i].width && y >= mon[i].y && y < mon[i].y + mon[i].height)
      m = &mon[i];
  if (!m) return -1;

  if (!leiste_da)
    {
      if (y > m->y + 1 || (knoepfe & (Button1Mask | Button2Mask | Button3Mask)))
        { leiste_rand_seit = 0; return -1; }
      if (!leiste_rand_seit) leiste_rand_seit = t;
      if (t - leiste_rand_seit < LEISTE_WARTEN_MS)
        return (int) (LEISTE_WARTEN_MS - (t - leiste_rand_seit));
      leiste_rand_seit = 0;
      if (!datei_da ("keine-vollbild-leiste") && !pausiert () && vollbild_vorne (d, root, m))
        leiste_zeigen (d, root, m);
      return leiste_da ? 100 : -1;
    }

  /* Zeiger auf einem anderen Bildschirm (z.B. nach oben durchgeschoben) heisst: weg von der Leiste */
  hier = x >= leiste_m.x && x < leiste_m.x + leiste_m.width && y >= leiste_m.y;
  /* Leiste ist da: bleibt, solange der Zeiger auf ihr ist, ein Menue offen ist oder eine Taste gedrueckt */
  if (blende_start && !blende_rein)
    {
      if (hier && y < leiste_unten) { blende_rein = 1; blende_start = t - (LEISTE_BLENDE_MS - (t - blende_start)); }
      return 16;
    }
  if ((hier && y < leiste_unten + LEISTE_RAND) || anz_menues > 0 || (knoepfe & (Button1Mask | Button2Mask | Button3Mask)))
    { leiste_weg_seit = 0; return 100; }
  if (!leiste_weg_seit) leiste_weg_seit = t;
  if (t - leiste_weg_seit >= LEISTE_WEG_MS)
    {
      /* nicht mehr im Vollbild (z.B. anderes Fenster vorne)?  dann gleich weg, sonst weich */
      leiste_verstecken (d, root, !vollbild_vorne (d, root, &leiste_m));
      return blende_start ? 16 : -1;
    }
  return (int) (LEISTE_WEG_MS - (t - leiste_weg_seit));
}

/* ------------------------------------------------------------------ Dock im Vollbild
 * Wie am Mac: im Vollbild ist das Dock (Plank) verdeckt.  Stoesst der Zeiger unten an den Bildschirmrand, kommt
 * es ueber das Vollbild (weich eingeblendet, Zustand "immer oben") und bleibt, solange der Zeiger darauf ist oder
 * eine Maustaste gedrueckt ist.  Geht der Zeiger weg, blendet es nach 0,3 s wieder aus.
 * Abschalten pro Konto: ~/.config/boskoop/kein-vollbild-dock.  Bei "Bewegung reduzieren" ohne Einblenden. */
#define DOCK_MAX 4
static Window dock[DOCK_MAX];
static int anz_dock = 0, dock_da = 0, dock_oben = 0, dock_blende_rein = 0;
static long dock_rand_seit = 0, dock_weg_seit = 0, dock_blende_start = 0;

static void docks_finden (Display *d, Window root, XRRMonitorInfo *m)
{
  unsigned long *a, n, i;
  anz_dock = 0; dock_oben = m->y + m->height;
  n = eigenschaft (d, root, a_liste, XA_WINDOW, &a);
  for (i = 0; i < n && anz_dock < DOCK_MAX; i++)
    {
      XClassHint k = { 0 }; XWindowAttributes at; Window kind; int x, y, passt;
      if (!XGetClassHint (d, a[i], &k)) continue;
      passt = k.res_class && strcasecmp (k.res_class, "Plank") == 0;
      if (k.res_name) XFree (k.res_name);
      if (k.res_class) XFree (k.res_class);
      if (!passt || !XGetWindowAttributes (d, a[i], &at) || at.map_state != IsViewable
          || !XTranslateCoordinates (d, a[i], root, 0, 0, &x, &y, &kind))
        continue;
      /* nur ein Dock unten an diesem Bildschirm */
      if (y + at.height < m->y + m->height - 2 || x + at.width <= m->x || x >= m->x + m->width) continue;
      dock[anz_dock++] = a[i];
      if (y < dock_oben) dock_oben = y;
    }
  if (a) XFree (a);
}

static void dock_deckkraft (Display *d, double wert)
{
  int i;
  for (i = 0; i < anz_dock; i++)
    if (wert >= 1.0) XDeleteProperty (d, dock[i], a_deckkraft);
    else
      {
        unsigned long v = (unsigned long) (wert * 0xffffffffUL);
        XChangeProperty (d, dock[i], a_deckkraft, XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &v, 1);
      }
}

static void dock_ganz_oben (Display *d, Window root, int ja)
{
  int i;
  for (i = 0; i < anz_dock; i++)
    {
      XEvent e = { 0 };
      e.xclient.type = ClientMessage;
      e.xclient.window = dock[i];
      e.xclient.message_type = a_zustand;
      e.xclient.format = 32;
      e.xclient.data.l[0] = ja ? 1 : 0;
      e.xclient.data.l[1] = a_oben;
      e.xclient.data.l[3] = 2;
      XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
      if (ja) XRaiseWindow (d, dock[i]);
    }
}

static void dock_fertig_weg (Display *d, Window root)
{
  dock_ganz_oben (d, root, 0);
  XSync (d, False);
  dock_deckkraft (d, 1.0);
  dock_da = 0; dock_blende_start = 0; anz_dock = 0; dock_weg_seit = 0;
  XFlush (d);
}

static int dock_blende_schritt (Display *d, Window root)
{
  long t;
  double w;
  if (!dock_blende_start) return -1;
  t = jetzt_ms () - dock_blende_start;
  if (t >= LEISTE_BLENDE_MS)
    {
      dock_blende_start = 0;
      if (dock_blende_rein) { dock_deckkraft (d, 1.0); XFlush (d); }
      else dock_fertig_weg (d, root);
      return -1;
    }
  w = (double) t / LEISTE_BLENDE_MS;
  w = 1.0 - (1.0 - w) * (1.0 - w);
  dock_deckkraft (d, dock_blende_rein ? w : 1.0 - w);
  XFlush (d);
  return 16;
}

/* Ist ein Menue offen (z.B. Rechtsklick auf ein Dock-Symbol)?  Dann haelt es den Zeiger fest. */
static int zeiger_gefangen (Display *d, Window root)
{
  int r = XGrabPointer (d, root, False, 0, GrabModeAsync, GrabModeAsync, None, None, CurrentTime);
  if (r == GrabSuccess) { XUngrabPointer (d, CurrentTime); XFlush (d); return 0; }
  return r == AlreadyGrabbed;
}

static int dock_pruefen (Display *d, Window root, int x, int y, unsigned int knoepfe)
{
  long t = jetzt_ms ();
  int i, unten;
  XRRMonitorInfo *m = NULL;
  for (i = 0; i < anz_mon; i++)
    if (x >= mon[i].x && x < mon[i].x + mon[i].width && y >= mon[i].y && y < mon[i].y + mon[i].height)
      m = &mon[i];
  if (!m) return -1;
  unten = m->y + m->height - 1;

  if (!dock_da)
    {
      if (y < unten - 1 || (knoepfe & (Button1Mask | Button2Mask | Button3Mask)))
        { dock_rand_seit = 0; return -1; }
      if (!dock_rand_seit) dock_rand_seit = t;
      if (t - dock_rand_seit < LEISTE_WARTEN_MS)
        return (int) (LEISTE_WARTEN_MS - (t - dock_rand_seit));
      dock_rand_seit = 0;
      if (datei_da ("kein-vollbild-dock") || pausiert () || !vollbild_vorne (d, root, m)) return -1;
      docks_finden (d, root, m);
      if (!anz_dock) return -1;
      dock_da = 1; dock_weg_seit = 0;
      if (datei_da ("kein-genie")) dock_blende_start = 0;
      else { dock_deckkraft (d, 0.0); dock_blende_start = jetzt_ms (); dock_blende_rein = 1; }
      dock_ganz_oben (d, root, 1);
      XFlush (d);
      return dock_blende_start ? 16 : 100;
    }

  /* Dock ist da: bleibt, solange der Zeiger darauf ist oder eine Taste gedrueckt */
  if (dock_blende_start && !dock_blende_rein)
    {
      if (y >= dock_oben) { dock_blende_rein = 1; dock_blende_start = t - (LEISTE_BLENDE_MS - (t - dock_blende_start)); }
      return 16;
    }
  if (y >= dock_oben - LEISTE_RAND || (knoepfe & (Button1Mask | Button2Mask | Button3Mask)) || zeiger_gefangen (d, root))
    { dock_weg_seit = 0; return 100; }
  if (!dock_weg_seit) dock_weg_seit = t;
  if (t - dock_weg_seit >= LEISTE_WEG_MS)
    {
      if (datei_da ("kein-genie") || !vollbild_vorne (d, root, m)) dock_fertig_weg (d, root);
      else
        {
          long schon = dock_blende_start && dock_blende_rein ? t - dock_blende_start : LEISTE_BLENDE_MS;
          if (schon > LEISTE_BLENDE_MS) schon = LEISTE_BLENDE_MS;
          dock_blende_start = t - (LEISTE_BLENDE_MS - schon); dock_blende_rein = 0;
        }
      return dock_blende_start ? 16 : -1;
    }
  return (int) (LEISTE_WEG_MS - (t - dock_weg_seit));
}

/* X-Fehler nicht toedlich: Fenster (Leiste, Dock, Programme) koennen jederzeit verschwinden.  Ohne eigenen
 * Handler beendet Xlib das Programm beim ersten BadWindow, und es startet erst mit der naechsten Anmeldung neu. */
static int fehler_still (Display *dd, XErrorEvent *e) { (void) dd; (void) e; return 0; }

int main (void)
{
  Display *d = XOpenDisplay (NULL);
  int opcode, ev, err, ecke = -1, bereit = 1, rr_ev = -1, rr_err, zieht_zuletzt = 0;
  long seit = 0;
  int leiste_warte = -1, dock_warte = -1;
  Window root;
  XIEventMask maske;
  unsigned char bits[XIMaskLen (XI_LASTEVENT)] = { 0 };
  struct pollfd pf;

  if (!d) { fprintf (stderr, "boskoop-ecken: kein Bildschirm\n"); return 1; }
  XSetErrorHandler (fehler_still);
  if (!XQueryExtension (d, "XInputExtension", &opcode, &ev, &err)) return 1;
  {
    int major = 2, minor = 3;   /* XInput 2 ankuendigen, sonst kommen keine Roh-Ereignisse (2.3: Bremsen) */
    if (XIQueryVersion (d, &major, &minor) != Success) return 1;
    {
      int fx_ev, fx_err, fmaj = 5, fmin = 0;
      if ((major > 2 || minor >= 3) && XFixesQueryExtension (d, &fx_ev, &fx_err))
        {
          XFixesQueryVersion (d, &fmaj, &fmin);
          bremse_ok = fmaj >= 5;
        }
    }
  }
  signal (SIGCHLD, SIG_IGN);
  root = DefaultRootWindow (d);
  XISetMask (bits, XI_RawMotion);
  if (bremse_ok)
    {
      XISetMask (bits, XI_BarrierHit);
      XISetMask (bits, XI_BarrierLeave);
    }
  maske.deviceid = XIAllMasterDevices;
  maske.mask_len = sizeof bits;
  maske.mask = bits;
  XISelectEvents (d, root, &maske, 1);
  if (XRRQueryExtension (d, &rr_ev, &rr_err))
    XRRSelectInput (d, root, RRScreenChangeNotifyMask);
  monitore_holen (d, root);
  leiste_atome (d);
  XFlush (d);
  pf.fd = ConnectionNumber (d);
  pf.events = POLLIN;

  for (;;)
    {
      int warte = -1;
      if (ecke >= 0 && bereit)
        warte = (int) ((zieht_zuletzt ? WARTEN_ZIEHEN_MS : WARTEN_MS) - (jetzt_ms () - seit));
      if (warte < 0 && ecke >= 0 && bereit) warte = 0;
      {
        int b = blende_schritt (d, root), b2 = dock_blende_schritt (d, root);
        if (b >= 0 && (warte < 0 || b < warte)) warte = b;
        if (b2 >= 0 && (warte < 0 || b2 < warte)) warte = b2;
      }
      if (leiste_warte >= 0 && (warte < 0 || leiste_warte < warte)) warte = leiste_warte;
      if (dock_warte >= 0 && (warte < 0 || dock_warte < warte)) warte = dock_warte;
      if (!XPending (d) && poll (&pf, 1, warte) < 0)
        continue;
      while (XPending (d))
        {
          XEvent e;
          XNextEvent (d, &e);
          if (rr_ev >= 0 && e.type == rr_ev + RRScreenChangeNotify)
            {
              XRRUpdateConfiguration (&e);
              monitore_holen (d, root);
              oben_weg (d);
              continue;
            }
          if (e.type == MapNotify || e.type == UnmapNotify || e.type == DestroyNotify || e.type == Expose
              || e.type == MotionNotify || e.type == LeaveNotify || e.type == ButtonPress || e.type == ButtonRelease)
            {
              leiste_ereignis (d, root, &e);
              continue;
            }
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == opcode && XGetEventData (d, &e.xcookie))
            {
              if (e.xcookie.evtype == XI_BarrierHit || e.xcookie.evtype == XI_BarrierLeave)
                oben_druck_ereignis (d, (XIBarrierEvent *) e.xcookie.data);
              XFreeEventData (d, &e.xcookie);
            }
        }
      {
        Window r, c; int x, y, wx, wy, weit; unsigned int knoepfe;
        if (!XQueryPointer (d, root, &r, &c, &x, &y, &wx, &wy, &knoepfe))
          continue;
        oben_pruefen (d, root, x, y);
        leiste_warte = leiste_pruefen (d, root, x, y, knoepfe);
        dock_warte = dock_pruefen (d, root, x, y, knoepfe);
        int neu = ecke_bei (x, y, &weit);
        if (weit >= WEG) bereit = 1;
        if (neu != ecke) { ecke = neu; seit = jetzt_ms (); }
        /* Beim Ziehen (Maustaste gedrueckt, z.B. ein Bildschirmfoto vom Schreibtisch in ein Fenster) wirkt
         * wie am Mac nur "Schreibtisch": Fenster weg oder wieder her, dann dort ablegen.  Etwas laenger
         * warten, damit Fenster-an-den-Rand-Ziehen nicht aus Versehen ausloest. */
        int zieht = (knoepfe & (Button1Mask | Button2Mask | Button3Mask)) != 0;
        zieht_zuletzt = zieht;
        if (ecke >= 0 && bereit && jetzt_ms () - seit >= (zieht ? WARTEN_ZIEHEN_MS : WARTEN_MS))
          {
            char was[64];
            if (aktion (ecke, was, sizeof was) && (!zieht || strcmp (was, "schreibtisch") == 0) && !pausiert ())
              starten (was);
            bereit = 0;
          }
      }
    }
}
