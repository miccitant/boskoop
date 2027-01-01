/* boskoop-mission: Mission Control wie am Mac.
 *
 * Alle Fenster des aktuellen Schreibtischs gleiten aus ihrer Position in eine Uebersicht,
 * der Hintergrund wird abgedunkelt, oben stehen die Schreibtische.  Klick auf ein Fenster holt es
 * nach vorne (es gleitet an seinen Platz zurueck), Klick daneben, esc oder nochmal aufrufen schliesst.
 * Pfeiltasten + Enter gehen auch.  Wie am Mac: oben rechts "+" legt einen weiteren Schreibtisch an,
 * das "×" an einem Schreibtisch entfernt ihn (seine Fenster wandern auf den Schreibtisch davor; mit ⌥ zeigen
 * alle ihr "×").  Ein Fenster auf einen Schreibtisch oben ziehen verschiebt es dorthin, auf das "+" gezogen
 * bekommt es einen neuen Schreibtisch.  Die Schreibtische oben zeigen ihre Fenster: der aktuelle live, die
 * anderen so, wie sie zuletzt in Mission Control zu sehen waren (kleine Bilder in $XDG_RUNTIME_DIR, nur im
 * RAM), sonst als Rahmen mit dem Programmsymbol.  Schreibtische lassen sich mit der Maus umsortieren,
 * ⌥-Klick wechselt und bleibt in Mission Control, Leertaste zeigt das Fenster unter der Maus gross,
 * ⌃← ⌃→ wechselt den Schreibtisch, ⌃1..9 springt hin, ⌃↑ ⌃↓ schliesst.
 * Vollbild-Programme haben wie am Mac einen eigenen Schreibtisch (boskoop-vollbild-raum): er heisst oben wie
 * das Programm, statt "×" hat er den Knopf "Vollbild beenden", und andere Fenster lassen sich nicht hineinziehen.
 * Alle Knoepfe und Rundungen sind selbst gezeichnet (keine fremden Grafiken), Schrift: Inter.  Die Fensterinhalte kommen direkt vom Fenstermanager (XComposite),
 * gezeichnet wird mit XRender (Grafikkarte), daher fluessig auch auf alten MacBooks.
 * Laeuft nur, solange die Uebersicht offen ist (wenige MB).
 *
 * Mit dem Trackpad (Touchegg): drei Finger nach oben oeffnet, und die Fenster folgen dabei den Fingern;
 * drei Finger nach unten schliesst wieder, ebenfalls mit den Fingern.  Fensterinhalte bleiben live
 * (Videos laufen weiter).
 *   boskoop-mission          oeffnen (oder schliessen, wenn schon offen)
 *   boskoop-mission --geste  von der Wisch-Geste aus: folgt den Fingern; ist es schon offen, nichts tun
 *   boskoop-mission --offen  nur pruefen: Rueckgabe 0 wenn offen, sonst 3
 *
 * Bauen: cc -O2 -o boskoop-mission boskoop-mission.c $(pkg-config --cflags --libs x11 xcomposite xrender xft xrandr xdamage gio-2.0) -lm
 */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <X11/XKBlib.h>
#include <X11/XF86keysym.h>
#include <X11/extensions/Xcomposite.h>
#include <X11/extensions/Xrender.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/Xdamage.h>
#include <gio/gio.h>
#include <X11/Xft/Xft.h>
#include <math.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <dirent.h>
#include <sys/stat.h>

#define MAX_FENSTER 64
#define OEFFNEN_MS 260.0
#define SCHLIESSEN_MS 210.0
#define ZEITLUPE 10      /* so viel langsamer mit gedrueckter ⇧, wie am Mac */

typedef struct { double x, y, w, h; } Rechteck;

typedef struct {
  Window client, rahmen;
  Rechteck von, nach;         /* Position auf dem Bildschirm / in der Uebersicht */
  Picture bild;
  Pixmap pix;
  Damage schaden;
  int argb;
  char titel[256];
  char klasse[64];            /* Programm (WM_CLASS), zum Gruppieren */
  int rang;
} Fenster;

static Display *d;
static int scr;
static Window root, win;
static int W, H;
static double skala = 1.0;              /* HiDPI */
static Fenster f[MAX_FENSTER];
static int n;
static Picture puffer_bild, hintergrund = None;
static Pixmap puffer;
static XftFont *schrift, *schrift_klein, *schrift_gross;
static XftDraw *xft;
static int ueber = -1;                  /* Fenster unter der Maus / mit Tastatur gewaehlt */
static Rechteck bereich;               /* Platz fuer die Fenster */
/* Schreibtische oben */
static int anz_desk = 1, akt_desk = 0, ueber_desk = -1, ueber_plus = 0, ueber_weg = -1;
static Rechteck desk[16], plus_knopf;
static char desk_name[16][64];
#define DESK_MAX 16
/* Vollbild-Schreibtische (boskoop-vollbild-raum): das Fenster, dem der Schreibtisch gehoert, sonst None */
static Window desk_voll[16];
/* Fenster in den kleinen Schreibtischen oben */
typedef struct {
  Window client;
  long desk;
  Rechteck von;
  Picture bild, symbol;       /* zwischengespeichertes Bild / Programmsymbol (oder None) */
  int bw, bh, sg;             /* Groesse von bild, Kantenlaenge von symbol */
} Mini;
#define MAX_MINI 128
static Mini mini[MAX_MINI];
static int n_mini;
static int nicht_kopieren = 0;
static int gross = -1;                  /* Leertaste: dieses Fenster gross ansehen */
static double gross_t = 0;
static int desk_druck = -1, desk_ziehen = 0;
static int alle_x = 0;                  /* ⌥ gedrueckt: alle "×" zeigen */
static int druck_fenster = -1, ziehen = 0, druck_x, druck_y, zieh_x, zieh_y;
/* Live-Inhalte und Trackpad-Geste */
static int damage_ev = -1, neu_malen = 0;
static double t_jetzt = 0;              /* 0 = Fenster am Platz, 1 = Uebersicht */
static volatile int g_aktiv = 0, g_ende = 0, g_richtung = 0, g_finger = 0, g_zaehler = 0;
static volatile double g_prozent = 0;
static double g_letzte = 0;             /* Zeitpunkt der letzten Meldung von Touchegg (ms) */
#define STILL_MS 10000                  /* so lange ohne Meldung von Touchegg: Geste gilt als losgelassen */
static GDBusConnection *touchegg = NULL;
#define TOUCHEGG_WARTEN_MS 500   /* laenger antwortet ein gesundes Touchegg nie */
static void glib_abarbeiten (void);
static void rund_fuellen (Rechteck z, double r, double cr, double cg, double cb, double a);
static void nachricht (Window w, const char *typ, long a0, long a1, long a2);

static Atom A(const char *n) { return XInternAtom (d, n, False); }

/* X-Fehler nicht toedlich: Fenster koennen jederzeit verschwinden (BadWindow, BadDamage, BadMatch).  Ohne
 * eigenen Handler beendet Xlib das Programm, und die Uebersicht verschwaende mitten in der Benutzung. */
static int fehler_still (Display *dd, XErrorEvent *e) { (void) dd; (void) e; return 0; }

static const char *danach = NULL;   /* nach dem Schliessen starten (F4, ⌘F3) */
static double geoeffnet;   /* Zeitpunkt (ms), ab dem die Uebersicht die Tastatur hat */
/* Die Taste, mit der geoeffnet wurde, solange sie noch unten ist (sonst 0).  Solange jemand sie haelt (in Zeitlupe mit
 * ⇧ ganz natuerlich), gehoert die Tastatur noch xfsettingsd, und das ruft uns bei jeder Wiederholung neu auf. */
static KeyCode gehalten;
static double losgelassen; /* wann sie losgelassen wurde */
static int tastatur;       /* haben wir die Tastatur schon? */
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

static void titel_holen (Window w, char *aus, size_t n_)
{
  unsigned long anz; unsigned char *p = eigenschaft (w, A ("_NET_WM_NAME"), A ("UTF8_STRING"), &anz);
  aus[0] = 0;
  if (p && anz) snprintf (aus, n_, "%s", (char *) p);
  else
    {
      char *t = NULL;
      if (XFetchName (d, w, &t) && t) { snprintf (aus, n_, "%s", t); XFree (t); }
    }
  if (p) XFree (p);
}

/* Hintergrundbild: das Schreibtisch-Fenster von xfdesktop */
static void hintergrund_holen (void)
{
  unsigned long anz, i; Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST_STACKING"), XA_WINDOW, &anz);
  Window r, eltern, *kinder; unsigned int nk, k;
  /* xfdesktop steht nicht immer in der Liste: unter den Kindern von root suchen */
  if (XQueryTree (d, root, &r, &eltern, &kinder, &nk))
    {
      for (k = 0; k < nk && hintergrund == None; k++)
        {
          Window kw = kinder[k], *enk; unsigned int ne, j; Window r2, e2;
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
                    Pixmap p = XCompositeNameWindowPixmap (d, kw);
                    XRenderPictureAttributes pa = { .subwindow_mode = IncludeInferiors };
                    hintergrund = XRenderCreatePicture (d, p, XRenderFindVisualFormat (d, at.visual), CPSubwindowMode, &pa);
                    XRenderSetPictureFilter (d, hintergrund, "good", NULL, 0);
                  }
                break;
              }
        }
      if (kinder) XFree (kinder);
    }
  if (liste) XFree (liste);
  (void) i;
}

static void fenster_sammeln (void)
{
  unsigned long anz, i;
  Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST_STACKING"), XA_WINDOW, &anz);
  akt_desk = karte (root, "_NET_CURRENT_DESKTOP", 0);
  for (i = 0; liste && i < anz && n < MAX_FENSTER; i++)
    {
      Window c = liste[i];
      long desk_c = karte (c, "_NET_WM_DESKTOP", akt_desk);
      XWindowAttributes at;
      if (desk_c != akt_desk && desk_c != 0xFFFFFFFFL && desk_c != -1) continue;
      if (hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_HIDDEN") ||
          hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_SKIP_TASKBAR")) continue;
      if (hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_SPLASH") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_NOTIFICATION")) continue;
      Window r = rahmen_von (c);
      if (!r || !XGetWindowAttributes (d, r, &at) || at.map_state != IsViewable || at.width < 20 || at.height < 20) continue;
      Fenster *x = &f[n];
      memset (x, 0, sizeof *x);
      x->client = c; x->rahmen = r;
      x->von = (Rechteck) { at.x, at.y, at.width + 2 * at.border_width, at.height + 2 * at.border_width };
      x->pix = XCompositeNameWindowPixmap (d, r);
      XRenderPictFormat *pf = XRenderFindVisualFormat (d, at.visual);
      x->argb = pf && pf->type == PictTypeDirect && pf->direct.alphaMask;
      XRenderPictureAttributes pa = { .subwindow_mode = IncludeInferiors };
      x->bild = XRenderCreatePicture (d, x->pix, pf, CPSubwindowMode, &pa);
      XRenderSetPictureFilter (d, x->bild, "good", NULL, 0);
      titel_holen (c, x->titel, sizeof x->titel);
      {
        XClassHint kh = { NULL, NULL };
        if (XGetClassHint (d, c, &kh))
          {
            snprintf (x->klasse, sizeof x->klasse, "%s", kh.res_class ? kh.res_class : "");
            if (kh.res_name) XFree (kh.res_name);
            if (kh.res_class) XFree (kh.res_class);
          }
      }
      if (damage_ev >= 0)
        x->schaden = XDamageCreate (d, r, XDamageReportNonEmpty);
      n++;
    }
  if (liste) XFree (liste);
}

