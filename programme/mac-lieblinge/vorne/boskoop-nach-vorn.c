/* boskoop-nach-vorn: Programm starten und sein Fenster nach vorn holen, wie ein Klick im Dock am Mac.
 * Fuer alles, was aus einem Overlay oder Menue heraus ein Programm oeffnet (Kontrollzentrum, Menues oben
 * rechts): das Fenster soll vorn liegen und die Tastatur haben, auch wenn das Programm schon laeuft, in
 * einem anderen Schreibtisch liegt, im Dock abgelegt ist oder der Fenstermanager neue Fenster nicht von
 * selbst nach vorn laesst.
 *
 *   boskoop-nach-vorn [-e] [-k KLASSE] BEFEHL [ARGUMENTE …]
 *     -k KLASSE  Fensterklasse des Programms (WM_CLASS, Gross/Klein egal); ohne -k der Name des Befehls
 *     -e         nur ein Fenster: ist schon eines da, wird es nur nach vorn geholt und nichts gestartet
 *                (fuer Programme, die sonst ein zweites Mal aufgehen, z. B. LocalSend)
 *
 * Ablauf: vorhandenes Fenster sofort nach vorn; Befehl starten; auf ein neues Fenster der Klasse warten
 * und es nach vorn holen. Solange ein Programm erst laedt, zeigt der Mauszeiger "beschaeftigt"
 * (Startmeldung nach freedesktop.org, die der Fenstermanager anzeigt), damit der Klick nicht ins Leere
 * zu gehen scheint. Braucht nur Xlib.
 * Bauen: cc -O2 -o boskoop-nach-vorn boskoop-nach-vorn.c -lX11 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include <time.h>
#include <sys/select.h>
#include <sys/wait.h>

#define WARTEN_START 30.0   /* s: so lange darf ein Programm bis zum ersten Fenster brauchen (alte Macs, Flatpak) */
#define WARTEN_OFFEN 3.0    /* s: lief es schon, kommt ein weiteres Fenster (Dialog) schnell oder gar nicht */
#define WARTEN_ENDE  8.0    /* s: Befehl ist schon fertig (hat ein laufendes Programm angestossen) */

static Display *d;
static Window wurzel, helfer;
static Atom a_liste, a_stapel, a_aktiv, a_sn_anfang, a_sn;

static int
fehler_egal (Display *dpy, XErrorEvent *e)
{
  (void) dpy; (void) e;   /* ein Fenster kann zwischen Liste und Abfrage verschwinden */
  return 0;
}

static double
jetzt (void)
{
  struct timespec t;
  clock_gettime (CLOCK_MONOTONIC, &t);
  return t.tv_sec + t.tv_nsec / 1e9;
}

/* Zeit des X-Servers: die braucht der Fenstermanager, um zu wissen, dass der Wunsch frisch ist */
static Time
serverzeit (void)
{
  XEvent e;
  XSelectInput (d, helfer, PropertyChangeMask);
  XChangeProperty (d, helfer, XA_WM_NAME, XA_STRING, 8, PropModeAppend, (unsigned char *) "", 0);
  XWindowEvent (d, helfer, PropertyChangeMask, &e);
  return e.xproperty.time;
}

static int
passt (Window w, const char *klasse)
{
  XClassHint h = { NULL, NULL };
  int ja = 0;
  if (XGetClassHint (d, w, &h))
    ja = (h.res_name && !strcasecmp (h.res_name, klasse)) || (h.res_class && !strcasecmp (h.res_class, klasse));
  if (h.res_name) XFree (h.res_name);
  if (h.res_class) XFree (h.res_class);
  return ja;
}

/* verwaltete Fenster, unterstes zuerst */
static Window *
fenster_liste (unsigned long *n)
{
  Atom typ, a[2] = { a_stapel, a_liste };
  int format;
  unsigned long rest;
  unsigned char *daten = NULL;
  *n = 0;
  for (int i = 0; i < 2; i++)
    {
      if (XGetWindowProperty (d, wurzel, a[i], 0, 8192, False, XA_WINDOW, &typ, &format, n, &rest, &daten) == Success
          && daten && typ == XA_WINDOW && format == 32 && *n > 0)
        return (Window *) daten;
      if (daten) XFree (daten);
      daten = NULL;
      *n = 0;
    }
  return NULL;
}

