/* boskoop-hilfen-dienst: kleine Bedienungshilfen wie am Mac, die im Hintergrund laufen muessen.
 *
 *   Zeiger zum Finden schuetteln   Schuettelt man die Maus (oder wischt hin und her), wird der Zeiger
 *                                  kurz gross, damit man ihn sofort sieht.
 *   Bildschirm blinken             Statt (oder zusaetzlich zu) einem Warnton blinkt der Bildschirm kurz auf
 *                                  (fuer Menschen, die schlecht hoeren).
 *
 * Einstellung: ~/.config/boskoop/bedienungshilfen.conf (Zeilen schuetteln=1, blinken=1), geschrieben von
 * boskoop-einstellungen.  SIGHUP liest sie neu; ist nichts davon an, beendet sich das Programm.
 * Wartet nur auf Ereignisse (XInput2, XKB), braucht im Ruhezustand keine Rechenzeit, ca. 2 MB Speicher.
 *
 *   boskoop-hilfen-dienst            laufen (gestartet von boskoop-hilfen anwenden)
 *   boskoop-hilfen-dienst --zeigen   Zeiger einmal gross zeigen (zum Ausprobieren)
 *   boskoop-hilfen-dienst --blinken  einmal blinken
 *
 * Bauen: cc -O2 -o boskoop-hilfen-dienst boskoop-hilfen-dienst.c $(pkg-config --cflags --libs x11 xi xfixes xext cairo) -lm
 */
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <X11/XKBlib.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xfixes.h>
#include <X11/extensions/shape.h>
#include <cairo/cairo.h>
#include <cairo/cairo-xlib.h>
#include <math.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define FENSTER 220          /* Groesse des Fensters fuer den grossen Zeiger (Pixel) */
#define SICHTBAR_MS 900      /* so lange bleibt der Zeiger nach dem letzten Schuetteln gross */
#define WACHSEN_MS 140       /* Zeit fuers Grosswerden und Kleinwerden */
#define FENSTER_MS 700       /* Zeitraum, in dem die Richtungswechsel zaehlen */
#define WECHSEL 4            /* so viele Richtungswechsel sind ein Schuetteln */
#define STRECKE 28           /* Mindeststrecke zwischen zwei Wechseln (Pixel) */
#define BLINK_MS 160

static Display *d;
static Window root;
static int scr;
static Visual *argb_visual;
static Colormap argb_cmap;
static int xi_opcode = -1, xkb_event = -1;
static volatile sig_atomic_t neu_lesen = 1, ende = 0;
static int schuetteln_an, blinken_an;