/* ---- kleine Bilder der Fenster fuer die Schreibtische oben (nur im RAM: $XDG_RUNTIME_DIR) ---- */
static const char *zwischen_ordner (void)
{
  static char pfad[256];
  if (!pfad[0])
    {
      const char *rt = getenv ("XDG_RUNTIME_DIR");
      if (!rt || !*rt) return NULL;
      snprintf (pfad, sizeof pfad, "%s/boskoop-mission", rt);
      mkdir (pfad, 0700);
    }
  return pfad;
}

static void bild_merken (Fenster *x)
{
  const char *o = zwischen_ordner ();
  char pfad[320]; FILE *fp;
  int tw = (int) fmax (1, lround (x->von.w / 5)), th = (int) fmax (1, lround (x->von.h / 5));
  XRenderPictFormat *argb = XRenderFindStandardFormat (d, PictStandardARGB32);
  Pixmap pm; Picture pc; XImage *im; XTransform t;
  if (!o || !x->bild) return;
  pm = XCreatePixmap (d, root, tw, th, 32);
  pc = XRenderCreatePicture (d, pm, argb, 0, NULL);
  memset (&t, 0, sizeof t);
  t.matrix[0][0] = XDoubleToFixed (x->von.w / tw);
  t.matrix[1][1] = XDoubleToFixed (x->von.h / th);
  t.matrix[2][2] = XDoubleToFixed (1);
  XRenderSetPictureTransform (d, x->bild, &t);
  XRenderComposite (d, PictOpSrc, x->bild, None, pc, 0, 0, 0, 0, 0, 0, tw, th);
  im = XGetImage (d, pm, 0, 0, tw, th, AllPlanes, ZPixmap);
  if (im)
    {
      snprintf (pfad, sizeof pfad, "%s/%lx", o, x->client);
      if ((fp = fopen (pfad, "wb")))
        {
          int y, k[2] = { tw, th };
          fwrite (k, sizeof k, 1, fp);
          for (y = 0; y < th; y++)
            {
              int xx;
              for (xx = 0; xx < tw; xx++)
                {
                  unsigned int px = (unsigned int) XGetPixel (im, xx, y);
                  if (!x->argb) px |= 0xff000000u;
                  fwrite (&px, 4, 1, fp);
                }
            }
          fclose (fp);
        }
      XDestroyImage (im);
    }
  XRenderFreePicture (d, pc);
  XFreePixmap (d, pm);
}

static Picture argb_bild (const unsigned int *daten, int w, int h)
{
  XRenderPictFormat *argb = XRenderFindStandardFormat (d, PictStandardARGB32);
  Pixmap pm = XCreatePixmap (d, root, w, h, 32);
  GC gc = XCreateGC (d, pm, 0, NULL);
  char *kopie = malloc ((size_t) w * h * 4);
  XImage *im;
  Picture pc;
  memcpy (kopie, daten, (size_t) w * h * 4);
  im = XCreateImage (d, argb ? DefaultVisual (d, scr) : NULL, 32, ZPixmap, 0, kopie, w, h, 32, 0);
  XPutImage (d, pm, gc, im, 0, 0, 0, 0, w, h);
  XDestroyImage (im);
  XFreeGC (d, gc);
  pc = XRenderCreatePicture (d, pm, argb, 0, NULL);
  XRenderSetPictureFilter (d, pc, "good", NULL, 0);
  XFreePixmap (d, pm);
  return pc;
}

static Picture bild_laden (Window c, int *bw, int *bh)
{
  const char *o = zwischen_ordner ();
  char pfad[320]; FILE *fp; int k[2]; unsigned int *daten; Picture pc = None;
  if (!o) return None;
  snprintf (pfad, sizeof pfad, "%s/%lx", o, c);
  if (!(fp = fopen (pfad, "rb"))) return None;
  if (fread (k, sizeof k, 1, fp) == 1 && k[0] > 0 && k[1] > 0 && k[0] < 4000 && k[1] < 4000)
    {
      daten = malloc ((size_t) k[0] * k[1] * 4);
      if (fread (daten, 4, (size_t) k[0] * k[1], fp) == (size_t) k[0] * k[1])
        { pc = argb_bild (daten, k[0], k[1]); *bw = k[0]; *bh = k[1]; }
      free (daten);
    }
  fclose (fp);
  return pc;
}

/* Programmsymbol aus _NET_WM_ICON, moeglichst um 64 Pixel */
static Picture symbol_laden (Window c, int *g)
{
  unsigned long anz, pos = 0, beste = 0; long bg = 0;
  unsigned long *p = (unsigned long *) eigenschaft (c, A ("_NET_WM_ICON"), XA_CARDINAL, &anz);
  Picture pc = None;
  if (!p) return None;
  while (pos + 2 < anz)
    {
      long w = p[pos], h = p[pos + 1];
      if (w <= 0 || h <= 0 || pos + 2 + (unsigned long) (w * h) > anz) break;
      if (w == h && (bg == 0 || labs (w - 64) < labs (bg - 64))) { bg = w; beste = pos; }
      pos += 2 + w * h;
    }
  if (bg > 0)
    {
      unsigned int *daten = malloc ((size_t) bg * bg * 4);
      long i;
      for (i = 0; i < bg * bg; i++)
        {
          unsigned int v = (unsigned int) p[beste + 2 + i], a = v >> 24;
          unsigned int r = ((v >> 16) & 0xff) * a / 255, gg = ((v >> 8) & 0xff) * a / 255, b = (v & 0xff) * a / 255;
          daten[i] = (a << 24) | (r << 16) | (gg << 8) | b;     /* vormultipliert fuer XRender */
        }
      pc = argb_bild (daten, (int) bg, (int) bg);
      *g = (int) bg;
      free (daten);
    }
  XFree (p);
  return pc;
}

static void mini_freigeben (void)
{
  int i;
  for (i = 0; i < n_mini; i++)
    {
      if (mini[i].bild) XRenderFreePicture (d, mini[i].bild);
      if (mini[i].symbol) XRenderFreePicture (d, mini[i].symbol);
    }
  n_mini = 0;
}

static void mini_sammeln (void)
{
  unsigned long anz, i;
  Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST_STACKING"), XA_WINDOW, &anz);
  mini_freigeben ();
  for (i = 0; liste && i < anz && n_mini < MAX_MINI; i++)
    {
      Window c = liste[i], r, wurzel; int x, y; unsigned int w, h, rb, tiefe;
      long dk = karte (c, "_NET_WM_DESKTOP", -1);
      Mini *m;
      if (dk < 0 || dk == 0xFFFFFFFFL || dk >= DESK_MAX) continue;
      if (hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_HIDDEN") ||
          hat_atom (c, "_NET_WM_STATE", "_NET_WM_STATE_SKIP_TASKBAR") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK") ||
          hat_atom (c, "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP")) continue;
      r = rahmen_von (c);
      if (!r || !XGetGeometry (d, r, &wurzel, &x, &y, &w, &h, &rb, &tiefe) || w < 20 || h < 20) continue;
      m = &mini[n_mini++];
      memset (m, 0, sizeof *m);
      m->client = c; m->desk = dk;
      m->von = (Rechteck) { x, y, w + 2 * rb, h + 2 * rb };
      if (dk != akt_desk)
        {
          m->bild = bild_laden (c, &m->bw, &m->bh);
          if (!m->bild) m->symbol = symbol_laden (c, &m->sg);
        }
    }
  if (liste) XFree (liste);
}

/* Bilder von Fenstern, die es nicht mehr gibt, wegraeumen */
static void zwischen_aufraeumen (void)
{
  const char *o = zwischen_ordner ();
  unsigned long anz, i; Window *liste; DIR *dir; struct dirent *e;
  if (!o || !(dir = opendir (o))) return;
  liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST"), XA_WINDOW, &anz);
  while ((e = readdir (dir)))
    {
      unsigned long w; char *ende; int da = 0; char pfad[600];
      if (e->d_name[0] == '.') continue;
      w = strtoul (e->d_name, &ende, 16);
      for (i = 0; liste && i < anz; i++) if (liste[i] == w) da = 1;
      if (!da) { snprintf (pfad, sizeof pfad, "%s/%s", o, e->d_name); unlink (pfad); }
    }
  closedir (dir);
  if (liste) XFree (liste);
}

static void alle_merken (void)
{
  int i;
  for (i = 0; i < n; i++) bild_merken (&f[i]);
}

static void schreibtische_holen (void)
{
  /* Namen wie am Mac: "Schreibtisch 1", "Schreibtisch 2" ... (Xfce-Namen wie "Arbeitsflaeche 1" nicht) */
  const char *sp = getenv ("LC_ALL");
  int i, deutsch;
  if (!sp || !*sp) sp = getenv ("LC_MESSAGES");
  if (!sp || !*sp) sp = getenv ("LANG");
  deutsch = sp && strncmp (sp, "de", 2) == 0;
  anz_desk = karte (root, "_NET_NUMBER_OF_DESKTOPS", 1);
  if (anz_desk > DESK_MAX) anz_desk = DESK_MAX;
  if (anz_desk < 1) anz_desk = 1;
  akt_desk = karte (root, "_NET_CURRENT_DESKTOP", 0);
  for (i = 0; i < anz_desk; i++) snprintf (desk_name[i], 64, deutsch ? "Schreibtisch %d" : "Desktop %d", i + 1);
  /* Vollbild-Schreibtische heissen wie ihr Programm, z.B. "Spotify" (wie am Mac) */
  memset (desk_voll, 0, sizeof desk_voll);
  {
    unsigned long anz, j;
    Window *liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST"), XA_WINDOW, &anz);
    for (j = 0; liste && j < anz; j++)
      {
        long dk;
        unsigned long l;
        unsigned char *name;
        if (karte (liste[j], "_BOSKOOP_VOLLBILD_RAUM", 0) != 1) continue;
        dk = karte (liste[j], "_NET_WM_DESKTOP", -1);
        if (dk < 0 || dk >= anz_desk || desk_voll[dk]) continue;
        desk_voll[dk] = liste[j];
        name = eigenschaft (liste[j], A ("_BOSKOOP_VOLLBILD_NAME"), A ("UTF8_STRING"), &l);
        if (name && l) snprintf (desk_name[dk], 64, "%s", (char *) name);
        else titel_holen (liste[j], desk_name[dk], 64);
        if (name) XFree (name);
      }
    if (liste) XFree (liste);
  }
}

