/* boskoop-wischen: mit drei Fingern seitlich zum naechsten Schreibtisch, und der Schreibtisch gleitet wirklich
 * hinueber, wie am Mac.
 *
 * Xfce (xfwm4) wechselt Schreibtische ohne jede Bewegung, und Toucheggs eigene "Animation" ist nur ein Kreis mit
 * Pfeil am Rand.  Dieses kleine Programm legt fuer die Dauer der Geste ein Bild ueber den Bildschirm: der
 * aktuelle Schreibtisch (Hintergrund + Fenster) liegt unter den Fingern und gleitet mit ihnen zur Seite, der
 * naechste kommt von der anderen Seite nach.  Menueleiste und Dock bleiben stehen (ausser auf einem
 * Vollbild-Schreibtisch, da sind sie nicht zu sehen).  Losgelassen: ab einem Viertel des Wegs oder mit Schwung
 * geht es zum neuen Schreibtisch, sonst gleitet der alte zurueck.  Gibt es dort keinen Schreibtisch mehr, gibt
 * der Schreibtisch wie am Mac nur ein Stueck nach und federt zurueck.
 *
 * Wie: vor der Geste wird der aktuelle Schreibtisch einmal ins Bild gemalt (XComposite + XRender, also von der
 * Grafikkarte), dann wechselt xfwm4 unsichtbar darunter schon auf den neuen Schreibtisch; dessen Fenster werden
 * live gezeichnet.  Wird die Geste abgebrochen, wechselt es unsichtbar zurueck.  Danach verschwindet das Bild,
 * und darunter steht genau das, was zuletzt zu sehen war.  Klicks gehen durch das Bild hindurch.
 *
 *   boskoop-wischen links|rechts      von der Geste aus (folgt den Fingern ueber Toucheggs D-Bus)
 *   boskoop-wischen links|rechts --ohne-finger   dasselbe ohne Finger (z.B. von einer Taste aus)
 * links = Finger nach links = naechster Schreibtisch (rechts davon).
 * Ohne Fenstereffekte (Sparmodus) oder mit "Bewegung reduzieren" (~/.config/boskoop/kein-genie) wird ohne
 * Bewegung gewechselt.  Zum Ansehen in Zeitlupe: BOSKOOP_ZEITLUPE=4; BOSKOOP_WISCHEN_TEST=1 meldet beim Loslassen
 * Weg und Schwung.
 * Laeuft nur waehrend der Geste (wenige MB, danach beendet).
 *
 * Bauen: cc -O2 -o boskoop-wischen boskoop-wischen.c $(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext gio-2.0) -lm
 */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xcomposite.h>
#include <X11/extensions/Xrender.h>
#include <X11/extensions/Xfixes.h>
#include <X11/extensions/shape.h>
#include <gio/gio.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define MAX_FENSTER 64
#define SCHWELLE 0.25          /* wie am Mac: ein Viertel des Wegs reicht */
#define SCHWUNG 0.8           /* oder so schnell gewischt (Anteil des Wegs pro Sekunde), auch wenn kurz */
#define NACHGEBEN 0.07         /* kein Schreibtisch mehr: so weit (Anteil der Breite) gibt er hoechstens nach */
#define WECHSEL_RUHE_MS 230    /* so lange nach einem Wechsel, bis xfwm4 die Fenster eingeblendet hat */
#define LUECKE 18              /* dunkle Fuge zwischen den Schreibtischen (Pixel, mal HiDPI) */

typedef struct {
  Window client, rahmen;
  int x, y, w, h;
  Picture bild;
  Pixmap pix;
  int argb;
  XserverRegion form;          /* unrechteckige Fenster (XShape): nur diese Flaeche malen */
  double seit;                 /* wann abgebildet (ms): frisch abgebildete Fenster weich einblenden */
} Fenster;

typedef struct {
  Fenster f[MAX_FENSTER];
  int n;
  int vollbild;                /* ein Vollbild-Fenster auf diesem Schreibtisch: Leiste und Dock unsichtbar */
} Ebene;