/* oberstes Fenster der Klasse; mit "ohne" nur eines, das dort nicht vorkommt (also neu ist) */
static Window
fenster_suchen (const char *klasse, const Window *ohne, unsigned long n_ohne)
{
  unsigned long n;
  Window *l = fenster_liste (&n), gefunden = 0;
  for (unsigned long i = n; l && i-- > 0 && !gefunden; )
    {
      int alt = 0;
      for (unsigned long j = 0; j < n_ohne && !alt; j++) alt = ohne[j] == l[i];
      if (!alt && passt (l[i], klasse)) gefunden = l[i];
    }
  if (l) XFree (l);
  return gefunden;
}

/* alle Fenster der Klasse merken, um spaeter ein neues zu erkennen */
static Window *
fenster_merken (const char *klasse, unsigned long *n_aus)
{
  unsigned long n, m = 0;
  Window *l = fenster_liste (&n), *aus = calloc (n + 1, sizeof (Window));
  for (unsigned long i = 0; l && aus && i < n; i++)
    if (passt (l[i], klasse)) aus[m++] = l[i];
  if (l) XFree (l);
  *n_aus = aus ? m : 0;
  return aus;
}

/* Fenster nach vorn: Bitte an den Fenstermanager wie von Dock oder Fensterliste (Quelle 2). Die erfuellt er
 * immer, auch wenn er Programmen selbst das Vordraengen verbietet. Er holt das Fenster dabei aus dem Dock
 * zurueck und in den aktuellen Schreibtisch (je nach seiner Einstellung). */
