/* boskoop-mission: Mission Control wie am Mac.
 *
 * Alle Fenster des aktuellen Schreibtischs gleiten aus ihrer Position in eine Uebersicht,
 * der Hintergrund wird abgedunkelt, oben stehen die Schreibtische.  Klick auf ein Fenster holt es
 * nach vorne (es gleitet an seinen Platz zurueck), Klick daneben, esc oder nochmal aufrufen schliesst.
 * Pfeiltasten + Enter gehen auch.  Die Fensterinhalte kommen direkt vom Fenstermanager (XComposite),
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

#define MAX_FENSTER 64
#define OEFFNEN_MS 320.0
#define SCHLIESSEN_MS 260.0

typedef struct { double x, y, w, h; } Rechteck;

typedef struct {
  Window client, rahmen;
  Rechteck von, nach;         /* Position auf dem Bildschirm / in der Uebersicht */
  Picture bild;
  Pixmap pix;
  Damage schaden;
  int argb;
  char titel[256];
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
static XftFont *schrift, *schrift_klein;
static XftDraw *xft;
static int ueber = -1;                  /* Fenster unter der Maus / mit Tastatur gewaehlt */
static Rechteck bereich;               /* Platz fuer die Fenster */
/* Schreibtische oben */
static int anz_desk = 1, akt_desk = 0, ueber_desk = -1;
static Rechteck desk[16];
static char desk_name[16][64];
/* Live-Inhalte und Trackpad-Geste */
static int damage_ev = -1, neu_malen = 0;
static double t_jetzt = 0;              /* 0 = Fenster am Platz, 1 = Uebersicht */
static volatile int g_aktiv = 0, g_ende = 0, g_richtung = 0, g_finger = 0, g_zaehler = 0;
static volatile double g_prozent = 0;
static GDBusConnection *touchegg = NULL;
static void glib_abarbeiten (void);

static Atom A(const char *n) { return XInternAtom (d, n, False); }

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
      if (damage_ev >= 0)
        x->schaden = XDamageCreate (d, r, XDamageReportNonEmpty);
      n++;
    }
  if (liste) XFree (liste);
}

