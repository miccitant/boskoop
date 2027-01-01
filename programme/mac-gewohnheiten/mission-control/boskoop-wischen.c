/* boskoop-wischen: mit drei Fingern seitlich zum naechsten Schreibtisch, und der Schreibtisch gleitet wirklich
 * hinueber, wie am Mac.
 *
 * Xfce (xfwm4) wechselt Schreibtische ohne jede Bewegung, und Toucheggs eigene "Animation" ist nur ein Kreis mit
 * Pfeil am Rand.  Dieses kleine Programm legt fuer die Dauer der Geste ein Bild ueber den Bildschirm: der
 * aktuelle Schreibtisch (Hintergrund + Fenster) liegt unter den Fingern und gleitet genau mit ihnen zur Seite, der
 * naechste kommt nahtlos von der anderen Seite nach.  Jeder Bildschirm gleitet fuer sich (ein Fernseher daneben
 * gibt keine schwarzen Streifen).  Menueleiste und Dock bleiben stehen (ausser auf einem Vollbild-Schreibtisch).
 * Losgelassen: ab einem Viertel des Wegs oder mit Schwung geht es zum neuen Schreibtisch, sonst gleitet der alte
 * zurueck.  Gibt es dort keinen Schreibtisch mehr, gibt er wie am Mac nur ein Stueck nach und federt zurueck.
 *
 * Damit es auch auf alten MacBooks fluessig bleibt, wechselt xfwm4 erst beim Loslassen: waehrend die Finger
 * ziehen, zeigt der naechste Schreibtisch das Bild, das beim letzten Wegwischen von ihm gemerkt wurde (nur im RAM,
 * $XDG_RUNTIME_DIR/boskoop-wischen, halbe Aufloesung).  Passt das Bild nicht mehr (andere Fenster, verschoben),
 * oder gibt es noch keins, wird wie frueher sofort gewechselt und der neue Schreibtisch live gemalt.  Am Ende
 * blendet das Bild kurz aus, darunter steht der echte Schreibtisch.  Klicks gehen durch das Bild hindurch.
 *
 *   boskoop-wischen links|rechts      von der Geste aus (folgt den Fingern ueber Toucheggs D-Bus)
 *   boskoop-wischen links|rechts --ohne-finger   dasselbe ohne Finger (z.B. von einer Taste aus)
 * links = Finger nach links = naechster Schreibtisch (rechts davon).
 * Ohne Fenstereffekte (Sparmodus), mit "Bewegung reduzieren" (~/.config/boskoop/kein-genie) und wenn Mission
 * Control oder der Obstkorb offen ist, wird ohne Bewegung gewechselt.  Zum Ansehen in Zeitlupe: BOSKOOP_ZEITLUPE=4;
 * BOSKOOP_WISCHEN_TEST=1 meldet Startzeit, Bilder pro Sekunde, Weg und Schwung.
 * Laeuft nur waehrend der Geste (wenige MB, danach beendet).
 *
 * Bauen: cc -O2 -o boskoop-wischen boskoop-wischen.c $(pkg-config --cflags --libs x11 xcomposite xrender xfixes xext xrandr gio-2.0) -lm
 */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/extensions/Xrandr.h>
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
#include <stdint.h>
#include <sys/stat.h>

