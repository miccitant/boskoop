/* boskoop-vollbild-raum: Vollbild-Programme bekommen ihren eigenen Schreibtisch, wie am Mac.
 *
 * Geht ein Fenster ins Vollbild (gruener Knopf, ⌃⌘F, F11, ein Film, ein Spiel), legt boskoop gleich rechts
 * neben dem aktuellen Schreibtisch einen neuen an, schiebt das Fenster dorthin und wechselt hin.  In der
 * Vogelperspektive steht dieser Schreibtisch oben mit dem Namen des Programms (z.B. "Spotify").  Endet das
 * Vollbild (gruener Knopf, esc, ⌃⌘F) oder wird das Fenster geschlossen oder ins Dock gelegt, kommt es auf den
 * Schreibtisch links davon zurueck und sein Vollbild-Schreibtisch verschwindet wieder.
 *
 * Erkennungszeichen am Fenster: Eigenschaft _BOSKOOP_VOLLBILD_RAUM (CARDINAL 1) und _BOSKOOP_VOLLBILD_NAME
 * (UTF8, Programmname).  Die Vogelperspektive (boskoop-mission) liest beide.  Startet der Dienst neu (Update),
 * uebernimmt er die schon markierten Fenster.
 *
 * Mehrere Bildschirme (z.B. Fernseher am MacBook): Schreibtische gelten unter X11 fuer alle Bildschirme zugleich.
 * Damit der andere Bildschirm wie am Mac bleibt, wie er ist, kommen seine Fenster mit auf den Vollbild-Schreibtisch
 * und beim Ende des Vollbilds wieder mit zurueck.
 *
 * Ausgenommen: Fenster, die "immer oben" oder auf allen Schreibtischen stehen (Sperr- und Zeitlimit-Fenster
 * wie tuxsitter), Dialoge, Bildschirmschoner, boskoop-eigene Werkzeuge.
 * Abschalten pro Konto: ~/.config/boskoop/kein-vollbild-schreibtisch (Systemeinstellungen > Schreibtisch & Dock).
 * Wartet nur auf Ereignisse des Fenstermanagers, braucht im Ruhezustand keine Rechenzeit (unter 1 MB).
 *
 * Bauen: cc -O2 -o boskoop-vollbild-raum boskoop-vollbild-raum.c -lX11 -lXrandr */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xrandr.h>
#include <ctype.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>

#define MAX_RAUM 16
#define MAX_DESK 16
#define AUF_ALLEN 0xFFFFFFFFUL

static Display *d;
static Window root;
static Atom a_liste, a_zustand, a_vollbild, a_versteckt, a_oben, a_klebt, a_typ, a_normal, a_desk, a_anz,
            a_akt, a_aktiv, a_raum, a_raum_name, a_utf8;

/* bekannte Fenster mit eigenem Vollbild-Schreibtisch */
typedef struct { Window w; long desk; int hat_bs; XRectangle bs; } Raum;   /* bs: Bildschirm des Vollbilds */
static Raum raum[MAX_RAUM];
static int n_raum;

/* alle Fenster, die wir beobachten (um neue in _NET_CLIENT_LIST zu erkennen) */
static Window *gesehen = NULL;
static unsigned long n_gesehen = 0;

static int fehler_still (Display *dd, XErrorEvent *e) { (void) dd; (void) e; return 0; }

static unsigned long liste_holen (Window w, Atom name, Atom typ, unsigned long **aus)
{
  Atom t; int f; unsigned long n = 0, rest; unsigned char *daten = NULL;
  *aus = NULL;
  if (XGetWindowProperty (d, w, name, 0, 4096, False, typ, &t, &f, &n, &rest, &daten) != Success || !daten)
    return 0;
  if (f != 32 || !n) { XFree (daten); return 0; }
  *aus = (unsigned long *) daten;
  return n;
}

static long zahl (Window w, Atom name, long ersatz)
{
  unsigned long *a; long v;
  if (!liste_holen (w, name, AnyPropertyType, &a)) return ersatz;
  v = (long) a[0]; XFree (a);
  return v;
}

static int hat_atom (Window w, Atom name, Atom gesucht)
{
  unsigned long *a, n, i; int ja = 0;
  n = liste_holen (w, name, XA_ATOM, &a);
  for (i = 0; i < n; i++) if (a[i] == gesucht) ja = 1;
  if (a) XFree (a);
  return ja;
}

