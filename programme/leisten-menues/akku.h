/* boskoop: Akku-Menue. Ladestand gross, wie lange er noch reicht, Akku schonen (Ladelimit),
 * Energiemodus Leise / Ausgewogen / Power mit einem Klick, Temperatur und Luefter.
 * Liest UPower ueber D-Bus (meldet Aenderungen selbst) und den Modus aus /run/leise/modus.
 * Ersetzt das Batterie-Symbol der Energieverwaltung und das Leise/Power-Symbol. */
#pragma once
#include <gio/gio.h>
#include <glib/gstdio.h>
#include <stdlib.h>
#include "menue.h"

typedef struct {
  Teil teil;
  GDBusProxy *geraet, *upower;
  GFileMonitor *modus_wacht;
  gboolean vorhanden, am_netz;
  double prozent;
  guint32 zustand;
  gint64 bis_leer, bis_voll;
  char *upower_symbol;
  char *temp_datei, *luefter_datei;
  guint werte_id;
  GtkWidget *kopf_rechts, *gross, *info, *balken, *werte, *modi[3];
  gboolean wechselt;
} Akku;

static const char *AKKU_MODI[3] = { "leise", "ausgewogen", "power" };

static char *
datei_lesen (const char *p)
{
  char *s = NULL;
  if (!p || !g_file_get_contents (p, &s, NULL, NULL)) return NULL;
  return g_strstrip (s);
}

static int
akku_modus (void)
{
  const char *orte[] = { "/run/leise/modus", "/var/lib/leise/modus", NULL };
  for (int i = 0; orte[i]; i++)
    {
      char *m = datei_lesen (orte[i]);
      if (!m) continue;
      for (int k = 0; k < 3; k++)
        if (g_str_equal (m, AKKU_MODI[k])) { g_free (m); return k; }
      g_free (m);
    }
  return 1;
}

static gboolean
akku_modus_da (void)
{
  return g_file_test ("/usr/local/bin/leise", G_FILE_TEST_IS_EXECUTABLE);
}

/* Ladelimit (Akku schonen), 0 = aus/unbekannt */
static int
akku_limit (void)
{
  char *s = datei_lesen ("/run/akku-limit/status");
  gboolean ok = s && g_str_equal (s, "ok");
  g_free (s);
  if (!ok) return 0;
  char *v = datei_lesen ("/etc/akku-limit.conf");
  int l = v ? atoi (v) : 80;
  g_free (v);
  return (l >= 50 && l < 100) ? l : 0;
}

/* Temperatur- und Luefterdatei einmal suchen (applesmc TC0P, sonst coretemp Package) */
static void
akku_sensoren (Akku *a)
{
  GDir *d = g_dir_open ("/sys/class/hwmon", 0, NULL);
  if (!d) return;
  const char *n;
  GPtrArray *orte = g_ptr_array_new_with_free_func (g_free);
  while ((n = g_dir_read_name (d)))
    {
      g_ptr_array_add (orte, g_strdup_printf ("/sys/class/hwmon/%s", n));
      g_ptr_array_add (orte, g_strdup_printf ("/sys/class/hwmon/%s/device", n));
    }
  g_dir_close (d);
  for (guint i = 0; i < orte->len; i++)
    {
      const char *h = orte->pdata[i];
      char *np = g_strdup_printf ("%s/name", h), *name = datei_lesen (np);
      g_free (np);
      for (int k = 1; k < 40; k++)
        {
          char *lp = g_strdup_printf ("%s/temp%d_label", h, k), *l = datei_lesen (lp);
          g_free (lp);
          if (!l) continue;
          gboolean passt = (name && g_str_equal (name, "applesmc") && g_str_equal (l, "TC0P"))
                           || (!a->temp_datei && g_str_equal (l, "Package id 0"));
          if (passt)
            {
              g_free (a->temp_datei);
              a->temp_datei = g_strdup_printf ("%s/temp%d_input", h, k);
            }
          g_free (l);
        }
      char *f = g_strdup_printf ("%s/fan1_input", h);
      if (!a->luefter_datei && g_file_test (f, G_FILE_TEST_EXISTS)) a->luefter_datei = f;
      else g_free (f);
      g_free (name);
    }
  g_ptr_array_unref (orte);
}

