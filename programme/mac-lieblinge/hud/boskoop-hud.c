/* boskoop-hud: Lautstaerke, Helligkeit und Tastaturlicht wie am Mac aendern und als grosses
 * Kaestchen oben rechts unter der Menueleiste zeigen, wie in modernen macOS-Versionen (Name + Regler).
 *
 *   boskoop-hud lauter|leiser|stumm|heller|dunkler|tastatur-heller|tastatur-dunkler [fein]
 *   boskoop-hud spielen|vor|zurueck|stopp
 *   boskoop-hud sichtbar      (fast dunkles Display auf ein Viertel stellen, ohne Kaestchen)
 *
 * spielen/vor/zurueck/stopp (Tasten F7-F9): steuern den Player, der gerade spielt (Spotify, Brave, ...),
 * ueber MPRIS auf dem Sitzungs-Bus, wie die Wiedergabetasten am Mac. Ohne Kaestchen (der Mac zeigt
 * dafuer auch keins). Wer zuletzt gesteuert wurde, merkt sich $XDG_RUNTIME_DIR/boskoop-medien-zuletzt:
 * so bleibt ⏯ beim selben Player, auch wenn er gerade pausiert.
 * ⏮/⏭ kurz druecken = Lied wechseln, gedrueckt halten = im Lied spulen (wie am Mac). Die Tasten-
 * wiederholung startet boskoop-hud dabei immer wieder: solange eines spult (Sperrdatei), und kurz
 * danach, tun die weiteren nichts, sonst ginge es nach dem Loslassen doch noch Lieder weiter.
 *
 * Vorne eine Praesentation im Vollbild (Impress, Schaukasten): vor/zurueck blaettern darin.
 *
 * "fein" = Viertelschritte (am Mac ⇧⌥ + Taste). Laeuft nur kurz: das erste Aufrufen zeigt das Fenster,
 * weitere Tastendruecke gehen ueber einen Unix-Socket an dieses Fenster; 1,5 s nach dem letzten
 * Druck blendet es aus und beendet sich (kein Speicher im Hintergrund).
 * Ton ueber pactl (PipeWire/PulseAudio), Licht ueber logind SetBrightness (ohne Passwort).
 * Beim Aendern der Lautstaerke spielt boskoop-ton den Plopp (abschaltbar).
 * Zeichnet alles selbst (cairo), keine Apple-Grafiken.
 *
 * Bauen: cc -O2 -o boskoop-hud boskoop-hud.c $(pkg-config --cflags --libs x11 xrandr cairo cairo-xlib gio-2.0) -lXtst -lm
 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/XTest.h>
#include <X11/keysym.h>
#include <X11/XF86keysym.h>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <cairo.h>
#include <cairo-xlib.h>
#include <gio/gio.h>
#include <math.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <unistd.h>
#include <locale.h>
#include <libintl.h>
#define _(t) dgettext ("boskoop", t)

#define SCHRITTE 16
#define ZEIGEN_MS 1500
#define AUSBLENDEN_MS 300

enum art { TON, LICHT, TASTATUR };

static struct {
  Display *dpy;
  Window win;
  Visual *visual;
  int tiefe, argb;
  int x, y, breite, hoehe;
  double skala;
  int dunkel;
  enum art art;
  double wert;          /* 0..1 */
  int stumm;
  double deckkraft;
} h;

/* ------------------------------------------------------------------ Hilfen */
static long
jetzt_ms (void)
{
  struct timeval tv;
  gettimeofday (&tv, NULL);
  return tv.tv_sec * 1000L + tv.tv_usec / 1000;
}

static char *
befehl (const char *cmd)
{
  gchar *aus = NULL;
  if (!g_spawn_command_line_sync (cmd, &aus, NULL, NULL, NULL)) return NULL;
  return aus;
}

static void
socket_pfad (char *p, size_t n)
{
  const char *r = getenv ("XDG_RUNTIME_DIR");
  if (r && *r) snprintf (p, n, "%s/boskoop-hud", r);
  else snprintf (p, n, "/tmp/boskoop-hud-%d", (int) getuid ());
}

/* ------------------------------------------------------------------ Ton */
static double
ton_lesen (int *stumm)
{
  char *v = befehl ("pactl get-sink-volume @DEFAULT_SINK@");
  char *m = befehl ("pactl get-sink-mute @DEFAULT_SINK@");
  double w = 0;
  if (v)
    {
      char *p = strchr (v, '%');
      if (p)
        {
          while (p > v && (p[-1] >= '0' && p[-1] <= '9')) p--;
          w = atoi (p) / 100.0;
        }
    }
  *stumm = m && (strstr (m, "yes") || strstr (m, "ja"));
  g_free (v);
  g_free (m);
  return w;
}

