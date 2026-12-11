/* boskoop-ecken: aktive Ecken wie am Mac.  Bleibt der Mauszeiger kurz in einer Bildschirmecke,
 * startet die eingestellte Aktion (Mission Control, Schreibtisch, Programme, Bildschirmschoner ...).
 * Einstellung: ~/.config/boskoop/ecken.conf, sonst /etc/xdg/boskoop/ecken.conf  (Zeilen oben-links=, oben-rechts=, unten-links=, unten-rechts=;
 * Werte siehe boskoop-mission-control), aendern mit dem Programm "Aktive Ecken".
 * Wartet nur auf Mausbewegungen (XInput2), braucht im Ruhezustand keine Rechenzeit.
 * Bauen: cc -O2 -o boskoop-ecken boskoop-ecken.c -lX11 -lXi -lXrandr */
#include <X11/Xlib.h>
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

int main (void)
{
  Display *d = XOpenDisplay (NULL);
  int opcode, ev, err, ecke = -1, bereit = 1, rr_ev = -1, rr_err, zieht_zuletzt = 0;
  long seit = 0;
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
  XFlush (d);
  pf.fd = ConnectionNumber (d);
  pf.events = POLLIN;

  for (;;)
    {
      int warte = -1;
      if (ecke >= 0 && bereit)
        warte = (int) ((zieht_zuletzt ? WARTEN_ZIEHEN_MS : WARTEN_MS) - (jetzt_ms () - seit));
      if (warte < 0 && ecke >= 0 && bereit) warte = 0;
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
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == opcode && XGetEventData (d, &e.xcookie))
            XFreeEventData (d, &e.xcookie);
        }
      {
        Window r, c; int x, y, wx, wy, weit; unsigned int knoepfe;
        if (!XQueryPointer (d, root, &r, &c, &x, &y, &wx, &wy, &knoepfe))
          continue;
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