static void nachricht (Window w, Atom typ, long a0, long a1, long a2)
{
  XEvent e;
  memset (&e, 0, sizeof e);
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.message_type = typ;
  e.xclient.format = 32;
  e.xclient.data.l[0] = a0; e.xclient.data.l[1] = a1; e.xclient.data.l[2] = a2;
  XSendEvent (d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
}

static int datei_da (const char *name)
{
  char pfad[1024];
  const char *cfg = getenv ("XDG_CONFIG_HOME");
  if (cfg && *cfg) snprintf (pfad, sizeof pfad, "%s/boskoop/%s", cfg, name);
  else snprintf (pfad, sizeof pfad, "%s/.config/boskoop/%s", getenv ("HOME") ? getenv ("HOME") : "", name);
  return access (pfad, F_OK) == 0;
}

static int raum_von (Window w)
{
  int i;
  for (i = 0; i < n_raum; i++) if (raum[i].w == w) return i;
  return -1;
}

static int ist_raum_desk (long desk, Window ausser)
{
  int i;
  for (i = 0; i < n_raum; i++) if (raum[i].desk == desk && raum[i].w != ausser) return 1;
  return 0;
}

static int anzahl (void) { long n = zahl (root, a_anz, 1); return n < 1 ? 1 : (int) n; }

/* warten, bis der Fenstermanager die neue Zahl der Schreibtische uebernommen hat (hoechstens 0,5 s) */
static void warten_auf_anzahl (int soll)
{
  int i;
  for (i = 0; i < 50 && anzahl () != soll; i++) { XSync (d, False); usleep (10000); }
}

/* wie viele Fenster (ausser w) liegen auf diesem Schreibtisch? */
static int fenster_auf (long desk, Window ausser)
{
  unsigned long *l, n, i; int z = 0;
  n = liste_holen (root, a_liste, XA_WINDOW, &l);
  for (i = 0; i < n; i++)
    if (l[i] != ausser && zahl (l[i], a_desk, -1) == desk) z++;
  if (l) XFree (l);
  return z;
}

/* alle Fenster ab Schreibtisch "ab" um "um" verschieben (Platz machen oder Luecke schliessen) */
static void schieben (long ab, int um, Window ausser)
{
  unsigned long *l, n, i; int k;
  n = liste_holen (root, a_liste, XA_WINDOW, &l);
  for (i = 0; i < n; i++)
    {
      long dk;
      if (l[i] == ausser) continue;
      dk = zahl (l[i], a_desk, -1);
      if (dk < ab || (unsigned long) dk == AUF_ALLEN) continue;
      nachricht (l[i], a_desk, dk + um, 2, 0);
    }
  if (l) XFree (l);
  for (k = 0; k < n_raum; k++)
    if (raum[k].w != ausser && raum[k].desk >= ab) raum[k].desk += um;
}

/* ---- mehrere Bildschirme ---- */
static int mitte (Window w, int *mx, int *my)
{
  XWindowAttributes at; Window kind; int x, y;
  if (!XGetWindowAttributes (d, w, &at) || !XTranslateCoordinates (d, w, root, 0, 0, &x, &y, &kind)) return 0;
  *mx = x + at.width / 2; *my = y + at.height / 2;
  return 1;
}

/* Bildschirm, auf dem w steht; 0 = nur ein Bildschirm oder unbekannt */
static int bildschirm_von (Window w, XRectangle *r)
{
  int n = 0, i, mx, my, ok = 0;
  XRRMonitorInfo *m = XRRGetMonitors (d, root, True, &n);
  if (!m) return 0;
  if (n > 1 && mitte (w, &mx, &my))
    for (i = 0; i < n; i++)
      if (mx >= m[i].x && mx < m[i].x + m[i].width && my >= m[i].y && my < m[i].y + m[i].height)
        {
          r->x = m[i].x; r->y = m[i].y; r->width = m[i].width; r->height = m[i].height;
          ok = 1;
        }
  XRRFreeMonitors (m);
  return ok;
}

/* Fenster der anderen Bildschirme von Schreibtisch "von" nach "nach" mitnehmen; gibt die Zahl zurueck */
static int mitnehmen (long von, long nach, Window ausser, XRectangle *r)
{
  unsigned long *l, n, i; int z = 0, mx, my;
  n = liste_holen (root, a_liste, XA_WINDOW, &l);
  for (i = 0; i < n; i++)
    {
      if (l[i] == ausser || zahl (l[i], a_desk, -1) != von || !mitte (l[i], &mx, &my)) continue;
      if (mx >= r->x && mx < r->x + r->width && my >= r->y && my < r->y + r->height) continue;
      nachricht (l[i], a_desk, nach, 2, 0);
      z++;
    }
  if (l) XFree (l);
  return z;
}

/* warten, bis auf "desk" (ausser w) nichts mehr liegt (hoechstens 0,5 s) */
static void warten_bis_leer (long desk, Window w)
{
  int i;
  for (i = 0; i < 50 && fenster_auf (desk, w) > 0; i++) { XSync (d, False); usleep (10000); }
}

/* ---- Programmname fuer die Vogelperspektive: Name= aus der .desktop-Datei, sonst WM_CLASS huebsch ---- */
static char sprache[8] = "";   /* "de" aus LANG, fuer Name[de]= */

static int desktop_name (const char *ordner, const char *klasse, char *aus, size_t n)
{
  DIR *dir = opendir (ordner);
  struct dirent *e;
  int ok = 0;
  if (!dir) return 0;
  while (!ok && (e = readdir (dir)))
    {
      char pfad[1024], zeile[512], name[512] = "", name_sp[512] = "", wm[512] = "", stamm[256], such[16];
      size_t l = strlen (e->d_name);
      FILE *f;
      int passt, im_eintrag = 0, versteckt = 0;
      if (l < 9 || strcmp (e->d_name + l - 8, ".desktop") != 0) continue;
      snprintf (stamm, sizeof stamm, "%.*s", (int) (l - 8), e->d_name);
      snprintf (such, sizeof such, "Name[%s]=", sprache);
      snprintf (pfad, sizeof pfad, "%s/%s", ordner, e->d_name);
      if (!(f = fopen (pfad, "r"))) continue;
      while (fgets (zeile, sizeof zeile, f))
        {
          zeile[strcspn (zeile, "\r\n")] = 0;
          if (zeile[0] == '[') { im_eintrag = strcmp (zeile, "[Desktop Entry]") == 0; continue; }
          if (!im_eintrag) continue;
          if (!strncmp (zeile, "Name=", 5) && !name[0]) snprintf (name, sizeof name, "%s", zeile + 5);
          else if (sprache[0] && !strncmp (zeile, such, strlen (such)) && !name_sp[0])
            snprintf (name_sp, sizeof name_sp, "%s", zeile + strlen (such));
          else if (!strncmp (zeile, "StartupWMClass=", 15)) snprintf (wm, sizeof wm, "%s", zeile + 15);
          else if (!strcmp (zeile, "NoDisplay=true")) versteckt = 1;
        }
      fclose (f);
      /* "com.spotify.Client" passt zu "spotify" ueber den letzten Teil nicht immer, daher auch Teilwort */
      passt = (wm[0] && !strcasecmp (wm, klasse)) || !strcasecmp (stamm, klasse)
              || (strlen (klasse) > 3 && strcasestr (stamm, klasse) && !versteckt);
      if (passt && (name_sp[0] || name[0])) { snprintf (aus, n, "%s", name_sp[0] ? name_sp : name); ok = 1; }
    }
  closedir (dir);
  return ok;
}

static void programm_name (Window w, char *aus, size_t n)
{
  XClassHint k = { 0 };
  const char *ordner[] = { "/usr/local/share/applications", "/usr/share/applications",
                           "/var/lib/flatpak/exports/share/applications", NULL };
  char eigen[1024], eigen_fp[1024];
  const char *home = getenv ("HOME") ? getenv ("HOME") : "";
  int i;
  aus[0] = 0;
  if (!XGetClassHint (d, w, &k)) return;
  snprintf (eigen, sizeof eigen, "%s/.local/share/applications", home);
  snprintf (eigen_fp, sizeof eigen_fp, "%s/.local/share/flatpak/exports/share/applications", home);
  if (k.res_class)
    {
      if (!desktop_name (eigen, k.res_class, aus, n) && !desktop_name (eigen_fp, k.res_class, aus, n))
        for (i = 0; ordner[i] && !desktop_name (ordner[i], k.res_class, aus, n); i++) ;
      if (!aus[0])
        {
          /* "google-chrome" -> "Google Chrome" */
          size_t j; int gross = 1;
          snprintf (aus, n, "%s", k.res_class);
          for (j = 0; aus[j]; j++)
            {
              if (aus[j] == '-' || aus[j] == '_') { aus[j] = ' '; gross = 1; }
              else if (gross) { aus[j] = (char) toupper ((unsigned char) aus[j]); gross = 0; }
            }
        }
    }
  if (k.res_name) XFree (k.res_name);
  if (k.res_class) XFree (k.res_class);
}

/* Bekommt dieses Fenster einen eigenen Schreibtisch? */
static int ausgenommen (Window w)
{
  static const char *klassen[] = { "tuxsitter", "xfce4-screensaver", "light-locker", "xfdesktop", "plank",
                                   "xfce4-panel", "boskoop-mission", "boskoop-auswahl", "boskoop-aufnahme",
                                   "boskoop-uebersicht", "boskoop-obstkorb", "boskoop-fensterbrett", "slick-greeter", NULL };
  /* boskoop-obstkorb: xfwm4 nimmt einem Vollbild-Fenster "immer oben" wieder weg, darum hier mit Namen.  Der
   * Umzug kostete ihn den Fokus und er schloss sich ohne Animation (Sparmodus) sofort wieder. */
  XClassHint k = { 0 };
  Window fuer;
  unsigned long *typ;
  int i, raus = 0;
  if (hat_atom (w, a_zustand, a_oben) || hat_atom (w, a_zustand, a_klebt)) return 1;
  if ((unsigned long) zahl (w, a_desk, 0) == AUF_ALLEN) return 1;
  if (XGetTransientForHint (d, w, &fuer) && fuer) return 1;
  if (liste_holen (w, a_typ, XA_ATOM, &typ))
    {
      raus = typ[0] != a_normal;
      XFree (typ);
      if (raus) return 1;
    }
  if (XGetClassHint (d, w, &k))
    {
      for (i = 0; klassen[i] && !raus; i++)
        if ((k.res_class && strcasestr (k.res_class, klassen[i])) || (k.res_name && strcasestr (k.res_name, klassen[i])))
          raus = 1;
      if (k.res_name) XFree (k.res_name);
      if (k.res_class) XFree (k.res_class);
    }
  return raus;
}

static void merken (void)
{
  /* Anzahl offener Vollbild-Schreibtische fuer den naechsten Start (siehe aufraeumen_beim_start) */
  char pfad[1024]; FILE *f;
  const char *rt = getenv ("XDG_RUNTIME_DIR");
  if (!rt) return;
  snprintf (pfad, sizeof pfad, "%s/boskoop-vollbild-raeume", rt);
  if ((f = fopen (pfad, "w"))) { fprintf (f, "%d\n", n_raum); fclose (f); }
}

/* ---- Vollbild an: neuer Schreibtisch rechts vom aktuellen ---- */
static void rein (Window w)
{
  long ziel, wo = zahl (w, a_desk, -1);
  int n = anzahl ();
  unsigned long eins = 1;
  char name[256];
  if (n_raum >= MAX_RAUM || n >= MAX_DESK || wo < 0) return;
  ziel = wo + 1;              /* gleich rechts neben dem Schreibtisch des Fensters */
  nachricht (root, a_anz, n + 1, 0, 0);
  XSync (d, False);
  warten_auf_anzahl (n + 1);
  if (anzahl () != n + 1) return;
  raum[n_raum].hat_bs = bildschirm_von (w, &raum[n_raum].bs);
  schieben (ziel, +1, w);
  programm_name (w, name, sizeof name);
  XChangeProperty (d, w, a_raum, XA_CARDINAL, 32, PropModeReplace, (unsigned char *) &eins, 1);
  XChangeProperty (d, w, a_raum_name, a_utf8, 8, PropModeReplace, (unsigned char *) name, (int) strlen (name));
  nachricht (w, a_desk, ziel, 2, 0);
  if (raum[n_raum].hat_bs) mitnehmen (wo, ziel, w, &raum[n_raum].bs);   /* anderer Bildschirm bleibt, wie er ist */
  nachricht (root, a_akt, ziel, CurrentTime, 0);
  nachricht (w, a_aktiv, 2, CurrentTime, 0);
  raum[n_raum].w = w; raum[n_raum].desk = ziel; n_raum++;
  XSync (d, False);
  merken ();
}

/* Schreibtisch "weg" entfernen und Fenster w (oder None) auf "hin" bringen; ist man gerade auf "weg", zu "hin"
 * wechseln.  Alles wird vorher gelesen: der Fenstermanager arbeitet unsere Nachrichten der Reihe nach ab. */
static void desk_entfernen (long weg, long hin, Window w)
{
  int n = anzahl ();
  long akt = zahl (root, a_akt, 0);
  if (weg < 0 || weg >= n) return;
  if (n < 2 || fenster_auf (weg, w) > 0)
    {
      /* es liegt noch etwas dort: als normalen Schreibtisch lassen, nur das Fenster zurueck */
      if (w != None)
        {
          nachricht (w, a_desk, hin, 2, 0);
          if (akt == weg) nachricht (root, a_akt, hin, CurrentTime, 0);
        }
      XSync (d, False);
      return;
    }
  if (hin > weg) hin--;
  schieben (weg + 1, -1, w);
  if (w != None) nachricht (w, a_desk, hin, 2, 0);
  if (akt == weg) nachricht (root, a_akt, hin, CurrentTime, 0);
  else if (akt > weg) nachricht (root, a_akt, akt - 1, CurrentTime, 0);
  nachricht (root, a_anz, n - 1, 0, 0);
  XSync (d, False);
  warten_auf_anzahl (n - 1);
}

/* der naechste normale Schreibtisch links davon (sonst rechts davon), -1 = keiner */
static long nachbar (long desk, Window ausser)
{
  long i; int n = anzahl ();
  for (i = desk - 1; i >= 0; i--) if (!ist_raum_desk (i, ausser)) return i;
  for (i = desk + 1; i < n; i++) if (!ist_raum_desk (i, ausser)) return i;
  return -1;
}

/* ---- Vollbild aus (oder Fenster ins Dock gelegt): zurueck auf den Schreibtisch davor ---- */
static void raus (int k, int fenster_da)
{
  Window w = raum[k].w;
  long desk = fenster_da ? zahl (w, a_desk, raum[k].desk) : raum[k].desk;
  long ziel = nachbar (desk, w), akt = zahl (root, a_akt, 0);
  XRectangle bs = raum[k].bs;
  int hat_bs = raum[k].hat_bs || (fenster_da && bildschirm_von (w, &bs));
  raum[k] = raum[--n_raum];
  if (fenster_da)
    {
      XDeleteProperty (d, w, a_raum);
      XDeleteProperty (d, w, a_raum_name);
    }
  if (ziel >= 0)
    {
      /* Fenster der anderen Bildschirme gehen mit zurueck, dann ist der Vollbild-Schreibtisch leer */
      if (hat_bs && mitnehmen (desk, ziel, w, &bs) > 0)
        warten_bis_leer (desk, fenster_da ? w : None);
      desk_entfernen (desk, ziel, fenster_da ? w : None);
      if (fenster_da && akt == desk && !hat_atom (w, a_zustand, a_versteckt))
        nachricht (w, a_aktiv, 2, CurrentTime, 0);
      XSync (d, False);
    }
  /* sonst: kein normaler Schreibtisch da, dieser wird einfach ein normaler */
  merken ();
}

static void beobachten (Window w)
{
  XSelectInput (d, w, PropertyChangeMask | StructureNotifyMask);
}

/* Fenster pruefen: soll es einen eigenen Schreibtisch haben, und hat es einen? */
static void pruefen (Window w)
{
  int k = raum_von (w);
  XWindowAttributes at;
  int soll;
  if (!XGetWindowAttributes (d, w, &at)) { if (k >= 0) raus (k, 0); return; }
  soll = hat_atom (w, a_zustand, a_vollbild) && !hat_atom (w, a_zustand, a_versteckt);
  if (k >= 0 && !soll) raus (k, 1);
  else if (k < 0 && soll && !datei_da ("kein-vollbild-schreibtisch") && !ausgenommen (w)) rein (w);
}

/* _NET_CLIENT_LIST hat sich geaendert: neue Fenster beobachten, verschwundene aufraeumen */
static void liste_neu (int erster)
{
  unsigned long *l, n, i, j;
  int k;
  n = liste_holen (root, a_liste, XA_WINDOW, &l);
  /* leere Liste: der Fenstermanager startet gerade neu (xfwm4 --replace, Absturz).  Dann nicht alle Vollbild-
   * Raeume abbauen und Schreibtische entfernen, waehrend keiner sie verwaltet; die naechste Liste raeumt auf. */
  if (n == 0)
    return;
  for (i = 0; i < n; i++)
    {
      for (j = 0; j < n_gesehen && gesehen[j] != l[i]; j++) ;
      if (j < n_gesehen) continue;
      beobachten (l[i]);
      if (erster)
        {
          /* nach einem Neustart des Dienstes: markierte Fenster wieder uebernehmen */
          if (zahl (l[i], a_raum, 0) == 1 && n_raum < MAX_RAUM)
            {
              if (hat_atom (l[i], a_zustand, a_vollbild))
                { raum[n_raum].w = l[i]; raum[n_raum].desk = zahl (l[i], a_desk, 0); n_raum++; }
              else
                { XDeleteProperty (d, l[i], a_raum); XDeleteProperty (d, l[i], a_raum_name); }
            }
        }
      else
        pruefen (l[i]);
    }
  /* geschlossene Fenster mit eigenem Schreibtisch */
  for (k = n_raum - 1; k >= 0; k--)
    {
      for (i = 0; i < n && l[i] != raum[k].w; i++) ;
      if (i == n) raus (k, 0);
    }
  if (gesehen) XFree (gesehen);
  gesehen = (Window *) l; n_gesehen = n;
}

/* Beim Anmelden: Vollbild-Schreibtische der letzten Sitzung, die leer geblieben sind, wieder weg.
 * xfwm4 merkt sich die Zahl der Schreibtische; ohne das stuende nach einem Absturz ein leerer zu viel da. */
static void aufraeumen_beim_start (void)
{
  char pfad[1024]; FILE *f; int alt = 0, n;
  const char *rt = getenv ("XDG_RUNTIME_DIR");
  if (n_raum || !rt) return;
  snprintf (pfad, sizeof pfad, "%s/boskoop-vollbild-raeume", rt);
  if (!(f = fopen (pfad, "r"))) return;
  if (fscanf (f, "%d", &alt) != 1) alt = 0;
  fclose (f);
  while (alt-- > 0 && (n = anzahl ()) > 1 && fenster_auf (n - 1, None) == 0)
    desk_entfernen (n - 1, n - 2, None);
}

int main (int argc, char **argv)
{
  (void) argc; (void) argv;
  if (!(d = XOpenDisplay (NULL))) { fprintf (stderr, "boskoop-vollbild-raum: kein Bildschirm\n"); return 1; }
  XSetErrorHandler (fehler_still);
  {
    const char *sp = getenv ("LC_ALL");
    if (!sp || !*sp) sp = getenv ("LC_MESSAGES");
    if (!sp || !*sp) sp = getenv ("LANG");
    if (sp && islower ((unsigned char) sp[0]) && islower ((unsigned char) sp[1])) snprintf (sprache, sizeof sprache, "%.2s", sp);
  }     /* Fenster koennen jederzeit verschwinden */
  root = DefaultRootWindow (d);
  a_liste = XInternAtom (d, "_NET_CLIENT_LIST", False);
  a_zustand = XInternAtom (d, "_NET_WM_STATE", False);
  a_vollbild = XInternAtom (d, "_NET_WM_STATE_FULLSCREEN", False);
  a_versteckt = XInternAtom (d, "_NET_WM_STATE_HIDDEN", False);
  a_oben = XInternAtom (d, "_NET_WM_STATE_ABOVE", False);
  a_klebt = XInternAtom (d, "_NET_WM_STATE_STICKY", False);
  a_typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE", False);
  a_normal = XInternAtom (d, "_NET_WM_WINDOW_TYPE_NORMAL", False);
  a_desk = XInternAtom (d, "_NET_WM_DESKTOP", False);
  a_anz = XInternAtom (d, "_NET_NUMBER_OF_DESKTOPS", False);
  a_akt = XInternAtom (d, "_NET_CURRENT_DESKTOP", False);
  a_aktiv = XInternAtom (d, "_NET_ACTIVE_WINDOW", False);
  a_raum = XInternAtom (d, "_BOSKOOP_VOLLBILD_RAUM", False);
  a_raum_name = XInternAtom (d, "_BOSKOOP_VOLLBILD_NAME", False);
  a_utf8 = XInternAtom (d, "UTF8_STRING", False);

  XSelectInput (d, root, PropertyChangeMask);
  liste_neu (1);
  aufraeumen_beim_start ();
  merken ();
  XFlush (d);
  for (;;)
    {
      XEvent e;
      XNextEvent (d, &e);
      if (e.type == PropertyNotify)
        {
          if (e.xproperty.window == root)
            {
              if (e.xproperty.atom == a_liste) liste_neu (0);
            }
          else if (e.xproperty.atom == a_zustand)
            pruefen (e.xproperty.window);
          else if (e.xproperty.atom == a_desk)
            {
              int k = raum_von (e.xproperty.window);
              if (k >= 0) raum[k].desk = zahl (e.xproperty.window, a_desk, raum[k].desk);
            }
        }
    }
}