static void
ton_aendern (int richtung, int fein)
{
  int stumm;
  double w = ton_lesen (&stumm);
  if (richtung == 0)
    {
      g_spawn_command_line_sync ("pactl set-sink-mute @DEFAULT_SINK@ toggle", NULL, NULL, NULL, NULL);
      h.wert = w;
      h.stumm = !stumm;
      return;
    }
  double schritt = 1.0 / SCHRITTE / (fein ? 4 : 1);
  /* auf das Raster runden, dann einen Schritt weiter (wie am Mac) */
  double n = round (w / schritt) + richtung;
  w = CLAMP (n * schritt, 0, 1);
  gchar *c = g_strdup_printf ("pactl set-sink-volume @DEFAULT_SINK@ %d%%", (int) lround (w * 100));
  g_spawn_command_line_sync (c, NULL, NULL, NULL, NULL);
  g_free (c);
  if (richtung > 0 && stumm)
    g_spawn_command_line_sync ("pactl set-sink-mute @DEFAULT_SINK@ 0", NULL, NULL, NULL, NULL), stumm = 0;
  h.wert = w;
  h.stumm = stumm || w <= 0;
}

/* Plopp wie am Mac (abschaltbar: boskoop-ton --einstellen lautstaerke aus) */
static void
ton_feedback (void)
{
  if (h.stumm) return;
  gchar *argv[] = { "boskoop-ton", "audio-volume-change", NULL };
  g_spawn_async (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                 NULL, NULL, NULL, NULL);
}

/* ------------------------------------------------------------------ Licht */
static gchar *
licht_suchen (const char *klasse, int *max, int *wert, const char *bevorzugt)
{
  gchar *d = g_build_filename ("/sys/class", klasse, NULL);
  GDir *dir = g_dir_open (d, 0, NULL);
  const char *n;
  gchar *gefunden = NULL;
  int bester = -1;
  while (dir && (n = g_dir_read_name (dir)))
    {
      if (bevorzugt && !strstr (n, bevorzugt)) continue;
      gchar *tf = g_build_filename (d, n, "type", NULL), *typ = NULL;
      g_file_get_contents (tf, &typ, NULL, NULL);
      int rang = !typ ? 1 : g_str_has_prefix (typ, "firmware") ? 3 : g_str_has_prefix (typ, "platform") ? 2 : 1;
      if (rang > bester) { g_free (gefunden); gefunden = g_strdup (n); bester = rang; }
      g_free (tf); g_free (typ);
    }
  if (dir) g_dir_close (dir);
  *max = 0;
  if (gefunden)
    {
      gchar *f = g_build_filename (d, gefunden, "max_brightness", NULL), *t = NULL;
      if (g_file_get_contents (f, &t, NULL, NULL)) *max = atoi (t);
      g_free (f); g_free (t);
      f = g_build_filename (d, gefunden, "brightness", NULL); t = NULL;
      if (g_file_get_contents (f, &t, NULL, NULL)) *wert = atoi (t);
      g_free (f); g_free (t);
      if (*max <= 0) { g_free (gefunden); gefunden = NULL; }
    }
  g_free (d);
  return gefunden;
}

static int
licht_aendern (const char *klasse, const char *bevorzugt, int richtung, int fein)
{
  int max = 0, wert = 0;
  gchar *name = licht_suchen (klasse, &max, &wert, bevorzugt);
  if (!name) return 0;
  double schritt = 1.0 / SCHRITTE / (fein ? 4 : 1);
  double w = (double) wert / max;
  double n = round (w / schritt) + richtung;
  w = CLAMP (n * schritt, 0, 1);
  int roh = (int) lround (w * max);
  /* Wie am Mac: die unterste Stufe der Tasten schaltet das Licht ganz aus (heller holt es zurueck).
   * Nur der Regler im Kontrollzentrum bleibt bei mindestens 1 %. */
  GDBusConnection *sys = g_bus_get_sync (G_BUS_TYPE_SYSTEM, NULL, NULL);
  if (sys)
    {
      GVariant *r = g_dbus_connection_call_sync (sys, "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                                                 "org.freedesktop.login1.Session", "SetBrightness",
                                                 g_variant_new ("(ssu)", klasse, name, (guint32) roh),
                                                 NULL, 0, 2000, NULL, NULL);
      if (r) g_variant_unref (r);
      g_object_unref (sys);
    }
  g_free (name);
  h.wert = w;
  h.stumm = 0;
  return 1;
}

/* ------------------------------------------------------------------ Wiedergabetasten (MPRIS) */
#define MPRIS "org.mpris.MediaPlayer2."

