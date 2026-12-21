/* boskoop-nachtschicht: Night Shift wie am Mac.  Abends werden die Bildschirmfarben langsam waermer,
 * morgens wieder normal.  Kleines Hintergrundprogramm (unter 1 MB), schreibt nur die Farbtabelle der
 * Grafikkarte (XRandR-Gamma), keine Fenster, kein Netz.
 *
 * Einstellung: ~/.config/boskoop/nachtschicht.conf
 *   plan=sonne|zeiten|aus     Sonnenuntergang bis Sonnenaufgang (Ort aus der Zeitzone) / eigene Zeiten / nie
 *   von=22:00  bis=07:00      bei plan=zeiten
 *   waerme=3400               Kelvin in der Nacht (2700 sehr warm .. 6000 kaum)
 *   manuell=an|aus  bis=...   "Bis morgen einschalten" (Kontrollzentrum), gilt bis zum naechsten Wechsel
 *   ort=48.2,16.37            optional, sonst aus /usr/share/zoneinfo/zone.tab
 *
 *   boskoop-nachtschicht            Hintergrundprogramm (Autostart)
 *   boskoop-nachtschicht an|aus|umschalten   bis zum naechsten planmaessigen Wechsel (wie am Mac)
 *   boskoop-nachtschicht status     gibt "an" oder "aus" aus (fuer das Kontrollzentrum)
 *   boskoop-nachtschicht vorschau K [S]  S Sekunden (2) lang K Kelvin zeigen
 *
 * Vorschau beim Ziehen am Regler: der Regler schreibt die Kelvin in die Eigenschaft
 * _BOSKOOP_NACHTSCHICHT_VORSCHAU (CARDINAL/32) am Wurzelfenster.  Nur dieses Hintergrundprogramm
 * schreibt die Farbtabelle und gleitet mit 60 Bildern pro Sekunde weich dorthin; 2 Sekunden nach der
 * letzten Aenderung (oder wenn die Eigenschaft verschwindet) gleitet es zurueck.  So kaempfen nie
 * mehrere Programme um die Farben (frueher: ein Prozess je Reglerschritt -> starkes Flackern).
 *
 * Bauen: cc -O2 -o boskoop-nachtschicht boskoop-nachtschicht.c -lX11 -lXrandr -lm */
#include <X11/Xlib.h>
#include <X11/extensions/Xrandr.h>
#include <X11/Xatom.h>
#include <math.h>
#include <poll.h>
#include <sys/inotify.h>
#include <libgen.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define TAG 6500.0
#define UEBERGANG (30 * 60)        /* so lange dauert der Wechsel bei Sonnenuntergang/-aufgang, Sekunden */
#define VORSCHAU_HALTEN 2.0        /* Sekunden nach der letzten Reglerbewegung */
#define VORSCHAU_NAME "_BOSKOOP_NACHTSCHICHT_VORSCHAU"

typedef struct {
  char plan[16];
  int von, bis;                    /* Minuten nach Mitternacht */
  double waerme;
  char manuell[8];
  long manuell_bis;
  double breite, laenge;
  int ort_da;
} Einst;

static char pfad[1024];

static void pfad_setzen (void)
{
  const char *c = getenv ("XDG_CONFIG_HOME");
  if (c && *c) snprintf (pfad, sizeof pfad, "%s/boskoop/nachtschicht.conf", c);
  else snprintf (pfad, sizeof pfad, "%s/.config/boskoop/nachtschicht.conf", getenv ("HOME") ? getenv ("HOME") : "");
}

static int uhrzeit (const char *s)
{
  int h = 0, m = 0;
  sscanf (s, "%d:%d", &h, &m);
  return ((h % 24) * 60 + m % 60);
}