static Display *d;
static int scr;
static Window root, win;
static int W, H;
static double skala = 1.0, zeitlupe = 1.0;
static Picture puffer_bild, hintergrund = None, bild_a = None;
static Pixmap puffer, pix_a;
static Ebene neu, oben;        /* Fenster des neuen Schreibtischs (live), Leiste + Dock (live) */
static int a_vollbild = 0, form_da = 0;
static int neu_dirty = 1;
static volatile int g_ende = 0, g_zaehler = 0;
static volatile double g_prozent = 0;
static GDBusConnection *touchegg = NULL;

static Atom A (const char *n) { return XInternAtom (d, n, False); }

static double jetzt (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000.0 + t.tv_nsec / 1e6;
}

static unsigned char *eigenschaft (Window w, Atom a, Atom typ, unsigned long *anz)
{
  Atom t; int fm; unsigned long n_, rest; unsigned char *p = NULL;
  if (XGetWindowProperty (d, w, a, 0, 1 << 20, False, typ, &t, &fm, &n_, &rest, &p) != Success || !p)
    { *anz = 0; return NULL; }
  *anz = n_;
  return p;
}

static long karte (Window w, const char *name, long ersatz)
{
  unsigned long anz; long *p = (long *) eigenschaft (w, A (name), XA_CARDINAL, &anz);
  long v = (p && anz) ? p[0] : ersatz;
  if (p) XFree (p);
  return v;
}

static int hat_atom (Window w, const char *eig, const char *wert)
{
  unsigned long anz, i; Atom *p = (Atom *) eigenschaft (w, A (eig), XA_ATOM, &anz);
  int ja = 0; Atom ziel = A (wert);
  for (i = 0; p && i < anz; i++) if (p[i] == ziel) ja = 1;
  if (p) XFree (p);
  return ja;
}

static Window rahmen_von (Window w)
{
  Window r, eltern, *kinder; unsigned int nk;
  for (;;)
    {
      if (!XQueryTree (d, w, &r, &eltern, &kinder, &nk)) return None;
      if (kinder) XFree (kinder);
      if (eltern == root || eltern == None) return w;
      w = eltern;
    }
}

static void nachricht (Window w, const char *typ, long a0, long a1)
{
  XEvent e;
  memset (&e, 0, sizeof e);
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.message_type = A (typ);
  e.xclient.format = 32;
  e.xclient.data.l[0] = a0; e.xclient.data.l[1] = a1;
  XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
}

static void wechseln (long ziel)
{
  nachricht (root, "_NET_CURRENT_DESKTOP", ziel, CurrentTime);
  XFlush (d);
}

/* Hintergrundbild: das Schreibtisch-Fenster von xfdesktop (mit den Symbolen) */
static void hintergrund_holen (void)
{
  Window r, eltern, *kinder; unsigned int nk, k;
  if (!XQueryTree (d, root, &r, &eltern, &kinder, &nk)) return;
  for (k = 0; k < nk && hintergrund == None; k++)
    {
      Window kw = kinder[k], *enk, r2, e2; unsigned int ne, j;
      Window kandidaten[32]; int nkand = 0;
      kandidaten[nkand++] = kw;
      if (XQueryTree (d, kw, &r2, &e2, &enk, &ne))
        { for (j = 0; j < ne && nkand < 32; j++) kandidaten[nkand++] = enk[j]; if (enk) XFree (enk); }
      for (j = 0; j < (unsigned) nkand; j++)
        if (hat_atom (kandidaten[j], "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP"))
          {
            XWindowAttributes at;
            if (XGetWindowAttributes (d, kw, &at) && at.map_state == IsViewable)
              {
                XRenderPictureAttributes pa = { .subwindow_mode = IncludeInferiors };
                hintergrund = XRenderCreatePicture (d, XCompositeNameWindowPixmap (d, kw),
                                                    XRenderFindVisualFormat (d, at.visual), CPSubwindowMode, &pa);
              }
            break;
          }
    }
  if (kinder) XFree (kinder);
}