static char *
status_lesen (GDBusConnection *c, const char *name)
{
  GVariant *r = g_dbus_connection_call_sync (c, name, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties",
      "Get", g_variant_new ("(ss)", "org.mpris.MediaPlayer2.Player", "PlaybackStatus"), G_VARIANT_TYPE ("(v)"),
      G_DBUS_CALL_FLAGS_NONE, 400, NULL, NULL);
  if (!r) return NULL;
  GVariant *v = NULL;
  g_variant_get (r, "(v)", &v);
  char *s = g_variant_is_of_type (v, G_VARIANT_TYPE_STRING) ? g_variant_dup_string (v, NULL) : NULL;
  g_variant_unref (v);
  g_variant_unref (r);
  return s;
}

/* ist die Taste gerade unten? (auch waehrend der Tastenwiederholung)  k2: dieselbe Taste der Apple-Fernbedienung,
 * die der Kern als "Browser vor/zurueck" meldet */
static int
taste_unten (Display *d, KeyCode k, KeyCode k2)
{
  char m[32];
  XQueryKeymap (d, m);
  return ((k && (m[k / 8] >> (k % 8)) & 1) || (k2 && (m[k2 / 8] >> (k2 % 8)) & 1));
}

/* Laeuft vorne eine Praesentation oder Diashow im Vollbild (Impress, Schaukasten, Dokumentenbetrachter)? Dann blaettern
 * vor/zurueck darin, wie am Mac, statt die Musik im Hintergrund zu wechseln (auch von der Apple-Fernbedienung). */
static int
praesentation_blaettern (int richtung)
{
  static const char *klassen[] = { "soffice", "libreoffice-impress", "boskoop-vorschau", "xreader", "evince", NULL };
  Display *d = XOpenDisplay (NULL);
  if (!d) return 0;
  Atom t; int f, ja = 0; unsigned long n = 0, rest; unsigned char *p = NULL;
  Window w = None;
  if (XGetWindowProperty (d, DefaultRootWindow (d), XInternAtom (d, "_NET_ACTIVE_WINDOW", False), 0, 1, False, XA_WINDOW,
                          &t, &f, &n, &rest, &p) == Success && p)
    { if (n && f == 32) w = (Window) *(unsigned long *) p; XFree (p); }
  if (w)
    {
      Atom voll = XInternAtom (d, "_NET_WM_STATE_FULLSCREEN", False);
      int vollbild = 0;
      p = NULL; n = 0;
      if (XGetWindowProperty (d, w, XInternAtom (d, "_NET_WM_STATE", False), 0, 32, False, XA_ATOM, &t, &f, &n, &rest, &p)
          == Success && p)
        { for (unsigned long i = 0; f == 32 && i < n; i++) if (((unsigned long *) p)[i] == voll) vollbild = 1; XFree (p); }
      XClassHint k = { NULL, NULL };
      if (vollbild && XGetClassHint (d, w, &k))
        {
          for (int i = 0; klassen[i]; i++)
            if ((k.res_name && !strcasecmp (k.res_name, klassen[i])) || (k.res_class && !strcasecmp (k.res_class, klassen[i])))
              ja = 1;
          if (k.res_name) XFree (k.res_name);
          if (k.res_class) XFree (k.res_class);
        }
    }
  KeyCode kc = XKeysymToKeycode (d, richtung > 0 ? XK_Right : XK_Left);
  if (ja && kc)
    {
      XTestFakeKeyEvent (d, kc, True, 0);
      XTestFakeKeyEvent (d, kc, False, 0);
      XSync (d, False);
    }
  XCloseDisplay (d);
  return ja && kc;
}

#define HALTEN_MS 350      /* laenger gedrueckt = spulen */
#define SPUL_TAKT_MS 200
#define NACH_SPULEN_MS 700 /* so lange nach dem Spulen werden Wiederholungen verschluckt */

