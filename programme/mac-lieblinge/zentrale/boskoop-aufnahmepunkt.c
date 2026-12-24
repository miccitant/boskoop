/* boskoop-aufnahmepunkt: zeigt wie am Mac mit einem farbigen Punkt, ob Kamera oder Mikrofon benutzt werden.
 *   gruen   = Kamera oder Mikrofon sind gerade an
 *   orange  = eines war kuerzlich an (bis man das Kontrollzentrum oeffnet, hoechstens eine Stunde)
 * Der Punkt erscheint am Symbol des Kontrollzentrums oben rechts (Icon= im Starter der Leiste) und im
 * Kontrollzentrum selbst (liest den Zustand aus $XDG_RUNTIME_DIR/boskoop-aufnahmepunkt.zustand).
 *
 * Kostet im Ruhezustand nichts: Kamera ueber inotify (Oeffnen/Schliessen von /dev/video*), Mikrofon ueber
 * die Ereignisse des Tonsystems (libpulse, auch mit PipeWire). Nur bei einem Ereignis wird kurz nachgesehen.
 * Laeuft einmal je Konto (Autostart). Aus: ~/.config/boskoop/kein-aufnahmepunkt.
 *   boskoop-aufnahmepunkt            im Hintergrund laufen
 *   boskoop-aufnahmepunkt --status   einmal nachsehen und ausgeben (zum Pruefen)
 * Bauen: cc -O2 boskoop-aufnahmepunkt.c $(pkg-config --cflags --libs gio-2.0 libpulse-mainloop-glib) */
#include <gio/gio.h>
#include <glib/gstdio.h>
#include <glib-unix.h>
#include <pulse/pulseaudio.h>
#include <pulse/glib-mainloop.h>
#include <sys/inotify.h>
#include <sys/file.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <time.h>

#define ORANGE_SEKUNDEN 3600   /* so lange bleibt der orange Punkt hoechstens, wenn man nicht nachsieht */
#define WARTEN_MS 400          /* kurzes Oeffnen (Geraete abfragen, Pegel) zaehlt nicht */

typedef struct {
  GPtrArray *jetzt;   /* Programmnamen, die gerade aufnehmen */
  gchar *zuletzt;     /* wer zuletzt (fuer "kuerzlich") */
  gint64 ende;        /* wann zuletzt beendet (Sekunden), 0 = laeuft oder nie */
} Geraet;

static Geraet kamera, mikro;
static gchar *zustand_datei, *gesehen_datei;
static gint64 gesehen;            /* wann das Kontrollzentrum zuletzt offen war */
static int ino = -1;
static guint kamera_timer, mikro_timer, orange_timer;
static pa_glib_mainloop *pa_loop;
static pa_context *pa_ctx;
static GHashTable *quelle_ist_monitor;   /* Index einer Quelle -> Monitor eines Ausgangs? */
static GPtrArray *mikro_neu;
static gboolean nur_status;
static GMainLoop *schleife;
static const char *geraete = "/dev";      /* zum Pruefen: BOSKOOP_AUFNAHME_DEV */
static gchar *video_vorne;               /* "/dev/video" */
static GHashTable *app_namen;            /* Programmdatei -> Anzeigename (aus den .desktop-Dateien) */

/* ---------- Namen ---------- */
static const char *
schoener_name (const char *bin)
{
  if (!bin || !*bin) return NULL;
  if (!app_namen)
    {
      app_namen = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, g_free);
      GList *alle = g_app_info_get_all ();
      for (GList *l = alle; l; l = l->next)
        {
          const char *exe = g_app_info_get_executable (l->data);
          const char *n = g_app_info_get_display_name (l->data);
          if (exe && n)
            {
              gchar *b = g_path_get_basename (exe);
              if (!g_hash_table_contains (app_namen, b)) g_hash_table_insert (app_namen, b, g_strdup (n));
              else g_free (b);
            }
        }
      g_list_free_full (alle, g_object_unref);
    }
  const char *n = g_hash_table_lookup (app_namen, bin);
  return n ? n : bin;
}

static void
dazu (GPtrArray *a, const char *name)
{
  for (guint i = 0; i < a->len; i++)
    if (!g_strcmp0 (a->pdata[i], name)) return;
  g_ptr_array_add (a, g_strdup (name));
}

/* ---------- Zustand schreiben, Punkt setzen ---------- */
static const char *
farbe (void)
{
  if (kamera.jetzt->len || mikro.jetzt->len) return "gruen";
  gint64 jetzt = g_get_real_time () / G_USEC_PER_SEC;
  gint64 e = MAX (kamera.ende, mikro.ende);
  if (e > 0 && e > gesehen && jetzt - e < ORANGE_SEKUNDEN) return "orange";
  return "aus";
}