/* Ort aus der Zeitzone: zone.tab enthaelt fuer jede Zone die Koordinaten der Stadt */
static int ort_aus_zeitzone (double *br, double *la)
{
  char zone[256] = "", z[512];
  FILE *f;
  ssize_t n = readlink ("/etc/localtime", z, sizeof z - 1);
  const char *tz = getenv ("TZ");
  if (tz && *tz && *tz != ':') snprintf (zone, sizeof zone, "%s", tz);
  else if (n > 0)
    {
      char *p;
      z[n] = 0;
      if ((p = strstr (z, "zoneinfo/"))) snprintf (zone, sizeof zone, "%s", p + 9);
    }
  if (!zone[0] && (f = fopen ("/etc/timezone", "r")))
    {
      if (fgets (zone, sizeof zone, f)) zone[strcspn (zone, "\r\n")] = 0;
      fclose (f);
    }
  if (!zone[0] || !(f = fopen ("/usr/share/zoneinfo/zone.tab", "r")))
    return 0;
  while (fgets (z, sizeof z, f))
    {
      char land[8], koord[32], name[256];
      if (z[0] == '#' || sscanf (z, "%7s %31s %255s", land, koord, name) != 3 || strcmp (name, zone) != 0)
        continue;
      /* +DDMM+DDDMM oder +DDMMSS+DDDMMSS */
      {
        char *t = koord + 1;
        while (*t && *t != '+' && *t != '-') t++;
        int lb = t - koord - 1, ll = strlen (t) - 1;
        double g[2];
        const char *teil[2] = { koord, t };
        int len[2] = { lb, ll }, gr[2] = { 2, 3 }, k;
        for (k = 0; k < 2; k++)
          {
            char a[8] = "", b[4] = "", c[4] = "0";
            memcpy (a, teil[k] + 1, gr[k]);
            memcpy (b, teil[k] + 1 + gr[k], 2);
            if (len[k] > gr[k] + 2) memcpy (c, teil[k] + 3 + gr[k], 2);
            g[k] = atof (a) + atof (b) / 60.0 + atof (c) / 3600.0;
            if (teil[k][0] == '-') g[k] = -g[k];
          }
        *br = g[0]; *la = g[1];
        fclose (f);
        return 1;
      }
    }
  fclose (f);
  return 0;
}

static void lesen (Einst *e)
{
  char z[256];
  FILE *f;
  memset (e, 0, sizeof *e);
  strcpy (e->plan, "sonne");
  e->von = 22 * 60; e->bis = 7 * 60; e->waerme = 3400;
  if ((f = fopen (pfad, "r")))
    {
      while (fgets (z, sizeof z, f))
        {
          char *w = strchr (z, '=');
          if (!w) continue;
          *w++ = 0;
          w[strcspn (w, "\r\n")] = 0;
          if (!strcmp (z, "plan")) snprintf (e->plan, sizeof e->plan, "%s", w);
          else if (!strcmp (z, "von")) e->von = uhrzeit (w);
          else if (!strcmp (z, "bis")) e->bis = uhrzeit (w);
          else if (!strcmp (z, "waerme")) e->waerme = atof (w);
          else if (!strcmp (z, "manuell")) snprintf (e->manuell, sizeof e->manuell, "%s", w);
          else if (!strcmp (z, "manuell_bis")) e->manuell_bis = atol (w);
          else if (!strcmp (z, "ort") && sscanf (w, "%lf,%lf", &e->breite, &e->laenge) == 2) e->ort_da = 1;
        }
      fclose (f);
    }
  if (e->waerme < 1900) e->waerme = 1900;
  if (e->waerme > 6500) e->waerme = 6500;
  if (!e->ort_da) e->ort_da = ort_aus_zeitzone (&e->breite, &e->laenge);
}

static void schreiben (const Einst *e)
{
  char tmp[1100];
  FILE *f;
  for (char *s = pfad + 1; *s; s++)        /* Ordner anlegen (mkdir -p) */
    if (*s == '/') { *s = 0; mkdir (pfad, 0755); *s = '/'; }
  snprintf (tmp, sizeof tmp, "%s.neu", pfad);
  if (!(f = fopen (tmp, "w"))) return;
  fprintf (f, "plan=%s\nvon=%02d:%02d\nbis=%02d:%02d\nwaerme=%d\n", e->plan,
           e->von / 60, e->von % 60, e->bis / 60, e->bis % 60, (int) e->waerme);
  if (e->manuell[0]) fprintf (f, "manuell=%s\nmanuell_bis=%ld\n", e->manuell, e->manuell_bis);
  if (e->ort_da)
    {
      /* nur schreiben, wenn der Ort wirklich in der Datei stand */
      FILE *a = fopen (pfad, "r");
      char z[256];
      while (a && fgets (z, sizeof z, a))
        if (!strncmp (z, "ort=", 4)) fputs (z, f);
      if (a) fclose (a);
    }
  fclose (f);
  rename (tmp, pfad);
}

