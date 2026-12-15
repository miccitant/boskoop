/* boskoop-auswahl: ⇧⌘4 wie am Mac.
 *
 * Fadenkreuz: Bereich aufziehen, loslassen speichert ihn.  Leertaste wechselt in den Fenstermodus:
 * das Fenster unter der Maus wird blau hinterlegt, der Zeiger wird zur Kamera, ein Klick fotografiert
 * nur dieses Fenster (auch wenn andere darueber liegen, mit runden Ecken und ohne Hintergrund).
 * Nochmal Leertaste: zurueck zum Bereich.  esc bricht ab.
 * Ist gerade ein Menue offen (es haelt Maus und Tastatur fest), wird der Bildschirm mit dem Menue
 * eingefroren, das Menue geschlossen und im eingefrorenen Bild ausgewaehlt: wie am Mac ist das
 * offene Menue dann mit auf dem Bild.
 *
 *   boskoop-auswahl DATEI.png   (oder DATEI.tiff: schneller, ungepackt)
 * Rueckgabe: 0 gespeichert, 1 abgebrochen, 2 geht hier nicht (keine Fenstereffekte) -> anderes Werkzeug nehmen.
 *
 * Laeuft nur waehrend der Auswahl.  Alles selbst gezeichnet, Kamera-Zeiger eigene Pixelgrafik.
 * Bauen: cc -O2 -o boskoop-auswahl boskoop-auswahl.c $(pkg-config --cflags --libs x11 xcomposite xrender xext xtst gdk-pixbuf-2.0) -lm
 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <X11/cursorfont.h>
#include <X11/extensions/Xcomposite.h>
#include <X11/extensions/Xrender.h>
#include <X11/extensions/shape.h>
#include <X11/extensions/XTest.h>
#include <gdk-pixbuf/gdk-pixbuf.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static Display *d;
static int scr, W, H;
static Window root, win;
static Picture bild;            /* unser Fenster (ARGB) */
static double skala = 1;
static int fenstermodus = 0;
static int zieht = 0, ax, ay, mx, my;
static Window ziel = None;      /* Rahmen des Fensters unter der Maus */
static XRectangle ziel_r;
static Cursor kreuz, kamera;
static Pixmap standbild = None;      /* eingefrorener Bildschirm (wenn ein Menue offen war) */
static Picture standbild_bild = None;

static Atom A (const char *n) { return XInternAtom (d, n, False); }

static void fuellen (int x, int y, int w, int h, double r, double g, double b, double a)
{
  XRenderColor c = { (unsigned short) (r * a * 65535), (unsigned short) (g * a * 65535), (unsigned short) (b * a * 65535), (unsigned short) (a * 65535) };
  if (w > 0 && h > 0) XRenderFillRectangle (d, PictOpOver, bild, &c, x, y, (unsigned) w, (unsigned) h);
}

static void rahmen (int x, int y, int w, int h, int dicke, double r, double g, double b, double a)
{
  fuellen (x, y, w, dicke, r, g, b, a);
  fuellen (x, y + h - dicke, w, dicke, r, g, b, a);
  fuellen (x, y + dicke, dicke, h - 2 * dicke, r, g, b, a);
  fuellen (x + w - dicke, y + dicke, dicke, h - 2 * dicke, r, g, b, a);
}

/* oberstes normales Fenster unter der Maus (Rahmen des Fenstermanagers) */
static Window fenster_unter (int x, int y, XRectangle *r)
{
  unsigned long anz, i; Atom t; int fm; unsigned long rest; unsigned char *p = NULL;
  Window *liste, gefunden = None;
  if (XGetWindowProperty (d, root, A ("_NET_CLIENT_LIST_STACKING"), 0, 4096, False, XA_WINDOW, &t, &fm, &anz, &rest, &p) != Success || !p)
    return None;
  liste = (Window *) p;
  for (i = anz; i-- > 0 && gefunden == None; )
    {
      Window c = liste[i], w = c, wurzel, eltern, *kinder; unsigned int nk;
      XWindowAttributes at;
      Atom *typ = NULL; unsigned long nt = 0; int normal = 1;
      unsigned char *q = NULL;
      if (XGetWindowProperty (d, c, A ("_NET_WM_WINDOW_TYPE"), 0, 16, False, XA_ATOM, &t, &fm, &nt, &rest, &q) == Success && q)
        {
          unsigned long k; typ = (Atom *) q;
          for (k = 0; k < nt; k++)
            if (typ[k] == A ("_NET_WM_WINDOW_TYPE_DESKTOP") || typ[k] == A ("_NET_WM_WINDOW_TYPE_DOCK")) normal = 0;
          XFree (q);
        }
      if (!normal) continue;
      /* zum Rahmen hochgehen */
      for (;;)
        {
          if (!XQueryTree (d, w, &wurzel, &eltern, &kinder, &nk)) break;
          if (kinder) XFree (kinder);
          if (eltern == root || eltern == None) break;
          w = eltern;
        }
      if (!XGetWindowAttributes (d, w, &at) || at.map_state != IsViewable) continue;
      if (x >= at.x && x < at.x + at.width && y >= at.y && y < at.y + at.height)
        {
          gefunden = w;
          *r = (XRectangle) { (short) at.x, (short) at.y, (unsigned short) at.width, (unsigned short) at.height };
        }
    }
  XFree (p);
  return gefunden;
}