static int
medien (const char *was)
{
  const char *methode = !strcmp (was, "spielen") ? "PlayPause" : !strcmp (was, "vor") ? "Next"
                      : !strcmp (was, "zurueck") ? "Previous" : !strcmp (was, "stopp") ? "Stop" : NULL;
  if (!methode) return -1;
  int richtung = !strcmp (methode, "Next") ? 1 : !strcmp (methode, "Previous") ? -1 : 0;
  const char *rtd = getenv ("XDG_RUNTIME_DIR");
  char *gespult = g_strdup_printf ("%s/boskoop-medien-gespult", rtd && *rtd ? rtd : g_get_tmp_dir ());
  if (richtung)
    {
      char *sp = g_strdup_printf ("%s/boskoop-medien.sperre", rtd && *rtd ? rtd : g_get_tmp_dir ());
      int f = open (sp, O_CREAT | O_RDWR | O_CLOEXEC, 0600);
      g_free (sp);
      /* ein anderes boskoop-hud kuemmert sich schon um diese Taste (spult gerade) */
      if (f >= 0 && flock (f, LOCK_EX | LOCK_NB) < 0) { g_free (gespult); return 0; }
      /* gerade fertig gespult: das ist nur noch eine Wiederholung vom Halten */
      struct stat st;
      if (!stat (gespult, &st) && jetzt_ms () - (st.st_mtim.tv_sec * 1000L + st.st_mtim.tv_nsec / 1000000) < NACH_SPULEN_MS)
        { g_free (gespult); return 0; }
      /* die Sperre bleibt bis zum Ende des Prozesses (f wird nicht geschlossen) */
      if (praesentation_blaettern (richtung)) { g_free (gespult); return 0; }
    }
  GDBusConnection *c = g_bus_get_sync (G_BUS_TYPE_SESSION, NULL, NULL);
  if (!c) return 1;
  GVariant *r = g_dbus_connection_call_sync (c, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
      "ListNames", NULL, G_VARIANT_TYPE ("(as)"), G_DBUS_CALL_FLAGS_NONE, 1000, NULL, NULL);
  if (!r) return 1;

  const char *rt = getenv ("XDG_RUNTIME_DIR");
  char *merk = g_strdup_printf ("%s/boskoop-medien-zuletzt", rt && *rt ? rt : g_get_tmp_dir ());
  char *zuletzt = NULL;
  if (g_file_get_contents (merk, &zuletzt, NULL, NULL)) g_strstrip (zuletzt);

  /* Wahl wie am Mac: wer spielt (bei mehreren der zuletzt gesteuerte), sonst der zuletzt gesteuerte,
   * sonst einer, der pausiert ist, sonst Spotify, sonst irgendeiner. */
  char *spielt = NULL, *pausiert = NULL, *spotify = NULL, *erster = NULL;
  int zuletzt_da = 0;
  GVariantIter *it;
  const char *n;
  g_variant_get (r, "(as)", &it);
  while (g_variant_iter_next (it, "&s", &n))
    {
      if (!g_str_has_prefix (n, MPRIS)) continue;
      char *st = status_lesen (c, n);
      if (!st) continue;
      int gleich = zuletzt && !strcmp (n, zuletzt);
      if (gleich) zuletzt_da = 1;
      if (!strcmp (st, "Playing") && (!spielt || gleich)) { g_free (spielt); spielt = g_strdup (n); }
      else if (!strcmp (st, "Paused") && !pausiert) pausiert = g_strdup (n);
      if (!spotify && strstr (n + strlen (MPRIS), "spotify")) spotify = g_strdup (n);
      if (!erster) erster = g_strdup (n);
      g_free (st);
    }
  g_variant_iter_free (it);
  g_variant_unref (r);

  const char *ziel = spielt ? spielt : zuletzt_da ? zuletzt : pausiert ? pausiert : spotify ? spotify : erster;
  int ok = 1;
  int gespult_hat = 0;
  if (ziel && richtung)
    {
      /* kurz oder lang? Waehrend HALTEN_MS nachsehen, ob die Taste noch unten ist. */
      Display *d = XOpenDisplay (NULL);
      KeyCode k = d ? XKeysymToKeycode (d, richtung > 0 ? XF86XK_AudioNext : XF86XK_AudioPrev) : 0;
      KeyCode k2 = d ? XKeysymToKeycode (d, richtung > 0 ? XF86XK_Forward : XF86XK_Back) : 0;
      long anfang = jetzt_ms ();
      int lang = k || k2;
      while (lang && jetzt_ms () - anfang < HALTEN_MS)
        {
          if (!taste_unten (d, k, k2)) lang = 0;
          else usleep (15000);
        }
      /* lang: spulen, solange gehalten; je laenger, desto schneller (2 s, dann 5 s, dann 10 s je Takt) */
      while (lang && taste_unten (d, k, k2))
        {
          long t = jetzt_ms () - anfang;
          gint64 us = (gint64) (t < 2000 ? 2 : t < 5000 ? 5 : 10) * 1000000 * richtung;
          GVariant *a = g_dbus_connection_call_sync (c, ziel, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player",
              "Seek", g_variant_new ("(x)", us), NULL, G_DBUS_CALL_FLAGS_NONE, 1000, NULL, NULL);
          if (!a) break;   /* Player kann nicht spulen: dann wie ein kurzer Druck */
          g_variant_unref (a);
          gespult_hat = 1;
          usleep (SPUL_TAKT_MS * 1000);
        }
      if (d) XCloseDisplay (d);
      if (gespult_hat)
        {
          ok = 0;
          g_file_set_contents (merk, ziel, -1, NULL);
          g_file_set_contents (gespult, "", 0, NULL);
        }
    }
  if (ziel && !gespult_hat)
    {
      GVariant *a = g_dbus_connection_call_sync (c, ziel, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player",
          methode, NULL, NULL, G_DBUS_CALL_FLAGS_NONE, 1000, NULL, NULL);
      if (a) { g_variant_unref (a); ok = 0; g_file_set_contents (merk, ziel, -1, NULL); }
    }
  g_free (gespult);
  g_free (spielt); g_free (pausiert); g_free (spotify); g_free (erster); g_free (zuletzt); g_free (merk);
  g_object_unref (c);
  return ok;
}