/* Sonnenaufgang/-untergang (NOAA, vereinfacht) fuer den Tag von t, in Unix-Sekunden. 0 = Polartag/-nacht */
static int sonne (time_t t, double br, double la, time_t *auf, time_t *unter)
{
  struct tm g;
  gmtime_r (&t, &g);
  double tag = g.tm_yday + 1;
  double gam = 2 * M_PI / 365.0 * (tag - 1);
  double eqt = 229.18 * (0.000075 + 0.001868 * cos (gam) - 0.032077 * sin (gam)
                         - 0.014615 * cos (2 * gam) - 0.040849 * sin (2 * gam));
  double dekl = 0.006918 - 0.399912 * cos (gam) + 0.070257 * sin (gam) - 0.006758 * cos (2 * gam)
                + 0.000907 * sin (2 * gam) - 0.002697 * cos (3 * gam) + 0.00148 * sin (3 * gam);
  double phi = br * M_PI / 180.0;
  double c = cos (90.833 * M_PI / 180.0) / (cos (phi) * cos (dekl)) - tan (phi) * tan (dekl);
  if (c > 1 || c < -1) return 0;
  double ha = acos (c) * 180.0 / M_PI;
  g.tm_hour = g.tm_min = g.tm_sec = 0;
  time_t mitternacht = timegm (&g);
  *auf = mitternacht + (time_t) ((720 - 4 * (la + ha) - eqt) * 60);
  *unter = mitternacht + (time_t) ((720 - 4 * (la - ha) - eqt) * 60);
  return 1;
}

/* Anteil Nacht 0..1 laut Plan, und wann der naechste Wechsel ist */
static double plan_anteil (const Einst *e, time_t t, time_t *naechster)
{
  *naechster = t + 24 * 3600;
  if (!strcmp (e->plan, "aus")) return 0;
  if (!strcmp (e->plan, "zeiten") || !e->ort_da)
    {
      struct tm l;
      localtime_r (&t, &l);
      int min = l.tm_hour * 60 + l.tm_min, von = e->von, bis = e->bis;
      int nacht = von <= bis ? (min >= von && min < bis) : (min >= von || min < bis);
      /* weicher Wechsel ueber 20 Minuten nach der eingestellten Zeit */
      int ab = nacht ? (min - von + 1440) % 1440 : (min - bis + 1440) % 1440;
      double s = ab * 60 + l.tm_sec;
      double a = s < 20 * 60 ? s / (20 * 60.0) : 1.0;
      int bis_wechsel = ((nacht ? bis : von) - min + 1440) % 1440;
      *naechster = t + bis_wechsel * 60 - l.tm_sec;
      return nacht ? a : 1.0 - a;
    }
  /* Sonne: um den Untergang herum ueber UEBERGANG Sekunden waermer, um den Aufgang wieder kaelter */
  time_t auf, unter, auf2, unter2;
  if (!sonne (t, e->breite, e->laenge, &auf, &unter))
    {
      struct tm l;
      localtime_r (&t, &l);
      return (l.tm_mon >= 3 && l.tm_mon <= 8) == (e->breite > 0) ? 0 : 1;   /* Polartag / Polarnacht */
    }
  /* auf/unter liegen am UTC-Tag von t; den naechstgelegenen Wechsel nehmen */
  sonne (t + 86400, e->breite, e->laenge, &auf2, &unter2);
  double a;
  if (t < auf - UEBERGANG / 2) { a = 1; *naechster = auf - UEBERGANG / 2; }
  else if (t < auf + UEBERGANG / 2) { a = 1 - (double) (t - (auf - UEBERGANG / 2)) / UEBERGANG; *naechster = auf + UEBERGANG / 2; }
  else if (t < unter - UEBERGANG / 2) { a = 0; *naechster = unter - UEBERGANG / 2; }
  else if (t < unter + UEBERGANG / 2) { a = (double) (t - (unter - UEBERGANG / 2)) / UEBERGANG; *naechster = unter + UEBERGANG / 2; }
  else { a = 1; *naechster = auf2 - UEBERGANG / 2; }
  return a;
}

/* Gilt gerade Nacht laut Plan (fuer Statusanzeige und "bis morgen")? */
static double anteil (const Einst *e, time_t t)
{
  time_t n;
  if (e->manuell[0] && t < e->manuell_bis)
    return !strcmp (e->manuell, "an") ? 1.0 : 0.0;
  return plan_anteil (e, t, &n);
}