/* Am Netzteil, kein Ladestrom, und der Akku ist deutlich unter dem, was er haben soll (Ladelimit, sonst 100 %):
 * Er laedt nicht, obwohl er muesste. UPower nennt das trotzdem "voll geladen", weil der Kernel bei Strom 0
 * "Full" meldet (MintBook 15.12.2026: 42 %, Stecker sass nicht richtig, LED dunkel).
 * Knapp unter dem Ziel ist Strom 0 normal: Der Mac laedt erst nach, wenn ein paar Prozent fehlen. */
#define AKKU_NACHLADEN_AB 7
static gboolean
akku_laedt_nicht (double prozent, guint32 zustand, gboolean am_netz, int limit)
{
  if (!am_netz || (zustand != 4 && zustand != 5)) return FALSE;
  return prozent < (limit ? limit : 100) - AKKU_NACHLADEN_AB;
}

/* Symbol nach Ladestand, ohne "geladen" und ohne Blitz (Stufen wie bei UPower) */
static const char *
akku_symbol_stand (double prozent)
{
  if (prozent < 10) return "battery-empty-symbolic";
  if (prozent < 30) return "battery-caution-symbolic";
  if (prozent < 60) return "battery-low-symbolic";
  if (prozent < 90) return "battery-good-symbolic";
  return "battery-full-symbolic";
}

static char *
dauer_text (gint64 s)
{
  int min = (int) (s / 60);
  if (min < 1) return g_strdup (_("weniger als 1 Min."));
  if (min < 60) return g_strdup_printf (_("%d Min."), min);
  return g_strdup_printf (_("%d Std. %d Min."), min / 60, min % 60);
}

/* Ehrliche Restlaufzeit wie in den Systemeinstellungen (restlaufzeit): nicht der springende Augenblickswert von
 * UPower, sondern der Durchschnittsverbrauch der letzten 30 Minuten im Akkubetrieb (sonst der letzten 3 Stunden),
 * aus upowers Verlauf /var/lib/upower/history-rate-MODELL-*.dat. So zeigen Menue und Einstellungen dasselbe.
 * 0 = kein Verlauf, dann bleibt UPowers Wert. */
static gint64
akku_bis_leer_schnitt (double energie_wh)
{
  if (energie_wh <= 0) return 0;
  char *modell = NULL;
  GDir *ps = g_dir_open ("/sys/class/power_supply", 0, NULL);
  const char *n;
  while (ps && !modell && (n = g_dir_read_name (ps)))
    if (g_str_has_prefix (n, "BAT"))
      {
        char *p = g_strdup_printf ("/sys/class/power_supply/%s/model_name", n);
        modell = datei_lesen (p);
        g_free (p);
      }
  if (ps) g_dir_close (ps);
  if (!modell) return 0;
  g_strdelimit (modell, " \t", '_');
  char *anfang = g_strdup_printf ("history-rate-%s", modell);
  char *datei = NULL;
  gint64 neuest = 0;
  GDir *d = g_dir_open ("/var/lib/upower", 0, NULL);
  while (d && (n = g_dir_read_name (d)))
    if (g_str_has_prefix (n, anfang) && g_str_has_suffix (n, ".dat"))
      {
        char *p = g_build_filename ("/var/lib/upower", n, NULL);
        GStatBuf st;
        if (g_stat (p, &st) == 0 && st.st_mtime > neuest) { neuest = st.st_mtime; g_free (datei); datei = p; }
        else g_free (p);
      }
  if (d) g_dir_close (d);
  g_free (anfang); g_free (modell);
  char *inhalt = NULL;
  gint64 erg = 0;
  if (datei && g_file_get_contents (datei, &inhalt, NULL, NULL))
    {
      gint64 jetzt = g_get_real_time () / G_USEC_PER_SEC;
      char **z = g_strsplit (inhalt, "\n", -1);
      for (int fenster = 0; fenster < 2 && !erg; fenster++)
        {
          gint64 seit = jetzt - (fenster ? 3 * 3600 : 1800);
          double summe = 0;
          int anzahl = 0;
          for (int i = 0; z[i]; i++)
            {
              char **t = g_strsplit_set (z[i], " \t", -1);
              if (g_strv_length (t) >= 3 && g_ascii_strtoll (t[0], NULL, 10) >= seit && g_str_equal (t[2], "discharging"))
                {
                  g_strdelimit (t[1], ",", '.');     /* upower schreibt je nach Sprache 49,0 */
                  double r = g_ascii_strtod (t[1], NULL);
                  if (r > 0.3) { summe += r; anzahl++; }
                }
              g_strfreev (t);
            }
          if (anzahl >= 4) erg = (gint64) (energie_wh / (summe / anzahl) * 3600);
        }
      g_strfreev (z);
    }
  g_free (inhalt); g_free (datei);
  return erg;
}

