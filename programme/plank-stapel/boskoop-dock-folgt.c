/* boskoop-dock-folgt: das Dock kommt zu dir, wie am Mac mit mehreren Bildschirmen.
 *
 * Es gibt nur ein Dock.  Schiebst du den Mauszeiger auf einem anderen Bildschirm unten an den Rand und
 * laesst ihn kurz dort, wandert das Dock auf diesen Bildschirm.  Das geht auch, wenn unter dem Rand noch ein
 * Bildschirm liegt (siehe Bremse).  Wird ein Bildschirm abgesteckt, ist das Dock sofort wieder am
 * Hauptbildschirm.  Mit nur einem Bildschirm tut das Programm nichts.
 *
 * Plank kann das Dock auf einen Bildschirm setzen (Einstellung "monitor", leer = Hauptbildschirm) und
 * uebernimmt eine Aenderung sofort; dieses Programm aendert nur diese Einstellung.
 * Wartet nur auf Mausbewegungen (XInput2), braucht im Ruhezustand keine Rechenzeit.
 * Ausschalten: Datei ~/.config/boskoop/dock-folgt-aus anlegen (wird bei jedem Ausloesen geprueft).
 *
 * Bremse: Liegt unter einem Bildschirm noch einer, wuerde der Zeiger am unteren Rand einfach weiterrutschen, und
 * das Dock waere dort nicht zu holen.  An jedem solchen Uebergang liegt deshalb eine unsichtbare Kante
 * (XFixes-Barriere).  Spueren soll man sie nur, wenn man dort wirklich anhalten will, wie am Mac:
 *  - wer zuegig nach unten faehrt (ab SCHNELL), geht ohne Halt durch
 *  - wer gerade erst von unten gekommen ist (ZURUECK_MS), geht ohne Halt wieder zurueck
 *  - wer langsam an den Rand kommt, bleibt dort stehen (und holt so das Dock); ein kleiner Schubs (NACHSCHIEBEN)
 *    geht weiter.
 * Wird ein Fenster gezogen, bremst sie nicht: es soll auf den unteren Bildschirm wandern koennen.
 *
 * Dateien und Ordner ziehen (wie am Mac): dann haelt die Bremse fester (DRUCK Pixel in DRUCK_MS), und bleibt der Zeiger unten am
 * Rand, kommt das Dock auf diesen Bildschirm; so kann man auch auf dem oberen Bildschirm etwas ins Dock oder auf den
 * Papierkorb ziehen.  Nachschieben geht weiter auf den unteren Bildschirm.  Ein Datei-Ziehen erkennt das Programm
 * daran, dass seit dem Druecken der Maustaste jemand die Ablage "XdndSelection" uebernommen hat (das tut jedes
 * Programm, das Dateien zieht, ein Fenster-Ziehen nie).
 *
 * Abstecken: Xfce laesst einen abgesteckten Ausgang manchmal eingeschaltet (Geister-Bildschirm, mit Skalierung
 * sogar riesig).  Dann bleibt der X-Bildschirm groesser als das MacBook: schwarze Raender, Vogelperspektive und
 * Wischen sehen falsch aus.  Kurz nach jedem Um-/Abstecken schaltet dieses Programm solche Ausgaenge ab
 * (xrandr --output NAME --off, das verkleinert auch den Bildschirm wieder).
 *
 * Danach raeumt "boskoop-bildschirme stand" auf (nur wenn sich etwas geaendert hat): neuer Bildschirm rechts daneben in
 * passender Groesse, Menueleiste auf jedem Bildschirm, Deckel zu mit Netzteil und Bildschirm = weiterlaufen.
 *
 * Bauen: cc -O2 -o boskoop-dock-folgt boskoop-dock-folgt.c $(pkg-config --cflags --libs gio-2.0) -lX11 -lXi -lXrandr -lXfixes
 */
#include <X11/Xlib.h>
#include <X11/extensions/XInput2.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/Xfixes.h>
#include <gio/gio.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <signal.h>
#include <glob.h>