/* Starter des Kontrollzentrums in der Leiste (~/.config/xfce4/panel/launcher-N/NAME.desktop): Icon= tauschen.
 * Die Leiste beobachtet diese Ordner und laedt eine geaenderte Datei sofort neu. */
static void
leiste_symbol (const char *f)
{
  const char *soll = !strcmp (f, "gruen") ? "boskoop-kontrollzentrum-gruen"
                   : !strcmp (f, "orange") ? "boskoop-kontrollzentrum-orange" : "boskoop-kontrollzentrum";
  gchar *wurzel = g_build_filename (g_get_user_config_dir (), "xfce4", "panel", NULL);
  GDir *d = g_dir_open (wurzel, 0, NULL);
  const char *n;
  while (d && (n = g_dir_read_name (d)))
    {
      if (!g_str_has_prefix (n, "launcher-")) continue;
      gchar *ord = g_build_filename (wurzel, n, NULL);
      GDir *d2 = g_dir_open (ord, 0, NULL);
      const char *m;
      while (d2 && (m = g_dir_read_name (d2)))
        {
          if (!g_str_has_suffix (m, ".desktop")) continue;
          gchar *p = g_build_filename (ord, m, NULL);
          GKeyFile *k = g_key_file_new ();
          if (g_key_file_load_from_file (k, p, G_KEY_FILE_KEEP_COMMENTS | G_KEY_FILE_KEEP_TRANSLATIONS, NULL))
            {
              gchar *exec = g_key_file_get_string (k, "Desktop Entry", "Exec", NULL);
              gchar *icon = g_key_file_get_string (k, "Desktop Entry", "Icon", NULL);
              gboolean unseres = exec && g_str_has_prefix (exec, "boskoop-kontrollzentrum") && !strstr (exec, "--")
                                 && icon && g_str_has_prefix (icon, "boskoop-kontrollzentrum");
              if (unseres && strcmp (icon, soll))
                {
                  g_key_file_set_string (k, "Desktop Entry", "Icon", soll);
                  g_key_file_save_to_file (k, p, NULL);
                }
              g_free (exec);
              g_free (icon);
            }
          g_key_file_free (k);
          g_free (p);
        }
      if (d2) g_dir_close (d2);
      g_free (ord);
    }
  if (d) g_dir_close (d);
  g_free (wurzel);
}

static gboolean orange_vorbei (gpointer u);

static void
geraet_schreiben (GString *s, const char *gruppe, Geraet *g)
{
  g_string_append_printf (s, "[%s]\njetzt=", gruppe);
  for (guint i = 0; i < g->jetzt->len; i++)
    g_string_append_printf (s, "%s%s", i ? ";" : "", (char *) g->jetzt->pdata[i]);
  g_string_append_printf (s, "\nzuletzt=%s\nende=%" G_GINT64_FORMAT "\n\n", g->zuletzt ? g->zuletzt : "", g->ende);
}

static void
melden (void)
{
  const char *f = farbe ();
  GString *s = g_string_new ("");
  g_string_append_printf (s, "[punkt]\nfarbe=%s\n\n", f);
  geraet_schreiben (s, "kamera", &kamera);
  geraet_schreiben (s, "mikrofon", &mikro);
  if (nur_status) { fputs (s->str, stdout); g_string_free (s, TRUE); return; }
  gchar *alt = NULL;
  if (!g_file_get_contents (zustand_datei, &alt, NULL, NULL) || strcmp (alt, s->str))
    g_file_set_contents (zustand_datei, s->str, -1, NULL);
  g_free (alt);
  g_string_free (s, TRUE);
  leiste_symbol (f);
  /* orange erlischt nach einer Stunde von selbst */
  if (orange_timer) { g_source_remove (orange_timer); orange_timer = 0; }
  if (!strcmp (f, "orange"))
    {
      gint64 rest = MAX (kamera.ende, mikro.ende) + ORANGE_SEKUNDEN - g_get_real_time () / G_USEC_PER_SEC;
      orange_timer = g_timeout_add_seconds (MAX (rest, 1) + 1, orange_vorbei, NULL);
    }
}

static gboolean
orange_vorbei (gpointer u)
{
  (void) u;
  orange_timer = 0;
  melden ();
  return G_SOURCE_REMOVE;
}