static void malen (void)
{
  XRenderColor leer = { 0, 0, 0, 0 };
  if (standbild_bild)
    XRenderComposite (d, PictOpSrc, standbild_bild, None, bild, 0, 0, 0, 0, 0, 0, W, H);
  else
    XRenderFillRectangle (d, PictOpSrc, bild, &leer, 0, 0, W, H);
  if (fenstermodus)
    {
      if (ziel != None)
        fuellen (ziel_r.x, ziel_r.y, ziel_r.width, ziel_r.height, 0.35, 0.6, 1.0, 0.35);
    }
  else if (zieht)
    {
      int x = ax < mx ? ax : mx, y = ay < my ? ay : my, w = abs (mx - ax), h = abs (my - ay);
      fuellen (x, y, w, h, 0.85, 0.85, 0.88, 0.28);
      rahmen (x, y, w, h, (int) fmax (1, lround (skala)), 1, 1, 1, 0.9);
    }
  XFlush (d);
}

/* Kamera-Zeiger: kleine selbst gezeichnete Kamera (Rand dunkel, Inhalt hell) */
static Cursor kamera_machen (void)
{
  static const char *bild_[] = {
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "...........#######..............",
    "..........#.......#.............",
    "....######.........#######......",
    "...#.....................#......",
    "...#........#####........#......",
    "...#......##.....##......#......",
    "...#.....#.........#.....#......",
    "...#.....#.........#.....#......",
    "...#....#...........#....#......",
    "...#....#...........#....#......",
    "...#....#...........#....#......",
    "...#.....#.........#.....#......",
    "...#.....#.........#.....#......",
    "...#......##.....##......#......",
    "...#........#####........#......",
    "...#.....................#......",
    "....#####################.......",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
  };
  unsigned char form[32 * 4], maske[32 * 4];
  int x, y;
  memset (form, 0, sizeof form); memset (maske, 0, sizeof maske);
  for (y = 0; y < 32; y++)
    {
      /* innen fuellen: zwischen erstem und letztem # einer Zeile */
      int l = -1, r = -1;
      for (x = 0; x < 32; x++) if (bild_[y][x] == '#') { if (l < 0) l = x; r = x; }
      for (x = 0; x < 32; x++)
        {
          int rand = bild_[y][x] == '#', innen = l >= 0 && x > l && x < r && y > 7 && y < 23;
          if (rand) form[y * 4 + x / 8] |= 1 << (x % 8);
          if (rand || innen) maske[y * 4 + x / 8] |= 1 << (x % 8);
        }
    }
  Pixmap pf = XCreateBitmapFromData (d, root, (char *) form, 32, 32);
  Pixmap pm = XCreateBitmapFromData (d, root, (char *) maske, 32, 32);
  XColor dunkel = { .red = 0x2000, .green = 0x2000, .blue = 0x2400 }, hell = { .red = 0xffff, .green = 0xffff, .blue = 0xffff };
  Cursor c = XCreatePixmapCursor (d, pf, pm, &dunkel, &hell, 15, 16);
  XFreePixmap (d, pf); XFreePixmap (d, pm);
  return c;
}