/* ------------------------------------------------------------------ Befehl ausfuehren */
static int
ausfuehren (const char *was, int fein)
{
  if (!strcmp (was, "lauter")) { h.art = TON; ton_aendern (+1, fein); ton_feedback (); }
  else if (!strcmp (was, "leiser")) { h.art = TON; ton_aendern (-1, fein); ton_feedback (); }
  else if (!strcmp (was, "stumm")) { h.art = TON; ton_aendern (0, fein); }
  else if (!strcmp (was, "heller")) { h.art = LICHT; return licht_aendern ("backlight", NULL, +1, fein); }
  else if (!strcmp (was, "dunkler")) { h.art = LICHT; return licht_aendern ("backlight", NULL, -1, fein); }
  else if (!strcmp (was, "tastatur-heller")) { h.art = TASTATUR; return licht_aendern ("leds", "kbd_backlight", +1, fein); }
  else if (!strcmp (was, "tastatur-dunkler")) { h.art = TASTATUR; return licht_aendern ("leds", "kbd_backlight", -1, fein); }
  else return 0;
  return 1;
}

/* "sichtbar" (Ausschaltknopf in der Sperre): ein fast dunkles Display auf mindestens ein Viertel stellen.
 * Ohne Kaestchen; ist es hell genug, passiert nichts. */
static int
licht_sichtbar (void)
{
  int max = 0, wert = 0;
  gchar *name = licht_suchen ("backlight", &max, &wert, NULL);
  if (!name) return 1;
  g_free (name);
  /* bis zur vierten von 16 Stufen; das Ende der Schleife haengt nicht davon ab, ob das Setzen klappt */
  for (int i = (int) round ((double) wert / max * SCHRITTE); i < SCHRITTE / 4; i++)
    if (!licht_aendern ("backlight", NULL, +1, 0)) return 1;
  return 0;
}

/* ------------------------------------------------------------------ Zeichnen */
static void
rund_rechteck (cairo_t *cr, double x, double y, double b, double hh, double r)
{
  cairo_new_sub_path (cr);
  cairo_arc (cr, x + b - r, y + r, r, -M_PI / 2, 0);
  cairo_arc (cr, x + b - r, y + hh - r, r, 0, M_PI / 2);
  cairo_arc (cr, x + r, y + hh - r, r, M_PI / 2, M_PI);
  cairo_arc (cr, x + r, y + r, r, M_PI, 3 * M_PI / 2);
  cairo_close_path (cr);
}

static void
lautsprecher (cairo_t *cr, double cx, double cy, double s)
{
  /* Korb + Trichter */
  cairo_move_to (cr, cx - 0.42 * s, cy - 0.14 * s);
  cairo_line_to (cr, cx - 0.24 * s, cy - 0.14 * s);
  cairo_line_to (cr, cx - 0.02 * s, cy - 0.34 * s);
  cairo_line_to (cr, cx - 0.02 * s, cy + 0.34 * s);
  cairo_line_to (cr, cx - 0.24 * s, cy + 0.14 * s);
  cairo_line_to (cr, cx - 0.42 * s, cy + 0.14 * s);
  cairo_close_path (cr);
  cairo_fill (cr);
  int wellen = h.stumm ? 0 : h.wert <= 0 ? 0 : h.wert < 0.34 ? 1 : h.wert < 0.67 ? 2 : 3;
  cairo_set_line_width (cr, 0.055 * s);
  cairo_set_line_cap (cr, CAIRO_LINE_CAP_ROUND);
  for (int i = 1; i <= 3; i++)
    {
      double r = (0.06 + 0.12 * i) * s;
      cairo_save (cr);
      if (i > wellen) cairo_set_source_rgba (cr, h.dunkel ? 1 : 0, h.dunkel ? 1 : 0, h.dunkel ? 1 : 0, 0.18);
      cairo_new_sub_path (cr);
      cairo_arc (cr, cx + 0.02 * s, cy, r, -M_PI / 4.2, M_PI / 4.2);
      cairo_stroke (cr);
      cairo_restore (cr);
    }
}

static void
sonne (cairo_t *cr, double cx, double cy, double s, int klein)
{
  double r = (klein ? 0.12 : 0.16) * s;
  cairo_arc (cr, cx, cy, r, 0, 2 * M_PI);
  cairo_fill (cr);
  cairo_set_line_width (cr, 0.075 * s);
  cairo_set_line_cap (cr, CAIRO_LINE_CAP_ROUND);
  for (int i = 0; i < 8; i++)
    {
      double a = i * M_PI / 4;
      double r1 = r + 0.08 * s, r2 = r + (klein ? 0.15 : 0.2) * s;
      cairo_move_to (cr, cx + cos (a) * r1, cy + sin (a) * r1);
      cairo_line_to (cr, cx + cos (a) * r2, cy + sin (a) * r2);
    }
  cairo_stroke (cr);
}