static void ebene_leeren (Ebene *e)
{
  int i;
  for (i = 0; i < e->n; i++)
    {
      XRenderFreePicture (d, e->f[i].bild);
      XFreePixmap (d, e->f[i].pix);
      if (e->f[i].form) XFixesDestroyRegion (d, e->f[i].form);
    }
  e->n = 0; e->vollbild = 0;
}

/* Fenster einsammeln, von hinten nach vorne.  welcher >= 0: die Fenster dieses Schreibtischs (ohne die auf
 * allen Schreibtischen); welcher < 0: was stehen bleibt (Leiste, Dock, Fenster auf allen Schreibtischen). */
static void sammeln (Ebene *e, long welcher, Ebene *alt)
{
  unsigned long anz, i;
  Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST_STACKING"), XA_WINDOW, &anz);
  Ebene vorher = { .n = 0 };
  if (alt) { vorher = *alt; alt->n = 0; }
  e->n = 0; e->vollbild = 0;
  for (i = 0; liste && i < anz && e->n < MAX_FENSTER; i++)
    {
      Window c = liste[i], r;
      long desk = karte (c, "_NET_WM_DESKTOP", -1);
      int ueberall = desk == 0xFFFFFFFFL || desk == -1;
      int dock = hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK");
      XWindowAttributes at;
      int k, gefunden = -1;
      if (c == win) continue;
      if (hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP")) continue;
      if (welcher >= 0 ? (dock || ueberall || desk != welcher) : !(dock || ueberall)) continue;
      if (hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_HIDDEN")) continue;
      r = rahmen_von (c);
      if (!r || !XGetWindowAttributes (d, r, &at) || at.map_state != IsViewable) continue;
      if (welcher >= 0 && hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_FULLSCREEN")) e->vollbild = 1;
      /* schon von vorher bekannt (Neu-Einsammeln nach einem Abbilden): behalten */
      for (k = 0; k < vorher.n; k++)
        if (vorher.f[k].rahmen == r) { gefunden = k; break; }
      if (gefunden >= 0)
        {
          Fenster x = vorher.f[gefunden];
          vorher.f[gefunden].bild = None;
          x.x = at.x; x.y = at.y;
          e->f[e->n++] = x;
          continue;
        }
      {
        Fenster *x = &e->f[e->n];
        XRenderPictFormat *pf = XRenderFindVisualFormat (d, at.visual);
        XRenderPictureAttributes pa = { .subwindow_mode = IncludeInferiors };
        memset (x, 0, sizeof *x);
        x->client = c; x->rahmen = r;
        x->x = at.x; x->y = at.y;
        x->w = at.width + 2 * at.border_width; x->h = at.height + 2 * at.border_width;
        x->pix = XCompositeNameWindowPixmap (d, r);
        x->argb = pf && pf->type == PictTypeDirect && pf->direct.alphaMask;
        x->bild = XRenderCreatePicture (d, x->pix, pf, CPSubwindowMode, &pa);
        x->seit = jetzt ();
        {
          int bs, xb, yb, cs, xc, yc; unsigned int wb, hb, wc, hc;
          if (form_da && XShapeQueryExtents (d, r, &bs, &xb, &yb, &wb, &hb, &cs, &xc, &yc, &wc, &hc) && bs)
            x->form = XFixesCreateRegionFromWindow (d, r, WindowRegionBounding);
        }
        e->n++;
      }
    }
  for (i = 0; i < (unsigned long) vorher.n; i++)
    if (vorher.f[i].bild != None)
      {
        XRenderFreePicture (d, vorher.f[i].bild); XFreePixmap (d, vorher.f[i].pix);
        if (vorher.f[i].form) XFixesDestroyRegion (d, vorher.f[i].form);
      }
  if (liste) XFree (liste);
}

static void fuellen (Picture ziel, double x, double y, double w, double h, double a)
{
  XRenderColor c = { 0, 0, 0, (unsigned short) (a * 65535) };
  if (w <= 0 || h <= 0 || a <= 0) return;
  XRenderFillRectangle (d, PictOpOver, ziel, &c, (int) lround (x), (int) lround (y), (unsigned) lround (w), (unsigned) lround (h));
}

/* weicher Schatten unter einem Fenster, aehnlich dem von xfwm4 (damit am Ende nichts springt) */
static void schatten (Picture ziel, double x, double y, double w, double h, double a)
{
  int i;
  for (i = 1; i <= 6; i++)
    fuellen (ziel, x - i * skala, y - i * skala + 4 * skala, w + 2 * i * skala, h + 2 * i * skala, a * 0.035);
}

static void fenster_malen (Picture ziel, Fenster *x, double dx, double deckkraft, int mit_schatten)
{
  Picture maske = None;
  if (x->x + dx + x->w < 0 || x->x + dx > W) return;
  if (mit_schatten && !x->argb && !x->form) schatten (ziel, x->x + dx, x->y, x->w, x->h, deckkraft);
  if (x->form) XFixesSetPictureClipRegion (d, ziel, (int) lround (x->x + dx), x->y, x->form);
  if (deckkraft < 0.999)
    {
      XRenderColor c = { 0, 0, 0, (unsigned short) (fmax (0, deckkraft) * 65535) };
      maske = XRenderCreateSolidFill (d, &c);
    }
  XRenderComposite (d, (x->argb || maske) ? PictOpOver : PictOpSrc, x->bild, maske, ziel, 0, 0, 0, 0,
                    (int) lround (x->x + dx), x->y, (unsigned) x->w, (unsigned) x->h);
  if (x->form) XFixesSetPictureClipRegion (d, ziel, 0, 0, None);
  if (maske) XRenderFreePicture (d, maske);
}

static void hintergrund_malen (Picture ziel, double dx)
{
  XRenderColor schwarz = { 0, 0, 0, 0xffff };
  if (dx <= -W || dx >= W) return;
  if (hintergrund)
    XRenderComposite (d, PictOpSrc, hintergrund, None, ziel, 0, 0, 0, 0, (int) lround (dx), 0, W, H);
  else
    XRenderFillRectangle (d, PictOpSrc, ziel, &schwarz, (int) lround (dx), 0, W, H);
}

/* Der aktuelle Schreibtisch, einmal als Bild (vor dem Wechsel) */
static void bild_a_malen (long akt)
{
  Ebene e = { .n = 0 };
  int i;
  pix_a = XCreatePixmap (d, root, W, H, DefaultDepth (d, scr));
  bild_a = XRenderCreatePicture (d, pix_a, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
  hintergrund_malen (bild_a, 0);
  sammeln (&e, akt, NULL);
  for (i = 0; i < e.n; i++) fenster_malen (bild_a, &e.f[i], 0, 1, 1);
  a_vollbild = e.vollbild;
  ebene_leeren (&e);
}

/* p: wie weit gewischt, 0 = alter Schreibtisch, 1 = neuer.  seite: +1 = neuer kommt von rechts. */
static void malen (double p, int seite, int ziel_da)
{
  double luecke = LUECKE * skala;
  double dx_a = -seite * p * (W + luecke), dx_b = dx_a + seite * (W + luecke);
  double t = jetzt (), leiste;
  int i;
  XRenderColor fuge = { 0x0800, 0x0800, 0x0a00, 0xffff };
  XRenderFillRectangle (d, PictOpSrc, puffer_bild, &fuge, 0, 0, W, H);
  XRenderComposite (d, PictOpSrc, bild_a, None, puffer_bild, 0, 0, 0, 0, (int) lround (dx_a), 0, W, H);
  if (ziel_da && fabs (dx_b) < W)
    {
      hintergrund_malen (puffer_bild, dx_b);
      for (i = 0; i < neu.n; i++)
        fenster_malen (puffer_bild, &neu.f[i], dx_b, fmin (1, (t - neu.f[i].seit) / 120.0), 1);
    }
  /* Leiste und Dock stehen still; auf einem Vollbild-Schreibtisch sind sie nicht da */
  leiste = (1 - p) * (a_vollbild ? 0 : 1) + p * (ziel_da && neu.vollbild ? 0 : 1);
  if (!ziel_da) leiste = a_vollbild ? 0 : 1;
  for (i = 0; i < oben.n; i++)
    fenster_malen (puffer_bild, &oben.f[i], 0, leiste, 0);
  XCopyArea (d, puffer, win, DefaultGC (d, scr), 0, 0, W, H, 0, 0);
}

/* ---- Trackpad: Touchegg meldet die Wisch-Geste mit Fortschritt in Prozent (D-Bus) ---- */
static void geste_signal (GDBusConnection *c, const gchar *sender, const gchar *pfad, const gchar *schnittstelle,
                          const gchar *signal, GVariant *werte, gpointer daten)
{
  guint32 typ, richtung, geraet; gdouble prozent; gint32 finger; guint64 zeit;
  (void) c; (void) sender; (void) pfad; (void) schnittstelle; (void) daten;
  g_variant_get (werte, "(uudiut)", &typ, &richtung, &prozent, &finger, &geraet, &zeit);
  if (typ != 1) return;                 /* nur Wischen */
  g_prozent = prozent; g_zaehler++;
  if (strcmp (signal, "OnGestureEnd") == 0) g_ende = 1;
}

static void touchegg_verbinden (void)
{
  GError *fehler = NULL;
  touchegg = g_dbus_connection_new_for_address_sync ("unix:abstract=touchegg",
               G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT, NULL, NULL, &fehler);
  if (!touchegg) { if (fehler) g_error_free (fehler); return; }
  g_dbus_connection_signal_subscribe (touchegg, NULL, "io.github.joseexposito.Touchegg", NULL,
                                      "/io/github/joseexposito/Touchegg", NULL, G_DBUS_SIGNAL_FLAGS_NONE,
                                      geste_signal, NULL, NULL);
}

static void glib_abarbeiten (void)
{
  while (g_main_context_iteration (NULL, FALSE)) ;
}

/* X-Ereignisse: neue Fenster auf dem neuen Schreibtisch abgebildet?  Uebernommen worden (zweites Wischen)? */
static int x_abholen (Atom auswahl)
{
  int weg = 0;
  while (XPending (d))
    {
      XEvent e;
      XNextEvent (d, &e);
      if (e.type == MapNotify || e.type == UnmapNotify || e.type == ConfigureNotify) neu_dirty = 1;
      else if (e.type == SelectionClear && e.xselectionclear.selection == auswahl) weg = 1;
    }
  return weg;
}

static void bild_warten (double start, double ms)
{
  double rest = ms - (jetzt () - start);
  if (rest > 0) usleep ((useconds_t) (rest * 1000));
}

static int bewegung_aus (void)
{
  const char *h = getenv ("HOME");
  char pfad[512];
  if (!h) return 0;
  snprintf (pfad, sizeof pfad, "%s/.config/boskoop/kein-genie", h);
  return access (pfad, F_OK) == 0;
}

int main (int argc, char **argv)
{
  int ev, er, i, seite = 0, finger = 1, ziel_da, fertig, abgeloest = 0;
  long akt, anz, ziel;
  double p = 0, letzt, start, t_wechsel = 0, hist_t[8] = { 0 }, hist_p[8] = { 0 };
  int hist_i = 0;
  Atom auswahl;
  Window vorgaenger;
  for (i = 1; i < argc; i++)
    {
      if (strcmp (argv[i], "links") == 0) seite = 1;
      else if (strcmp (argv[i], "rechts") == 0) seite = -1;
      else if (strcmp (argv[i], "--ohne-finger") == 0) finger = 0;
    }
  if (!seite) { fprintf (stderr, "Aufruf: boskoop-wischen links|rechts [--ohne-finger]\n"); return 1; }
  if (getenv ("BOSKOOP_ZEITLUPE")) zeitlupe = fmax (1, atof (getenv ("BOSKOOP_ZEITLUPE")));
  if (!(d = XOpenDisplay (NULL))) { fprintf (stderr, "boskoop-wischen: kein Bildschirm\n"); return 1; }
  scr = DefaultScreen (d);
  root = RootWindow (d, scr);
  W = DisplayWidth (d, scr); H = DisplayHeight (d, scr);

  /* Schon ein Wischen unterwegs (schnell zweimal gewischt)?  Das alte springt ans Ende, dann geht es weiter. */
  auswahl = A ("_BOSKOOP_WISCHEN");
  vorgaenger = XGetSelectionOwner (d, auswahl);
  if (vorgaenger != None)
    {
      XSelectInput (d, vorgaenger, StructureNotifyMask);
      XSetSelectionOwner (d, auswahl, root, CurrentTime);   /* vorlaeufig, damit das alte aufgibt */
      XSync (d, False);
      start = jetzt ();
      while (jetzt () - start < 400)
        {
          XEvent e;
          if (XCheckTypedWindowEvent (d, vorgaenger, DestroyNotify, &e)) break;
          { XWindowAttributes at; if (!XGetWindowAttributes (d, vorgaenger, &at)) break; }
          usleep (5000);
        }
      usleep (20000);
    }

  akt = karte (root, "_NET_CURRENT_DESKTOP", 0);
  anz = karte (root, "_NET_NUMBER_OF_DESKTOPS", 1);
  ziel = akt + seite;
  ziel_da = ziel >= 0 && ziel < anz;

  /* Ohne Fenstereffekte gibt es keine Fensterbilder; mit "Bewegung reduzieren" keine Bewegung */
  {
    char name[32]; snprintf (name, sizeof name, "_NET_WM_CM_S%d", scr);
    if (XGetSelectionOwner (d, A (name)) == None || bewegung_aus ()
        || !XCompositeQueryExtension (d, &ev, &er) || !XRenderQueryExtension (d, &ev, &er))
      {
        if (ziel_da) wechseln (ziel);
        XSync (d, False);
        return 0;
      }
  }
  {
    char *dpi = XGetDefault (d, "Xft", "dpi");
    if (dpi && atof (dpi) > 0) skala = atof (dpi) / 96.0;
    if (skala < 1) skala = 1;
  }
  { int se, sf, ma = 5, mi = 0; form_da = XShapeQueryExtension (d, &se, &sf) && XFixesQueryExtension (d, &se, &sf) && XFixesQueryVersion (d, &ma, &mi); }
  if (finger) touchegg_verbinden ();
  if (!touchegg) finger = 0;

  hintergrund_holen ();
  bild_a_malen (akt);
  sammeln (&oben, -1, NULL);

  {
    XSetWindowAttributes wa;
    XRectangle leer;
    XserverRegion r;
    wa.override_redirect = True;
    wa.background_pixmap = None;
    wa.event_mask = 0;
    win = XCreateWindow (d, root, 0, 0, W, H, 0, CopyFromParent, InputOutput, CopyFromParent,
                         CWOverrideRedirect | CWBackPixmap | CWEventMask, &wa);
    XStoreName (d, win, "Schreibtisch wechseln");
    {
      XClassHint ch = { "boskoop-wischen", "Boskoop-wischen" };
      XSetClassHint (d, win, &ch);
    }
    /* Klicks gehen hindurch */
    if (XFixesQueryExtension (d, &ev, &er))
      {
        memset (&leer, 0, sizeof leer);
        r = XFixesCreateRegion (d, &leer, 0);
        XFixesSetWindowShapeRegion (d, win, ShapeInput, 0, 0, r);
        XFixesDestroyRegion (d, r);
      }
  }
  puffer = XCreatePixmap (d, win, W, H, DefaultDepth (d, scr));
  puffer_bild = XRenderCreatePicture (d, puffer, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
  XSetSelectionOwner (d, auswahl, win, CurrentTime);
  XSelectInput (d, root, SubstructureNotifyMask);

  /* erstes Bild = genau der Bildschirm jetzt; erst dann zeigen, dann unsichtbar darunter wechseln */
  malen (0, seite, 0);
  XMapRaised (d, win);
  XSync (d, False);
  malen (0, seite, 0);
  XSync (d, False);
  if (ziel_da)
    {
      wechseln (ziel);
      XSync (d, False);
      t_wechsel = jetzt ();
    }

  /* den Fingern folgen */
  letzt = start = jetzt ();
  fertig = 0;
  if (finger)
    {
      double warte_bis = start + 300;
      for (;;)
        {
          double s = jetzt (), roh, soll;
          glib_abarbeiten ();
          if (x_abholen (auswahl)) { abgeloest = 1; break; }
          if (neu_dirty && ziel_da) { neu_dirty = 0; sammeln (&neu, ziel, &neu); }
          /* noch gar keine Meldung von Touchegg: die Geste war schon vorbei, also einfach ganz wischen */
          if (g_zaehler == 0 && s > warte_bis) { fertig = 1; break; }
          roh = fmin (1, fmax (0, g_prozent / 100.0));
          /* kein Schreibtisch mehr: nur ein Stueck nachgeben, immer zaeher */
          soll = ziel_da ? roh : NACHGEBEN * (1 - exp (-roh * 3));
          p += (soll - p) * fmin (1, (s - letzt) / 35.0);   /* weich hinterher, aber eng an den Fingern */
          letzt = s;
          hist_t[hist_i % 8] = s; hist_p[hist_i % 8] = roh; hist_i++;
          malen (p, seite, ziel_da);
          XSync (d, False);
          if (g_ende) break;
          bild_warten (s, 1000.0 / 60);
        }
      if (!abgeloest && !fertig)
        {
          /* losgelassen: ab einem Viertel, oder mit Schwung (schnell gewischt, auch wenn kurz) */
          double v = 0;
          int k = hist_i - 1, j = hist_i > 8 ? hist_i - 8 : 0;
          while (j < k && hist_t[k % 8] - hist_t[j % 8] > 120) j++;
          if (k > j && hist_t[k % 8] > hist_t[j % 8])
            v = (hist_p[k % 8] - hist_p[j % 8]) / (hist_t[k % 8] - hist_t[j % 8]) * 1000;   /* Anteil pro Sekunde */
          if (getenv ("BOSKOOP_WISCHEN_TEST")) fprintf (stderr, "losgelassen bei %.0f %%, Schwung %.2f/s\n", g_prozent, v);
          fertig = ziel_da && (g_prozent / 100.0 >= SCHWELLE || (v > SCHWUNG && g_prozent > 5));
        }
    }
  else
    fertig = 1;
  if (!ziel_da) fertig = 0;

  /* zu Ende gleiten: ausrollen wie am Mac (rasch, dann sanft) */
  {
    double von = p, bis = fertig && !abgeloest ? 1 : 0, dauer, t;
    dauer = (abgeloest ? 0 : (ziel_da ? 160 + 260 * fabs (bis - von) : 260)) * zeitlupe;
    start = jetzt ();
    if (!fertig && ziel_da)
      {
        wechseln (akt);   /* abgebrochen: unsichtbar zurueck, waehrend der alte zurueckgleitet */
        XSync (d, False);
        t_wechsel = jetzt ();
      }
    do
      {
        double s = jetzt (), q;
        glib_abarbeiten ();
        if (x_abholen (auswahl)) { abgeloest = 1; dauer = 0; }
        if (neu_dirty && ziel_da) { neu_dirty = 0; sammeln (&neu, ziel, &neu); }
        t = dauer > 0 ? fmin (1, (s - start) / dauer) : 1;
        q = 1 - pow (1 - t, 3);
        p = von + (bis - von) * q;
        malen (p, seite, ziel_da);
        XSync (d, False);
        if (t < 1) bild_warten (s, 1000.0 / 60);
      }
    while (t < 1);
  }
  /* Nach einem Wechsel blendet xfwm4 die Fenster weich ein (180 ms, einblenden.patch) und sie malen ihren Inhalt
   * neu: so lange bleibt das Bild noch liegen, dann ist darunter alles fertig */
  if (ziel_da)
    {
      double rest = WECHSEL_RUHE_MS - (jetzt () - t_wechsel);
      if (abgeloest) rest = fmin (rest, 60);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  XUnmapWindow (d, win);
  XSync (d, False);
  XDestroyWindow (d, win);
  XSync (d, False);
  return 0;
}