/* ---------- Werte lesen ---------- */
static void
akku_lesen (Akku *a)
{
  a->vorhanden = FALSE;
  if (a->upower)
    {
      GVariant *v = g_dbus_proxy_get_cached_property (a->upower, "OnBattery");
      if (v) { a->am_netz = !g_variant_get_boolean (v); g_variant_unref (v); }
    }
  if (!a->geraet) return;
  GVariant *v;
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "IsPresent"))) { a->vorhanden = g_variant_get_boolean (v); g_variant_unref (v); }
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "Percentage"))) { a->prozent = g_variant_get_double (v); g_variant_unref (v); }
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "State"))) { a->zustand = g_variant_get_uint32 (v); g_variant_unref (v); }
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "TimeToEmpty"))) { a->bis_leer = g_variant_get_int64 (v); g_variant_unref (v); }
  if (a->bis_leer > 0 && (v = g_dbus_proxy_get_cached_property (a->geraet, "Energy")))
    {
      gint64 schnitt = akku_bis_leer_schnitt (g_variant_get_double (v));
      if (schnitt > 0) a->bis_leer = schnitt;
      g_variant_unref (v);
    }
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "TimeToFull"))) { a->bis_voll = g_variant_get_int64 (v); g_variant_unref (v); }
  if ((v = g_dbus_proxy_get_cached_property (a->geraet, "IconName")))
    {
      g_free (a->upower_symbol);
      a->upower_symbol = g_variant_dup_string (v, NULL);
      g_variant_unref (v);
    }
#ifdef PROBE
  /* Probe: Zustand vorgeben, z. B. BOSKOOP_AKKU_PROBE="42 4 1" = 42 %, UPower-Zustand 4, am Netzteil */
  const char *vor = g_getenv ("BOSKOOP_AKKU_PROBE");
  int z = 0, netz = 0;
  if (vor && sscanf (vor, "%lf %d %d", &a->prozent, &z, &netz) == 3)
    {
      a->vorhanden = TRUE;
      a->zustand = (guint32) z;
      a->am_netz = netz != 0;
    }
#endif
}

/* ---------- Menue fuellen ---------- */
static gboolean
akku_balken_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  Akku *a = u;
  double b = gtk_widget_get_allocated_width (w), h = gtk_widget_get_allocated_height (w);
  int n = 20, voll = (int) lround (a->prozent / 100.0 * n);
  double gap = 2, pad = 2, sb = (b - 2 * pad - (n - 1) * gap) / n;
  cairo_rectangle (cr, 0, 0, b, h);
  cairo_set_source_rgba (cr, 1, 1, 1, 0.08);
  cairo_fill (cr);
  for (int i = 0; i < n; i++)
    {
      cairo_rectangle (cr, pad + i * (sb + gap), pad, sb, h - 2 * pad);
      if (i < voll)
        {
          if (a->prozent <= 10) cairo_set_source_rgb (cr, 0.92, 0.33, 0.27);
          else if (a->prozent <= 20) cairo_set_source_rgb (cr, 0.96, 0.66, 0.20);
          else cairo_set_source_rgb (cr, 0.37, 0.77, 0.42);
        }
      else cairo_set_source_rgba (cr, 1, 1, 1, 0.06);
      cairo_fill (cr);
    }
  return FALSE;
}

static gboolean
akku_werte_zeigen (gpointer u)
{
  Akku *a = u;
  if (!a->werte) { a->werte_id = 0; return G_SOURCE_REMOVE; }
  char *t = datei_lesen (a->temp_datei), *r = datei_lesen (a->luefter_datei);
  GString *s = g_string_new (NULL);
  if (t) g_string_append_printf (s, "%d °C", (int) lround (atoi (t) / 1000.0));
  if (r)
    {
      int u_min = (int) (lround (atoi (r) / 100.0) * 100);
      if (s->len) g_string_append (s, "   ·   ");
      g_string_append_printf (s, _("Lüfter %d U/min"), u_min);
    }
  gtk_label_set_text (GTK_LABEL (a->werte), s->str);
  gtk_widget_set_visible (a->werte, s->len > 0);
  g_string_free (s, TRUE);
  g_free (t); g_free (r);
  return G_SOURCE_CONTINUE;
}