static void schreibtische_holen (void)
{
  unsigned long anz, i; char *p;
  anz_desk = karte (root, "_NET_NUMBER_OF_DESKTOPS", 1);
  if (anz_desk > 16) anz_desk = 16;
  for (i = 0; i < (unsigned long) anz_desk; i++) snprintf (desk_name[i], 64, "%lu", i + 1);
  p = (char *) eigenschaft (root, A ("_NET_DESKTOP_NAMES"), A ("UTF8_STRING"), &anz);
  if (p)
    {
      unsigned long pos = 0;
      for (i = 0; i < (unsigned long) anz_desk && pos < anz; i++)
        { if (p[pos]) snprintf (desk_name[i], 64, "%s", p + pos); pos += strlen (p + pos) + 1; }
      XFree (p);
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
  double hoehe = (anz_desk > 1) ? 96 * skala : 0, b = hoehe * W / H, abst = 18 * skala;
  double gesamt = anz_desk * b + (anz_desk - 1) * abst;
  for (i = 0; i < anz_desk; i++)
    desk[i] = (Rechteck) { (W - gesamt) / 2 + i * (b + abst), 16 * skala, b, hoehe };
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

static void rahmen_linie (Rechteck r, double dicke, double cr, double cg, double cb)
{
  fuellen (r.x - dicke, r.y - dicke, r.w + 2 * dicke, dicke, cr, cg, cb, 1);
  fuellen (r.x - dicke, r.y + r.h, r.w + 2 * dicke, dicke, cr, cg, cb, 1);
  fuellen (r.x - dicke, r.y, dicke, r.h, cr, cg, cb, 1);
  fuellen (r.x + r.w, r.y, dicke, r.h, cr, cg, cb, 1);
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
    fuellen (mx - gi.xOff / 2.0 - 10 * skala, y - fo->ascent - 5 * skala, gi.xOff + 20 * skala, fo->ascent + fo->descent + 10 * skala, 0.1, 0.1, 0.12, 0.85);
  XftColorAllocValue (d, DefaultVisual (d, scr), DefaultColormap (d, scr), &wc, &weiss);
  XftDrawStringUtf8 (xft, &weiss, fo, (int) lround (mx - gi.xOff / 2.0), (int) lround (y), (FcChar8 *) kurz, strlen (kurz));
  XftColorFree (d, DefaultVisual (d, scr), DefaultColormap (d, scr), &weiss);
}

static Rechteck zwischen (Rechteck a, Rechteck b, double t)
{
  return (Rechteck) { a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.w + (b.w - a.w) * t, a.h + (b.h - a.h) * t };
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
  if (anz_desk > 1)
    for (i = 0; i < anz_desk; i++)
      {
        Rechteck r = desk[i];
        r.y -= (1 - t) * (r.h + 30 * skala);
        if (hintergrund) bild_zeichnen (hintergrund, 0, voll, r, t);
        else fuellen (r.x, r.y, r.w, r.h, 0.3, 0.3, 0.32, t);
        if (i == akt_desk) rahmen_linie (r, 2 * skala, 1, 1, 1);
        else if (i == ueber_desk) rahmen_linie (r, 2 * skala, 0.04, 0.52, 1);
        if (t > 0.6) text_mitte (schrift_klein, desk_name[i], r.x + r.w / 2, r.y + r.h + 18 * skala, 0);
      }
  for (i = 0; i < n; i++)
    {
      if (i == oben) continue;
      Rechteck r = zwischen (f[i].von, f[i].nach, t);
      schatten (r, t);
      bild_zeichnen (f[i].bild, f[i].argb, (Rechteck) { 0, 0, f[i].von.w, f[i].von.h }, r, 1);
    }
  if (oben >= 0)
    {
      Rechteck r = zwischen (f[oben].von, f[oben].nach, t);
      bild_zeichnen (f[oben].bild, f[oben].argb, (Rechteck) { 0, 0, f[oben].von.w, f[oben].von.h }, r, 1);
    }
  if (t >= 1 && ueber >= 0 && ueber < n)
    {
      Rechteck r = f[ueber].nach;
      rahmen_linie (r, 4 * skala, 0.04, 0.52, 1);
      text_mitte (schrift, f[ueber].titel[0] ? f[ueber].titel : "–", r.x + r.w / 2, r.y + r.h + 30 * skala, 1);
    }
  XCopyArea (d, puffer, win, DefaultGC (d, scr), 0, 0, W, H, 0, 0);
}

static void animieren (double von, double bis, double dauer, int oben)
{
  double start = jetzt (), t;
  int bilder = 0;
  do
    {
      double s = jetzt ();
      bilder++;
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
  g_richtung = richtung; g_finger = finger; g_prozent = prozent; g_zaehler++;
  if (strcmp (signal, "OnGestureEnd") == 0) { g_ende = 1; g_aktiv = 0; }
  else { g_aktiv = 1; g_ende = 0; }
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
      double rest = 1000.0 / 60 - (jetzt () - s);
      if (rest > 0) usleep ((useconds_t) (rest * 1000));
    }
  g_ende = 0;
  /* losgelassen: wie am Mac reicht ein Viertel des Wegs */
  return zu ? (g_prozent < 25) : (g_prozent >= 25);
}

/* Schreibtisch gewechselt (drei Finger seitlich): Uebersicht mit den neuen Fenstern */
static void neu_sammeln (void)
{
  int i;
  for (i = 0; i < n; i++)
    {
      if (f[i].schaden) XDamageDestroy (d, f[i].schaden);
      XRenderFreePicture (d, f[i].bild);
      XFreePixmap (d, f[i].pix);
    }
  n = 0; ueber = -1;
  fenster_sammeln ();
  for (i = 0; i < n; i++) if (f[i].client == win) f[i] = f[--n];
  anordnen ();
  malen (1, -1);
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
  if (anz_desk < 2) return -1;
  for (i = 0; i < anz_desk; i++)
    if (x >= desk[i].x && x < desk[i].x + desk[i].w && y >= desk[i].y && y < desk[i].y + desk[i].h) return i;
  return -1;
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

static void beenden (int gewaehlt)
{
  animieren (t_jetzt, 0, SCHLIESSEN_MS * fmax (0.4, t_jetzt), gewaehlt);
  if (gewaehlt >= 0)
    nachricht (f[gewaehlt].client, "_NET_ACTIVE_WINDOW", 2, CurrentTime, 0);
  XUngrabKeyboard (d, CurrentTime);
  XUnmapWindow (d, win);
  XSync (d, False);
  exit (0);
}

int main (int argc, char **argv)
{
  int ev, er, i, geste = 0, nur_pruefen = 0;
  Atom auswahl;
  for (i = 1; i < argc; i++)
    {
      if (strcmp (argv[i], "--geste") == 0) geste = 1;
      else if (strcmp (argv[i], "--offen") == 0) nur_pruefen = 1;
    }
  if (!(d = XOpenDisplay (NULL))) { fprintf (stderr, "boskoop-mission: kein Bildschirm\n"); return 1; }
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
    double oben = (anz_desk > 1 ? 150 : 50) * skala;
    bereich = (Rechteck) { mon.x + 50 * skala, mon.y + oben, mon.w - 100 * skala, mon.h - oben - 90 * skala };
  }
  schreibtisch_leiste ();
  anordnen ();

  {
    XSetWindowAttributes wa;
    wa.override_redirect = True;
    wa.background_pixmap = None;
    wa.event_mask = ExposureMask | KeyPressMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask;
    win = XCreateWindow (d, root, 0, 0, W, H, 0, CopyFromParent, InputOutput, CopyFromParent,
                         CWOverrideRedirect | CWBackPixmap | CWEventMask, &wa);
    XStoreName (d, win, "Mission Control");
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
  }
  /* erstes Bild schon fertig malen, bevor das Fenster erscheint: kein Flackern */
  malen (0, -1);
  XMapRaised (d, win);
  XSelectInput (d, root, PropertyChangeMask);
  XSetSelectionOwner (d, auswahl, win, CurrentTime);
  for (i = 0; i < 50 && XGrabKeyboard (d, win, True, GrabModeAsync, GrabModeAsync, CurrentTime) != GrabSuccess; i++)
    usleep (10000);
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
              else beenden (-1);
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
            int u = fenster_bei (e.xmotion.x, e.xmotion.y), ud = desk_bei (e.xmotion.x, e.xmotion.y);
            if (u != ueber || ud != ueber_desk) { ueber = u; ueber_desk = ud; malen (1, -1); }
          }
          break;
        case ButtonRelease:
          if (e.xbutton.button > 3) break;
          {
            int ud = desk_bei (e.xbutton.x, e.xbutton.y);
            if (ud >= 0 && ud != akt_desk)
              {
                nachricht (root, "_NET_CURRENT_DESKTOP", ud, CurrentTime, 0);
                XUnmapWindow (d, win);
                XSync (d, False);
                return 0;
              }
            beenden (fenster_bei (e.xbutton.x, e.xbutton.y));
          }
          break;
        case KeyPress:
          {
            KeySym k = XLookupKeysym (&e.xkey, 0);
            if (k == XK_Escape || k == XK_space) beenden (-1);
            else if (k == XK_Return || k == XK_KP_Enter) beenden (ueber);
            else if (k == XK_Left || k == XK_Right || k == XK_Up || k == XK_Down || k == XK_Tab)
              {
                ueber = nachbar (ueber, k == XK_Left ? -1 : (k == XK_Right || k == XK_Tab) ? 1 : 0,
                                 k == XK_Up ? -1 : k == XK_Down ? 1 : 0);
                malen (1, -1);
              }
          }
          break;
        case PropertyNotify:
          if (e.xproperty.window == root && e.xproperty.atom == A ("_NET_CURRENT_DESKTOP"))
            neu_sammeln ();
          break;
        case ClientMessage:
          if (e.xclient.message_type == auswahl) beenden (-1);
          break;
        }
    }
}