/* ---- Anordnung: Raster, das die Fenster moeglichst gross zeigt, Reihenfolge nach Lage ---- */
static int nach_lage (const void *a, const void *b)
{
  const Fenster *p = a, *q = b;
  double ya = p->von.y + p->von.h / 2, yb = q->von.y + q->von.h / 2;
  if (fabs (ya - yb) > 80 * skala) return ya < yb ? -1 : 1;
  return (p->von.x + p->von.w / 2) < (q->von.x + q->von.w / 2) ? -1 : 1;
}

/* Fenster nach Programm gruppieren (Einstellung "Fenster nach Programm gruppieren"):
 * Fenster eines Programms stehen nebeneinander, Programme in der Reihenfolge ihres ersten Fensters. */
static int nach_rang (const void *a, const void *b)
{
  return ((const Fenster *) a)->rang - ((const Fenster *) b)->rang;
}

static int nach_programm_an (void)
{
  char p[512];
  const char *c = getenv ("XDG_CONFIG_HOME");
  if (c && *c) snprintf (p, sizeof p, "%s/boskoop/vogel-nach-programm", c);
  else snprintf (p, sizeof p, "%s/.config/boskoop/vogel-nach-programm", getenv ("HOME") ? getenv ("HOME") : "");
  return access (p, F_OK) == 0;
}

static void anordnen (void)
{
  int spalten, beste = 1, i;
  double beste_flaeche = -1, luecke = 28 * skala;
  Fenster sortiert[MAX_FENSTER];
  int stapel[MAX_FENSTER];
  if (n == 0) return;
  /* Stapelreihenfolge merken, Anordnung nach Lage auf dem Bildschirm */
  for (i = 0; i < n; i++) { sortiert[i] = f[i]; stapel[i] = i; }
  qsort (sortiert, n, sizeof (Fenster), nach_lage);
  if (nach_programm_an ())
    {
      int j, k;
      for (i = 0; i < n; i++)
        {
          for (j = 0; j < i && strcmp (sortiert[j].klasse, sortiert[i].klasse) != 0; j++) ;
          k = (j < i) ? sortiert[j].rang / 1000 : i;
          sortiert[i].rang = k * 1000 + i;
        }
      qsort (sortiert, n, sizeof (Fenster), nach_rang);
    }
  for (spalten = 1; spalten <= n; spalten++)
    {
      int zeilen = (n + spalten - 1) / spalten;
      double zb = (bereich.w - luecke * (spalten - 1)) / spalten, zh = (bereich.h - luecke * (zeilen - 1)) / zeilen;
      double flaeche = 0;
      for (i = 0; i < n; i++)
        {
          double s = fmin (1.0, fmin (zb / sortiert[i].von.w, zh / sortiert[i].von.h));
          flaeche += s * s * sortiert[i].von.w * sortiert[i].von.h;
        }
      if (flaeche > beste_flaeche) { beste_flaeche = flaeche; beste = spalten; }
    }
  {
    int zeilen = (n + beste - 1) / beste;
    double zb = (bereich.w - luecke * (beste - 1)) / beste, zh = (bereich.h - luecke * (zeilen - 1)) / zeilen;
    for (i = 0; i < n; i++)
      {
        int z = i / beste, s = i % beste;
        int in_zeile = (z == zeilen - 1) ? n - z * beste : beste;
        double zeilen_breite = in_zeile * zb + (in_zeile - 1) * luecke;
        double x0 = bereich.x + (bereich.w - zeilen_breite) / 2 + s * (zb + luecke);
        double y0 = bereich.y + (bereich.h - (zeilen * zh + (zeilen - 1) * luecke)) / 2 + z * (zh + luecke);
        Fenster *x = &sortiert[i];
        double sk = fmin (1.0, fmin (zb / x->von.w, zh / x->von.h));
        x->nach = (Rechteck) { x0 + (zb - x->von.w * sk) / 2, y0 + (zh - x->von.h * sk) / 2, x->von.w * sk, x->von.h * sk };
      }
  }
  /* Ziele zurueck in Stapelreihenfolge (oberstes Fenster zuletzt gezeichnet) */
  for (i = 0; i < n; i++)
    {
      int j;
      for (j = 0; j < n; j++) if (sortiert[j].client == f[stapel[i]].client) f[i].nach = sortiert[j].nach;
    }
}

static void schreibtisch_leiste (void)
{
  int i;
  double hoehe = 96 * skala, b = hoehe * W / H, abst = 18 * skala;
  double gesamt = anz_desk * b + (anz_desk - 1) * abst;
  for (i = 0; i < anz_desk; i++)
    desk[i] = (Rechteck) { (W - gesamt) / 2 + i * (b + abst), 16 * skala, b, hoehe };
  /* "+" ganz rechts oben, wie am Mac */
  plus_knopf = (Rechteck) { W - 24 * skala - 0.6 * b, 16 * skala, 0.6 * b, hoehe };
}

/* ---- Zeichnen ---- */
static double weich (double t) { t = fmin (1, fmax (0, t)); return 1 - pow (1 - t, 3); }

static void fuellen (double x, double y, double w, double h, double r, double g, double b, double a)
{
  XRenderColor c = { (unsigned short) (r * a * 65535), (unsigned short) (g * a * 65535), (unsigned short) (b * a * 65535), (unsigned short) (a * 65535) };
  if (w <= 0 || h <= 0) return;
  XRenderFillRectangle (d, PictOpOver, puffer_bild, &c, (int) lround (x), (int) lround (y), (unsigned) lround (w), (unsigned) lround (h));
}

static void bild_zeichnen (Picture p, int argb, Rechteck quelle, Rechteck ziel, double deckkraft)
{
  XTransform t;
  double sx = quelle.w / ziel.w, sy = quelle.h / ziel.h;
  Picture maske = None;
  if (ziel.w < 1 || ziel.h < 1) return;
  memset (&t, 0, sizeof t);
  t.matrix[0][0] = XDoubleToFixed (sx);
  t.matrix[1][1] = XDoubleToFixed (sy);
  t.matrix[2][2] = XDoubleToFixed (1);
  t.matrix[0][2] = XDoubleToFixed (quelle.x);
  t.matrix[1][2] = XDoubleToFixed (quelle.y);
  XRenderSetPictureTransform (d, p, &t);
  if (deckkraft < 0.999)
    {
      XRenderColor c = { 0, 0, 0, (unsigned short) (deckkraft * 65535) };
      maske = XRenderCreateSolidFill (d, &c);
    }
  XRenderComposite (d, (argb || maske) ? PictOpOver : PictOpSrc, p, maske, puffer_bild, 0, 0, 0, 0,
                    (int) lround (ziel.x), (int) lround (ziel.y), (unsigned) lround (ziel.w), (unsigned) lround (ziel.h));
  if (maske) XRenderFreePicture (d, maske);
}

static void schatten (Rechteck r, double a)
{
  int i;
  for (i = 1; i <= 4; i++)
    fuellen (r.x - i * skala, r.y - i * skala + 3 * skala, r.w + 2 * i * skala, r.h + 2 * i * skala, 0, 0, 0, a * 0.10);
}

static void text_mitte (XftFont *fo, const char *t, double mx, double y, int pille)
{
  XGlyphInfo gi; XftColor weiss; XRenderColor wc = { 0xffff, 0xffff, 0xffff, 0xffff };
  char kurz[256];
  int len;
  snprintf (kurz, sizeof kurz, "%s", t);
  XftTextExtentsUtf8 (d, fo, (FcChar8 *) kurz, strlen (kurz), &gi);
  while (gi.xOff > W * 0.4 && strlen (kurz) > 4)
    {
      /* zu lang: hinten kuerzen (UTF-8-sicher) und … anhaengen */
      len = strlen (kurz) - 4;
      while (len > 0 && (kurz[len] & 0xC0) == 0x80) len--;
      strcpy (kurz + len, "…");
      XftTextExtentsUtf8 (d, fo, (FcChar8 *) kurz, strlen (kurz), &gi);
    }
  if (pille)
    {
      Rechteck z = { mx - gi.xOff / 2.0 - 12 * skala, y - fo->ascent - 6 * skala, gi.xOff + 24 * skala, fo->ascent + fo->descent + 12 * skala };
      rund_fuellen (z, z.h / 2, 0.11, 0.11, 0.13, 0.82);
    }
  XftColorAllocValue (d, DefaultVisual (d, scr), DefaultColormap (d, scr), &wc, &weiss);
  XftDrawStringUtf8 (xft, &weiss, fo, (int) lround (mx - gi.xOff / 2.0), (int) lround (y), (FcChar8 *) kurz, strlen (kurz));
  XftColorFree (d, DefaultVisual (d, scr), DefaultColormap (d, scr), &weiss);
}

static Rechteck zwischen (Rechteck a, Rechteck b, double t)
{
  return (Rechteck) { a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.w + (b.w - a.w) * t, a.h + (b.h - a.h) * t };
}

/* ---- runde Formen (selbst gezeichnet, weich gekantet): Masken fuer XRender, zwischengespeichert ---- */
enum { FORM_RECHTECK, FORM_RING, FORM_KREUZ, FORM_PLUS, FORM_VOLLBILD_AUS };

/* Abstand zu einem Dreieck (negativ = innen), fuer das Zeichen "Vollbild beenden" */
static double dreieck_abstand (double px, double py, const double *e)
{
  double dd = 1e9, s = 0;
  int k, innen = 1;
  for (k = 0; k < 3; k++)
    {
      const double *a = e + 2 * k, *b = e + 2 * ((k + 1) % 3);
      double kreuz = (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]);
      if (k == 0) s = kreuz;
      else if ((kreuz > 0) != (s > 0)) innen = 0;
      double ab = (b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]);
      double t = fmin (1, fmax (0, ((px - a[0]) * (b[0] - a[0]) + (py - a[1]) * (b[1] - a[1])) / ab));
      dd = fmin (dd, hypot (px - a[0] - t * (b[0] - a[0]), py - a[1] - t * (b[1] - a[1])));
    }
  return innen ? -dd : dd;
}
typedef struct { int art, w, h, r10, d10; Picture p; } Form;
#define MAX_FORM 48
static Form formen[MAX_FORM];
static int n_form, form_naechste;