static void
akku_menue_aktualisieren (Akku *a)
{
  if (!a->teil.menue.fenster) return;
  if (a->kopf_rechts)
    gtk_label_set_text (GTK_LABEL (a->kopf_rechts), a->vorhanden ? (a->am_netz ? _("Netzteil") : _("Akku")) : "");
  if (a->gross)
    {
      char p[16];
      g_snprintf (p, sizeof p, "%d %%", (int) lround (a->prozent));
      gtk_label_set_text (GTK_LABEL (a->gross), p);
    }
  if (a->info)
    {
      int lim = akku_limit ();
      char *z1 = NULL, *d;
      gboolean stockt = akku_laedt_nicht (a->prozent, a->zustand, a->am_netz, lim);
      if (stockt)
        z1 = g_strdup (_("Lädt nicht\nSitzt der Stecker richtig?"));
      else switch (a->zustand)
        {
        case 1: /* laedt */
          d = a->bis_voll > 0 ? dauer_text (a->bis_voll) : NULL;
          z1 = d ? g_strdup_printf (_("Lädt · voll in etwa %s"), d) : g_strdup (_("Lädt"));
          g_free (d);
          break;
        case 2: case 6: /* entlaedt */
          d = a->bis_leer > 0 ? dauer_text (a->bis_leer) : NULL;
          z1 = d ? g_strdup_printf (_("Reicht noch etwa %s"), d) : g_strdup (_("Läuft mit Akku"));
          g_free (d);
          break;
        case 4: z1 = g_strdup (_("Voll geladen")); break;
        case 5: z1 = g_strdup (lim ? _("Lädt gerade nicht, um den Akku zu schonen") : _("Lädt gerade nicht")); break;
        default: z1 = g_strdup (a->am_netz ? _("Am Netzteil") : ""); break;
        }
      char *z = lim && a->zustand != 5 && !stockt ? g_strdup_printf (_("%s\nLädt nur bis %d %% (Akku schonen)"), z1, lim) : g_strdup (z1);
      gtk_label_set_text (GTK_LABEL (a->info), z);
      g_free (z); g_free (z1);
    }
  if (a->balken) gtk_widget_queue_draw (a->balken);
  int m = akku_modus ();
  for (int i = 0; i < 3; i++)
    if (a->modi[i])
      {
        GtkWidget *k = g_object_get_data (G_OBJECT (a->modi[i]), "kachel");
        g_object_set_data (G_OBJECT (k), "an", GINT_TO_POINTER (i == m));
        GtkStyleContext *c = gtk_widget_get_style_context (a->modi[i]);
        if (i == m) gtk_style_context_add_class (c, "an"); else gtk_style_context_remove_class (c, "an");
        gtk_widget_queue_draw (a->modi[i]);
      }
}

static void
akku_wechsel_fertig (GPid pid, gint status, gpointer u)
{
  (void) status;
  Akku *a = u;
  g_spawn_close_pid (pid);
  a->wechselt = FALSE;
  akku_menue_aktualisieren (a);
  teil_neu (&a->teil);
}

static void
akku_modus_klick (GtkButton *b, gpointer u)
{
  Akku *a = u;
  int i = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (b), "modus"));
  if (a->wechselt || i == akku_modus ()) return;
  char *argv[] = { "pkexec", "/usr/local/bin/leise", (char *) AKKU_MODI[i], NULL };
  GPid pid;
  if (g_spawn_async (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_DO_NOT_REAP_CHILD
                     | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, &pid, NULL))
    {
      a->wechselt = TRUE;
      g_child_watch_add (pid, akku_wechsel_fertig, a);
    }
}

static void
akku_einstellungen (GtkButton *b, gpointer u)
{
  (void) b;
  Akku *a = u;
  gchar *e = g_find_program_in_path ("boskoop-einstellungen");
  menue_starten (&a->teil.menue, e ? "boskoop-einstellungen batterie" : "xfce4-power-manager-settings");
  g_free (e);
}

static void
akku_menue_zu (gpointer u)
{
  Akku *a = u;
  a->kopf_rechts = a->gross = a->info = a->balken = a->werte = NULL;
  for (int i = 0; i < 3; i++) a->modi[i] = NULL;
  if (a->werte_id) { g_source_remove (a->werte_id); a->werte_id = 0; }
}

