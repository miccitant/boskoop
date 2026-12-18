/* boskoop-ecken: aktive Ecken wie am Mac.  Bleibt der Mauszeiger kurz in einer Bildschirmecke,
 * startet die eingestellte Aktion (Mission Control, Schreibtisch, Programme, Bildschirmschoner ...).
 * Einstellung: ~/.config/boskoop/ecken.conf, sonst /etc/xdg/boskoop/ecken.conf  (Zeilen oben-links=, oben-rechts=, unten-links=, unten-rechts=;
 * Werte siehe boskoop-mission-control), aendern mit dem Programm "Aktive Ecken".
 * Ausserdem: Menueleiste im Vollbild oben am Rand hervorholen wie am Mac (siehe unten).
 * Wartet nur auf Mausbewegungen (XInput2), braucht im Ruhezustand keine Rechenzeit.
 * Bauen: cc -O2 -o boskoop-ecken boskoop-ecken.c -lX11 -lXi -lXrandr */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xrandr.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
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
 * der Zeiger sie wieder verlaesst und kein Menue mehr offen ist.  Dafuer bekommt das Leisten-Fenster kurz den
 * Zustand "immer oben" (_NET_WM_STATE_ABOVE): xfwm4 stellt Leisten damit ueber Vollbild-Fenster.
 * Abschalten pro Konto: ~/.config/boskoop/keine-vollbild-leiste.  Bei "Bewegung reduzieren"
 * (~/.config/boskoop/kein-genie) ohne Einblenden. */

#define LEISTE_WARTEN_MS 90    /* so lange muss der Zeiger oben anstossen (Mac: kurz, nicht beim Vorbeiflitzen) */
#define LEISTE_WEG_MS 300      /* so lange darf der Zeiger unter der Leiste sein, bevor sie wieder geht */
#define LEISTE_RAND 8          /* Pixel Spielraum unter der Leiste */
#define LEISTE_BLENDE_MS 140   /* Ein- und Ausblenden */
#define LEISTE_MAX 8

static Atom a_aktiv, a_zustand, a_vollbild, a_oben, a_liste, a_typ, a_dock, a_deckkraft,
            a_menue[4];
static Window leiste[LEISTE_MAX];
static int anz_leiste = 0;
static int leiste_da = 0;          /* 1 = Leiste steht ueber dem Vollbild */
static long leiste_rand_seit = 0;  /* seit wann stoesst der Zeiger oben an (0 = nicht) */
static long leiste_weg_seit = 0;   /* seit wann ist der Zeiger unter der Leiste (0 = nicht) */
static long blende_start = 0;      /* laufendes Ein- (blende_rein=1) oder Ausblenden */
static int blende_rein = 0;
static int leiste_unten = 0;       /* Unterkante der hochgeholten Leiste (Bildschirm-Pixel) */
static Window offene_menues[16];
static int anz_menues = 0;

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
  a_aktiv = XInternAtom (d, "_NET_ACTIVE_WINDOW", False);
  a_zustand = XInternAtom (d, "_NET_WM_STATE", False);
  a_vollbild = XInternAtom (d, "_NET_WM_STATE_FULLSCREEN", False);
  a_oben = XInternAtom (d, "_NET_WM_STATE_ABOVE", False);
  a_liste = XInternAtom (d, "_NET_CLIENT_LIST", False);
  a_typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE", False);
  a_dock = XInternAtom (d, "_NET_WM_WINDOW_TYPE_DOCK", False);
  a_deckkraft = XInternAtom (d, "_NET_WM_WINDOW_OPACITY", False);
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