/* Farbe einer Temperatur, bezogen auf Weiss bei 6500 K (Naeherung an die Schwarzkoerperkurve) */
static void farbe (double k, double rgb[3])
{
  double t = k / 100.0, r, g, b;
  if (t <= 66) r = 255; else r = 329.698727446 * pow (t - 60, -0.1332047592);
  if (t <= 66) g = 99.4708025861 * log (t) - 161.1195681661; else g = 288.1221695283 * pow (t - 60, -0.0755148492);
  if (t >= 66) b = 255; else if (t <= 19) b = 0; else b = 138.5177312231 * log (t - 10) - 305.0447927307;
  /* Weiss bei 6500 K */
  rgb[0] = r / 255.0; rgb[1] = g / 254.1; rgb[2] = b / 250.0;
  for (int i = 0; i < 3; i++) rgb[i] = rgb[i] < 0 ? 0 : rgb[i] > 1 ? 1 : rgb[i];
}

/* Bildschirmliste merken: beim Gleiten 60x pro Sekunde nicht jedes Mal neu fragen */
static XRRScreenResources *res_cache;

static void bildschirme_neu (void)
{
  if (res_cache) XRRFreeScreenResources (res_cache);
  res_cache = NULL;
}

static void setzen (Display *d, double kelvin)
{
  XRRScreenResources *res;
  double rgb[3];
  int i, j;
  if (!res_cache) res_cache = XRRGetScreenResourcesCurrent (d, DefaultRootWindow (d));
  if (!(res = res_cache)) return;
  farbe (kelvin, rgb);
  for (i = 0; i < res->ncrtc; i++)
    {
      int n = XRRGetCrtcGammaSize (d, res->crtcs[i]);
      if (n < 2) continue;
      XRRCrtcGamma *g = XRRAllocGamma (n);
      for (j = 0; j < n; j++)
        {
          double v = (double) j / (n - 1) * 65535.0;
          g->red[j] = v * rgb[0]; g->green[j] = v * rgb[1]; g->blue[j] = v * rgb[2];
        }
      XRRSetCrtcGamma (d, res->crtcs[i], g);
      XRRFreeGamma (g);
    }
  XFlush (d);
}