static const char *MODUS_SYMBOL[3] = { "blatt", "waage", "blitz" };

static void
akku_menue_oeffnen (Akku *a, GtkWidget *anker)
{
  Menue *m = &a->teil.menue;
  m->anker = anker;
  m->zu = akku_menue_zu;
  m->daten = a;
  menue_neu (m);
  akku_lesen (a);
  menue_kopf (m, a->vorhanden ? _("Akku") : _("Energie"), &a->kopf_rechts);
  if (a->vorhanden)
    {
      GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 12);
      gtk_widget_set_margin_start (z, 8);
      gtk_widget_set_margin_end (z, 8);
      a->gross = menue_label ("", "gross");
      gtk_box_pack_start (GTK_BOX (z), a->gross, FALSE, FALSE, 0);
      a->info = menue_label ("", "klein");
      gtk_label_set_ellipsize (GTK_LABEL (a->info), PANGO_ELLIPSIZE_NONE);
      gtk_label_set_line_wrap (GTK_LABEL (a->info), TRUE);
      gtk_label_set_max_width_chars (GTK_LABEL (a->info), 30);
      gtk_widget_set_valign (a->info, GTK_ALIGN_CENTER);
      gtk_box_pack_start (GTK_BOX (z), a->info, TRUE, TRUE, 0);
      gtk_box_pack_start (GTK_BOX (m->inhalt), z, FALSE, FALSE, 0);
      a->balken = gtk_drawing_area_new ();
      gtk_widget_set_size_request (a->balken, -1, 10);
      gtk_widget_set_margin_start (a->balken, 8);
      gtk_widget_set_margin_end (a->balken, 8);
      gtk_widget_set_margin_top (a->balken, 6);
      gtk_widget_set_margin_bottom (a->balken, 2);
      g_signal_connect (a->balken, "draw", G_CALLBACK (akku_balken_malen), a);
      gtk_box_pack_start (GTK_BOX (m->inhalt), a->balken, FALSE, FALSE, 0);
    }
  if (akku_modus_da ())
    {
      menue_abschnitt (m->inhalt, _("Energiemodus"));
      GtkWidget *reihe = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
      gtk_box_set_homogeneous (GTK_BOX (reihe), TRUE);
      gtk_widget_set_margin_start (reihe, 8);
      gtk_widget_set_margin_end (reihe, 8);
      const char *namen[3] = { _("Leise"), _("Ausgewogen"), _("Power") };
      for (int i = 0; i < 3; i++)
        {
          GtkWidget *b = gtk_button_new ();
          menue_klasse (b, "modus");
          GtkWidget *v = gtk_box_new (GTK_ORIENTATION_VERTICAL, 3);
          GtkWidget *k = menue_kachel (MODUS_SYMBOL[i], FALSE);
          gtk_widget_set_halign (k, GTK_ALIGN_CENTER);
          gtk_box_pack_start (GTK_BOX (v), k, FALSE, FALSE, 0);
          GtkWidget *l = menue_label (namen[i], "klein");
          gtk_label_set_xalign (GTK_LABEL (l), 0.5);
          gtk_box_pack_start (GTK_BOX (v), l, FALSE, FALSE, 0);
          gtk_container_add (GTK_CONTAINER (b), v);
          g_object_set_data (G_OBJECT (b), "kachel", k);
          g_object_set_data (G_OBJECT (b), "modus", GINT_TO_POINTER (i));
          g_signal_connect (b, "clicked", G_CALLBACK (akku_modus_klick), a);
          gtk_box_pack_start (GTK_BOX (reihe), b, TRUE, TRUE, 0);
          a->modi[i] = b;
        }
      gtk_box_pack_start (GTK_BOX (m->inhalt), reihe, FALSE, FALSE, 0);
      a->werte = menue_label ("", "klein");
      gtk_label_set_xalign (GTK_LABEL (a->werte), 0.5);
      gtk_widget_set_margin_top (a->werte, 6);
      gtk_box_pack_start (GTK_BOX (m->inhalt), a->werte, FALSE, FALSE, 0);
    }
  menue_trenner (m->inhalt);
  GtkWidget *e = menue_textzeile (a->vorhanden ? _("Batterie-Einstellungen …") : _("Energie-Einstellungen …"));
  g_signal_connect (e, "clicked", G_CALLBACK (akku_einstellungen), a);
  gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
  menue_zeigen (m);
  akku_menue_aktualisieren (a);
  if (a->werte)
    {
      akku_werte_zeigen (a);
      a->werte_id = g_timeout_add_seconds (3, akku_werte_zeigen, a);
    }
}