/* Fenster vorne im Vollbild und auf diesem Bildschirm (m)? */
static int vollbild_vorne (Display *d, Window root, XRRMonitorInfo *m)
{
  unsigned long *a; Window w, kind; int x, y; XWindowAttributes at;
  if (!eigenschaft (d, root, a_aktiv, XA_WINDOW, &a)) return 0;
  w = a[0]; XFree (a);
  if (!w || !hat_atom (d, w, a_zustand, a_vollbild)) return 0;
  if (!XGetWindowAttributes (d, w, &at) || !XTranslateCoordinates (d, w, root, 0, 0, &x, &y, &kind)) return 0;
  return x <= m->x && y <= m->y && x + at.width >= m->x + m->width;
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

static void deckkraft (Display *d, double wert)
{
  int i;
  for (i = 0; i < anz_leiste; i++)
    if (wert >= 1.0)
      XDeleteProperty (d, leiste[i], a_deckkraft);
    else
      {
        unsigned long v = (unsigned long) (wert * 0xffffffffUL);
        XChangeProperty (d, leiste[i], a_deckkraft, XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &v, 1);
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

static void leiste_zeigen (Display *d, Window root, XRRMonitorInfo *m)
{
  leisten_finden (d, root, m);
  if (!anz_leiste) return;
  leiste_da = 1; leiste_weg_seit = 0; anz_menues = 0;
  XSelectInput (d, root, SubstructureNotifyMask);   /* Menues der Leiste mitbekommen */
  if (datei_da ("kein-genie"))
    blende_start = 0;
  else
    {
      deckkraft (d, 0.0);
      blende_start = jetzt_ms (); blende_rein = 1;
    }
  ganz_oben (d, root, 1);
  XFlush (d);
}

static void leiste_fertig_weg (Display *d, Window root)
{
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
static void leiste_ereignis (Display *d, XEvent *e)
{
  int i, k;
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

/* bei jeder Mausbewegung und jedem Zeitschritt: gibt Wartezeit bis zum naechsten Blick zurueck (-1 = keine) */
static int leiste_pruefen (Display *d, Window root, int x, int y, unsigned int knoepfe)
{
  long t = jetzt_ms ();
  int i;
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
      if (!datei_da ("keine-vollbild-leiste") && vollbild_vorne (d, root, m))
        leiste_zeigen (d, root, m);
      return leiste_da ? 100 : -1;
    }

  /* Leiste ist da: bleibt, solange der Zeiger auf ihr ist, ein Menue offen ist oder eine Taste gedrueckt */
  if (blende_start && !blende_rein)
    {
      if (y < leiste_unten) { blende_rein = 1; blende_start = t - (LEISTE_BLENDE_MS - (t - blende_start)); }
      return 16;
    }
  if (y < leiste_unten + LEISTE_RAND || anz_menues > 0 || (knoepfe & (Button1Mask | Button2Mask | Button3Mask)))
    { leiste_weg_seit = 0; return 100; }
  if (!leiste_weg_seit) leiste_weg_seit = t;
  if (t - leiste_weg_seit >= LEISTE_WEG_MS)
    {
      /* nicht mehr im Vollbild (z.B. anderes Fenster vorne)?  dann gleich weg, sonst weich */
      leiste_verstecken (d, root, !vollbild_vorne (d, root, m));
      return blende_start ? 16 : -1;
    }
  return (int) (LEISTE_WEG_MS - (t - leiste_weg_seit));
}

int main (void)
{
  Display *d = XOpenDisplay (NULL);
  int opcode, ev, err, ecke = -1, bereit = 1, rr_ev = -1, rr_err, zieht_zuletzt = 0;
  long seit = 0;
  int leiste_warte = -1;
  Window root;
  XIEventMask maske;
  unsigned char bits[XIMaskLen (XI_LASTEVENT)] = { 0 };
  struct pollfd pf;

  if (!d) { fprintf (stderr, "boskoop-ecken: kein Bildschirm\n"); return 1; }
  if (!XQueryExtension (d, "XInputExtension", &opcode, &ev, &err)) return 1;
  {
    int major = 2, minor = 2;   /* XInput 2 ankuendigen, sonst kommen keine Roh-Ereignisse */
    if (XIQueryVersion (d, &major, &minor) != Success) return 1;
  }
  signal (SIGCHLD, SIG_IGN);
  root = DefaultRootWindow (d);
  XISetMask (bits, XI_RawMotion);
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
        int b = blende_schritt (d, root);
        if (b >= 0 && (warte < 0 || b < warte)) warte = b;
      }
      if (leiste_warte >= 0 && (warte < 0 || leiste_warte < warte)) warte = leiste_warte;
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
              continue;
            }
          if (e.type == MapNotify || e.type == UnmapNotify || e.type == DestroyNotify)
            {
              leiste_ereignis (d, &e);
              continue;
            }
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == opcode && XGetEventData (d, &e.xcookie))
            XFreeEventData (d, &e.xcookie);
        }
      {
        Window r, c; int x, y, wx, wy, weit; unsigned int knoepfe;
        if (!XQueryPointer (d, root, &r, &c, &x, &y, &wx, &wy, &knoepfe))
          continue;
        leiste_warte = leiste_pruefen (d, root, x, y, knoepfe);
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
            if (aktion (ecke, was, sizeof was) && (!zieht || strcmp (was, "schreibtisch") == 0))
              starten (was);
            bereit = 0;
          }
      }
    }
}