#define RAND 3                 /* so viele Pixel ueber dem unteren Rand zaehlen als "unten" */
#define WARTEN_MS 250          /* echter Rand: so lange dagegen druecken */
#define WARTEN_UEBERGANG_MS 600 /* ... ohne Bremse mit Bildschirm darunter: so lange ganz unten stehen bleiben */
#define SCHNELL 0.8            /* Pixel je ms: so schnell faehrt man durch, nicht an den Rand */
#define TEMPO_MS 60            /* ... gemessen ueber die letzte Strecke vor dem Rand */
#define ZURUECK_MS 1500        /* so kurz nach dem Hochfahren geht es ungebremst wieder hinunter */
#define NACHSCHIEBEN 100       /* langsam am Rand: so weit weiterschieben, dann darf der Zeiger durch */
#define PAUSE_MS 300           /* ... nach so langer Ruhe zaehlt das Schieben von vorn */
#define DRUCK 220              /* beim Ziehen von Dateien: so weit gegen die Bremse schieben */
#define DRUCK_OHNE_DOCK 400    /* ... auf einem Bildschirm, auf dem das Dock gerade nicht steht */
#define DRUCK_MS 700           /* ... innerhalb dieser Zeit */
#define BREMSEN_MAX 8

static const char *SCHEMA = "net.launchpad.plank.dock.settings";
static const char *PFAD = "/net/launchpad/plank/docks/dock1/";

static XRRMonitorInfo *mon = NULL;
static int anz_mon = 0;
static char **namen = NULL;
static GSettings *plank = NULL;

/* Bremsen an den Uebergaengen nach unten */
static PointerBarrier bremsen[BREMSEN_MAX];
static int bremse_von[BREMSEN_MAX];     /* Bildschirm ueber der Bremse */
static int anz_bremsen = 0, bremse_mon = -2, bremse_ok = 0;
static double druck = 0;
static long druck_seit = 0, druck_zuletzt = 0;

/* Weg des Zeigers kurz vor dem Rand (fuer das Tempo) */
#define WEG_MAX 32
static struct { long t; int y; } weg[WEG_MAX];
static int weg_n = 0, zeiger_mon = -1, hoch_auf = -1;
static long hoch_seit = 0;
static long taste_ab = 0;     /* wann die Maustaste zuletzt gedrueckt wurde */
static long dnd_ab = 0;       /* wann zuletzt ein Ziehen von Dateien (XdndSelection) begann */

static long jetzt_ms (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000L + t.tv_nsec / 1000000L;
}

#define GEISTER_MS 1500       /* nach dem Umstecken so lange warten, bis Xfce fertig ist */

/* abgesteckte, aber noch eingeschaltete Ausgaenge abschalten */
static void geister_weg (Display *d, Window root)
{
  XRRScreenResources *res = XRRGetScreenResourcesCurrent (d, root);
  int i;
  if (!res) return;
  for (i = 0; i < res->noutput; i++)
    {
      XRROutputInfo *o = XRRGetOutputInfo (d, res, res->outputs[i]);
      if (!o) continue;
      if (o->connection == RR_Disconnected && o->crtc != None)
        {
          pid_t p = fork ();
          if (p == 0)
            {
              execlp ("xrandr", "xrandr", "--output", o->name, "--off", (char *) NULL);
              _exit (127);
            }
          fprintf (stderr, "boskoop-dock-folgt: %s ist abgesteckt, schalte ab\n", o->name);
        }
      XRRFreeOutputInfo (o);
    }
  XRRFreeScreenResources (res);
}

/* ---- Anordnung, Menueleisten und Deckel: das macht boskoop-bildschirme, hier wird es nur gerufen ---- */
#define DECKEL_MS 5000        /* zugeklappt am Bildschirm: so oft nachsehen, ob das Netzteil noch steckt */
static unsigned long stand_da = 0;     /* angesteckte Ausgaenge (Bit je Ausgang) beim letzten Mal */
static unsigned long stand_an = 0;     /* davon eingeschaltet */
static int stand_innen = 0, stand_erst = 1, deckel_wach = 0;

static void bildschirme_stand (const char *grund)
{
  pid_t p = fork ();
  if (p == 0)
    {
      signal (SIGCHLD, SIG_DFL);       /* geerbtes SIG_IGN: Python bekaeme von seinen Befehlen keinen Rueckgabewert */
      setsid ();
      execlp ("boskoop-bildschirme", "boskoop-bildschirme", "stand", grund, (char *) NULL);
      _exit (127);
    }
}

static int datei_hat (const char *muster, const char *text)
{
  glob_t g;
  size_t i;
  int ja = 0;
  if (glob (muster, 0, NULL, &g) == 0)
    for (i = 0; i < g.gl_pathc && !ja; i++)
      {
        char z[128] = "";
        FILE *f = fopen (g.gl_pathv[i], "r");
        if (!f) continue;
        if (fgets (z, sizeof z, f) && strstr (z, text)) ja = 1;
        fclose (f);
      }
  globfree (&g);
  return ja;
}