static long jetzt_ms (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

static void einstellung_lesen (void)
{
  char pfad[1024], z[128];
  const char *cfg = getenv ("XDG_CONFIG_HOME");
  FILE *f;
  if (cfg && *cfg)
    snprintf (pfad, sizeof pfad, "%s/boskoop/bedienungshilfen.conf", cfg);
  else
    snprintf (pfad, sizeof pfad, "%s/.config/boskoop/bedienungshilfen.conf", getenv ("HOME") ? getenv ("HOME") : "");
  schuetteln_an = blinken_an = 0;
  if (!(f = fopen (pfad, "r")))
    return;
  while (fgets (z, sizeof z, f))
    {
      if (!strncmp (z, "schuetteln=1", 12)) schuetteln_an = 1;
      if (!strncmp (z, "blinken=1", 9)) blinken_an = 1;
    }
  fclose (f);
}

static void signal_hup (int s) { (void) s; neu_lesen = 1; }
static void signal_ende (int s) { (void) s; ende = 1; }

/* Durchsichtiges Fenster, das keine Klicks faengt */
static Window overlay (int x, int y, int b, int h)
{
  XSetWindowAttributes a;
  Window w;
  a.override_redirect = True;
  a.background_pixel = 0;
  a.border_pixel = 0;
  a.colormap = argb_cmap;
  w = XCreateWindow (d, root, x, y, b, h, 0, 32, InputOutput, argb_visual,
                     CWOverrideRedirect | CWBackPixel | CWBorderPixel | CWColormap, &a);
  XShapeCombineRectangles (d, w, ShapeInput, 0, 0, NULL, 0, ShapeSet, Unsorted);
  {
    Atom typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE", False);
    Atom wert = XInternAtom (d, "_NET_WM_WINDOW_TYPE_NOTIFICATION", False);
    XChangeProperty (d, w, typ, XA_ATOM, 32, PropModeReplace, (unsigned char *) &wert, 1);
  }
  return w;
}

/* ---------------------------------------------------------------- grosser Zeiger */
static Window zeiger_fenster = None;
static long zeiger_bis = 0, zeiger_seit = 0;
static double zeiger_basis = 24;      /* normale Zeigergroesse */

static void pfeil (cairo_t *cr, double s)
{
  /* klassischer Pfeil, Spitze bei (0,0), Hoehe 1 */
  cairo_move_to (cr, 0, 0);
  cairo_line_to (cr, 0, 0.78 * s);
  cairo_line_to (cr, 0.19 * s, 0.61 * s);
  cairo_line_to (cr, 0.32 * s, 0.92 * s);
  cairo_line_to (cr, 0.44 * s, 0.87 * s);
  cairo_line_to (cr, 0.31 * s, 0.57 * s);
  cairo_line_to (cr, 0.55 * s, 0.57 * s);
  cairo_close_path (cr);
}

static double zeiger_faktor (long t)
{
  double max = (FENSTER - 20) / zeiger_basis;
  double f;
  if (max > 5) max = 5;
  if (t - zeiger_seit < WACHSEN_MS)
    f = (double) (t - zeiger_seit) / WACHSEN_MS;
  else if (zeiger_bis - t < WACHSEN_MS)
    f = (double) (zeiger_bis - t) / WACHSEN_MS;
  else
    f = 1;
  if (f < 0) f = 0;
  f = f * f * (3 - 2 * f);
  return 1 + (max - 1) * f;
}

static void zeiger_malen (long t)
{
  Window r, k;
  int x, y, wx, wy;
  unsigned int m;
  cairo_surface_t *fl;
  cairo_t *cr;
  double s;

  XQueryPointer (d, root, &r, &k, &x, &y, &wx, &wy, &m);
  XMoveWindow (d, zeiger_fenster, x - 10, y - 10);
  fl = cairo_xlib_surface_create (d, zeiger_fenster, argb_visual, FENSTER, FENSTER);
  cr = cairo_create (fl);
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba (cr, 0, 0, 0, 0);
  cairo_paint (cr);
  cairo_set_operator (cr, CAIRO_OPERATOR_OVER);
  s = zeiger_basis * zeiger_faktor (t);
  cairo_translate (cr, 10, 10);
  pfeil (cr, s);
  cairo_set_line_join (cr, CAIRO_LINE_JOIN_ROUND);
  cairo_set_source_rgb (cr, 0, 0, 0);
  cairo_fill_preserve (cr);
  cairo_set_line_width (cr, s * 0.06 > 1.5 ? s * 0.06 : 1.5);
  cairo_set_source_rgb (cr, 1, 1, 1);
  cairo_stroke (cr);
  cairo_destroy (cr);
  cairo_surface_destroy (fl);
  XFlush (d);
}

static void zeiger_zeigen (void)
{
  long t = jetzt_ms ();
  if (zeiger_fenster == None)
    {
      const char *g = XGetDefault (d, "Xcursor", "size");
      zeiger_basis = g ? atof (g) : 24;
      if (zeiger_basis < 16) zeiger_basis = 24;
      zeiger_fenster = overlay (0, 0, FENSTER, FENSTER);
      XMapRaised (d, zeiger_fenster);
      XFixesHideCursor (d, root);
      zeiger_seit = t;
    }
  zeiger_bis = t + SICHTBAR_MS;
  zeiger_malen (t);
}

static void zeiger_weg (void)
{
  if (zeiger_fenster == None) return;
  XDestroyWindow (d, zeiger_fenster);
  XFixesShowCursor (d, root);
  XFlush (d);
  zeiger_fenster = None;
}

/* ---------------------------------------------------------------- Schuetteln erkennen */
static long wechsel_zeit[16];
static int wechsel_n = 0;
static int letzt_x = -1, richtung = 0, strecke = 0;

static void bewegung (void)
{
  Window r, k;
  int x, y, wx, wy, dx, neu, i, j;
  unsigned int m;
  long t = jetzt_ms ();

  XQueryPointer (d, root, &r, &k, &x, &y, &wx, &wy, &m);
  if (letzt_x < 0) { letzt_x = x; return; }
  dx = x - letzt_x;
  letzt_x = x;
  if (!dx) return;
  neu = dx > 0 ? 1 : -1;
  if (neu == richtung)
    {
      strecke += abs (dx);
      return;
    }
  if (strecke >= STRECKE)
    {
      if (wechsel_n == 16)
        {
          memmove (wechsel_zeit, wechsel_zeit + 1, 15 * sizeof (long));
          wechsel_n = 15;
        }
      wechsel_zeit[wechsel_n++] = t;
    }
  richtung = neu;
  strecke = abs (dx);
  /* alte Wechsel vergessen */
  for (i = 0, j = 0; i < wechsel_n; i++)
    if (t - wechsel_zeit[i] <= FENSTER_MS)
      wechsel_zeit[j++] = wechsel_zeit[i];
  wechsel_n = j;
  if (wechsel_n >= WECHSEL)
    zeiger_zeigen ();
}

/* ---------------------------------------------------------------- Blinken */
static Window blink_fenster = None;
static long blink_bis = 0;

static void blinken (void)
{
  cairo_surface_t *fl;
  cairo_t *cr;
  int b = DisplayWidth (d, scr), h = DisplayHeight (d, scr);
  if (blink_fenster == None)
    {
      blink_fenster = overlay (0, 0, b, h);
      XMapRaised (d, blink_fenster);
    }
  fl = cairo_xlib_surface_create (d, blink_fenster, argb_visual, b, h);
  cr = cairo_create (fl);
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba (cr, 1, 1, 1, 0.55);
  cairo_paint (cr);
  cairo_destroy (cr);
  cairo_surface_destroy (fl);
  XFlush (d);
  blink_bis = jetzt_ms () + BLINK_MS;
}

static void blinken_weg (void)
{
  if (blink_fenster == None) return;
  XDestroyWindow (d, blink_fenster);
  XFlush (d);
  blink_fenster = None;
}

/* ---------------------------------------------------------------- Ereignisse */
static int xi_an = 0, xkb_an = 0;

static void ereignisse_waehlen (void)
{
  unsigned char maske[XIMaskLen (XI_LASTEVENT)] = { 0 };
  XIEventMask em;
  if (schuetteln_an != xi_an)
    {
      em.deviceid = XIAllMasterDevices;
      em.mask_len = sizeof maske;
      em.mask = maske;
      if (schuetteln_an)
        XISetMask (maske, XI_RawMotion);
      XISelectEvents (d, root, &em, 1);
      xi_an = schuetteln_an;
    }
  if (blinken_an != xkb_an && xkb_event >= 0)
    {
      XkbSelectEvents (d, XkbUseCoreKbd, XkbBellNotifyMask, blinken_an ? XkbBellNotifyMask : 0);
      xkb_an = blinken_an;
    }
  XFlush (d);
}

int main (int argc, char **argv)
{
  XVisualInfo vi;
  int ev, er, maj = 2, min = 0, op, xkb_err;
  int nur_zeigen = argc > 1 && !strcmp (argv[1], "--zeigen");
  int nur_blinken = argc > 1 && !strcmp (argv[1], "--blinken");

  if (!(d = XOpenDisplay (NULL)))
    {
      fprintf (stderr, "boskoop-hilfen-dienst: kein Bildschirm\n");
      return 1;
    }
  scr = DefaultScreen (d);
  root = RootWindow (d, scr);
  if (!XMatchVisualInfo (d, scr, 32, TrueColor, &vi))
    {
      fprintf (stderr, "boskoop-hilfen-dienst: kein durchsichtiges Fenster moeglich\n");
      return 1;
    }
  argb_visual = vi.visual;
  argb_cmap = XCreateColormap (d, root, argb_visual, AllocNone);
  if (!XQueryExtension (d, "XInputExtension", &xi_opcode, &ev, &er) || XIQueryVersion (d, &maj, &min) != Success)
    xi_opcode = -1;
  maj = XkbMajorVersion; min = XkbMinorVersion;
  if (!XkbQueryExtension (d, &op, &xkb_event, &xkb_err, &maj, &min))
    xkb_event = -1;

  if (nur_zeigen || nur_blinken)
    {
      long bis;
      if (nur_blinken) blinken ();
      else zeiger_zeigen ();
      bis = jetzt_ms () + (nur_blinken ? BLINK_MS : SICHTBAR_MS);
      while (jetzt_ms () < bis)
        {
          if (zeiger_fenster) zeiger_malen (jetzt_ms ());
          usleep (16000);
        }
      zeiger_weg ();
      blinken_weg ();
      XCloseDisplay (d);
      return 0;
    }

  signal (SIGHUP, signal_hup);
  signal (SIGTERM, signal_ende);
  signal (SIGINT, signal_ende);

  while (!ende)
    {
      struct pollfd p = { ConnectionNumber (d), POLLIN, 0 };
      int warten = -1;
      long t;

      if (neu_lesen)
        {
          neu_lesen = 0;
          einstellung_lesen ();
          if (!schuetteln_an && !blinken_an)
            break;
          if (xi_opcode < 0) schuetteln_an = 0;
          ereignisse_waehlen ();
        }
      while (XPending (d))
        {
          XEvent e;
          XNextEvent (d, &e);
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == xi_opcode)
            {
              if (XGetEventData (d, &e.xcookie))
                {
                  if (e.xcookie.evtype == XI_RawMotion)
                    bewegung ();
                  XFreeEventData (d, &e.xcookie);
                }
            }
          else if (xkb_event >= 0 && e.type == xkb_event)
            {
              XkbEvent *k = (XkbEvent *) &e;
              if (k->any.xkb_type == XkbBellNotify && blinken_an)
                blinken ();
            }
        }
      t = jetzt_ms ();
      if (zeiger_fenster)
        {
          if (t >= zeiger_bis)
            zeiger_weg ();
          else
            {
              zeiger_malen (t);
              warten = 16;
            }
        }
      if (blink_fenster)
        {
          if (t >= blink_bis)
            blinken_weg ();
          else if (warten < 0 || blink_bis - t < warten)
            warten = (int) (blink_bis - t);
        }
      if (XPending (d))
        continue;
      if (poll (&p, 1, warten) < 0 && !neu_lesen && !ende)
        usleep (1000);
    }
  zeiger_weg ();
  blinken_weg ();
  XCloseDisplay (d);
  return 0;
}
