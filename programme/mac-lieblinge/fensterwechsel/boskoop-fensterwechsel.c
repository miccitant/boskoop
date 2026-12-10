/* boskoop-fensterwechsel: ⌘` wie am Mac, wechselt zwischen den Fenstern DESSELBEN Programms
 * auf dem aktuellen Schreibtisch (⇧⌘` rueckwaerts).  Minimierte Fenster bleiben unten, wie am Mac.
 *   boskoop-fensterwechsel [--zurueck]
 * Bauen: cc -O2 -o boskoop-fensterwechsel boskoop-fensterwechsel.c -lX11 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static Display *d;

static unsigned char *eigenschaft (Window w, const char *name, Atom typ, unsigned long *n)
{
  Atom at; int f; unsigned long rest; unsigned char *p = NULL;
  *n = 0;
  if (XGetWindowProperty (d, w, XInternAtom (d, name, False), 0, 4096, False, typ, &at, &f, n, &rest, &p) != Success)
    return NULL;
  return p;
}

static long zahl (Window w, const char *name, long sonst)
{
  unsigned long n; long v = sonst;
  long *p = (long *) eigenschaft (w, name, XA_CARDINAL, &n);
  if (p && n) v = p[0];
  if (p) XFree (p);
  return v;
}

static int minimiert (Window w)
{
  unsigned long n, i; int ja = 0;
  Atom versteckt = XInternAtom (d, "_NET_WM_STATE_HIDDEN", False);
  Atom *p = (Atom *) eigenschaft (w, "_NET_WM_STATE", XA_ATOM, &n);
  for (i = 0; p && i < n; i++) if (p[i] == versteckt) ja = 1;
  if (p) XFree (p);
  return ja;
}

static int normal (Window w)
{
  unsigned long n, i; int ja = 1;
  Atom *p = (Atom *) eigenschaft (w, "_NET_WM_WINDOW_TYPE", XA_ATOM, &n);
  for (i = 0; p && i < n; i++)
    if (p[i] != XInternAtom (d, "_NET_WM_WINDOW_TYPE_NORMAL", False) && p[i] != XInternAtom (d, "_NET_WM_WINDOW_TYPE_DIALOG", False))
      ja = 0;
  if (p) XFree (p);
  return ja;
}

static void klasse (Window w, char *aus, size_t n)
{
  XClassHint h = { 0 };
  aus[0] = 0;
  if (XGetClassHint (d, w, &h))
    {
      snprintf (aus, n, "%s", h.res_class ? h.res_class : "");
      if (h.res_name) XFree (h.res_name);
      if (h.res_class) XFree (h.res_class);
    }
}

int main (int argc, char **argv)
{
  int zurueck = argc > 1 && !strcmp (argv[1], "--zurueck");
  unsigned long n, i;
  if (!(d = XOpenDisplay (NULL))) return 1;
  Window root = DefaultRootWindow (d);
  Window *akt = (Window *) eigenschaft (root, "_NET_ACTIVE_WINDOW", XA_WINDOW, &n);
  if (!akt || !n || !akt[0]) return 0;
  Window a = akt[0];
  char ka[256], k[256];
  klasse (a, ka, sizeof ka);
  if (!ka[0]) return 0;
  long schreibtisch = zahl (root, "_NET_CURRENT_DESKTOP", 0);
  Window *liste = (Window *) eigenschaft (root, "_NET_CLIENT_LIST", XA_WINDOW, &n);
  if (!liste) return 0;
  /* passende Fenster in fester Reihenfolge (wie sie geoeffnet wurden), damit ⌘` reihum geht */
  Window gleich[256];
  int m = 0, pos = -1;
  for (i = 0; i < n && m < 256; i++)
    {
      long t = zahl (liste[i], "_NET_WM_DESKTOP", schreibtisch);
      if (t != schreibtisch && t != -1 && t != 0xFFFFFFFF) continue;
      klasse (liste[i], k, sizeof k);
      if (strcmp (k, ka) || !normal (liste[i])) continue;
      if (liste[i] != a && minimiert (liste[i])) continue;
      if (liste[i] == a) pos = m;
      gleich[m++] = liste[i];
    }
  if (m < 2 || pos < 0) return 0;
  Window ziel = gleich[(pos + (zurueck ? m - 1 : 1)) % m];
  XEvent e = { 0 };
  e.xclient.type = ClientMessage;
  e.xclient.window = ziel;
  e.xclient.message_type = XInternAtom (d, "_NET_ACTIVE_WINDOW", False);
  e.xclient.format = 32;
  e.xclient.data.l[0] = 2;            /* Quelle: Benutzer-Werkzeug */
  e.xclient.data.l[1] = CurrentTime;
  e.xclient.data.l[2] = a;
  XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
  XFlush (d);
  XCloseDisplay (d);
  return 0;
}