static int speichern (XImage *im, int w, int h, int mit_alpha, const unsigned char *form, const char *datei)
{
  guchar *daten = g_malloc ((gsize) w * h * 4);
  int x, y, ok;
  GdkPixbuf *pb;
  for (y = 0; y < h; y++)
    for (x = 0; x < w; x++)
      {
        unsigned long px = XGetPixel (im, x, y);
        unsigned int a = mit_alpha ? (px >> 24) & 0xff : 255;
        if (form && !form[(size_t) y * w + x]) { px = 0; a = 0; }   /* ausserhalb der Fensterform (runde Ecken) */
        unsigned int r = (px >> 16) & 0xff, g = (px >> 8) & 0xff, b = px & 0xff;
        guchar *o = daten + ((size_t) y * w + x) * 4;
        if (mit_alpha && a > 0 && a < 255) { r = r * 255 / a; g = g * 255 / a; b = b * 255 / a; }  /* nicht mehr vormultipliziert */
        o[0] = r > 255 ? 255 : r; o[1] = g > 255 ? 255 : g; o[2] = b > 255 ? 255 : b; o[3] = a;
      }
  pb = gdk_pixbuf_new_from_data (daten, GDK_COLORSPACE_RGB, TRUE, 8, w, h, w * 4, NULL, NULL);
  /* DATEI.tiff: ungepackt und darum sofort fertig (boskoop-miniatur schreibt das PNG im Hintergrund) */
  ok = gdk_pixbuf_save (pb, datei, g_str_has_suffix (datei, ".tiff") ? "tiff" : "png", NULL, NULL);
  g_object_unref (pb);
  g_free (daten);
  return ok;
}

static void weg (void)
{
  XUngrabPointer (d, CurrentTime);
  XUngrabKeyboard (d, CurrentTime);
  XUnmapWindow (d, win);
  XSync (d, False);
  usleep (80000);            /* Fenstermanager malt den Bildschirm ohne uns neu */
}