#define MAX_FENSTER 64
#define SCHWELLE 0.25          /* wie am Mac: ein Viertel des Wegs reicht */
#define SCHWUNG 0.8           /* oder so schnell gewischt (Anteil des Wegs pro Sekunde), auch wenn kurz */
#define NACHGEBEN 0.07         /* kein Schreibtisch mehr: so weit (Anteil der Breite) gibt er hoechstens nach */
#define WECHSEL_RUHE_MS 230    /* so lange nach einem Wechsel, bis xfwm4 die Fenster eingeblendet hat */
#define AUSBLENDEN_MS 110      /* am Ende blendet das Bild weich aus, darunter der echte Schreibtisch */
#define MAX_MON 8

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
static Picture puffer_bild, hintergrund = None, bild_a = None, bild_b = None;
static Pixmap puffer, pix_a, pix_b = None;
typedef struct { int x, y, w, h; } Mon;
static Mon mon[MAX_MON];
static int n_mon = 0;
static int test = 0;
static Ebene neu, oben;        /* Fenster des neuen Schreibtischs (live), Leiste + Dock (live) */
static int a_vollbild = 0, form_da = 0;
static int neu_dirty = 1;
#define STILL_MS 10000         /* so lange ohne Meldung von Touchegg: Geste gilt als losgelassen */
static volatile int g_ende = 0, g_zaehler = 0;
static volatile double g_prozent = 0, g_letzte = 0;   /* g_letzte: Zeit der letzten Meldung von Touchegg */
static GDBusConnection *touchegg = NULL;
#define TOUCHEGG_WARTEN_MS 500   /* laenger antwortet ein gesundes Touchegg nie */

static Atom A (const char *n) { return XInternAtom (d, n, False); }

/* X-Fehler still schlucken: ein Fenster kann jederzeit verschwinden (BadWindow), der Vorgaenger beim schnellen
 * zweiten Wischen auch. Ohne das beendete Xlib das Programm und das Wischen ging verloren. */
static int fehler_still (Display *dd, XErrorEvent *e) { (void) dd; (void) e; return 0; }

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

/* Widgets am Schreibtisch (programme/fensterbrett: auf allen Schreibtischen, unter allen Fenstern) gehoeren zum
 * Hintergrund und gleiten mit ihm mit */