static double jetzt (void)
{
  struct timespec ts;
  clock_gettime (CLOCK_MONOTONIC, &ts);
  return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Vorschau-Kelvin am Wurzelfenster lesen, 0 = keine */
static double vorschau_lesen (Display *d, Atom a)
{
  Atom typ;
  int fmt;
  unsigned long n, rest;
  unsigned char *daten = NULL;
  double k = 0;
  if (XGetWindowProperty (d, DefaultRootWindow (d), a, 0, 1, False, XA_CARDINAL, &typ, &fmt, &n, &rest,
                          &daten) == Success && daten && typ == XA_CARDINAL && fmt == 32 && n == 1)
    k = *(long *) daten;
  if (daten) XFree (daten);
  if (k && k < 1900) k = 1900;
  if (k > 6500) k = 6500;
  return k;
}

static volatile sig_atomic_t ende;
static void stopp (int s) { (void) s; ende = 1; }

static time_t datei_zeit (void)
{
  struct stat s;
  return stat (pfad, &s) == 0 ? s.st_mtime * 1000 + s.st_mtim.tv_nsec / 1000000 : 0;
}

int main (int argc, char **argv)
{
  Einst e;
  pfad_setzen ();
  lesen (&e);
  time_t t = time (NULL);

  if (argc > 1 && strcmp (argv[1], "vorschau") != 0)
    {
      const char *b = argv[1];
      if (!strcmp (b, "status"))
        {
          puts (anteil (&e, t) > 0.5 ? "an" : "aus");
          return 0;
        }
      int an;
      if (!strcmp (b, "an")) an = 1;
      else if (!strcmp (b, "aus")) an = 0;
      else if (!strcmp (b, "umschalten")) an = anteil (&e, t) <= 0.5;
      else { fprintf (stderr, "boskoop-nachtschicht [an|aus|umschalten|status|vorschau KELVIN]\n"); return 2; }
      /* wie am Mac: gilt bis zum naechsten planmaessigen Wechsel; ohne Plan bis morgen frueh 7 Uhr */
      time_t n;
      double p = plan_anteil (&e, t, &n);
      if ((p > 0.5) == an)
        e.manuell[0] = 0;                              /* entspricht dem Plan: nichts Besonderes merken */
      else
        {
          snprintf (e.manuell, sizeof e.manuell, "%s", an ? "an" : "aus");
          if (!strcmp (e.plan, "aus") || n > t + 20 * 3600)
            {
              struct tm l;
              localtime_r (&t, &l);
              l.tm_mday += l.tm_hour >= 7; l.tm_hour = 7; l.tm_min = l.tm_sec = 0;
              n = mktime (&l);
            }
          else if (!strcmp (e.plan, "zeiten") || !e.ort_da)
            n += 20 * 60;                              /* samt weichem Wechsel, sonst flackert er kurz auf */
          else
            /* mitten im Uebergang ist der naechste Wechsel nur dessen Ende: weiter bis dahin, wo der Plan
               von sich aus dasselbe will, sonst geht es kurz nach Sonnenuntergang gleich wieder an */
            for (int i = 0; i < 4; i++)
              {
                time_t danach;
                if (plan_anteil (&e, n, &danach) == an) break;
                n = danach;
              }
          e.manuell_bis = n;
        }
      schreiben (&e);
      return 0;
    }

  Display *d = XOpenDisplay (NULL);
  if (!d) { fprintf (stderr, "boskoop-nachtschicht: kein Bildschirm\n"); return 1; }

  if (argc > 2)       /* vorschau KELVIN [SEKUNDEN]: kurz zeigen, dann zurueck zum aktuellen Stand */
    {
      Atom sv = XInternAtom (d, "_BOSKOOP_NACHTSCHICHT", False);
      Atom va = XInternAtom (d, VORSCHAU_NAME, False);
      long k = atol (argv[2]);
      int sek = argc > 3 ? atoi (argv[3]) : 2;
      if (XGetSelectionOwner (d, sv) != None)
        {
          /* der Dienst gleitet selbst hin und nach VORSCHAU_HALTEN zurueck; laenger halten = auffrischen */
          for (int i = 0; i <= sek - (int) VORSCHAU_HALTEN; i++)
            {
              XChangeProperty (d, DefaultRootWindow (d), va, XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &k, 1);
              XFlush (d);
              if (i < sek - (int) VORSCHAU_HALTEN) sleep (1);
            }
        }
      else
        {
          /* ohne Dienst: direkt zeigen und neutral zuruecksetzen */
          setzen (d, k);
          sleep (sek);
          setzen (d, TAG);
        }
      XCloseDisplay (d);
      return 0;
    }

  /* nur einmal pro Sitzung */
  Atom sel = XInternAtom (d, "_BOSKOOP_NACHTSCHICHT", False);
  if (XGetSelectionOwner (d, sel) != None) return 0;
  Window w = XCreateSimpleWindow (d, DefaultRootWindow (d), 0, 0, 1, 1, 0, 0, 0);
  XSetSelectionOwner (d, sel, w, CurrentTime);

  int rr_ev, rr_err;
  XRRQueryExtension (d, &rr_ev, &rr_err);
  XRRSelectInput (d, DefaultRootWindow (d), RRScreenChangeNotifyMask | RRCrtcChangeNotifyMask);
  Atom va = XInternAtom (d, VORSCHAU_NAME, False);
  XSelectInput (d, DefaultRootWindow (d), PropertyChangeMask);
  XDeleteProperty (d, DefaultRootWindow (d), va);      /* Reste einer alten Sitzung */
  signal (SIGTERM, stopp);
  signal (SIGINT, stopp);

  double ist = TAG, gesetzt = -1;
  double vorschau = vorschau_lesen (d, va), vorschau_bis = vorschau ? jetzt () + VORSCHAU_HALTEN : 0;
  double letztes = jetzt ();
  time_t mt = datei_zeit ();
  struct pollfd pf[2] = { { ConnectionNumber (d), POLLIN, 0 }, { -1, POLLIN, 0 } };
  /* Einstellungsdatei per inotify beobachten statt jede Sekunde nachzusehen (Akku: weniger Aufwachen).
   * Klappt das nicht (Ordner fehlt noch), wird wie frueher jede Sekunde nachgesehen. */
  int ino = inotify_init1 (IN_NONBLOCK | IN_CLOEXEC);
  if (ino >= 0)
    {
      char ordner[1024];
      snprintf (ordner, sizeof ordner, "%s", pfad);
      if (inotify_add_watch (ino, dirname (ordner), IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE | IN_DELETE) >= 0)
        pf[1].fd = ino;
      else
        { close (ino); ino = -1; }
    }
  int neu_setzen = 1;
  while (!ende)
    {
      while (XPending (d))
        {
          XEvent ev;
          XNextEvent (d, &ev);
          if (ev.type == rr_ev + RRScreenChangeNotify || ev.type == rr_ev + RRNotify)
            {
              neu_setzen = 1;      /* anderer Bildschirm angesteckt: Farbtabelle neu schreiben */
              bildschirme_neu ();
            }
          else if (ev.type == PropertyNotify && ev.xproperty.atom == va)
            {
              vorschau = ev.xproperty.state == PropertyNewValue ? vorschau_lesen (d, va) : 0;
              vorschau_bis = vorschau ? jetzt () + VORSCHAU_HALTEN : 0;
            }
        }
      double nun = jetzt ();
      if (vorschau && nun >= vorschau_bis)
        {
          vorschau = 0;
          XDeleteProperty (d, DefaultRootWindow (d), va);
          XFlush (d);
        }
      time_t m = datei_zeit ();
      if (m != mt) { mt = m; lesen (&e); }
      t = time (NULL);
      if (e.manuell[0] && t >= e.manuell_bis) { e.manuell[0] = 0; schreiben (&e); mt = datei_zeit (); }
      double soll = vorschau ? vorschau : TAG + (e.waerme - TAG) * anteil (&e, t);
      /* Weich gleiten, 60 Bilder pro Sekunde, zeitbasiert (gleich schnell, egal wie oft wir dran sind):
       * beim Ziehen am Regler folgt die Farbe flink (Zeitkonstante 90 ms), sonst ruhig (0,45 s, wie am Mac). */
      double dt = nun - letztes;
      letztes = nun;
      if (dt > 0.1 || dt <= 0) dt = 1.0 / 60;
      if (fabs (soll - ist) > 0.5)
        {
          double tau = vorschau ? 0.09 : 0.45;
          double neu = ist + (soll - ist) * (1 - exp (-dt / tau));
          if (fabs (soll - neu) < 3) neu = soll;     /* letzter Rest: nicht ewig nachkriechen */
          ist = neu;
        }
      else ist = soll;
      /* nur schreiben, wenn sich sichtbar etwas aendert (unter 1 K sieht niemand) */
      if (neu_setzen || fabs (ist - gesetzt) >= 1 || (ist == soll && ist != gesetzt))
        {
          setzen (d, ist);
          gesetzt = ist;
          neu_setzen = 0;
        }
      if (ist != soll) { poll (pf, 1, 16); continue; }
      /* ruhig: aufwachen bei X-Ereignis, geaenderter Einstellung, Ende der Vorschau oder beim naechsten
       * Wechsel laut Plan. Waehrend des weichen Uebergangs abends/morgens jede Sekunde, sonst hoechstens
       * alle 30 s (nach dem Aufwachen aus dem Ruhezustand stimmt die Farbe so spaetestens nach 30 s). */
      int warte = 1000;
      if (pf[1].fd >= 0)
        {
          time_t naechster;
          double a = plan_anteil (&e, t, &naechster);
          if (e.manuell[0] && t < e.manuell_bis)
            naechster = e.manuell_bis;
          if ((e.manuell[0] && t < e.manuell_bis) || a <= 0.0 || a >= 1.0)
            {
              long s = (long) (naechster - t);
              warte = s <= 1 ? 1000 : s >= 30 ? 30000 : (int) (s * 1000);
            }
        }
      if (vorschau)
        {
          int b = (int) ((vorschau_bis - nun) * 1000) + 1;
          if (b < warte) warte = b < 1 ? 1 : b;
        }
      if (poll (pf, pf[1].fd >= 0 ? 2 : 1, warte) > 0 && pf[1].fd >= 0 && (pf[1].revents & POLLIN))
        {
          char puffer[4096];
          while (read (ino, puffer, sizeof puffer) > 0)
            ;
        }
    }
  setzen (d, TAG);
  XCloseDisplay (d);
  return 0;
}