/* neuer Stand eines Geraets: merkt sich Ende und wer zuletzt */
static gboolean
uebernehmen (Geraet *g, GPtrArray *neu)
{
  gboolean anders = neu->len != g->jetzt->len;
  for (guint i = 0; !anders && i < neu->len; i++)
    anders = g_strcmp0 (neu->pdata[i], g->jetzt->pdata[i]) != 0;
  if (!anders) { g_ptr_array_unref (neu); return FALSE; }
  if (neu->len)
    {
      g_free (g->zuletzt);
      g->zuletzt = g_strdup (neu->pdata[0]);
      g->ende = 0;
    }
  else if (g->jetzt->len)
    g->ende = g_get_real_time () / G_USEC_PER_SEC;
  g_ptr_array_unref (g->jetzt);
  g->jetzt = neu;
  return TRUE;
}

/* ---------- Kamera: wer hat /dev/video* offen? ---------- */
static GPtrArray *
kamera_nutzer (void)
{
  GPtrArray *a = g_ptr_array_new_with_free_func (g_free);
  DIR *p = opendir ("/proc");
  struct dirent *e;
  uid_t ich = getuid ();
  while (p && (e = readdir (p)))
    {
      if (e->d_name[0] < '1' || e->d_name[0] > '9') continue;
      char pfad[300];
      snprintf (pfad, sizeof pfad, "/proc/%s/fd", e->d_name);
      GStatBuf st;
      if (g_stat (pfad, &st) || st.st_uid != ich) continue;   /* nur eigene Programme sind lesbar */
      DIR *fd = opendir (pfad);
      struct dirent *f;
      gboolean hat = FALSE;
      while (fd && !hat && (f = readdir (fd)))
        {
          char l[600], ziel[300];
          snprintf (l, sizeof l, "%s/%s", pfad, f->d_name);
          ssize_t n = readlink (l, ziel, sizeof ziel - 1);
          if (n > 0) { ziel[n] = 0; hat = g_str_has_prefix (ziel, video_vorne); }
        }
      if (fd) closedir (fd);
      if (!hat) continue;
      gchar *comm = NULL;
      snprintf (pfad, sizeof pfad, "/proc/%s/comm", e->d_name);
      if (g_file_get_contents (pfad, &comm, NULL, NULL))
        {
          g_strstrip (comm);
          /* PipeWire/WirePlumber reichen die Kamera nur weiter: dann ohne Programmnamen */
          const char *n = (!strcmp (comm, "pipewire") || !strcmp (comm, "wireplumber")) ? "" : schoener_name (comm);
          dazu (a, n);
        }
      g_free (comm);
    }
  if (p) closedir (p);
  return a;
}

static gboolean
kamera_pruefen (gpointer u)
{
  (void) u;
  kamera_timer = 0;
  if (uebernehmen (&kamera, kamera_nutzer ())) melden ();
  return G_SOURCE_REMOVE;
}

static void
kamera_spaeter (void)
{
  if (kamera_timer) g_source_remove (kamera_timer);
  kamera_timer = g_timeout_add (WARTEN_MS, kamera_pruefen, NULL);
}

static void
video_beobachten (const char *name)
{
  gchar *p = g_build_filename (geraete, name, NULL);
  inotify_add_watch (ino, p, IN_OPEN | IN_CLOSE);
  g_free (p);
}

static gboolean
inotify_lesen (gint fd, GIOCondition c, gpointer u)
{
  (void) c; (void) u;
  char puffer[4096] __attribute__ ((aligned (__alignof__ (struct inotify_event))));
  ssize_t n = read (fd, puffer, sizeof puffer);
  for (char *z = puffer; n > 0 && z < puffer + n;)
    {
      struct inotify_event *e = (struct inotify_event *) z;
      /* neue Kamera (Treiber nach dem Aufwachen neu geladen): auch beobachten */
      if ((e->mask & IN_CREATE) && e->len && g_str_has_prefix (e->name, "video"))
        video_beobachten (e->name);
      z += sizeof *e + e->len;
    }
  kamera_spaeter ();
  return G_SOURCE_CONTINUE;
}

static void
kamera_start (void)
{
  ino = inotify_init1 (IN_NONBLOCK | IN_CLOEXEC);
  if (ino < 0) return;
  inotify_add_watch (ino, geraete, IN_CREATE | IN_DELETE | IN_ONLYDIR);
  GDir *d = g_dir_open (geraete, 0, NULL);
  const char *n;
  while (d && (n = g_dir_read_name (d)))
    if (g_str_has_prefix (n, "video")) video_beobachten (n);
  if (d) g_dir_close (d);
  g_unix_fd_add (ino, G_IO_IN, inotify_lesen, NULL);
}