static int deckel_zu (void) { return datei_hat ("/proc/acpi/button/lid/*/state", "closed"); }
static int am_akku (void) { return datei_hat ("/sys/class/power_supply/A[DC]*/online", "0"); }

/* Was hat sich seit dem letzten Mal geaendert?  (Umstellungen von boskoop-bildschirme selbst aendern hier nichts.) */
static void umgesteckt (Display *d, Window root)
{
  XRRScreenResources *res = XRRGetScreenResourcesCurrent (d, root);
  unsigned long da = 0, an = 0;
  int i, innen = 0, aussen = 0;
  const char *grund = NULL;
  char p[4096];
  const char *h = getenv ("HOME");
  if (!res) return;
  for (i = 0; i < res->noutput && i < (int) (8 * sizeof da); i++)
    {
      XRROutputInfo *o = XRRGetOutputInfo (d, res, res->outputs[i]);
      if (!o) continue;
      if (o->connection == RR_Connected)
        {
          da |= 1UL << i;
          if (o->crtc != None) an |= 1UL << i;
          if (!strncmp (o->name, "eDP", 3) || !strncmp (o->name, "LVDS", 4)) innen = o->crtc != None;
          else aussen = 1;
        }
      XRRFreeOutputInfo (o);
    }
  XRRFreeScreenResources (res);
  snprintf (p, sizeof p, "%s/.config/boskoop/deckel-vorher", h ? h : "");
  if (stand_erst)      { if (aussen || access (p, F_OK) == 0) grund = "anmelden"; }
  else if (da & ~stand_da) grund = "angesteckt";
  else if (stand_da & ~da) grund = "abgesteckt";
  else if (innen && !stand_innen) grund = "aufgeklappt";
  /* Xfce hat einen angesteckten Bildschirm erst jetzt eingeschaltet: Menueleiste und Hintergrund nachziehen */
  else if (an != stand_an) grund = "umgestellt";
  stand_erst = 0; stand_da = da; stand_an = an; stand_innen = innen;
  deckel_wach = aussen && deckel_zu ();
  if (grund) bildschirme_stand (grund);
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
    if (m[0] ? namen[i] && strcmp (m, namen[i]) == 0 : mon[i].primary) { erg = i; break; }
  if (erg < 0)
    for (i = 0; i < anz_mon; i++)
      if (mon[i].primary) { erg = i; break; }
  g_free (m);
  return erg;
}

static void dock_setzen (int i)
{
  /* Hauptbildschirm = leer: so landet das Dock nach dem Abstecken von selbst richtig */
  const char *wert = (i < 0 || mon[i].primary || !namen[i]) ? "" : namen[i];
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
        if (namen[i] && strcmp (m, namen[i]) == 0) da = 1;
      if (!da)
        {
          g_settings_set_string (plank, "monitor", "");
          g_settings_sync ();
        }
    }
  g_free (m);
}

static void bremsen_weg (Display *d)
{
  int i;
  for (i = 0; i < anz_bremsen; i++)
    XFixesDestroyPointerBarrier (d, bremsen[i]);
  anz_bremsen = 0;
}

/* Ueberall dort eine Bremse, wo unter einem Bildschirm ein anderer anschliesst (dm = Bildschirm mit dem Dock) */
static void bremsen_setzen (Display *d, Window root, int dm)
{
  int i, k;
  bremsen_weg (d);
  bremse_mon = dm;
  druck = 0;
  if (!bremse_ok || dm < 0 || anz_mon < 2 || ausgeschaltet ())
    return;
  for (i = 0; i < anz_mon; i++)
    for (k = 0; k < anz_mon && anz_bremsen < BREMSEN_MAX; k++)
      {
        XRRMonitorInfo *m = &mon[i], *n = &mon[k];
        int u = m->y + m->height, l, r;
        if (k == i || n->y != u)
          continue;
        l = m->x > n->x ? m->x : n->x;
        r = (m->x + m->width < n->x + n->width ? m->x + m->width : n->x + n->width) - 1;
        if (l >= r)
          continue;
        /* nur nach oben durchlaessig: nach unten haelt sie den Zeiger */
        bremse_von[anz_bremsen] = i;
        bremsen[anz_bremsen++] = XFixesCreatePointerBarrier (d, root, l, u, r, u, BarrierNegativeY, 0, NULL);
      }
}

/* Ist gerade eine Maustaste gedrueckt? */
static int taste_gedrueckt (Display *d)
{
  Window r, c;
  int x, y, wx, wy;
  unsigned int knoepfe = 0;
  return XQueryPointer (d, DefaultRootWindow (d), &r, &c, &x, &y, &wx, &wy, &knoepfe)
         && (knoepfe & (Button1Mask | Button2Mask | Button3Mask));
}

