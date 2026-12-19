/* boskoop-dock-folgt: das Dock kommt zu dir, wie am Mac mit mehreren Bildschirmen.
 *
 * Es gibt nur ein Dock.  Schiebst du den Mauszeiger auf einem anderen Bildschirm unten an den Rand und
 * laesst ihn kurz dort, wandert das Dock auf diesen Bildschirm.  Liegt unter dem Rand noch ein Bildschirm
 * (z.B. ein Fernseher unter dem MacBook), rutscht der Zeiger dort einfach weiter; dann genuegt es, den Zeiger
 * etwas laenger ganz unten stehen zu lassen.  Wird ein Bildschirm abgesteckt, ist das Dock sofort wieder am
 * Hauptbildschirm.  Mit nur einem Bildschirm tut das Programm nichts.
 *
 * Plank kann das Dock auf einen Bildschirm setzen (Einstellung "monitor", leer = Hauptbildschirm) und
 * uebernimmt eine Aenderung sofort; dieses Programm aendert nur diese Einstellung.
 * Wartet nur auf Mausbewegungen (XInput2), braucht im Ruhezustand keine Rechenzeit.
 * Ausschalten: Datei ~/.config/boskoop/dock-folgt-aus anlegen (wird bei jedem Ausloesen geprueft).
 *
 * Bauen: cc -O2 -o boskoop-dock-folgt boskoop-dock-folgt.c $(pkg-config --cflags --libs gio-2.0) -lX11 -lXi -lXrandr
 */
#include <X11/Xlib.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xrandr.h>
#include <gio/gio.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define RAND 3                 /* so viele Pixel ueber dem unteren Rand zaehlen als "unten" */
#define WARTEN_MS 250          /* echter Rand: so lange dagegen druecken */
#define WARTEN_UEBERGANG_MS 600 /* Rand mit Bildschirm darunter: so lange ganz unten stehen bleiben */

static const char *SCHEMA = "net.launchpad.plank.dock.settings";
static const char *PFAD = "/net/launchpad/plank/docks/dock1/";

static XRRMonitorInfo *mon = NULL;
static int anz_mon = 0;
static char **namen = NULL;
static GSettings *plank = NULL;