/* ---------- Ereignisse ---------- */
static void
akku_geaendert (GDBusProxy *p, GVariant *ch, GStrv weg, gpointer u)
{
  (void) p; (void) ch; (void) weg;
  Akku *a = u;
  akku_lesen (a);
  akku_menue_aktualisieren (a);
  teil_neu (&a->teil);
}

static void
akku_modus_geaendert (GFileMonitor *mo, GFile *f, GFile *o, GFileMonitorEvent e, gpointer u)
{
  (void) mo; (void) f; (void) o;
  Akku *a = u;
  if (e == G_FILE_MONITOR_EVENT_CHANGES_DONE_HINT || e == G_FILE_MONITOR_EVENT_CREATED || e == G_FILE_MONITOR_EVENT_CHANGED)
    {
      akku_menue_aktualisieren (a);
      teil_neu (&a->teil);
    }
}

static const char *
akku_teil_symbol (Teil *t)
{
  Akku *a = (Akku *) t;
  if (a->vorhanden && akku_laedt_nicht (a->prozent, a->zustand, a->am_netz, akku_limit ()))
    return akku_symbol_stand (a->prozent);
  if (a->vorhanden && a->upower_symbol && *a->upower_symbol) return a->upower_symbol;
  static const char *m[3] = { "power-profile-power-saver-symbolic", "power-profile-balanced-symbolic",
                              "power-profile-performance-symbolic" };
  return m[akku_modus ()];
}

static char *
akku_teil_tipp (Teil *t)
{
  Akku *a = (Akku *) t;
  const char *namen[3] = { _("Leise"), _("Ausgewogen"), _("Power") };
  if (a->vorhanden) return g_strdup_printf ("%s: %d %%  ·  %s", _("Akku"), (int) lround (a->prozent), namen[akku_modus ()]);
  return g_strdup_printf ("%s: %s", _("Energiemodus"), namen[akku_modus ()]);
}

static void akku_teil_oeffnen (Teil *t, GtkWidget *w) { akku_menue_oeffnen ((Akku *) t, w); }
static gboolean akku_teil_da (Teil *t) { return ((Akku *) t)->vorhanden || akku_modus_da (); }

static Teil *
akku_neu (void)
{
  Akku *a = g_new0 (Akku, 1);
  a->teil.symbol = akku_teil_symbol;
  a->teil.tipp = akku_teil_tipp;
  a->teil.oeffnen = akku_teil_oeffnen;
  a->teil.da = akku_teil_da;
  GDBusProxyFlags fl = G_DBUS_PROXY_FLAGS_DO_NOT_AUTO_START;
  a->upower = g_dbus_proxy_new_for_bus_sync (G_BUS_TYPE_SYSTEM, fl, NULL, "org.freedesktop.UPower",
                                             "/org/freedesktop/UPower", "org.freedesktop.UPower", NULL, NULL);
  a->geraet = g_dbus_proxy_new_for_bus_sync (G_BUS_TYPE_SYSTEM, fl, NULL, "org.freedesktop.UPower",
                                             "/org/freedesktop/UPower/devices/DisplayDevice",
                                             "org.freedesktop.UPower.Device", NULL, NULL);
  if (a->geraet) g_signal_connect (a->geraet, "g-properties-changed", G_CALLBACK (akku_geaendert), a);
  if (a->upower) g_signal_connect (a->upower, "g-properties-changed", G_CALLBACK (akku_geaendert), a);
  GFile *f = g_file_new_for_path (g_file_test ("/run/leise", G_FILE_TEST_IS_DIR) ? "/run/leise/modus" : "/var/lib/leise/modus");
  a->modus_wacht = g_file_monitor_file (f, G_FILE_MONITOR_NONE, NULL, NULL);
  g_object_unref (f);
  if (a->modus_wacht) g_signal_connect (a->modus_wacht, "changed", G_CALLBACK (akku_modus_geaendert), a);
  akku_sensoren (a);
  akku_lesen (a);
  return &a->teil;
}