/* ---------- Mikrofon: Aufnahmen im Tonsystem ---------- */
static gboolean
wahr (const char *v)
{
  return v && (!g_ascii_strcasecmp (v, "true") || !strcmp (v, "1") || !g_ascii_strcasecmp (v, "yes"));
}

static void pa_verbinden (void);

static void
aufnahme_info (pa_context *c, const pa_source_output_info *i, int eol, void *u)
{
  (void) c; (void) u;
  if (eol)
    {
      if (mikro_neu && uebernehmen (&mikro, mikro_neu) && !nur_status) melden ();
      mikro_neu = NULL;
      if (nur_status) g_main_loop_quit (schleife);
      return;
    }
  if (!mikro_neu || i->corked) return;
  pa_proplist *p = i->proplist;
  /* nur Pegelanzeigen, Mithoeren eines Ausgangs, virtuelle Weichen (Loopback, Filter): kein Mikrofon */
  if (g_hash_table_contains (quelle_ist_monitor, GUINT_TO_POINTER (i->source + 1))) return;
  if (wahr (pa_proplist_gets (p, "resample.peaks")) || wahr (pa_proplist_gets (p, "stream.monitor"))
      || wahr (pa_proplist_gets (p, "stream.capture.sink")) || wahr (pa_proplist_gets (p, "node.virtual"))
      || pa_proplist_gets (p, "node.link-group"))
    return;
  if (i->resample_method && !strcmp (i->resample_method, "peaks")) return;
  const char *id = pa_proplist_gets (p, "application.id");
  const char *bin = pa_proplist_gets (p, "application.process.binary");
  const char *name = pa_proplist_gets (p, "application.name");
  if ((id && !strcmp (id, "org.PulseAudio.pavucontrol")) || (bin && !strcmp (bin, "pavucontrol"))) return;
  const char *zeigen = name && *name ? name : schoener_name (bin);
  dazu (mikro_neu, zeigen ? zeigen : "");
}

static void
quelle_info (pa_context *c, const pa_source_info *i, int eol, void *u)
{
  (void) u;
  if (!eol)
    {
      if (i->monitor_of_sink != PA_INVALID_INDEX)
        g_hash_table_add (quelle_ist_monitor, GUINT_TO_POINTER (i->index + 1));
      return;
    }
  if (mikro_neu) g_ptr_array_unref (mikro_neu);
  mikro_neu = g_ptr_array_new_with_free_func (g_free);
  pa_operation *o = pa_context_get_source_output_info_list (c, aufnahme_info, NULL);
  if (o) pa_operation_unref (o);
}

static gboolean
mikro_pruefen (gpointer u)
{
  (void) u;
  mikro_timer = 0;
  if (!pa_ctx || pa_context_get_state (pa_ctx) != PA_CONTEXT_READY) return G_SOURCE_REMOVE;
  g_hash_table_remove_all (quelle_ist_monitor);
  pa_operation *o = pa_context_get_source_info_list (pa_ctx, quelle_info, NULL);
  if (o) pa_operation_unref (o);
  return G_SOURCE_REMOVE;
}

static void
mikro_spaeter (void)
{
  if (mikro_timer) g_source_remove (mikro_timer);
  mikro_timer = g_timeout_add (WARTEN_MS, mikro_pruefen, NULL);
}

static void
pa_ereignis (pa_context *c, pa_subscription_event_type_t t, uint32_t idx, void *u)
{
  (void) c; (void) t; (void) idx; (void) u;
  mikro_spaeter ();
}

static gboolean
pa_nochmal (gpointer u)
{
  (void) u;
  pa_verbinden ();
  return G_SOURCE_REMOVE;
}

static void
pa_zustand (pa_context *c, void *u)
{
  (void) u;
  switch (pa_context_get_state (c))
    {
    case PA_CONTEXT_READY:
      pa_context_set_subscribe_callback (c, pa_ereignis, NULL);
      pa_operation_unref (pa_context_subscribe (c, PA_SUBSCRIPTION_MASK_SOURCE_OUTPUT | PA_SUBSCRIPTION_MASK_SOURCE, NULL, NULL));
      if (nur_status) mikro_pruefen (NULL); else mikro_spaeter ();
      break;
    case PA_CONTEXT_FAILED:
    case PA_CONTEXT_TERMINATED:
      if (nur_status) { g_main_loop_quit (schleife); break; }
      /* Tonsystem neu gestartet: Aufnahmen sind vorbei, in ein paar Sekunden neu verbinden */
      if (uebernehmen (&mikro, g_ptr_array_new_with_free_func (g_free))) melden ();
      pa_context_unref (pa_ctx);
      pa_ctx = NULL;
      g_timeout_add_seconds (3, pa_nochmal, NULL);
      break;
    default:
      break;
    }
}