static long jetzt_ms (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

static int ausgeschaltet (void)
{
  char p[4096];
  const char *h = getenv ("HOME");
  if (!h) return 0;
  snprintf (p, sizeof p, "%s/.config/boskoop/dock-folgt-aus", h);
  return access (p, F_OK) == 0;
}

static void monitore_holen (Display *d, Window root)
{
  int i;
  if (namen)
    {
      for (i = 0; i < anz_mon; i++) XFree (namen[i]);
      free (namen);
      namen = NULL;
    }
  if (mon) XRRFreeMonitors (mon);
  anz_mon = 0;
  mon = XRRGetMonitors (d, root, True, &anz_mon);
  if (!mon) { anz_mon = 0; return; }
  namen = calloc (anz_mon, sizeof (char *));
  for (i = 0; i < anz_mon; i++)
    namen[i] = XGetAtomName (d, mon[i].name);
}

/* Bildschirm, auf dem das Dock gerade steht (-1 = Hauptbildschirm / unbekannt) */
static int dock_monitor (void)
{
  gchar *m = g_settings_get_string (plank, "monitor");
  int i, erg = -1;
  for (i = 0; i < anz_mon; i++)
    if (m[0] ? strcmp (m, namen[i]) == 0 : mon[i].primary) { erg = i; break; }
  if (erg < 0)
    for (i = 0; i < anz_mon; i++)
      if (mon[i].primary) { erg = i; break; }
  g_free (m);
  return erg;
}

static void dock_setzen (int i)
{
  /* Hauptbildschirm = leer: so landet das Dock nach dem Abstecken von selbst richtig */
  const char *wert = (i < 0 || mon[i].primary) ? "" : namen[i];
  gchar *alt = g_settings_get_string (plank, "monitor");
  if (strcmp (alt, wert) != 0)
    {
      g_settings_set_string (plank, "monitor", wert);
      g_settings_sync ();
    }
  g_free (alt);
}

/* Nach dem Umstecken: steht das Dock auf einem Bildschirm, den es nicht mehr gibt, zurueck zum Hauptbildschirm */
static void aufraeumen (void)
{
  gchar *m = g_settings_get_string (plank, "monitor");
  int i, da = 0;
  if (m[0])
    {
      for (i = 0; i < anz_mon; i++)
        if (strcmp (m, namen[i]) == 0) da = 1;
      if (!da)
        {
          g_settings_set_string (plank, "monitor", "");
          g_settings_sync ();
        }
    }
  g_free (m);
}

/* Steht der Zeiger unten an einem Bildschirm?  Rueckgabe: Bildschirm oder -1; *uebergang = darunter liegt noch einer */
static int unten_bei (int x, int y, int *uebergang)
{
  int i, k;
  for (i = 0; i < anz_mon; i++)
    {
      XRRMonitorInfo *m = &mon[i];
      int u = m->y + m->height - 1;
      if (x < m->x || x >= m->x + m->width || y < m->y || y > u)
        continue;
      if (y < u - RAND + 1)
        return -1;
      *uebergang = 0;
      for (k = 0; k < anz_mon; k++)
        if (k != i && x >= mon[k].x && x < mon[k].x + mon[k].width && mon[k].y == u + 1)
          *uebergang = 1;
      return i;
    }
  return -1;
}

int main (void)
{
  Display *d;
  int opcode, ev, err, rr_ev = -1, rr_err, kandidat = -1, uebergang = 0;
  long seit = 0;
  Window root;
  XIEventMask maske;
  unsigned char bits[XIMaskLen (XI_LASTEVENT)] = { 0 };
  struct pollfd pf;
  GSettingsSchemaSource *quelle = g_settings_schema_source_get_default ();
  GSettingsSchema *schema = quelle ? g_settings_schema_source_lookup (quelle, SCHEMA, TRUE) : NULL;

  if (!schema) { fprintf (stderr, "boskoop-dock-folgt: Plank nicht installiert\n"); return 0; }
  g_settings_schema_unref (schema);
  plank = g_settings_new_with_path (SCHEMA, PFAD);

  d = XOpenDisplay (NULL);
  if (!d) { fprintf (stderr, "boskoop-dock-folgt: kein Bildschirm\n"); return 1; }
  if (!XQueryExtension (d, "XInputExtension", &opcode, &ev, &err)) return 1;
  {
    int major = 2, minor = 2;
    if (XIQueryVersion (d, &major, &minor) != Success) return 1;
  }
  root = DefaultRootWindow (d);
  XISetMask (bits, XI_RawMotion);
  maske.deviceid = XIAllMasterDevices;
  maske.mask_len = sizeof bits;
  maske.mask = bits;
  XISelectEvents (d, root, &maske, 1);
  if (XRRQueryExtension (d, &rr_ev, &rr_err))
    XRRSelectInput (d, root, RRScreenChangeNotifyMask);
  monitore_holen (d, root);
  aufraeumen ();
  XFlush (d);
  pf.fd = ConnectionNumber (d);
  pf.events = POLLIN;

  for (;;)
    {
      int warte = -1;
      if (kandidat >= 0)
        {
          warte = (int) ((uebergang ? WARTEN_UEBERGANG_MS : WARTEN_MS) - (jetzt_ms () - seit));
          if (warte < 0) warte = 0;
        }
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
              aufraeumen ();
              kandidat = -1;
              continue;
            }
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == opcode && XGetEventData (d, &e.xcookie))
            XFreeEventData (d, &e.xcookie);
        }
      if (anz_mon < 2)
        {
          kandidat = -1;
          continue;
        }
      {
        Window r, c;
        int x, y, wx, wy, ueb = 0, neu;
        unsigned int knoepfe;
        if (!XQueryPointer (d, root, &r, &c, &x, &y, &wx, &wy, &knoepfe))
          continue;
        /* beim Ziehen (Maustaste gedrueckt) nicht: man will etwas ablegen, nicht das Dock holen */
        if (knoepfe & (Button1Mask | Button2Mask | Button3Mask))
          {
            kandidat = -1;
            continue;
          }
        neu = unten_bei (x, y, &ueb);
        if (neu < 0 || neu == dock_monitor ())
          {
            kandidat = -1;
            continue;
          }
        if (neu != kandidat)
          {
            kandidat = neu;
            uebergang = ueb;
            seit = jetzt_ms ();
            continue;
          }
        if (jetzt_ms () - seit >= (uebergang ? WARTEN_UEBERGANG_MS : WARTEN_MS))
          {
            if (!ausgeschaltet ())
              dock_setzen (kandidat);
            kandidat = -1;
          }
      }
    }
}