static int ist_widget (Window w)
{
  long desk = karte (w, "_NET_WM_DESKTOP", -1);
  return (desk == 0xFFFFFFFFL || desk == -1) && hat_atom (w, "_NET_WM_STATE", "_NET_WM_STATE_BELOW") &&
         !hat_atom (w, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK");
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
      int widget = ueberall && ist_widget (c);
      XWindowAttributes at;
      int k, gefunden = -1;
      if (c == win) continue;
      if (hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP")) continue;
      if (welcher >= 0 ? (dock || (!widget && (ueberall || desk != welcher))) : (widget || !(dock || ueberall))) continue;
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


/* ---------------------------------------------------------------- Zeichnen, je Bildschirm */

/* Den Teil eines Bildes (liegt im Bildschirm bei ox/oy, Groesse ow x oh), der auf Monitor m faellt, um dx
 * verschoben zeichnen, und nur innerhalb von m: so gleitet jeder Bildschirm fuer sich. */
static void teil (Picture quelle, Picture maske, int op, int ox, int oy, int ow, int oh, const Mon *m, double dx)
{
  int sx0 = ox > m->x ? ox : m->x, sx1 = ox + ow < m->x + m->w ? ox + ow : m->x + m->w;
  int sy0 = oy > m->y ? oy : m->y, sy1 = oy + oh < m->y + m->h ? oy + oh : m->y + m->h;
  int idx = (int) lround (dx), d0, d1;
  if (sx1 <= sx0 || sy1 <= sy0) return;
  d0 = sx0 + idx; d1 = sx1 + idx;
  if (d0 < m->x) d0 = m->x;
  if (d1 > m->x + m->w) d1 = m->x + m->w;
  if (d1 <= d0) return;
  XRenderComposite (d, op, quelle, maske, puffer_bild, d0 - idx - ox, sy0 - oy, 0, 0, d0, sy0,
                    (unsigned) (d1 - d0), (unsigned) (sy1 - sy0));
}

static void rechteck (double x, double y, double w, double h, double a, const Mon *m, double dx)
{
  XRenderColor c = { 0, 0, 0, (unsigned short) (a * 65535) };
  Picture f;
  if (w <= 0 || h <= 0 || a <= 0) return;
  f = XRenderCreateSolidFill (d, &c);
  teil (f, None, PictOpOver, (int) lround (x), (int) lround (y), (int) lround (w), (int) lround (h), m, dx);
  XRenderFreePicture (d, f);
}

static void fenster_teil (Fenster *x, double dx, double deckkraft, int mit_schatten, const Mon *m)
{
  Picture maske = None;
  int i;
  if (mit_schatten && !x->argb && !x->form)   /* weicher Schatten wie der von xfwm4 */
    for (i = 1; i <= 6; i++)
      rechteck (x->x - i * skala, x->y - i * skala + 4 * skala, x->w + 2 * i * skala, x->h + 2 * i * skala,
                deckkraft * 0.035, m, dx);
  if (deckkraft < 0.999)
    {
      XRenderColor c = { 0, 0, 0, (unsigned short) (fmax (0, deckkraft) * 65535) };
      maske = XRenderCreateSolidFill (d, &c);
    }
  if (x->form) XFixesSetPictureClipRegion (d, puffer_bild, (int) lround (x->x + dx), x->y, x->form);
  teil (x->bild, maske, (x->argb || maske) ? PictOpOver : PictOpSrc, x->x, x->y, x->w, x->h, m, dx);
  if (x->form) XFixesSetPictureClipRegion (d, puffer_bild, 0, 0, None);
  if (maske) XRenderFreePicture (d, maske);
}

/* Fenster einfach an ihren Platz malen (fuer die gemerkten Bilder) */
static void ebene_flach (Picture ziel, Ebene *e)
{
  XRenderColor schwarz = { 0, 0, 0, 0xffff };
  Picture alt = puffer_bild;
  Mon ganz = { 0, 0, W, H };
  int i;
  puffer_bild = ziel;
  if (hintergrund) XRenderComposite (d, PictOpSrc, hintergrund, None, ziel, 0, 0, 0, 0, 0, 0, W, H);
  else XRenderFillRectangle (d, PictOpSrc, ziel, &schwarz, 0, 0, W, H);
  for (i = 0; i < e->n; i++) fenster_teil (&e->f[i], 0, 1, 1, &ganz);
  puffer_bild = alt;
}

/* Der aktuelle Schreibtisch, einmal als Bild (vor dem Wechsel) */
static void bild_a_malen (long akt)
{
  Ebene e = { .n = 0 };
  pix_a = XCreatePixmap (d, root, W, H, DefaultDepth (d, scr));
  bild_a = XRenderCreatePicture (d, pix_a, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
  sammeln (&e, akt, NULL);
  ebene_flach (bild_a, &e);
  a_vollbild = e.vollbild;
  ebene_leeren (&e);
}

/* p: wie weit gewischt, 0 = alter Schreibtisch, 1 = neuer.  seite: +1 = neuer kommt von rechts.
 * b_live: neuer Schreibtisch live (schon gewechselt), sonst sein gemerktes Bild (bild_b) */
static void malen (double p, int seite, int ziel_da, int b_live, int b_vollbild)
{
  double leiste;
  int i, k;
  double t = jetzt ();
  XRenderColor fuge = { 0, 0, 0, 0xffff };
  XRenderFillRectangle (d, PictOpSrc, puffer_bild, &fuge, 0, 0, W, H);
  for (k = 0; k < n_mon; k++)
    {
      const Mon *m = &mon[k];
      double dx_a = -seite * p * m->w, dx_b = dx_a + seite * m->w;
      teil (bild_a, None, PictOpSrc, 0, 0, W, H, m, dx_a);
      if (!ziel_da || fabs (dx_b) >= m->w) continue;
      if (b_live)
        {
          if (hintergrund) teil (hintergrund, None, PictOpSrc, 0, 0, W, H, m, dx_b);
          for (i = 0; i < neu.n; i++)
            fenster_teil (&neu.f[i], dx_b, fmin (1, (t - neu.f[i].seit) / 120.0), 1, m);
        }
      else if (bild_b)
        teil (bild_b, None, PictOpSrc, 0, 0, W, H, m, dx_b);
    }
  /* Leiste und Dock stehen still; auf einem Vollbild-Schreibtisch sind sie nicht da */
  leiste = (1 - p) * (a_vollbild ? 0 : 1) + p * (ziel_da && b_vollbild ? 0 : 1);
  if (!ziel_da) leiste = a_vollbild ? 0 : 1;
  {
    Mon ganz = { 0, 0, W, H };
    for (i = 0; i < oben.n; i++) fenster_teil (&oben.f[i], 0, leiste, 0, &ganz);
  }
  XCopyArea (d, puffer, win, DefaultGC (d, scr), 0, 0, W, H, 0, 0);
}

static void monitore_holen (void)
{
  int i, n = 0;
  XRRMonitorInfo *m = XRRGetMonitors (d, root, True, &n);
  for (i = 0; m && i < n && n_mon < MAX_MON; i++)
    if (m[i].width > 0 && m[i].height > 0)
      mon[n_mon++] = (Mon) { m[i].x, m[i].y, m[i].width, m[i].height };
  if (m) XRRFreeMonitors (m);
  /* gespiegelte (gleiche Flaeche) und umfassende Monitore weglassen, sonst wuerde doppelt gemalt */
  for (i = 0; i < n_mon; i++)
    {
      int j, weg = 0;
      for (j = 0; j < n_mon && !weg; j++)
        {
          Mon *a = &mon[i], *b = &mon[j];
          int gleich = a->x == b->x && a->y == b->y && a->w == b->w && a->h == b->h;
          int umfasst = a->x <= b->x && a->y <= b->y && a->x + a->w >= b->x + b->w && a->y + a->h >= b->y + b->h;
          if (j != i && ((gleich && j < i) || (umfasst && !gleich))) weg = 1;
        }
      if (weg) { mon[i--] = mon[--n_mon]; }
    }
  if (!n_mon) mon[n_mon++] = (Mon) { 0, 0, W, H };
}

/* ---------------------------------------------------------------- gemerkte Bilder der Schreibtische */

/* Kennung eines Schreibtischs: welche Fenster wo und in welcher Reihenfolge, Bildschirmgroesse.  Aendert sich
 * etwas davon, passt das gemerkte Bild nicht mehr. */
static uint64_t kennung (long welcher)
{
  unsigned long anz, i;
  Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST_STACKING"), XA_WINDOW, &anz);
  uint64_t h = 1469598103934665603ULL;
#define MISCH(v) do { h ^= (uint64_t) (v); h *= 1099511628211ULL; } while (0)
  MISCH (W); MISCH (H); MISCH (n_mon);
  for (i = 0; liste && i < anz; i++)
    {
      Window c = liste[i], r;
      XWindowAttributes at;
      if (karte (c, "_NET_WM_DESKTOP", -1) != welcher && !ist_widget (c)) continue;
      if (hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP") ||
          hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_HIDDEN")) continue;
      r = rahmen_von (c);
      if (!r || !XGetWindowAttributes (d, r, &at)) continue;
      MISCH (c); MISCH (at.x); MISCH (at.y); MISCH (at.width); MISCH (at.height);
    }
#undef MISCH
  if (liste) XFree (liste);
  return h;
}

static const char *merk_pfad (long welcher)
{
  static char pfad[300];
  const char *rt = getenv ("XDG_RUNTIME_DIR");
  if (!rt || !*rt) return NULL;
  snprintf (pfad, sizeof pfad, "%s/boskoop-wischen", rt);
  mkdir (pfad, 0700);
  snprintf (pfad, sizeof pfad, "%s/boskoop-wischen/schreibtisch-%ld", rt, welcher);
  return pfad;
}

typedef struct { char marke[8]; int w, h, tw, th, bpl, tiefe; uint64_t kennung; } Kopf;

static int merk_teiler (void) { return W * H > 2000000 ? 2 : 1; }   /* grosse Bildschirme: halbe Aufloesung */

/* Bild (Bildschirmgroesse) verkleinert in den RAM-Ordner schreiben */
static void merken (Picture bild, long welcher, uint64_t ken)
{
  const char *pfad = merk_pfad (welcher);
  int t = merk_teiler (), tw = W / t, th = H / t;
  Pixmap pm; Picture pc; XImage *im; XTransform tr;
  char tmp[320]; FILE *fp;
  if (!pfad || !bild) return;
  pm = XCreatePixmap (d, root, tw, th, DefaultDepth (d, scr));
  pc = XRenderCreatePicture (d, pm, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
  memset (&tr, 0, sizeof tr);
  tr.matrix[0][0] = XDoubleToFixed (t); tr.matrix[1][1] = XDoubleToFixed (t); tr.matrix[2][2] = XDoubleToFixed (1);
  XRenderSetPictureTransform (d, bild, &tr);
  XRenderSetPictureFilter (d, bild, "good", NULL, 0);
  XRenderComposite (d, PictOpSrc, bild, None, pc, 0, 0, 0, 0, 0, 0, tw, th);
  im = XGetImage (d, pm, 0, 0, tw, th, AllPlanes, ZPixmap);
  if (im)
    {
      Kopf k = { "BWISCH1", W, H, tw, th, im->bytes_per_line, im->depth, ken };
      snprintf (tmp, sizeof tmp, "%s.neu", pfad);
      if ((fp = fopen (tmp, "wb")))
        {
          int ok = fwrite (&k, sizeof k, 1, fp) == 1 && fwrite (im->data, (size_t) im->bytes_per_line, th, fp) == (size_t) th;
          if (fclose (fp) == 0 && ok) rename (tmp, pfad); else unlink (tmp);
        }
      XDestroyImage (im);
    }
  XRenderFreePicture (d, pc);
  XFreePixmap (d, pm);
}

/* gemerktes Bild laden, wenn es zur Kennung passt; als Bild in Bildschirmgroesse (hochskaliert) */
static int erinnern (long welcher, uint64_t ken)
{
  const char *pfad = merk_pfad (welcher);
  FILE *fp; Kopf k; char *daten; XImage *im; XTransform tr; GC gc;
  int ok = 0;
  if (!pfad || !(fp = fopen (pfad, "rb"))) return 0;
  if (fread (&k, sizeof k, 1, fp) == 1 && memcmp (k.marke, "BWISCH1", 8) == 0 && k.kennung == ken
      && k.w == W && k.h == H && k.tiefe == DefaultDepth (d, scr) && k.tw > 0 && k.th > 0 && k.tw <= W && k.th <= H
      && k.bpl >= k.tw * 4 && (daten = malloc ((size_t) k.bpl * k.th)))
    {
      if (fread (daten, (size_t) k.bpl, k.th, fp) == (size_t) k.th)
        {
          im = XCreateImage (d, DefaultVisual (d, scr), k.tiefe, ZPixmap, 0, daten, k.tw, k.th, 32, k.bpl);
          if (im)
            {
              pix_b = XCreatePixmap (d, root, k.tw, k.th, k.tiefe);
              gc = XCreateGC (d, pix_b, 0, NULL);
              XPutImage (d, pix_b, gc, im, 0, 0, 0, 0, k.tw, k.th);
              XFreeGC (d, gc);
              XDestroyImage (im);   /* gibt auch daten frei */
              daten = NULL;
              bild_b = XRenderCreatePicture (d, pix_b, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
              memset (&tr, 0, sizeof tr);
              tr.matrix[0][0] = XDoubleToFixed ((double) k.tw / W);
              tr.matrix[1][1] = XDoubleToFixed ((double) k.th / H);
              tr.matrix[2][2] = XDoubleToFixed (1);
              XRenderSetPictureTransform (d, bild_b, &tr);
              XRenderSetPictureFilter (d, bild_b, "bilinear", NULL, 0);
              ok = 1;
            }
        }
      free (daten);
    }
  fclose (fp);
  return ok;
}

/* ---------------------------------------------------------------- Trackpad: Touchegg meldet den Fortschritt */
static void geste_signal (GDBusConnection *c, const gchar *sender, const gchar *pfad, const gchar *schnittstelle,
                          const gchar *signal, GVariant *werte, gpointer daten)
{
  guint32 typ, richtung, geraet; gdouble prozent; gint32 finger; guint64 zeit;
  (void) c; (void) sender; (void) pfad; (void) schnittstelle; (void) daten;
  g_variant_get (werte, "(uudiut)", &typ, &richtung, &prozent, &finger, &geraet, &zeit);
  if (typ != 1) return;                 /* nur Wischen */
  g_prozent = prozent; g_zaehler++; g_letzte = jetzt ();
  if (strcmp (signal, "OnGestureEnd") == 0) g_ende = 1;
}

/* Verbinden mit Zeitgrenze: Haengt Touchegg (Socket da, aber keine Antwort), wartete die Anmeldung sonst ewig -
   das Programm oeffnete nie, und jeder weitere Aufruf blieb ebenso haengen. */
typedef struct { int fertig, verlassen; GDBusConnection *c; } Verbindung;

static void touchegg_da (GObject *q, GAsyncResult *r, gpointer daten)
{
  Verbindung *v = daten;
  (void) q;
  v->c = g_dbus_connection_new_for_address_finish (r, NULL);
  v->fertig = 1;
  if (v->verlassen) { if (v->c) g_object_unref (v->c); g_free (v); }   /* zu spaet: nicht mehr gebraucht */
}

static gboolean touchegg_zu_spaet (gpointer um)
{
  *(int *) um = 1;
  return G_SOURCE_REMOVE;
}

static void touchegg_verbinden (void)
{
  Verbindung *v = g_new0 (Verbindung, 1);
  GCancellable *abbruch = g_cancellable_new ();
  int um = 0;
  guint uhr = g_timeout_add (TOUCHEGG_WARTEN_MS, touchegg_zu_spaet, &um);
  g_dbus_connection_new_for_address ("unix:abstract=touchegg", G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT,
                                     NULL, abbruch, touchegg_da, v);
  while (!v->fertig && !um) g_main_context_iteration (NULL, TRUE);
  if (!um) g_source_remove (uhr);
  if (!v->fertig)
    {
      g_cancellable_cancel (abbruch);
      g_object_unref (abbruch);
      v->verlassen = 1;                 /* touchegg_da raeumt auf, wenn die Antwort doch noch kommt */
      return;
    }
  g_object_unref (abbruch);
  touchegg = v->c;
  g_free (v);
  if (!touchegg) return;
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

/* Mission Control (Vogelperspektive) oder Obstkorb offen?  Dann ohne Gleiten wechseln, die zeigen das selbst. */
static int anderes_offen (void)
{
  unsigned long anz, i;
  Window *liste;
  int ja = XGetSelectionOwner (d, A ("_BOSKOOP_MISSION_CONTROL")) != None;
  liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST"), XA_WINDOW, &anz);
  for (i = 0; !ja && liste && i < anz; i++)
    {
      XClassHint kh = { NULL, NULL };
      if (XGetClassHint (d, liste[i], &kh))
        {
          if ((kh.res_name && strcasestr (kh.res_name, "boskoop-obstkorb")) ||
              (kh.res_class && strcasestr (kh.res_class, "boskoop-obstkorb"))) ja = 1;
          if (kh.res_name) XFree (kh.res_name);
          if (kh.res_class) XFree (kh.res_class);
        }
    }
  if (liste) XFree (liste);
  return ja;
}

static void deckkraft_setzen (double a)
{
  unsigned long v = (unsigned long) (fmin (1, fmax (0, a)) * 0xffffffffUL);
  XChangeProperty (d, win, A ("_NET_WM_WINDOW_OPACITY"), XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &v, 1);
}

int main (int argc, char **argv)
{
  int ev, er, i, seite = 0, finger = 1, ziel_da, fertig, abgeloest = 0, b_live = 0, gewechselt = 0, bilder = 0;
  long akt, anz, ziel;
  double p = 0, start, t_start = jetzt (), t_wechsel = 0, hist_t[8] = { 0 }, hist_p[8] = { 0 }, t_erst = 0;
  int hist_i = 0, eingeholt = 0;
  uint64_t ken_a = 0;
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
  test = getenv ("BOSKOOP_WISCHEN_TEST") != NULL;
  if (!(d = XOpenDisplay (NULL))) { fprintf (stderr, "boskoop-wischen: kein Bildschirm\n"); return 1; }
  XSetErrorHandler (fehler_still);
  scr = DefaultScreen (d);
  root = RootWindow (d, scr);
  W = DisplayWidth (d, scr); H = DisplayHeight (d, scr);
  /* gleich verbinden: Toucheggs Meldungen kommen ab jetzt an, auch waehrend der Vorbereitung */
  if (finger) touchegg_verbinden ();
  if (!touchegg) finger = 0;

  /* Schon ein Wischen unterwegs (schnell zweimal gewischt)?  Das alte springt ans Ende, dann geht es weiter. */
  auswahl = A ("_BOSKOOP_WISCHEN");
  vorgaenger = XGetSelectionOwner (d, auswahl);
  if (vorgaenger != None)
    {
      XSelectInput (d, vorgaenger, StructureNotifyMask);
      XSetSelectionOwner (d, auswahl, root, CurrentTime);   /* vorlaeufig, damit das alte aufgibt */
      XSync (d, False);
      start = jetzt ();
      while (jetzt () - start < 600)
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
    if (XGetSelectionOwner (d, A (name)) == None || bewegung_aus () || anderes_offen ()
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
  monitore_holen ();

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
    if (form_da)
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

  /* erstes Bild = genau der Bildschirm jetzt; erst dann zeigen */
  malen (0, seite, 0, 0, 0);
  XMapRaised (d, win);
  XSync (d, False);
  if (test) fprintf (stderr, "boskoop-wischen: Bild da nach %.0f ms (%d Bildschirme, %dx%d)\n", jetzt () - t_start, n_mon, W, H);

  /* der naechste Schreibtisch: das gemerkte Bild, wenn es noch passt (dann wechselt xfwm4 erst beim Loslassen und
   * muss waehrend der Geste nichts tun); sonst gleich darunter wechseln und live malen */
  ken_a = kennung (akt);
  if (ziel_da)
    {
      if (!erinnern (ziel, kennung (ziel)))
        {
          b_live = 1;
          wechseln (ziel);
          XSync (d, False);
          t_wechsel = jetzt (); gewechselt = 1;
        }
      if (test) fprintf (stderr, "boskoop-wischen: %s nach %.0f ms\n", b_live ? "live (kein passendes Bild gemerkt)" : "gemerktes Bild", jetzt () - t_start);
    }

  /* den Fingern folgen: genau unter den Fingern, nur am Anfang kurz aufholen, was schon gewischt war */
  start = jetzt ();
  fertig = 0;
  if (finger)
    {
      double warte_bis = start + 300, letzt = jetzt ();
      for (;;)
        {
          double s = jetzt (), roh, soll;
          glib_abarbeiten ();
          if (x_abholen (auswahl)) { abgeloest = 1; break; }
          if (b_live && neu_dirty) { neu_dirty = 0; sammeln (&neu, ziel, &neu); }
          /* noch gar keine Meldung von Touchegg: die Geste war schon vorbei, also einfach ganz wischen */
          if (g_zaehler == 0 && s > warte_bis) { fertig = 1; break; }
          /* Touchegg weg (beendet, neu gestartet) oder das Ende ging verloren: wie losgelassen werten, sonst bliebe
           * das Vollbild mit dem eingefrorenen Bild fuer immer liegen. Ruhende Finger melden nichts, daher grosszuegig. */
          if (g_zaehler > 0 && (g_dbus_connection_is_closed (touchegg) || s - g_letzte > STILL_MS)) break;
          roh = fmin (1, fmax (0, g_prozent / 100.0));
          /* kein Schreibtisch mehr: nur ein Stueck nachgeben, immer zaeher */
          soll = ziel_da ? roh : NACHGEBEN * (1 - exp (-roh * 3));
          if (!eingeholt)
            {
              p += (soll - p) * fmin (1, (s - letzt) / 30.0);
              if (fabs (soll - p) < 0.01) eingeholt = 1;
            }
          else
            p = soll;
          letzt = s;
          hist_t[hist_i % 8] = s; hist_p[hist_i % 8] = roh; hist_i++;
          if (!t_erst) t_erst = s;
          malen (p, seite, ziel_da, b_live, neu.vollbild);
          XSync (d, False);
          bilder++;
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
          if (test)
            fprintf (stderr, "boskoop-wischen: losgelassen bei %.0f %%, Schwung %.2f/s, %d Bilder in %.0f ms (%.0f/s)\n",
                     g_prozent, v, bilder, jetzt () - t_erst, bilder * 1000.0 / fmax (1, jetzt () - t_erst));
          fertig = ziel_da && (g_prozent / 100.0 >= SCHWELLE || (v > SCHWUNG && g_prozent > 5));
        }
    }
  else
    fertig = 1;
  if (!ziel_da) fertig = 0;

  /* Losgelassen: jetzt erst (falls noch nicht) zum neuen Schreibtisch wechseln, abgebrochen: zurueck */
  if (fertig && !gewechselt)
    { wechseln (ziel); XSync (d, False); t_wechsel = jetzt (); gewechselt = 1; }
  else if (!fertig && gewechselt)
    { wechseln (akt); XSync (d, False); t_wechsel = jetzt (); }

  /* zu Ende gleiten: ausrollen wie am Mac (rasch, dann sanft) */
  {
    double von = p, bis = fertig ? 1 : 0, dauer, t;
    Window w1, w2; int x, y, u, v; unsigned int m = 0;
    /* Zeitlupe wie am Mac: mit gedrueckter ⇧ gleitet der Schreibtisch langsam zu Ende */
    XQueryPointer (d, DefaultRootWindow (d), &w1, &w2, &x, &y, &u, &v, &m);
    if (m & ShiftMask) zeitlupe = fmax (zeitlupe, 10);
    dauer = (abgeloest ? 0 : (ziel_da ? 140 + 240 * fabs (bis - von) : 260)) * zeitlupe;
    start = jetzt ();
    do
      {
        double s = jetzt (), q;
        glib_abarbeiten ();
        if (x_abholen (auswahl)) { abgeloest = 1; dauer = 0; }
        if (b_live && neu_dirty) { neu_dirty = 0; sammeln (&neu, ziel, &neu); }
        t = dauer > 0 ? fmin (1, (s - start) / dauer) : 1;
        q = 1 - pow (1 - t, 3);
        p = von + (bis - von) * q;
        malen (p, seite, ziel_da, b_live, neu.vollbild);
        XSync (d, False);
        if (t < 1) bild_warten (s, 1000.0 / 60);
      }
    while (t < 1);
  }
  /* Nach einem Wechsel blendet xfwm4 die Fenster ein (180 ms, einblenden.patch) und sie malen ihren Inhalt neu:
   * so lange bleibt das Bild noch liegen, dann blendet es weich aus und darunter steht der echte Schreibtisch */
  if (gewechselt)
    {
      double rest = WECHSEL_RUHE_MS * (abgeloest ? 0.3 : 1) - (jetzt () - t_wechsel);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  if (!abgeloest)
    {
      double dauer = AUSBLENDEN_MS * zeitlupe, t;
      start = jetzt ();
      do
        {
          double s = jetzt ();
          t = fmin (1, (s - start) / dauer);
          deckkraft_setzen (1 - t * t);
          XSync (d, False);
          if (t < 1) bild_warten (s, 1000.0 / 60);
        }
      while (t < 1);
    }
  XUnmapWindow (d, win);
  XSync (d, False);
  XDestroyWindow (d, win);
  XSync (d, False);

  /* fuers naechste Mal merken: der verlassene Schreibtisch, und der neue so, wie er jetzt dasteht */
  merken (bild_a, akt, ken_a);
  if (fertig)
    {
      Ebene e = { .n = 0 };
      Pixmap pm = XCreatePixmap (d, root, W, H, DefaultDepth (d, scr));
      Picture pc = XRenderCreatePicture (d, pm, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
      sammeln (&e, ziel, NULL);
      ebene_flach (pc, &e);
      merken (pc, ziel, kennung (ziel));
      ebene_leeren (&e);
      XRenderFreePicture (d, pc);
      XFreePixmap (d, pm);
    }
  XSync (d, False);
  return 0;
}