static void
pa_verbinden (void)
{
  pa_proplist *p = pa_proplist_new ();
  pa_proplist_sets (p, PA_PROP_APPLICATION_NAME, "boskoop-aufnahmepunkt");
  pa_proplist_sets (p, PA_PROP_APPLICATION_ID, "at.macfixer.boskoop.aufnahmepunkt");
  pa_ctx = pa_context_new_with_proplist (pa_glib_mainloop_get_api (pa_loop), "boskoop-aufnahmepunkt", p);
  pa_proplist_free (p);
  pa_context_set_state_callback (pa_ctx, pa_zustand, NULL);
  if (pa_context_connect (pa_ctx, NULL, PA_CONTEXT_NOFAIL, NULL) < 0 && nur_status)
    g_main_loop_quit (schleife);
}

/* ---------- Kontrollzentrum war offen: orange ist gesehen ---------- */
static void
gesehen_lesen (void)
{
  GStatBuf st;
  if (!g_stat (gesehen_datei, &st)) gesehen = st.st_mtime;
}

static void
gesehen_geaendert (GFileMonitor *m, GFile *f, GFile *o, GFileMonitorEvent e, gpointer u)
{
  (void) m; (void) f; (void) o; (void) u;
  if (e != G_FILE_MONITOR_EVENT_CHANGES_DONE_HINT && e != G_FILE_MONITOR_EVENT_CREATED
      && e != G_FILE_MONITOR_EVENT_ATTRIBUTE_CHANGED)
    return;
  gesehen_lesen ();
  melden ();
}

static gboolean
schluss (gpointer u)
{
  (void) u;
  g_main_loop_quit (schleife);
  return G_SOURCE_REMOVE;
}

static gboolean
beenden (gpointer u)
{
  (void) u;
  leiste_symbol ("aus");
  g_unlink (zustand_datei);
  g_main_loop_quit (schleife);
  return G_SOURCE_REMOVE;
}

int
main (int argc, char **argv)
{
  nur_status = argc > 1 && !strcmp (argv[1], "--status");
  if (g_getenv ("BOSKOOP_AUFNAHME_DEV")) geraete = g_getenv ("BOSKOOP_AUFNAHME_DEV");
  video_vorne = g_build_filename (geraete, "video", NULL);
  kamera.jetzt = g_ptr_array_new_with_free_func (g_free);
  mikro.jetzt = g_ptr_array_new_with_free_func (g_free);
  quelle_ist_monitor = g_hash_table_new (g_direct_hash, g_direct_equal);
  const char *rt = g_get_user_runtime_dir ();
  zustand_datei = g_build_filename (rt, "boskoop-aufnahmepunkt.zustand", NULL);
  gesehen_datei = g_build_filename (rt, "boskoop-aufnahmepunkt-gesehen", NULL);
  schleife = g_main_loop_new (NULL, FALSE);
  pa_loop = pa_glib_mainloop_new (NULL);

  if (nur_status)
    {
      uebernehmen (&kamera, kamera_nutzer ());
      pa_verbinden ();
      g_timeout_add_seconds (3, schluss, NULL);
      g_main_loop_run (schleife);
      melden ();
      return 0;
    }

  gchar *aus = g_build_filename (g_get_user_config_dir (), "boskoop", "kein-aufnahmepunkt", NULL);
  if (g_file_test (aus, G_FILE_TEST_EXISTS)) { leiste_symbol ("aus"); return 0; }
  g_free (aus);

  /* nur einmal je Konto */
  gchar *sperre = g_build_filename (rt, "boskoop-aufnahmepunkt.lock", NULL);
  int sf = open (sperre, O_RDWR | O_CREAT | O_CLOEXEC, 0600);
  if (sf < 0 || flock (sf, LOCK_EX | LOCK_NB)) return 0;

  gesehen_lesen ();
  GFileMonitor *gm = g_file_monitor_file (g_file_new_for_path (gesehen_datei), G_FILE_MONITOR_NONE, NULL, NULL);
  if (gm) g_signal_connect (gm, "changed", G_CALLBACK (gesehen_geaendert), NULL);

  kamera_start ();
  uebernehmen (&kamera, kamera_nutzer ());
  melden ();          /* auch: ein nach einem Absturz stehengebliebener Punkt geht weg */
  pa_verbinden ();
  g_unix_signal_add (SIGTERM, beenden, NULL);
  g_unix_signal_add (SIGINT, beenden, NULL);
  g_main_loop_run (schleife);
  return 0;
}