/* Werden gerade Dateien oder Ordner gezogen (nicht ein Fenster)? */
static int datei_zug (void)
{
  return taste_ab > 0 && dnd_ab >= taste_ab;
}

/* Zeiger ist jetzt bei x, y: merken, woher er kommt */
static void weg_merken (int x, int y)
{
  int i;
  long t = jetzt_ms ();
  weg[weg_n % WEG_MAX].t = t;
  weg[weg_n % WEG_MAX].y = y;
  weg_n++;
  for (i = 0; i < anz_mon; i++)
    if (x >= mon[i].x && x < mon[i].x + mon[i].width && y >= mon[i].y && y < mon[i].y + mon[i].height)
      {
        if (i != zeiger_mon)
          {
            hoch_auf = -1;
            if (zeiger_mon >= 0 && zeiger_mon < anz_mon && mon[zeiger_mon].y == mon[i].y + mon[i].height)
              { hoch_auf = i; hoch_seit = t; }
          }
        zeiger_mon = i;
        break;
      }
}

/* Wie schnell (Pixel je ms nach unten) kam der Zeiger an die Kante bei "rand"?  ueber = was darueber hinaus ging */
static double tempo (int rand, double ueber)
{
  long t = jetzt_ms (), alt = t;
  int i, y = rand;
  for (i = weg_n - 1; i >= 0 && i > weg_n - WEG_MAX; i--)
    {
      if (t - weg[i % WEG_MAX].t > TEMPO_MS)
        break;
      alt = weg[i % WEG_MAX].t;
      y = weg[i % WEG_MAX].y;
    }
  return (rand - y + ueber) / (double) (t - alt < 8 ? 8 : t - alt);
}

/* Zeiger stoesst an die Bremse: durchlassen, ausser er will wirklich dort stehen bleiben */
static void bremse_druck (Display *d, XIBarrierEvent *b)
{
  long t = jetzt_ms ();
  int i, von = -1, durch, erster;
  for (i = 0; i < anz_bremsen; i++)
    if (bremsen[i] == b->barrier) von = bremse_von[i];
  if (von < 0 || von >= anz_mon)
    return;
  if (b->evtype != XI_BarrierHit)
    {
      druck = 0;
      return;
    }
  if (datei_zug () && taste_gedrueckt (d))
    {
      if (t - druck_seit > DRUCK_MS) druck = 0;
      if (druck == 0) druck_seit = t;
      if (b->dy > 0) druck += b->dy;
      durch = druck >= (von == bremse_mon ? DRUCK : DRUCK_OHNE_DOCK);
    }
  else
    {
      erster = druck == 0 || t - druck_zuletzt > PAUSE_MS;
      if (erster) druck = 0;
      if (b->dy > 0) druck += b->dy;
      durch = druck >= NACHSCHIEBEN
              || (erster && tempo (mon[von].y + mon[von].height - 1, b->dy) >= SCHNELL)
              || (hoch_auf == von && t - hoch_seit < ZURUECK_MS)
              || taste_gedrueckt (d);
    }
  druck_zuletzt = t;
  if (durch)
    {
      XIBarrierReleasePointer (d, b->deviceid, b->barrier, b->eventid);
      XFlush (d);
      druck = 0;
    }
}

/* Steht der Zeiger unten an einem Bildschirm?  Rueckgabe: Bildschirm oder -1; *uebergang = darunter liegt noch einer, ungebremst */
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
          *uebergang = anz_bremsen == 0;     /* mit Bremse steht der Zeiger sicher, dann reicht die kurze Zeit */
      return i;
    }
  return -1;
}

/* X-Fehler nicht toedlich: Fenster (Leiste, Dock, Programme) koennen jederzeit verschwinden.  Ohne eigenen
 * Handler beendet Xlib das Programm beim ersten BadWindow, und es startet erst mit der naechsten Anmeldung neu. */
static int fehler_still (Display *dd, XErrorEvent *e) { (void) dd; (void) e; return 0; }