static void
nach_vorn (Window w, Time zeit)
{
  XEvent e;
  memset (&e, 0, sizeof e);
  e.xclient.type = ClientMessage;
  e.xclient.window = w;
  e.xclient.message_type = a_aktiv;
  e.xclient.format = 32;
  e.xclient.data.l[0] = 2;
  e.xclient.data.l[1] = (long) zeit;
  XSendEvent (d, wurzel, False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
  XFlush (d);
}

/* Startmeldung (startup-notification): Text in 20-Byte-Stuecken an das Wurzelfenster */
static void
sn_senden (const char *text)
{
  XEvent e;
  size_t n = strlen (text) + 1;
  memset (&e, 0, sizeof e);
  e.xclient.type = ClientMessage;
  e.xclient.window = helfer;
  e.xclient.format = 8;
  e.xclient.message_type = a_sn_anfang;
  while (n > 0)
    {
      size_t k = n < 20 ? n : 20;
      memset (e.xclient.data.b, 0, 20);
      memcpy (e.xclient.data.b, text, k);
      XSendEvent (d, wurzel, False, PropertyChangeMask, &e);
      text += k;
      n -= k;
      e.xclient.message_type = a_sn;
    }
  XFlush (d);
}

int
main (int argc, char **argv)
{
  const char *klasse = NULL;
  int eins = 0, i = 1;
  for (; i < argc && argv[i][0] == '-'; i++)
    {
      if (!strcmp (argv[i], "-e")) eins = 1;
      else if (!strcmp (argv[i], "-k") && i + 1 < argc) klasse = argv[++i];
      else if (!strcmp (argv[i], "--")) { i++; break; }
      else break;
    }
  if (i >= argc)
    {
      fprintf (stderr, "boskoop-nach-vorn [-e] [-k KLASSE] BEFEHL [ARGUMENTE …]\n");
      return 2;
    }
  char **befehl = argv + i;
  if (!klasse)
    {
      const char *s = strrchr (befehl[0], '/');
      klasse = s ? s + 1 : befehl[0];
    }

  d = XOpenDisplay (NULL);
  if (!d)
    {
      /* ohne X (z. B. Wayland ohne XWayland): wenigstens starten */
      execvp (befehl[0], befehl);
      return 127;
    }
  XSetErrorHandler (fehler_egal);
  wurzel = DefaultRootWindow (d);
  helfer = XCreateSimpleWindow (d, wurzel, -10, -10, 1, 1, 0, 0, 0);
  a_liste = XInternAtom (d, "_NET_CLIENT_LIST", False);
  a_stapel = XInternAtom (d, "_NET_CLIENT_LIST_STACKING", False);
  a_aktiv = XInternAtom (d, "_NET_ACTIVE_WINDOW", False);
  a_sn_anfang = XInternAtom (d, "_NET_STARTUP_INFO_BEGIN", False);
  a_sn = XInternAtom (d, "_NET_STARTUP_INFO", False);
  XSelectInput (d, wurzel, PropertyChangeMask);
  Time zeit = serverzeit ();

  /* 1. schon offen? sofort nach vorn */
  unsigned long n_vorher;
  Window *vorher = fenster_merken (klasse, &n_vorher);
  Window da = fenster_suchen (klasse, NULL, 0);
  if (da)
    {
      nach_vorn (da, zeit);
      if (eins) return 0;
    }

  /* 2. Befehl starten; laedt das Programm erst, den Zeiger "beschaeftigt" zeigen */
  char kennung[256] = "", meldung[600], name[96];
  if (!da)
    {
      size_t k = 0;
      for (const char *p = klasse; *p && k < sizeof name - 1; p++)     /* nur harmlose Zeichen in die Meldung */
        name[k++] = ((*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') || *p == '.' || *p == '-') ? *p : '_';
      name[k] = 0;
      snprintf (kennung, sizeof kennung, "boskoop-nach-vorn/%s/%d-0-boskoop_TIME%lu", name, (int) getpid (), (unsigned long) zeit);
      snprintf (meldung, sizeof meldung, "new: ID=\"%s\" NAME=\"%s\" SCREEN=%d", kennung, name, DefaultScreen (d));
      sn_senden (meldung);
    }
  pid_t kind = fork ();
  if (kind == 0)
    {
      close (ConnectionNumber (d));
      if (*kennung) setenv ("DESKTOP_STARTUP_ID", kennung, 1);
      else unsetenv ("DESKTOP_STARTUP_ID");
      execvp (befehl[0], befehl);
      _exit (127);
    }

  /* 3. auf ein neues Fenster der Klasse warten und es nach vorn holen */
  double ende = jetzt () + (da ? WARTEN_OFFEN : WARTEN_START);
  int pruefen = 1, kind_fertig = kind < 0;
  for (;;)
    {
      while (XPending (d))
        {
          XEvent e;
          XNextEvent (d, &e);
          if (e.type == PropertyNotify && e.xproperty.window == wurzel
              && (e.xproperty.atom == a_liste || e.xproperty.atom == a_stapel))
            {
              pruefen = 1;
              zeit = e.xproperty.time;
            }
        }
      if (pruefen)
        {
          Window neu = fenster_suchen (klasse, vorher, n_vorher);
          pruefen = 0;
          if (neu) { nach_vorn (neu, zeit); break; }
        }
      if (!kind_fertig)
        {
          int st;
          if (waitpid (kind, &st, WNOHANG) == kind)
            {
              kind_fertig = 1;
              if (!WIFEXITED (st) || WEXITSTATUS (st) != 0) break;   /* Start missglueckt: nicht weiter warten */
              if (ende > jetzt () + WARTEN_ENDE) ende = jetzt () + WARTEN_ENDE;
            }
        }
      double rest = ende - jetzt ();
      if (rest <= 0) break;
      if (rest > 0.25) rest = 0.25;
      fd_set f;
      FD_ZERO (&f);
      FD_SET (ConnectionNumber (d), &f);
      struct timeval tv = { 0, (suseconds_t) (rest * 1e6) };
      select (ConnectionNumber (d) + 1, &f, NULL, NULL, &tv);
    }
  if (*kennung)
    {
      snprintf (meldung, sizeof meldung, "remove: ID=\"%s\"", kennung);
      sn_senden (meldung);
    }
  free (vorher);
  XCloseDisplay (d);
  return 0;
}