static void
tastatur (cairo_t *cr, double cx, double cy, double s)
{
  /* Tastaturlicht: kleiner Halbkreis-Strahler ueber einer flachen Taste */
  rund_rechteck (cr, cx - 0.34 * s, cy + 0.14 * s, 0.68 * s, 0.16 * s, 0.04 * s);
  cairo_fill (cr);
  cairo_set_line_width (cr, 0.05 * s);
  cairo_set_line_cap (cr, CAIRO_LINE_CAP_ROUND);
  for (int i = 0; i < 5; i++)
    {
      double a = M_PI + M_PI * (i + 0.5) / 5;
      cairo_move_to (cr, cx + cos (a) * 0.1 * s, cy + 0.02 * s + sin (a) * 0.1 * s);
      cairo_line_to (cr, cx + cos (a) * 0.3 * s, cy + 0.02 * s + sin (a) * 0.3 * s);
    }
  cairo_stroke (cr);
}

static void
zeichnen (void)
{
  int B = h.breite, H = h.hoehe;
  double k = h.skala;
  cairo_surface_t *sf = cairo_xlib_surface_create (h.dpy, h.win, h.visual, B, H);
  cairo_t *cr = cairo_create (sf);
  cairo_set_operator (cr, CAIRO_OPERATOR_SOURCE);
  cairo_set_source_rgba (cr, 0, 0, 0, 0);
  cairo_paint (cr);
  cairo_set_operator (cr, CAIRO_OPERATOR_OVER);
  double a = h.deckkraft;

  /* Kaestchen wie ein Modul im Kontrollzentrum */
  if (h.argb) rund_rechteck (cr, 0.5, 0.5, B - 1, H - 1, 16 * k);
  else cairo_rectangle (cr, 0, 0, B, H);
  if (h.dunkel) cairo_set_source_rgba (cr, 0.17, 0.17, 0.18, a);
  else cairo_set_source_rgba (cr, 0.97, 0.97, 0.97, a);
  cairo_fill_preserve (cr);
  cairo_set_line_width (cr, 1);
  cairo_set_source_rgba (cr, h.dunkel ? 1 : 0, h.dunkel ? 1 : 0, h.dunkel ? 1 : 0, 0.12 * a);
  cairo_stroke (cr);

  double f = h.dunkel ? 1 : 0;
  /* Titel */
  const char *titel = h.art == TON ? _("Ton") : h.art == LICHT ? _("Bildschirm") : _("Tastaturbeleuchtung");
  cairo_select_font_face (cr, "Inter", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_BOLD);
  cairo_set_font_size (cr, 12.5 * k);
  cairo_set_source_rgba (cr, f, f, f, 0.88 * a);
  cairo_move_to (cr, 14 * k, 24 * k);
  cairo_show_text (cr, titel);

  /* Regler: Pille mit Fuellung, Symbol links in der Pille */
  double rx = 14 * k, ry = 36 * k, rb = B - 28 * k, rh = 24 * k, r = rh / 2;
  rund_rechteck (cr, rx, ry, rb, rh, r);
  cairo_set_source_rgba (cr, f, f, f, (h.dunkel ? 0.16 : 0.10) * a);
  cairo_fill (cr);
  double w = h.stumm ? 0 : h.wert;
  double fb = rh + (rb - rh) * w;            /* nie schmaler als ein Kreis, wie am Mac */
  cairo_save (cr);
  rund_rechteck (cr, rx, ry, rb, rh, r);
  cairo_clip (cr);
  rund_rechteck (cr, rx, ry, fb, rh, r);
  cairo_set_source_rgba (cr, 1, 1, 1, (h.dunkel ? 0.92 : 1) * a);
  cairo_fill_preserve (cr);
  if (!h.dunkel)
    {
      cairo_set_source_rgba (cr, 0, 0, 0, 0.10 * a);
      cairo_set_line_width (cr, 1);
      cairo_stroke (cr);
    }
  else cairo_new_path (cr);
  cairo_restore (cr);
  /* Symbol in der Pille (immer dunkel auf der hellen Fuellung) */
  cairo_set_source_rgba (cr, 0.25, 0.25, 0.27, 0.95 * a);
  double s = rh * 0.95, cx = rx + r + 1 * k, cy = ry + r;
  int alt_dunkel = h.dunkel;
  h.dunkel = 0;                               /* Wellen-Schatten fuer helle Flaeche */
  if (h.art == TON) lautsprecher (cr, cx + 0.12 * s, cy, s);
  else if (h.art == LICHT) sonne (cr, cx, cy, s, 0);
  else tastatur (cr, cx, cy - 0.04 * s, s * 0.9);
  h.dunkel = alt_dunkel;

  cairo_destroy (cr);
  cairo_surface_destroy (sf);
  XFlush (h.dpy);
}