int main (void)
{
  Display *d;
  int opcode, ev, err, rr_ev = -1, rr_err, fx_ev = -1, kandidat = -1, uebergang = 0;
  long seit = 0, geister_ab = 0;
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
  XSetErrorHandler (fehler_still);
  if (!XQueryExtension (d, "XInputExtension", &opcode, &ev, &err)) return 1;
  {
    int major = 2, minor = 3;
    if (XIQueryVersion (d, &major, &minor) != Success) return 1;
  }
  root = DefaultRootWindow (d);
  XISetMask (bits, XI_RawMotion);
  XISetMask (bits, XI_RawButtonPress);
  maske.deviceid = XIAllMasterDevices;
  maske.mask_len = sizeof bits;
  maske.mask = bits;
  {
    int fx_err, xi_major = 2, xi_minor = 3;
    /* Bremse braucht XFixes 5 und XInput 2.3 */
    if (XFixesQueryExtension (d, &fx_ev, &fx_err) && XIQueryVersion (d, &xi_major, &xi_minor) == Success
        && (xi_major > 2 || xi_minor >= 3))
      {
        int fmaj = 5, fmin = 0;
        XFixesQueryVersion (d, &fmaj, &fmin);
        if (fmaj >= 5)
          {
            bremse_ok = 1;
            XISetMask (bits, XI_BarrierHit);
            XISetMask (bits, XI_BarrierLeave);
          }
      }
  }
  XISelectEvents (d, root, &maske, 1);
  /* Beginn eines Datei-Ziehens mitbekommen (siehe datei_zug) */
  if (fx_ev >= 0 || XFixesQueryExtension (d, &fx_ev, &err))
    XFixesSelectSelectionInput (d, root, XInternAtom (d, "XdndSelection", False), XFixesSetSelectionOwnerNotifyMask);
  else
    fx_ev = -1;
  if (XRRQueryExtension (d, &rr_ev, &rr_err))
    XRRSelectInput (d, root, RRScreenChangeNotifyMask | RROutputChangeNotifyMask);
  signal (SIGCHLD, SIG_IGN);
  geister_ab = jetzt_ms ();   /* auch gleich beim Start einmal nachsehen */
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
      if (geister_ab)
        {
          long g = GEISTER_MS - (jetzt_ms () - geister_ab);
          if (g <= 0) { geister_weg (d, root); geister_ab = 0; umgesteckt (d, root); }
          else if (warte < 0 || g < warte) warte = (int) g;
        }
      if (deckel_wach && !geister_ab)
        {
          if (!deckel_zu ()) deckel_wach = 0;
          else if (am_akku ()) { deckel_wach = 0; bildschirme_stand ("netzteil"); }   /* wie am Mac: jetzt schlafen */
          else if (warte < 0 || warte > DECKEL_MS) warte = DECKEL_MS;
        }
      if (!XPending (d) && poll (&pf, 1, warte) < 0)
        continue;
      while (XPending (d))
        {
          XEvent e;
          XNextEvent (d, &e);
          if (fx_ev >= 0 && e.type == fx_ev + XFixesSelectionNotify)
            {
              dnd_ab = jetzt_ms ();
              continue;
            }
          if (rr_ev >= 0 && e.type == rr_ev + RRNotify)
            {
              geister_ab = jetzt_ms ();
              continue;
            }
          if (rr_ev >= 0 && e.type == rr_ev + RRScreenChangeNotify)
            {
              geister_ab = jetzt_ms ();
              XRRUpdateConfiguration (&e);
              monitore_holen (d, root);
              zeiger_mon = hoch_auf = -1;
              aufraeumen ();
              bremse_mon = -2;          /* Bremsen neu setzen */
              kandidat = -1;
              continue;
            }
          if (e.xcookie.type == GenericEvent && e.xcookie.extension == opcode && XGetEventData (d, &e.xcookie))
            {
              if (e.xcookie.evtype == XI_BarrierHit || e.xcookie.evtype == XI_BarrierLeave)
                bremse_druck (d, (XIBarrierEvent *) e.xcookie.data);
              else if (e.xcookie.evtype == XI_RawButtonPress && ((XIRawEvent *) e.xcookie.data)->detail <= 3)
                taste_ab = jetzt_ms ();
              XFreeEventData (d, &e.xcookie);
            }
        }
      {
        int dm = anz_mon >= 2 ? dock_monitor () : -1;
        if (dm != bremse_mon)
          bremsen_setzen (d, root, dm);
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
        weg_merken (x, y);
        /* beim Fenster-Ziehen nicht: das Fenster soll weiter, nicht das Dock kommen (Dateien duerfen das Dock holen) */
        if ((knoepfe & (Button1Mask | Button2Mask | Button3Mask)) && !datei_zug ())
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
              {
                dock_setzen (kandidat);
                bremsen_setzen (d, root, kandidat);
              }
            kandidat = -1;
          }
      }
    }
}