/* Abstand eines Punktes zu einem abgerundeten Rechteck (negativ = innen) */
static double rund_abstand (double x, double y, double w, double h, double r)
{
  double qx = fabs (x - w / 2) - (w / 2 - r), qy = fabs (y - h / 2) - (h / 2 - r);
  double ax = fmax (qx, 0), ay = fmax (qy, 0);
  return sqrt (ax * ax + ay * ay) + fmin (fmax (qx, qy), 0) - r;
}

static double strecke_abstand (double px, double py, double ax, double ay, double bx, double by)
{
  double vx = bx - ax, vy = by - ay, t = ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy);
  t = fmin (1, fmax (0, t));
  return hypot (px - ax - t * vx, py - ay - t * vy);
}

static Picture form (int art, int w, int h, double r, double dicke)
{
  int i, x, y;
  unsigned int *daten;
  Form *fo;
  if (w < 1 || h < 1) return None;
  for (i = 0; i < n_form; i++)
    if (formen[i].art == art && formen[i].w == w && formen[i].h == h &&
        formen[i].r10 == (int) lround (r * 10) && formen[i].d10 == (int) lround (dicke * 10))
      return formen[i].p;
  daten = malloc ((size_t) w * h * 4);
  for (y = 0; y < h; y++)
    for (x = 0; x < w; x++)
      {
        double px = x + 0.5, py = y + 0.5, a = 0, dd;
        switch (art)
          {
          case FORM_RECHTECK:
            a = 0.5 - rund_abstand (px, py, w, h, fmin (r, fmin (w, h) / 2.0));
            break;
          case FORM_RING:
            dd = rund_abstand (px, py, w, h, fmin (r, fmin (w, h) / 2.0));
            a = fmin (0.5 - dd, 0.5 + dd + dicke);
            break;
          case FORM_KREUZ:   /* × mitten im Feld, Arme bis r vom Rand */
            dd = fmin (strecke_abstand (px, py, r, r, w - r, h - r), strecke_abstand (px, py, w - r, r, r, h - r));
            a = 0.5 - (dd - dicke / 2);
            break;
          case FORM_PLUS:
            dd = fmin (strecke_abstand (px, py, w / 2.0, r, w / 2.0, h - r), strecke_abstand (px, py, r, h / 2.0, w - r, h / 2.0));
            a = 0.5 - (dd - dicke / 2);
            break;
          case FORM_VOLLBILD_AUS:   /* zwei Dreiecke zur Mitte hin, wie der gruene Knopf im Vollbild; r = Laenge, dicke = Luecke */
            {
              double cx = w / 2.0, cy = h / 2.0;
              double o[6] = { cx - dicke, cy - dicke, cx - dicke, cy - dicke - r, cx - dicke - r, cy - dicke };
              double u[6] = { cx + dicke, cy + dicke, cx + dicke, cy + dicke + r, cx + dicke + r, cy + dicke };
              dd = fmin (dreieck_abstand (px, py, o), dreieck_abstand (px, py, u));
              a = 0.5 - dd;
            }
            break;
          }
        a = fmin (1, fmax (0, a));
        unsigned int v = (unsigned int) lround (a * 255);
        daten[(size_t) y * w + x] = (v << 24) | (v << 16) | (v << 8) | v;
      }
  /* Platz im Zwischenspeicher: der Reihe nach ueberschreiben */
  if (n_form < MAX_FORM) fo = &formen[n_form++];
  else { fo = &formen[form_naechste]; form_naechste = (form_naechste + 1) % MAX_FORM; XRenderFreePicture (d, fo->p); }
  fo->art = art; fo->w = w; fo->h = h; fo->r10 = (int) lround (r * 10); fo->d10 = (int) lround (dicke * 10);
  fo->p = argb_bild (daten, w, h);
  XRenderSetPictureFilter (d, fo->p, "fast", NULL, 0);
  free (daten);
  return fo->p;
}

static void mit_maske (Picture quelle, Picture maske, double x, double y, int w, int h)
{
  XRenderComposite (d, PictOpOver, quelle, maske, puffer_bild, 0, 0, 0, 0, (int) lround (x), (int) lround (y), w, h);
}

static Picture farbe (double r, double g, double b, double a)
{
  XRenderColor c = { (unsigned short) (r * a * 65535), (unsigned short) (g * a * 65535), (unsigned short) (b * a * 65535), (unsigned short) (a * 65535) };
  return XRenderCreateSolidFill (d, &c);
}

/* abgerundetes Rechteck fuellen / als Linie */
static void rund_fuellen (Rechteck z, double r, double cr, double cg, double cb, double a)
{
  int w = (int) lround (z.w), h = (int) lround (z.h);
  Picture m = form (FORM_RECHTECK, w, h, r, 0), c;
  if (!m || a <= 0) return;
  c = farbe (cr, cg, cb, a);
  mit_maske (c, m, z.x, z.y, w, h);
  XRenderFreePicture (d, c);
}

static void rund_linie (Rechteck z, double r, double dicke, double cr, double cg, double cb, double a)
{
  int w = (int) lround (z.w + 2 * dicke), h = (int) lround (z.h + 2 * dicke);
  Picture m = form (FORM_RING, w, h, r + dicke, dicke), c;
  if (!m || a <= 0) return;
  c = farbe (cr, cg, cb, a);
  mit_maske (c, m, z.x - dicke, z.y - dicke, w, h);
  XRenderFreePicture (d, c);
}

static void zeichen (int art, Rechteck z, double rand, double dicke, double cr, double cg, double cb, double a)
{
  int w = (int) lround (z.w), h = (int) lround (z.h);
  Picture m = form (art, w, h, rand, dicke), c;
  if (!m || a <= 0) return;
  c = farbe (cr, cg, cb, a);
  mit_maske (c, m, z.x, z.y, w, h);
  XRenderFreePicture (d, c);
}

/* Bild (z.B. Hintergrund) mit runden Ecken */
static void bild_rund (Picture p, Rechteck quelle, Rechteck ziel, double r)
{
  XTransform t;
  int w = (int) lround (ziel.w), h = (int) lround (ziel.h);
  Picture m = form (FORM_RECHTECK, w, h, r, 0);
  if (!m) return;
  memset (&t, 0, sizeof t);
  t.matrix[0][0] = XDoubleToFixed (quelle.w / ziel.w);
  t.matrix[1][1] = XDoubleToFixed (quelle.h / ziel.h);
  t.matrix[2][2] = XDoubleToFixed (1);
  t.matrix[0][2] = XDoubleToFixed (quelle.x);
  t.matrix[1][2] = XDoubleToFixed (quelle.y);
  XRenderSetPictureTransform (d, p, &t);
  XRenderComposite (d, PictOpOver, p, m, puffer_bild, 0, 0, 0, 0, (int) lround (ziel.x), (int) lround (ziel.y), w, h);
}

/* Fenster im kleinen Schreibtisch i: aktueller live, andere als Bild oder Rahmen mit Symbol */
static void mini_zeichnen (int i, Rechteck r, double t)
{
  int j, k;
  double fk = r.w / W;
  XRectangle clip = { (short) lround (r.x), (short) lround (r.y), (unsigned short) lround (r.w), (unsigned short) lround (r.h) };
  XRenderPictureAttributes ohne = { .clip_mask = None };
  if (t <= 0.01) return;
  XRenderSetPictureClipRectangles (d, puffer_bild, 0, 0, &clip, 1);
  for (j = 0; j < n_mini; j++)
    {
      Mini *m = &mini[j];
      if (m->desk != i) continue;
      Rechteck z = { r.x + m->von.x * fk, r.y + m->von.y * fk, m->von.w * fk, m->von.h * fk };
      if (i == akt_desk)
        {
          for (k = 0; k < n; k++)
            if (f[k].client == m->client && !(ziehen && k == druck_fenster))
              bild_zeichnen (f[k].bild, f[k].argb, (Rechteck) { 0, 0, f[k].von.w, f[k].von.h }, z, t);
        }
      else if (m->bild)
        bild_zeichnen (m->bild, 1, (Rechteck) { 0, 0, m->bw, m->bh }, z, t);
      else if (desk_voll[i])
        {
          /* Vollbild-Programm noch ohne Bild: sein Symbol gross auf Schwarz, wie es gleich aussieht */
          if (m->symbol)
            {
              double g = fmin (r.h * 0.5, 48 * skala);
              bild_zeichnen (m->symbol, 1, (Rechteck) { 0, 0, m->sg, m->sg },
                             (Rechteck) { r.x + (r.w - g) / 2, r.y + (r.h - g) / 2, g, g }, t);
            }
        }
      else
        {
          double g;
          fuellen (z.x, z.y, z.w, z.h, 0.93, 0.93, 0.95, 0.92 * t);
          fuellen (z.x, z.y, z.w, fmax (1, 3 * skala * fk * 4), 0.78, 0.78, 0.8, t);
          if (m->symbol)
            {
              g = fmin (fmin (z.w, z.h) * 0.6, 32 * skala);
              bild_zeichnen (m->symbol, 1, (Rechteck) { 0, 0, m->sg, m->sg },
                             (Rechteck) { z.x + (z.w - g) / 2, z.y + (z.h - g) / 2, g, g }, t);
            }
        }
    }
  XRenderChangePicture (d, puffer_bild, CPClipMask, &ohne);
}

static Rechteck weg_knopf (int i)
{
  double g = 24 * skala;
  return (Rechteck) { desk[i].x - g * 0.35, desk[i].y - g * 0.35, g, g };
}

static void desk_zeichnen (int i, Rechteck r, double t)
{
  Rechteck voll = { 0, 0, W, H };
  if (desk_voll[i]) rund_fuellen (r, 8 * skala, 0, 0, 0, t);   /* Vollbild: nur das Programm, kein Hintergrundbild */
  else if (hintergrund) bild_rund (hintergrund, voll, r, 8 * skala);
  else rund_fuellen (r, 8 * skala, 0.3, 0.3, 0.32, t);
  mini_zeichnen (i, r, t);
}

/* beim Umsortieren: vor welchem Schreibtisch kaeme er hin (anz_desk = ganz hinten) */
static int desk_einfuegen (int mx)
{
  int j;
  for (j = 0; j < anz_desk; j++) if (mx < desk[j].x + desk[j].w / 2) return j;
  return anz_desk;
}