/* ------------------------------------------------------------------ Fenster */
/* Wie GTK: Fensterfaktor (GDK_SCALE oder Xfce xsettings WindowScalingFactor)
   mal Xft.dpi/96. Bei Xfce mit 2-fach-Skalierung bleibt Xft.dpi 96. */
static int
fensterfaktor_lesen (void)
{
  const char *e = g_getenv ("GDK_SCALE");
  if (e && atoi (e) >= 1) return atoi (e);
  gchar *f = g_build_filename (g_get_user_config_dir (), "xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", NULL), *t = NULL;
  int w = 1;
  if (g_file_get_contents (f, &t, NULL, NULL))
    {
      char *p = strstr (t, "name=\"WindowScalingFactor\"");
      if (p)
        {
          char *v = strstr (p, "value=\"");
          char *ende = strchr (p, '>');
          if (v && ende && v < ende && atoi (v + 7) >= 1) w = atoi (v + 7);
        }
    }
  g_free (t);
  g_free (f);
  return w;
}

static double
skala_lesen (Display *d)
{
  double dpi = 96;
  char *rm = XResourceManagerString (d);
  if (rm)
    {
      char *p = strstr (rm, "Xft.dpi:");
      if (p && atof (p + 8) >= 96) dpi = atof (p + 8);
    }
  return fensterfaktor_lesen () * dpi / 96.0;
}

static int
dunkel_lesen (void)
{
  gchar *f = g_build_filename (g_get_user_config_dir (), "xfce4/xfconf/xfce-perchannel-xml/xsettings.xml", NULL), *t = NULL;
  int d = 0;
  if (g_file_get_contents (f, &t, NULL, NULL))
    {
      char *p = strstr (t, "name=\"ThemeName\"");
      if (p)
        {
          char *e = strstr (p, "/>");
          gchar *z = g_ascii_strdown (p, e ? e - p : 120);
          d = strstr (z, "dark") != NULL;
          g_free (z);
        }
    }
  g_free (f); g_free (t);
  return d;
}

static void
fenster_machen (void)
{
  Display *d = h.dpy;
  int scr = DefaultScreen (d);
  Window root = RootWindow (d, scr);
  /* Bildschirm mit der Maus (sonst der erste) */
  int mx = 0, my = 0, bx = 0, by = 0, bb = DisplayWidth (d, scr), bh = DisplayHeight (d, scr);
  Window w1, w2; int wx, wy; unsigned int mm;
  XQueryPointer (d, root, &w1, &w2, &mx, &my, &wx, &wy, &mm);
  XRRScreenResources *res = XRRGetScreenResourcesCurrent (d, root);
  for (int i = 0; res && i < res->ncrtc; i++)
    {
      XRRCrtcInfo *c = XRRGetCrtcInfo (d, res, res->crtcs[i]);
      if (c && c->mode && mx >= c->x && mx < c->x + (int) c->width && my >= c->y && my < c->y + (int) c->height)
        { bx = c->x; by = c->y; bb = c->width; bh = c->height; }
      if (c) XRRFreeCrtcInfo (c);
    }
  if (res) XRRFreeScreenResources (res);

  h.skala = skala_lesen (d);
  h.breite = (int) lround (300 * h.skala);
  h.hoehe = (int) lround (72 * h.skala);
  /* oben rechts unter der Menueleiste (Arbeitsbereich ohne Leiste), wie in modernen macOS-Versionen */
  int oben = by;
  Atom wa = XInternAtom (d, "_NET_WORKAREA", True), t; int fmt; unsigned long n, rest; unsigned char *dat = NULL;
  if (wa != None && XGetWindowProperty (d, root, wa, 0, 4, False, XA_CARDINAL, &t, &fmt, &n, &rest, &dat) == Success
      && dat && n >= 4)
    {
      long *v = (long *) dat;
      if (v[1] > oben && v[1] < by + bh / 4) oben = (int) v[1];
    }
  if (dat) XFree (dat);
  int abstand = (int) lround (8 * h.skala);
  h.x = bx + bb - h.breite - abstand;
  h.y = oben + abstand;

  /* durchsichtig nur mit Fenstereffekten (Compositor) */
  char sel[32];
  snprintf (sel, sizeof sel, "_NET_WM_CM_S%d", scr);
  int compositor = XGetSelectionOwner (d, XInternAtom (d, sel, False)) != None;
  XVisualInfo vi;
  XSetWindowAttributes at = { 0 };
  unsigned long maske = CWOverrideRedirect | CWBackPixel | CWBorderPixel;
  at.override_redirect = True;
  if (compositor && XMatchVisualInfo (d, scr, 32, TrueColor, &vi))
    {
      h.visual = vi.visual; h.tiefe = 32; h.argb = 1;
      at.colormap = XCreateColormap (d, root, vi.visual, AllocNone);
      maske |= CWColormap;
    }
  else
    {
      h.visual = DefaultVisual (d, scr); h.tiefe = DefaultDepth (d, scr); h.argb = 0;
    }
  h.win = XCreateWindow (d, root, h.x, h.y, h.breite, h.hoehe, 0, h.tiefe, InputOutput, h.visual, maske, &at);
  /* Klicks gehen durch (leere Eingabeflaeche waere XShape; das Fenster ist nur kurz da, also reicht das) */
  Atom typ = XInternAtom (d, "_NET_WM_WINDOW_TYPE", False), osd = XInternAtom (d, "_NET_WM_WINDOW_TYPE_NOTIFICATION", False);
  XChangeProperty (d, h.win, typ, XA_ATOM, 32, PropModeReplace, (unsigned char *) &osd, 1);
  XStoreName (d, h.win, "boskoop-hud");
  XSelectInput (d, h.win, ExposureMask);
  XMapRaised (d, h.win);
  XFlush (d);
}