int main (int argc, char **argv)
{
  XVisualInfo vi;
  XSetWindowAttributes wa;
  char name[32];
  int i;
  if (argc < 2) { fprintf (stderr, "Aufruf: boskoop-auswahl DATEI.png\n"); return 1; }
  if (!(d = XOpenDisplay (NULL))) return 2;
  scr = DefaultScreen (d); root = RootWindow (d, scr);
  W = DisplayWidth (d, scr); H = DisplayHeight (d, scr);
  snprintf (name, sizeof name, "_NET_WM_CM_S%d", scr);
  if (XGetSelectionOwner (d, A (name)) == None) return 2;           /* ohne Fenstereffekte kein durchsichtiges Fenster */
  if (!XMatchVisualInfo (d, scr, 32, TrueColor, &vi)) return 2;
  {
    char *dpi = XGetDefault (d, "Xft", "dpi");
    if (dpi && atof (dpi) > 0) skala = fmax (1, atof (dpi) / 96.0);
  }
  wa.override_redirect = True;
  wa.colormap = XCreateColormap (d, root, vi.visual, AllocNone);
  wa.border_pixel = 0; wa.background_pixel = 0;
  wa.event_mask = ExposureMask | KeyPressMask | ButtonPressMask | ButtonReleaseMask | PointerMotionMask;
  win = XCreateWindow (d, root, 0, 0, W, H, 0, 32, InputOutput, vi.visual,
                       CWOverrideRedirect | CWColormap | CWBorderPixel | CWBackPixel | CWEventMask, &wa);
  XStoreName (d, win, "Bildschirmfoto");
  bild = XRenderCreatePicture (d, win, XRenderFindVisualFormat (d, vi.visual), 0, NULL);
  kreuz = XCreateFontCursor (d, XC_crosshair);
  kamera = kamera_machen ();
  XDefineCursor (d, win, kreuz);
  XMapRaised (d, win);
  XSync (d, False);
  for (i = 0; i < 100; i++)
    {
      if (i == 15 && standbild == None)
        {
          /* jemand haelt Maus/Tastatur fest, meist ein offenes Menue: Bildschirm samt Menue einfrieren,
           * (das Menue wird danach mit esc geschlossen, damit wir auswaehlen koennen) */
          XGCValues gv = { .subwindow_mode = IncludeInferiors };
          GC gc = XCreateGC (d, root, GCSubwindowMode, &gv);
          standbild = XCreatePixmap (d, root, W, H, DefaultDepth (d, scr));
          XCopyArea (d, root, standbild, gc, 0, 0, W, H, 0, 0);
          XFreeGC (d, gc);
          standbild_bild = XRenderCreatePicture (d, standbild, XRenderFindVisualFormat (d, DefaultVisual (d, scr)), 0, NULL);
          malen ();
        }
      if (standbild != None && (i == 15 || i == 35 || i == 55))
        {
          /* das Menue mit esc schliessen (einmal; fuer Untermenues spaeter nochmal, solange es noch festhaelt) */
          int ev_, er_, ma_, mi_;
          if (XTestQueryExtension (d, &ev_, &er_, &ma_, &mi_))
            {
              KeyCode esc = XKeysymToKeycode (d, XK_Escape);
              XTestFakeKeyEvent (d, esc, True, 0);
              XTestFakeKeyEvent (d, esc, False, 0);
              XSync (d, False);
            }
        }
      if (XGrabPointer (d, win, False, ButtonPressMask | ButtonReleaseMask | PointerMotionMask, GrabModeAsync, GrabModeAsync,
                        None, kreuz, CurrentTime) == GrabSuccess &&
          XGrabKeyboard (d, win, False, GrabModeAsync, GrabModeAsync, CurrentTime) == GrabSuccess)
        break;
      usleep (10000);
    }
  if (i == 100) { XUnmapWindow (d, win); XSync (d, False); return 2; }
  {
    Window r, c; int wx, wy; unsigned int kn;
    XQueryPointer (d, root, &r, &c, &mx, &my, &wx, &wy, &kn);
  }
  malen ();

  for (;;)
    {
      XEvent e;
      XNextEvent (d, &e);
      switch (e.type)
        {
        case Expose: malen (); break;
        case MotionNotify:
          while (XCheckTypedEvent (d, MotionNotify, &e)) ;
          mx = e.xmotion.x_root; my = e.xmotion.y_root;
          if (fenstermodus)
            {
              XRectangle r; Window w = fenster_unter (mx, my, &r);
              if (w != ziel || memcmp (&r, &ziel_r, sizeof r)) { ziel = w; ziel_r = r; malen (); }
            }
          else if (zieht) malen ();
          break;
        case ButtonPress:
          if (e.xbutton.button != 1) break;
          if (fenstermodus)
            {
              /* nur dieses Fenster: sein eigener Inhalt vom Fenstermanager, auch wenn etwas darueber liegt */
              XWindowAttributes at;
              Window w = ziel;
              int ok = 0;
              if (w == None) break;
              weg ();
              if (XGetWindowAttributes (d, w, &at))
                {
                  int argb = at.depth == 32;
                  Pixmap p = XCompositeNameWindowPixmap (d, w);
                  XImage *im = XGetImage (d, p, 0, 0, at.width + 2 * at.border_width, at.height + 2 * at.border_width, AllPlanes, ZPixmap);
                  if (im)
                    {
                      /* Form des Rahmens (runde Ecken des Fensterthemas): aussen durchsichtig */
                      int nr = 0, ord, k, xx, yy;
                      unsigned char *form = NULL;
                      XRectangle *rr = XShapeGetRectangles (d, w, ShapeBounding, &nr, &ord);
                      if (rr && nr > 0)
                        {
                          form = calloc ((size_t) im->width * im->height, 1);
                          for (k = 0; k < nr; k++)
                            for (yy = rr[k].y; yy < rr[k].y + rr[k].height; yy++)
                              for (xx = rr[k].x; xx < rr[k].x + rr[k].width; xx++)
                                if (xx >= 0 && yy >= 0 && xx < im->width && yy < im->height) form[(size_t) yy * im->width + xx] = 1;
                        }
                      if (rr) XFree (rr);
                      ok = speichern (im, im->width, im->height, argb, form, argv[1]);
                      free (form);
                      XDestroyImage (im);
                    }
                  XFreePixmap (d, p);
                }
              return ok ? 0 : 1;
            }
          zieht = 1; ax = mx = e.xbutton.x_root; ay = my = e.xbutton.y_root;
          malen ();
          break;
        case ButtonRelease:
          if (e.xbutton.button != 1 || !zieht) break;
          {
            int x = ax < mx ? ax : mx, y = ay < my ? ay : my, w = abs (mx - ax), h = abs (my - ay), ok = 0;
            zieht = 0;
            if (w < 3 || h < 3) { malen (); break; }        /* nur geklickt: weiter auswaehlen */
            weg ();
            XImage *im = XGetImage (d, standbild ? standbild : root, x, y, w, h, AllPlanes, ZPixmap);
            if (im) { ok = speichern (im, w, h, 0, NULL, argv[1]); XDestroyImage (im); }
            return ok ? 0 : 1;
          }
        case KeyPress:
          {
            KeySym k = XLookupKeysym (&e.xkey, 0);
            if (k == XK_Escape) { weg (); return 1; }
            if (k == XK_space && !zieht)
              {
                fenstermodus = !fenstermodus;
                XChangeActivePointerGrab (d, ButtonPressMask | ButtonReleaseMask | PointerMotionMask,
                                          fenstermodus ? kamera : kreuz, CurrentTime);
                ziel = None;
                if (fenstermodus)
                  {
                    Window r, c; int px, py, wx, wy; unsigned int kn;
                    XQueryPointer (d, root, &r, &c, &px, &py, &wx, &wy, &kn);
                    mx = px; my = py;
                    ziel = fenster_unter (mx, my, &ziel_r);
                  }
                malen ();
              }
          }
          break;
        }
    }
}