/* t: 0 = Fenster an ihrem Platz, 1 = Uebersicht.  oben: Fenster, das beim Schliessen nach vorne kommt */
static void malen (double t, int oben)
{
  int i;
  Rechteck voll = { 0, 0, W, H };
  if (hintergrund) bild_zeichnen (hintergrund, 0, voll, voll, 1);
  else fuellen (0, 0, W, H, 0.12, 0.12, 0.14, 1);
  fuellen (0, 0, W, H, 0, 0, 0, 0.42 * t);
  /* Schreibtische oben */
  for (i = 0; i < anz_desk; i++)
    {
      Rechteck r = desk[i];
      double ecke = 8 * skala;
      if (desk_ziehen && i == desk_druck) continue;      /* wird unten an der Maus gezeichnet */
      r.y -= (1 - t) * (r.h + 30 * skala);
      desk_zeichnen (i, r, t);
      if (i == akt_desk) rund_linie (r, ecke, 2.5 * skala, 1, 1, 1, 0.95 * t);
      else if (i == ueber_desk) rund_linie (r, ecke, 2.5 * skala, 0.04, 0.52, 1, t);
      if (t > 0.6) text_mitte (schrift_klein, desk_name[i], r.x + r.w / 2, r.y + r.h + 18 * skala, 0);
      /* runder "×"-Knopf zum Entfernen: unter der Maus (mit ⌥ an allen), nur wenn es mehr als einen gibt */
      if (t >= 1 && anz_desk > 1 && (i == ueber_desk || alle_x) && !ziehen && !desk_ziehen)
        {
          Rechteck k = weg_knopf (i);
          double hell = ueber_weg == i ? 0.38 : 0.2;
          rund_fuellen (k, k.w / 2, hell, hell, hell + 0.02, 0.94);
          rund_linie (k, k.w / 2, 1 * skala, 1, 1, 1, 0.22);
          if (desk_voll[i])   /* Vollbild-Schreibtisch: "Vollbild beenden" statt entfernen */
            zeichen (FORM_VOLLBILD_AUS, k, k.w * 0.27, 0.9 * skala, 1, 1, 1, 0.95);
          else
            zeichen (FORM_KREUZ, k, k.w * 0.33, 1.7 * skala, 1, 1, 1, 0.95);
        }
    }
  if (desk_ziehen && desk_druck >= 0 && desk_druck < anz_desk)
    {
      /* Schreibtisch wird umsortiert: Einfuegestelle als Strich, er selbst folgt der Maus */
      int j = desk_einfuegen (zieh_x);
      double sx = j < anz_desk ? desk[j].x - 9 * skala : desk[anz_desk - 1].x + desk[anz_desk - 1].w + 9 * skala;
      Rechteck r = desk[desk_druck];
      rund_fuellen ((Rechteck) { sx - 2 * skala, r.y, 4 * skala, r.h }, 2 * skala, 1, 1, 1, 0.9);
      r.x = zieh_x - r.w / 2;
      r.y += 6 * skala;
      schatten (r, 1);
      desk_zeichnen (desk_druck, r, 1);
      rund_linie (r, 8 * skala, 2.5 * skala, 0.04, 0.52, 1, 1);
    }
  if (anz_desk < DESK_MAX)
    {
      Rechteck r = plus_knopf;
      double g = 30 * skala;
      r.y -= (1 - t) * (r.h + 30 * skala);
      rund_fuellen (r, 8 * skala, 1, 1, 1, (ueber_plus ? 0.28 : 0.13) * t);
      if (ueber_plus && ziehen) rund_linie (r, 8 * skala, 2.5 * skala, 0.04, 0.52, 1, 1);
      zeichen (FORM_PLUS, (Rechteck) { r.x + (r.w - g) / 2, r.y + (r.h - g) / 2, g, g }, 3 * skala, 2.2 * skala, 1, 1, 1, 0.9 * t);
    }
  for (i = 0; i < n; i++)
    {
      if (i == oben || (ziehen && i == druck_fenster)) continue;
      Rechteck r = zwischen (f[i].von, f[i].nach, t);
      schatten (r, t);
      bild_zeichnen (f[i].bild, f[i].argb, (Rechteck) { 0, 0, f[i].von.w, f[i].von.h }, r, 1);
    }
  if (oben >= 0)
    {
      Rechteck r = zwischen (f[oben].von, f[oben].nach, t);
      bild_zeichnen (f[oben].bild, f[oben].argb, (Rechteck) { 0, 0, f[oben].von.w, f[oben].von.h }, r, 1);
    }
  if (ziehen && druck_fenster >= 0 && druck_fenster < n)
    {
      /* gezogenes Fenster: folgt der Maus, ueber der Leiste oben wird es klein */
      Fenster *x = &f[druck_fenster];
      double sk = fmin (x->nach.w / x->von.w, x->nach.h / x->von.h) * 0.8;
      if (zieh_y < desk[0].y + desk[0].h + 40 * skala) sk = fmin (sk, desk[0].h * 0.55 / x->von.h);
      Rechteck r = { zieh_x - x->von.w * sk / 2, zieh_y - x->von.h * sk / 2, x->von.w * sk, x->von.h * sk };
      schatten (r, 1);
      bild_zeichnen (x->bild, x->argb, (Rechteck) { 0, 0, x->von.w, x->von.h }, r, 0.9);
    }
  else if (t >= 1 && ueber >= 0 && ueber < n)
    {
      Rechteck r = f[ueber].nach;
      rund_linie ((Rechteck) { r.x - 2 * skala, r.y - 2 * skala, r.w + 4 * skala, r.h + 4 * skala }, 10 * skala, 3.5 * skala, 0.04, 0.52, 1, 1);
      text_mitte (schrift, f[ueber].titel[0] ? f[ueber].titel : "–", r.x + r.w / 2, r.y + r.h + 30 * skala, 1);
    }
  if (gross >= 0 && gross < n && gross_t > 0)
    {
      /* Leertaste ueber einem Fenster: gross ansehen, wie am Mac */
      Fenster *x = &f[gross];
      double sk = fmin (1, fmin (bereich.w * 0.92 / x->von.w, bereich.h * 0.92 / x->von.h));
      Rechteck ziel = { bereich.x + (bereich.w - x->von.w * sk) / 2, bereich.y + (bereich.h - x->von.h * sk) / 2, x->von.w * sk, x->von.h * sk };
      Rechteck r = zwischen (x->nach, ziel, weich (gross_t));
      fuellen (0, 0, W, H, 0, 0, 0, 0.45 * gross_t);
      schatten (r, 1);
      bild_zeichnen (x->bild, x->argb, (Rechteck) { 0, 0, x->von.w, x->von.h }, r, 1);
      if (gross_t >= 1)
        text_mitte (schrift, x->titel[0] ? x->titel : "–", r.x + r.w / 2, fmin (H - 20 * skala, r.y + r.h + 30 * skala), 1);
    }
  if (!nicht_kopieren) XCopyArea (d, puffer, win, DefaultGC (d, scr), 0, 0, W, H, 0, 0);
}

/* Zeitlupe wie am Mac: ist ⇧ beim Start einer Animation gedrueckt, laeuft sie langsamer */
static double zeitlupe (void)
{
  Window w1, w2; int x, y, u, v; unsigned int m = 0;
  XQueryPointer (d, root, &w1, &w2, &x, &y, &u, &v, &m);
  return (m & ShiftMask) ? ZEITLUPE : 1;
}

static void tastatur_holen (void)
{
  if (!tastatur)
    tastatur = XGrabKeyboard (d, win, True, GrabModeAsync, GrabModeAsync, CurrentTime) == GrabSuccess;
}

static int taste_unten (KeyCode k)
{
  char unten[32];
  XQueryKeymap (d, unten);
  return unten[k / 8] >> (k % 8) & 1;
}

/* die erste gedrueckte Taste ausser ⇧, ⌘ und Co. */
static KeyCode taste_suchen (void)
{
  char unten[32]; int k;
  XQueryKeymap (d, unten);
  for (k = 8; k < 256; k++)
    if (unten[k / 8] >> (k % 8) & 1)
      {
        KeySym s = XkbKeycodeToKeysym (d, k, 0, 0);
        if (s != NoSymbol && !IsModifierKey (s) && s != XK_ISO_Level3_Shift) return k;
      }
  return 0;
}

static Bool wiederholung (Display *x, XEvent *e, XPointer p)
{
  (void) x; (void) p;
  return (e->type == ClientMessage && e->xclient.window == win && e->xclient.message_type == A ("_BOSKOOP_MISSION_CONTROL"))
    || (e->type == KeyPress && e->xkey.keycode == gehalten);
}

/* Was die gehaltene Taste auf dem Weg der Wiederholung schickt, verwerfen: erst nach dem Loslassen (und 0,25 s
 * Nachlauf fuer schon gestartete Aufrufe) schliesst sie wieder. */
static void gehalten_pruefen (void)
{
  XEvent e;
  tastatur_holen ();
  if (!gehalten) return;
  if (!losgelassen && !taste_unten (gehalten)) losgelassen = jetzt ();
  while (XCheckIfEvent (d, &e, wiederholung, NULL)) ;
  if (losgelassen && jetzt () - losgelassen > 250) gehalten = 0;
}