/* ------------------------------------------------------------------ main */
int
main (int argc, char **argv)
{
  if (argc < 2)
    {
      fprintf (stderr, "boskoop-hud lauter|leiser|stumm|heller|dunkler|tastatur-heller|tastatur-dunkler [fein]\n"
                       "boskoop-hud spielen|vor|zurueck|stopp\n");
      return 2;
    }
  int m = medien (argv[1]);
  if (m >= 0) return m;
  if (!strcmp (argv[1], "sichtbar")) return licht_sichtbar ();
  int fein = argc > 2 && !strcmp (argv[2], "fein");
  setlocale (LC_ALL, "");
  bindtextdomain ("boskoop", getenv ("BOSKOOP_LOCALEDIR") ? getenv ("BOSKOOP_LOCALEDIR") : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  char pfad[100];
  socket_pfad (pfad, sizeof pfad);
  struct sockaddr_un adr = { .sun_family = AF_UNIX };
  snprintf (adr.sun_path, sizeof adr.sun_path, "%s", pfad);

  /* Laeuft schon ein Fenster? Dann nur den Befehl schicken. */
  int s = socket (AF_UNIX, SOCK_DGRAM, 0);
  char nachricht[64];
  snprintf (nachricht, sizeof nachricht, "%s %d", argv[1], fein);
  if (sendto (s, nachricht, strlen (nachricht), 0, (struct sockaddr *) &adr, sizeof adr) >= 0) return 0;
  unlink (pfad);
  if (bind (s, (struct sockaddr *) &adr, sizeof adr) < 0) s = -1;

  if (!ausfuehren (argv[1], fein)) { if (s >= 0) unlink (pfad); return 1; }
  h.dpy = XOpenDisplay (NULL);
  if (!h.dpy) { if (s >= 0) unlink (pfad); return 0; }
  h.dunkel = dunkel_lesen ();
  h.deckkraft = 1;
  fenster_machen ();
  zeichnen ();

  long ende = jetzt_ms () + ZEIGEN_MS;
  for (;;)
    {
      long n = jetzt_ms ();
      if (n >= ende + AUSBLENDEN_MS) break;
      double neu = n < ende ? 1 : 1 - (double) (n - ende) / AUSBLENDEN_MS;
      if (fabs (neu - h.deckkraft) > 0.001) { h.deckkraft = neu; zeichnen (); }
      struct pollfd p[2] = { { ConnectionNumber (h.dpy), POLLIN, 0 }, { s, POLLIN, 0 } };
      int warten = n < ende ? (int) (ende - n) : 16;
      poll (p, s >= 0 ? 2 : 1, warten);
      while (XPending (h.dpy))
        {
          XEvent e;
          XNextEvent (h.dpy, &e);
          if (e.type == Expose) zeichnen ();
        }
      if (s >= 0 && (p[1].revents & POLLIN))
        {
          char b[64] = { 0 };
          ssize_t l = recv (s, b, sizeof b - 1, 0);
          if (l > 0)
            {
              char was[48] = { 0 }; int f = 0;
              sscanf (b, "%47s %d", was, &f);
              if (ausfuehren (was, f))
                {
                  h.deckkraft = 1;
                  ende = jetzt_ms () + ZEIGEN_MS;
                  zeichnen ();
                }
            }
        }
    }
  if (s >= 0) { close (s); unlink (pfad); }
  XDestroyWindow (h.dpy, h.win);
  XCloseDisplay (h.dpy);
  return 0;
}