static void animieren (double von, double bis, double dauer, int oben)
{
  dauer *= zeitlupe ();
  double start = jetzt (), t;
  int bilder = 0;
  do
    {
      double s = jetzt ();
      bilder++;
      if (geoeffnet > 0) gehalten_pruefen ();
      t = fmin (1, (s - start) / dauer);
      t_jetzt = von + (bis - von) * weich (t);
      malen (t_jetzt, oben);
      XSync (d, False);
      glib_abarbeiten ();
      double rest = 1000.0 / 60 - (jetzt () - s);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  while (t < 1);
  if (getenv ("BOSKOOP_MISSION_ZEIT"))   /* zum Messen: wie fluessig war die Animation? */
    fprintf (stderr, "boskoop-mission: %d Bilder in %.0f ms (%.1f Bilder/s), %d Fenster, %dx%d\n",
             bilder, jetzt () - start, bilder * 1000.0 / (jetzt () - start), n, W, H);
}


/* ---- Trackpad: Touchegg meldet die Wisch-Geste mit Fortschritt in Prozent (D-Bus) ---- */
static void geste_signal (GDBusConnection *c, const gchar *sender, const gchar *pfad, const gchar *schnittstelle,
                          const gchar *signal, GVariant *werte, gpointer daten)
{
  guint32 typ, richtung, geraet; gdouble prozent; gint32 finger; guint64 zeit;
  (void) c; (void) sender; (void) pfad; (void) schnittstelle; (void) daten;
  g_variant_get (werte, "(uudiut)", &typ, &richtung, &prozent, &finger, &geraet, &zeit);
  if (typ != 1) return;                 /* nur Wischen */
  g_richtung = richtung; g_finger = finger; g_prozent = prozent; g_zaehler++; g_letzte = jetzt ();
  if (strcmp (signal, "OnGestureEnd") == 0) { g_ende = 1; g_aktiv = 0; }
  else { g_aktiv = 1; g_ende = 0; }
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

/* X-Ereignisse ohne Warten abholen: nur Damage (Fensterinhalt geaendert) */
static void schaden_abholen (void)
{
  while (XPending (d))
    {
      XEvent e;
      XPeekEvent (d, &e);
      if (damage_ev >= 0 && e.type == damage_ev + XDamageNotify)
        {
          XNextEvent (d, &e);
          XDamageSubtract (d, ((XDamageNotifyEvent *) &e)->damage, None, None);
          neu_malen = 1;
        }
      else break;
    }
}

/* Den Fingern folgen, bis die Geste endet.  zu: 0 = Oeffnen (nach oben), 1 = Schliessen (nach unten).
 * Rueckgabe: 1 = Uebersicht bleibt offen, 0 = zu */
static int folgen (int zu)
{
  double warte_bis = jetzt () + 300, letzt = jetzt ();
  for (;;)
    {
      double s = jetzt (), ziel;
      glib_abarbeiten ();
      schaden_abholen ();
      /* beim Oeffnen noch gar keine Meldung von Touchegg (Geste schon vorbei): normal oeffnen */
      if (!zu && g_zaehler == 0 && s > warte_bis)
        return 1;
      ziel = fmin (1, fmax (0, g_prozent / 100.0));
      if (zu) ziel = 1 - ziel;
      t_jetzt += (ziel - t_jetzt) * fmin (1, (s - letzt) / 40.0);   /* weich hinterher */
      letzt = s;
      malen (t_jetzt, -1);
      XSync (d, False);
      if (g_ende)
        break;
      /* Touchegg weg (beendet, neu gestartet) oder das Ende ging verloren: wie losgelassen werten.  Sonst
       * liefe diese Schleife ewig, mit gegriffener Tastatur ueber dem ganzen Bildschirm. */
      if (g_zaehler > 0 && (g_dbus_connection_is_closed (touchegg) || s - g_letzte > STILL_MS))
        break;
      double rest = 1000.0 / 60 - (jetzt () - s);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  g_ende = 0; g_aktiv = 0;   /* sonst ginge es nach verlorenem Ende gleich wieder hier hinein */
  /* losgelassen: wie am Mac reicht ein Viertel des Wegs */
  return zu ? (g_prozent < 25) : (g_prozent >= 25);
}

/* Schreibtisch gewechselt (drei Finger seitlich): Uebersicht mit den neuen Fenstern */
static void neu_sammeln (void)
{
  int i;
  alle_merken ();
  for (i = 0; i < n; i++)
    {
      if (f[i].schaden) XDamageDestroy (d, f[i].schaden);
      XRenderFreePicture (d, f[i].bild);
      XFreePixmap (d, f[i].pix);
    }
  n = 0; ueber = -1;
  fenster_sammeln ();
  for (i = 0; i < n; i++) if (f[i].client == win) f[i] = f[--n];
  druck_fenster = -1; ziehen = 0;
  /* Nummern von vorher gelten nicht mehr: sonst zeigte Enter nach Leertaste und ⌃→ ein Fenster des alten
     Schreibtischs (mit schon freigegebenem Bild) und holte es nach vorn */
  gross = -1; gross_t = 0;
  desk_druck = -1; desk_ziehen = 0; ueber_desk = -1; ueber_weg = -1;
  mini_sammeln ();
  anordnen ();
  malen (1, -1);
}

/* Fenster i auf Schreibtisch ziel schieben (aus der Uebersicht nehmen) */
static void fenster_verschieben (int i, long ziel)
{
  int j;
  bild_merken (&f[i]);
  nachricht (f[i].client, "_NET_WM_DESKTOP", ziel, 2, 0);
  for (j = 0; j < n_mini; j++)
    if (mini[j].client == f[i].client)
      {
        mini[j].desk = ziel;
        if (!mini[j].bild) mini[j].bild = bild_laden (mini[j].client, &mini[j].bw, &mini[j].bh);
      }
  if (f[i].schaden) XDamageDestroy (d, f[i].schaden);
  XRenderFreePicture (d, f[i].bild);
  XFreePixmap (d, f[i].pix);
  for (j = i; j < n - 1; j++) f[j] = f[j + 1];
  n--;
  ueber = -1;
  anordnen ();
}

/* ---- Aktionen ---- */
static void nachricht (Window w, const char *typ, long a0, long a1, long a2)
{
  XEvent e;
  memset (&e, 0, sizeof e);
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.message_type = A (typ);
  e.xclient.format = 32;
  e.xclient.data.l[0] = a0; e.xclient.data.l[1] = a1; e.xclient.data.l[2] = a2;
  XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
}

static int fenster_bei (int x, int y)
{
  int i;
  for (i = n - 1; i >= 0; i--)
    if (x >= f[i].nach.x && x < f[i].nach.x + f[i].nach.w && y >= f[i].nach.y && y < f[i].nach.y + f[i].nach.h)
      return i;
  return -1;
}

static int desk_bei (int x, int y)
{
  int i;
  for (i = 0; i < anz_desk; i++)
    if (x >= desk[i].x && x < desk[i].x + desk[i].w && y >= desk[i].y && y < desk[i].y + desk[i].h) return i;
  return -1;
}

static int in (Rechteck r, int x, int y) { return x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h; }

/* Schreibtisch dazu: Xfce merkt sich die Anzahl selbst (xfwm4 workspace_count) */
static void schreibtisch_dazu (void)
{
  if (anz_desk >= DESK_MAX) return;
  nachricht (root, "_NET_NUMBER_OF_DESKTOPS", anz_desk + 1, 0, 0);
}

/* Schreibtisch i entfernen: seine Fenster auf den davor (beim ersten: auf den naechsten), dahinter rueckt alles nach */
static void schreibtisch_weg (int weg)
{
  unsigned long anz, j; Window *liste;
  if (anz_desk < 2 || weg < 0 || weg >= anz_desk) return;
  liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST"), XA_WINDOW, &anz);
  for (j = 0; liste && j < anz; j++)
    {
      long dk = karte (liste[j], "_NET_WM_DESKTOP", -1);
      if (dk < 0 || dk == 0xFFFFFFFFL || dk < weg) continue;     /* auf allen Schreibtischen / davor */
      nachricht (liste[j], "_NET_WM_DESKTOP", dk == weg ? (weg > 0 ? weg - 1 : 0) : dk - 1, 2, 0);
    }
  if (liste) XFree (liste);
  if (akt_desk >= weg && akt_desk > 0)
    nachricht (root, "_NET_CURRENT_DESKTOP", akt_desk - 1, CurrentTime, 0);
  nachricht (root, "_NET_NUMBER_OF_DESKTOPS", anz_desk - 1, 0, 0);
  XSync (d, False);
}

/* naechstes Fenster in Pfeilrichtung */
static int nachbar (int von, int dx, int dy)
{
  int i, beste = -1; double bd = 1e18;
  if (von < 0) return n ? n - 1 : -1;
  double cx = f[von].nach.x + f[von].nach.w / 2, cy = f[von].nach.y + f[von].nach.h / 2;
  for (i = 0; i < n; i++)
    {
      if (i == von) continue;
      double ex = f[i].nach.x + f[i].nach.w / 2 - cx, ey = f[i].nach.y + f[i].nach.h / 2 - cy;
      if (dx && ex * dx <= 1) continue;
      if (dy && ey * dy <= 1) continue;
      double dist = ex * ex + ey * ey + (dx ? ey * ey * 3 : ex * ex * 3);
      if (dist < bd) { bd = dist; beste = i; }
    }
  return beste < 0 ? von : beste;
}

static void gross_animieren (int auf)
{
  double start = jetzt (), von = gross_t, t;
  do
    {
      double s = jetzt ();
      t = fmin (1, (s - start) / 200.0);
      gross_t = von + ((auf ? 1 : 0) - von) * t;
      malen (1, -1);
      XSync (d, False);
      double rest = 1000.0 / 60 - (jetzt () - s);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  while (t < 1);
  if (!auf) { gross = -1; gross_t = 0; malen (1, -1); }
}

/* Schreibtisch von an Stelle nach schieben: alle Fenster bekommen ihre neue Nummer */
static void schreibtische_umsortieren (int von, int nach)
{
  int alt_zu_neu[DESK_MAX], reihe[DESK_MAX], i, k = 0;
  unsigned long anz, j; Window *liste;
  if (von < 0 || von >= anz_desk || nach < 0 || nach >= anz_desk) return;   /* Schreibtische kamen/gingen beim Ziehen */
  for (i = 0; i < anz_desk; i++) if (i != von) reihe[k++] = i;
  for (i = anz_desk - 1; i > nach; i--) reihe[i] = reihe[i - 1];
  reihe[nach] = von;
  for (i = 0; i < anz_desk; i++) alt_zu_neu[reihe[i]] = i;
  liste = (Window *) eigenschaft (root, A ("_NET_CLIENT_LIST"), XA_WINDOW, &anz);
  for (j = 0; liste && j < anz; j++)
    {
      long dk = karte (liste[j], "_NET_WM_DESKTOP", -1);
      if (dk < 0 || dk >= anz_desk || alt_zu_neu[dk] == dk) continue;
      nachricht (liste[j], "_NET_WM_DESKTOP", alt_zu_neu[dk], 2, 0);
    }
  if (liste) XFree (liste);
  for (j = 0; j < (unsigned long) n_mini; j++)
    if (mini[j].desk >= 0 && mini[j].desk < anz_desk) mini[j].desk = alt_zu_neu[mini[j].desk];
  if (alt_zu_neu[akt_desk] != akt_desk)
    {
      akt_desk = alt_zu_neu[akt_desk];
      nachricht (root, "_NET_CURRENT_DESKTOP", akt_desk, CurrentTime, 0);
    }
  XSync (d, False);
}

/* Mit drei Fingern nach unten geschlossen: Marke fuer "boskoop-mission-control runter".  Touchegg startet
 * dessen Befehl zur selben Geste, und ist die Uebersicht da schon zu, darf diese Geste nicht auch noch den
 * Schreibtisch zeigen (wie am Mac: erst zu, erst ein zweites Wischen zeigt den Schreibtisch). */
static void zu_per_geste (void)
{
  const char *rt = getenv ("XDG_RUNTIME_DIR");
  char pfad[512]; FILE *fp;
  if (!rt) return;
  snprintf (pfad, sizeof pfad, "%s/boskoop-mission-geste-zu", rt);
  if ((fp = fopen (pfad, "w"))) fclose (fp);
}

static void beenden (int gewaehlt)
{
  animieren (t_jetzt, 0, SCHLIESSEN_MS * fmax (0.4, t_jetzt), gewaehlt);
  if (gewaehlt >= 0)
    nachricht (f[gewaehlt].client, "_NET_ACTIVE_WINDOW", 2, CurrentTime, 0);
  XUngrabKeyboard (d, CurrentTime);
  XUnmapWindow (d, win);
  XSync (d, False);
  alle_merken ();
  XSync (d, False);
  if (danach)   /* erst jetzt: die Tastatur ist wieder frei und die Auswahl gleich weg */
    {
      XSetSelectionOwner (d, A ("_BOSKOOP_MISSION_CONTROL"), None, CurrentTime);
      XSync (d, False);
      if (fork () == 0) { setsid (); execlp ("sh", "sh", "-c", danach, (char *) NULL); _exit (127); }
    }
  exit (0);
}

/* anderen Schreibtisch oeffnen: sein kleines Bild waechst auf den ganzen Bildschirm */
static void schreibtisch_zoomen (int i)
{
  double start = jetzt (), t, dauer = SCHLIESSEN_MS * zeitlupe ();
  Rechteck voll = { 0, 0, W, H };
  alle_merken ();
  nachricht (root, "_NET_CURRENT_DESKTOP", i, CurrentTime, 0);
  XSync (d, False);
  do
    {
      double s = jetzt ();
      t = fmin (1, (s - start) / dauer);
      Rechteck r = zwischen (desk[i], voll, weich (t));
      nicht_kopieren = 1; malen (1, -1); nicht_kopieren = 0;
      fuellen (0, 0, W, H, 0, 0, 0, 0.35 * t);
      if (hintergrund) bild_zeichnen (hintergrund, 0, voll, r, 1);
      else fuellen (r.x, r.y, r.w, r.h, 0.3, 0.3, 0.32, 1);
      mini_zeichnen (i, r, 1);
      XCopyArea (d, puffer, win, DefaultGC (d, scr), 0, 0, W, H, 0, 0);
      XSync (d, False);
      double rest = 1000.0 / 60 - (jetzt () - s);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  while (t < 1);
  XUngrabKeyboard (d, CurrentTime);
  XUnmapWindow (d, win);
  XSync (d, False);
  exit (0);
}

/* Ist ⌥ gerade gedrueckt?  Beide ⌥ kommen bei uns als dritte Ebene (AltGr, Mod5) an, damit Umlaute und
 * Sonderzeichen wie am Mac gehen (Toshy macht auch aus der linken AltGr).  Xfce uebersieht Mod5 bei Tastenkuerzeln
 * und ruft fuer ⌥F3 den Befehl von F3 auf, deshalb fragt boskoop-mission-control hier nach. */
static int option_gedrueckt (void)
{
  Window w1, w2; int x, y, u, v; unsigned int m = 0;
  Display *a = XOpenDisplay (NULL);
  if (!a) return 0;
  XQueryPointer (a, DefaultRootWindow (a), &w1, &w2, &x, &y, &u, &v, &m);
  XCloseDisplay (a);
  return (m & (Mod1Mask | Mod5Mask)) != 0;
}

int main (int argc, char **argv)
{
  int ev, er, i, geste = 0, nur_pruefen = 0;
  Atom auswahl;
  for (i = 1; i < argc; i++)
    {
      if (strcmp (argv[i], "--geste") == 0) geste = 1;
      else if (strcmp (argv[i], "--offen") == 0) nur_pruefen = 1;
      else if (strcmp (argv[i], "--option") == 0) return option_gedrueckt () ? 0 : 3;
    }
  umask (077);
  if (!(d = XOpenDisplay (NULL))) { fprintf (stderr, "boskoop-mission: kein Bildschirm\n"); return 1; }
  XSetErrorHandler (fehler_still);
  scr = DefaultScreen (d);
  root = RootWindow (d, scr);
  if (!XCompositeQueryExtension (d, &ev, &er) || !XRenderQueryExtension (d, &ev, &er))
    { fprintf (stderr, "boskoop-mission: XComposite/XRender fehlt\n"); return 1; }
  /* schon offen? dann schliessen (drei Finger nochmal, F3 nochmal) */
  auswahl = A ("_BOSKOOP_MISSION_CONTROL");
  {
    Window alt = XGetSelectionOwner (d, auswahl);
    if (nur_pruefen) return alt != None ? 0 : 3;
    /* von der Geste aus und schon offen: das offene Mission Control folgt den Fingern selbst */
    if (alt != None && geste) return 0;
    if (alt != None)
      {
        XEvent e; memset (&e, 0, sizeof e);
        e.xclient.type = ClientMessage; e.xclient.window = alt; e.xclient.message_type = auswahl; e.xclient.format = 32;
        XSendEvent (d, alt, False, NoEventMask, &e);
        XSync (d, False);
        return 0;
      }
  }
  /* Ohne Compositing (Sparmodus) gibt es keine Fensterbilder */
  {
    char name[32]; snprintf (name, sizeof name, "_NET_WM_CM_S%d", scr);
    if (XGetSelectionOwner (d, A (name)) == None)
      { fprintf (stderr, "boskoop-mission: Fenstereffekte sind aus\n"); return 2; }
  }
  /* Wie am Mac: wird gerade der Schreibtisch gezeigt (Fenster als Streifen am Rand), holt Mission Control
   * die Fenster zurueck und zeigt sie; sonst waere die Uebersicht leer */
  if (karte (root, "_NET_SHOWING_DESKTOP", 0) == 1)
    {
      XEvent e; int t;
      memset (&e, 0, sizeof e);
      e.xclient.type = ClientMessage; e.xclient.window = root;
      e.xclient.message_type = A ("_NET_SHOWING_DESKTOP"); e.xclient.format = 32; e.xclient.data.l[0] = 0;
      XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
      XSync (d, False);
      for (t = 0; t < 50 && karte (root, "_NET_SHOWING_DESKTOP", 0) == 1; t++) usleep (10000);
      usleep (30000);   /* Fenster sind wieder abgebildet, kurz ihren Inhalt malen lassen */
    }
  W = DisplayWidth (d, scr); H = DisplayHeight (d, scr);
  {
    char *dpi = XGetDefault (d, "Xft", "dpi");
    if (dpi && atof (dpi) > 0) skala = atof (dpi) / 96.0;
    if (skala < 1) skala = 1;
  }
  {
    int de, dfe;
    if (XDamageQueryExtension (d, &de, &dfe)) damage_ev = de;
  }
  touchegg_verbinden ();   /* auch bei F3 / Ecke: zum Schliessen mit drei Fingern nach unten */
  schreibtische_holen ();
  fenster_sammeln ();
  zwischen_aufraeumen ();
  mini_sammeln ();
  hintergrund_holen ();
  /* Bereich fuer die Fenster: Bildschirm unter der Maus, oben Platz fuer die Schreibtische */
  {
    int mn = 0; XRRMonitorInfo *m = XRRGetMonitors (d, root, True, &mn);
    Window r, c; int px, py, wx, wy; unsigned int kn;
    Rechteck mon = { 0, 0, W, H };
    XQueryPointer (d, root, &r, &c, &px, &py, &wx, &wy, &kn);
    for (i = 0; i < mn; i++)
      if (px >= m[i].x && px < m[i].x + m[i].width && py >= m[i].y && py < m[i].y + m[i].height)
        mon = (Rechteck) { m[i].x, m[i].y, m[i].width, m[i].height };
    if (m) XRRFreeMonitors (m);
    double oben = 150 * skala;
    bereich = (Rechteck) { mon.x + 50 * skala, mon.y + oben, mon.w - 100 * skala, mon.h - oben - 90 * skala };
  }
  schreibtisch_leiste ();
  anordnen ();

  {
    XSetWindowAttributes wa;
    wa.override_redirect = True;
    wa.background_pixmap = None;
    wa.event_mask = ExposureMask | KeyPressMask | KeyReleaseMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask;
    win = XCreateWindow (d, root, 0, 0, W, H, 0, CopyFromParent, InputOutput, CopyFromParent,
                         CWOverrideRedirect | CWBackPixmap | CWEventMask, &wa);
    XStoreName (d, win, "Vogelperspektive");
    {
      XClassHint ch = { "boskoop-mission", "Boskoop-mission" };
      XSetClassHint (d, win, &ch);
    }
  }
  puffer = XCreatePixmap (d, win, W, H, DefaultDepth (d, scr));
  puffer_bild = XRenderCreatePicture (d, puffer, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
  xft = XftDrawCreate (d, puffer, DefaultVisual (d, scr), DefaultColormap (d, scr));
  {
    char muster[80];
    snprintf (muster, sizeof muster, "Inter,sans-serif:pixelsize=%d:weight=medium", (int) lround (14 * skala));
    schrift = XftFontOpenName (d, scr, muster);
    snprintf (muster, sizeof muster, "Inter,sans-serif:pixelsize=%d", (int) lround (12 * skala));
    schrift_klein = XftFontOpenName (d, scr, muster);
    snprintf (muster, sizeof muster, "Inter,sans-serif:pixelsize=%d:weight=light", (int) lround (40 * skala));
    schrift_gross = XftFontOpenName (d, scr, muster);
  }
  /* erstes Bild schon fertig malen, bevor das Fenster erscheint: kein Flackern */
  malen (0, -1);
  XMapRaised (d, win);
  XSelectInput (d, root, PropertyChangeMask);
  XSetSelectionOwner (d, auswahl, win, CurrentTime);
  gehalten = geste ? 0 : taste_suchen ();
  for (i = 0; i < (gehalten ? 5 : 50) && !tastatur; i++)
    { tastatur_holen (); if (!tastatur) usleep (10000); }
  geoeffnet = jetzt ();
  XSync (d, False);
  if (geste && touchegg)
    {
      if (folgen (0)) animieren (t_jetzt, 1, OEFFNEN_MS * fmax (0.35, 1 - t_jetzt), -1);
      else beenden (-1);
    }
  else
    animieren (0, 1, OEFFNEN_MS, -1);
  g_zaehler = 0; g_aktiv = 0; g_ende = 0;

  {
    Window r, c; int px, py, wx, wy; unsigned int kn;
    XQueryPointer (d, root, &r, &c, &px, &py, &wx, &wy, &kn);
    ueber = fenster_bei (px, py);
    malen (1, -1);
  }

  for (;;)
    {
      XEvent e;
      if (gehalten || !tastatur) gehalten_pruefen ();
      if (!XPending (d))
        {
          struct pollfd pf = { ConnectionNumber (d), POLLIN, 0 };
          /* waehrend Videos laufen oder eine Geste kommt: oefter schauen */
          poll (&pf, 1, (neu_malen || g_aktiv) ? 16 : 40);
          glib_abarbeiten ();
          /* drei Finger nach unten: den Fingern folgend schliessen */
          if (g_aktiv && g_finger >= 3 && g_richtung == 2)
            {
              if (folgen (1)) animieren (t_jetzt, 1, OEFFNEN_MS * 0.6, -1);
              else { zu_per_geste (); beenden (-1); }
              g_zaehler = 0;
            }
          if (neu_malen && !XPending (d)) { neu_malen = 0; malen (1, -1); }
          continue;
        }
      XNextEvent (d, &e);
      if (damage_ev >= 0 && e.type == damage_ev + XDamageNotify)
        {
          XDamageSubtract (d, ((XDamageNotifyEvent *) &e)->damage, None, None);
          neu_malen = 1;
          continue;
        }
      switch (e.type)
        {
        case Expose:
          if (e.xexpose.count == 0) malen (1, -1);
          break;
        case MotionNotify:
          {
            if (desk_druck >= 0 && (e.xmotion.state & Button1Mask) && anz_desk > 1)
              {
                if (!desk_ziehen && abs (e.xmotion.x - druck_x) > 8 * skala) desk_ziehen = 1;
                if (desk_ziehen) { zieh_x = e.xmotion.x; zieh_y = e.xmotion.y; malen (1, -1); break; }
              }
            if (gross >= 0) break;
            if (druck_fenster >= 0 && (e.xmotion.state & Button1Mask))
              {
                if (!ziehen && hypot (e.xmotion.x - druck_x, e.xmotion.y - druck_y) > 8 * skala) ziehen = 1;
                if (ziehen)
                  {
                    zieh_x = e.xmotion.x; zieh_y = e.xmotion.y;
                    ueber_desk = desk_bei (zieh_x, zieh_y);
                    ueber_plus = in (plus_knopf, zieh_x, zieh_y);
                    malen (1, -1);
                    break;
                  }
              }
            int u = fenster_bei (e.xmotion.x, e.xmotion.y), ud = desk_bei (e.xmotion.x, e.xmotion.y);
            int up = in (plus_knopf, e.xmotion.x, e.xmotion.y), uw = -1;
            /* das "×" ragt etwas ueber den Schreibtisch hinaus: dort zaehlt es noch als darueber */
            if (ueber_desk >= 0 && anz_desk > 1 && in (weg_knopf (ueber_desk), e.xmotion.x, e.xmotion.y))
              { uw = ueber_desk; ud = ueber_desk; }
            if (alle_x && anz_desk > 1)
              { int q; for (q = 0; q < anz_desk; q++) if (in (weg_knopf (q), e.xmotion.x, e.xmotion.y)) uw = q; }
            if (u != ueber || ud != ueber_desk || up != ueber_plus || uw != ueber_weg)
              { ueber = u; ueber_desk = ud; ueber_plus = up; ueber_weg = uw; malen (1, -1); }
          }
          break;
        case ButtonPress:
          if (e.xbutton.button == 1)
            {
              druck_fenster = gross >= 0 ? -1 : fenster_bei (e.xbutton.x, e.xbutton.y);
              druck_x = e.xbutton.x; druck_y = e.xbutton.y; ziehen = 0; desk_ziehen = 0;
              desk_druck = desk_bei (e.xbutton.x, e.xbutton.y);
              if (ueber_weg >= 0 && in (weg_knopf (ueber_weg), e.xbutton.x, e.xbutton.y)) desk_druck = -1;
            }
          break;
        case ButtonRelease:
          if (e.xbutton.button > 3) break;
          if (desk_ziehen)
            {
              int von = desk_druck, j = desk_einfuegen (e.xbutton.x);
              desk_ziehen = 0; desk_druck = -1;
              if (j > von) j--;            /* Stelle nach dem Herausnehmen */
              if (von >= 0 && j != von) schreibtische_umsortieren (von, j);
              ueber_desk = -1; ueber_weg = -1;
              malen (1, -1);
              break;
            }
          desk_druck = -1;
          if (gross >= 0)
            {
              /* in der Grossansicht: Klick holt dieses Fenster nach vorne */
              beenden (gross);
            }
          if (ziehen)
            {
              int ud = desk_bei (e.xbutton.x, e.xbutton.y), fz = druck_fenster;
              ziehen = 0; druck_fenster = -1;
              /* wie am Mac: in einen Vollbild-Schreibtisch kommt nichts dazu, und ein Vollbild-Fenster bleibt in seinem */
              if (fz >= 0 && fz < n && karte (f[fz].client, "_BOSKOOP_VOLLBILD_RAUM", 0) == 1) fz = -1;
              if (fz >= 0 && fz < n && ud >= 0 && ud != akt_desk && !desk_voll[ud])
                fenster_verschieben (fz, ud);
              else if (fz >= 0 && fz < n && in (plus_knopf, e.xbutton.x, e.xbutton.y) && anz_desk < DESK_MAX)
                {
                  long neu = anz_desk;
                  schreibtisch_dazu ();
                  XSync (d, False);
                  fenster_verschieben (fz, neu);
                }
              ueber_desk = -1; ueber_plus = 0;
              malen (1, -1);
              break;
            }
          druck_fenster = -1;
          {
            int ud = desk_bei (e.xbutton.x, e.xbutton.y);
            if (in (plus_knopf, e.xbutton.x, e.xbutton.y)) { schreibtisch_dazu (); break; }
            if (ueber_weg >= 0 && ueber_weg < anz_desk && desk_voll[ueber_weg]
                && in (weg_knopf (ueber_weg), e.xbutton.x, e.xbutton.y))
              {
                /* Vollbild beenden: boskoop-vollbild-raum bringt das Fenster zurueck und nimmt den Schreibtisch weg,
                 * die Uebersicht zeichnet sich dann von selbst neu (Schreibtisch-Zahl aendert sich) */
                nachricht (desk_voll[ueber_weg], "_NET_WM_STATE", 0, (long) A ("_NET_WM_STATE_FULLSCREEN"), 0);
                XSync (d, False);
                ueber_weg = -1; ueber_desk = -1;
                break;
              }
            if (ueber_weg >= 0 && anz_desk > 1 && in (weg_knopf (ueber_weg), e.xbutton.x, e.xbutton.y))
              { schreibtisch_weg (ueber_weg); ueber_weg = -1; ueber_desk = -1; break; }
            /* ⌥-Klick: wechseln, aber in Mission Control bleiben */
            if (ud >= 0 && (e.xbutton.state & (Mod1Mask | Mod5Mask)))
              { if (ud != akt_desk) nachricht (root, "_NET_CURRENT_DESKTOP", ud, CurrentTime, 0); break; }
            /* Klick auf einen Schreibtisch: wie am Mac wird er gross und Mission Control geht zu */
            if (ud == akt_desk) beenden (-1);
            if (ud >= 0) schreibtisch_zoomen (ud);
            beenden (fenster_bei (e.xbutton.x, e.xbutton.y));
          }
          break;
        case KeyPress:
          {
            KeySym k = XLookupKeysym (&e.xkey, 0);
            /* wie am Mac: die Mission-Control-Taste (F3) nochmal schliesst wieder.  Solange die Uebersicht offen
             * ist, hat sie die Tastatur, die Taste kommt also hier an und nicht beim Tastenkuerzel.
             * Gedrueckt halten (Tastenwiederholung) schliesst nicht gleich wieder, auch nicht in Zeitlupe. */
            if (k == XF86XK_LaunchA || k == XK_F3)
              {
                /* ⌘F3 (kommt ueber Toshy als Strg an): zu und den Schreibtisch zeigen, wie am Mac */
                if (e.xkey.state & ControlMask) danach = "boskoop-mission-control schreibtisch";
                if (jetzt () - geoeffnet > 400 || danach) beenden (-1);
                break;
              }
            /* F4 (Launchpad-Taste): Mission Control zu, Obstkorb auf */
            if (k == XF86XK_LaunchB || k == XK_F4)
              {
                danach = "boskoop-mission-control programme";
                beenden (-1);
                break;
              }
            if (k == XK_Alt_L || k == XK_Alt_R || k == XK_ISO_Level3_Shift || k == XK_Meta_L || k == XK_Meta_R)
              { alle_x = 1; malen (1, -1); break; }
            /* ⌃ am Mac = Super hier (Toshy): ⌃← ⌃→ wechselt den Schreibtisch, ⌃↑ ⌃↓ schliesst, ⌃1..9 springt */
            if (e.xkey.state & Mod4Mask)
              {
                if (k == XK_Left && akt_desk > 0) nachricht (root, "_NET_CURRENT_DESKTOP", akt_desk - 1, CurrentTime, 0);
                else if (k == XK_Right && akt_desk < anz_desk - 1) nachricht (root, "_NET_CURRENT_DESKTOP", akt_desk + 1, CurrentTime, 0);
                else if (k == XK_Up || k == XK_Down) beenden (-1);
                else if (k >= XK_1 && k <= XK_9 && (int) (k - XK_1) < anz_desk)
                  { if ((int) (k - XK_1) == akt_desk) beenden (-1); schreibtisch_zoomen ((int) (k - XK_1)); }
                break;
              }
            if (k == XK_space)
              {
                /* Leertaste: Fenster unter der Maus gross ansehen, nochmal: wieder klein */
                if (gross >= 0) gross_animieren (0);
                else if (ueber >= 0) { gross = ueber; gross_animieren (1); }
                break;
              }
            if (k == XK_Escape)
              {
                if (gross >= 0) gross_animieren (0);
                else beenden (-1);
                break;
              }
            if (gross >= 0 && (k == XK_Return || k == XK_KP_Enter)) beenden (gross);
            else if (k == XK_Return || k == XK_KP_Enter) beenden (ueber);
            else if (k == XK_Left || k == XK_Right || k == XK_Up || k == XK_Down || k == XK_Tab)
              {
                ueber = nachbar (ueber, k == XK_Left ? -1 : (k == XK_Right || k == XK_Tab) ? 1 : 0,
                                 k == XK_Up ? -1 : k == XK_Down ? 1 : 0);
                malen (1, -1);
              }
          }
          break;
        case KeyRelease:
          {
            KeySym k = XLookupKeysym (&e.xkey, 0);
            if (k == XK_Alt_L || k == XK_Alt_R || k == XK_ISO_Level3_Shift || k == XK_Meta_L || k == XK_Meta_R)
              { alle_x = 0; ueber_weg = -1; malen (1, -1); }
          }
          break;
        case PropertyNotify:
          if (e.xproperty.window == root && e.xproperty.atom == A ("_NET_NUMBER_OF_DESKTOPS"))
            { schreibtische_holen (); schreibtisch_leiste (); neu_sammeln (); }
          else if (e.xproperty.window == root && e.xproperty.atom == A ("_NET_CURRENT_DESKTOP"))
            { akt_desk = karte (root, "_NET_CURRENT_DESKTOP", 0); neu_sammeln (); }
          break;
        case ClientMessage:
          if (e.xclient.message_type == auswahl) beenden (-1);
          break;
        }
    }
}
