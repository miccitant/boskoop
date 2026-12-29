/* boskoop-mitteilungen: Mitteilungszentrale wie am Mac (Klick auf Datum und Uhrzeit oben rechts).
 * Gleitet von rechts herein: Mitteilungen (aus dem Verlauf von xfce4-notifyd), darunter die
 * Widgets Kalender, Wetter (Open-Meteo, ohne Konto) und Erinnerungen.  Zweiter Klick schliesst.
 *   boskoop-mitteilungen            oeffnen/schliessen
 *   boskoop-mitteilungen --uhr      Text fuer die Uhr in der Menueleiste (alt, jetzt boskoop-uhr ohne GTK)
 *   boskoop-mitteilungen --dienst   im Hintergrund bereitstehen, damit ein Klick sofort oeffnet
 * Einstellungen: ~/.config/boskoop/mitteilungen.conf  (wetter=an|aus, ort=Name;Breite;Laenge)
 * Bauen: cc -O2 -o boskoop-mitteilungen boskoop-mitteilungen.c $(pkg-config --cflags --libs gtk+-3.0) -lm */
#include "zentrale.h"
#include <math.h>
#include <time.h>
#include <glib/gstdio.h>

typedef struct {
  GtkWidget *fenster, *liste, *wetter_box, *erinn_box, *erinn_eingabe;
  GDBusConnection *sitzung;
  int ziel_x, start_x, schritt;
  gchar *ort_name;
  double breite, laenge;
} MZ;

static MZ mz;
void ort_aendern (GtkButton *b, gpointer u);

static gchar *
einst_pfad (const char *name)
{
  return g_build_filename (g_get_user_config_dir (), "boskoop", name, NULL);
}

static gchar *
einst_lesen (const char *schluessel)
{
  gchar *p = einst_pfad ("mitteilungen.conf"), *t = NULL, *wert = NULL;
  if (g_file_get_contents (p, &t, NULL, NULL))
    {
      gchar **z = g_strsplit (t, "\n", -1);
      for (int i = 0; z[i]; i++)
        if (g_str_has_prefix (z[i], schluessel) && z[i][strlen (schluessel)] == '=')
          { g_free (wert); wert = g_strstrip (g_strdup (z[i] + strlen (schluessel) + 1)); }
      g_strfreev (z);
    }
  g_free (p); g_free (t);
  return wert;
}

static void
einst_schreiben (const char *schluessel, const char *wert)
{
  gchar *p = einst_pfad ("mitteilungen.conf"), *t = NULL;
  GString *neu = g_string_new (NULL);
  if (g_file_get_contents (p, &t, NULL, NULL))
    {
      gchar **z = g_strsplit (t, "\n", -1);
      for (int i = 0; z[i]; i++)
        if (*z[i] && !(g_str_has_prefix (z[i], schluessel) && z[i][strlen (schluessel)] == '='))
          g_string_append_printf (neu, "%s\n", z[i]);
      g_strfreev (z);
    }
  g_string_append_printf (neu, "%s=%s\n", schluessel, wert);
  gchar *d = g_path_get_dirname (p);
  g_mkdir_with_parents (d, 0755);
  g_file_set_contents (p, neu->str, -1, NULL);
  g_free (d); g_free (p); g_free (t); g_string_free (neu, TRUE);
}

static GtkWidget *
ueberschrift (const char *text)
{
  GtkWidget *l = gtk_label_new (text);
  gtk_style_context_add_class (gtk_widget_get_style_context (l), "titel");
  gtk_label_set_xalign (GTK_LABEL (l), 0);
  return l;
}

/* ---------- Mitteilungen (org.xfce.Notifyd.Log) ---------- */
static void mitteilungen_fuellen (void);

static gchar *
wann (gint64 us)
{
  gint64 jetzt = g_get_real_time ();
  gint64 min = (jetzt - us) / 60000000;
  if (min < 1) return g_strdup (_("jetzt"));
  if (min < 60) return g_strdup_printf (_("vor %d Min."), (int) min);
  GDateTime *d = g_date_time_new_from_unix_local (us / 1000000);
  GDateTime *h = g_date_time_new_now_local ();
  gchar *t = g_date_time_get_day_of_year (d) == g_date_time_get_day_of_year (h) && g_date_time_get_year (d) == g_date_time_get_year (h)
             ? g_date_time_format (d, "%H:%M") : g_date_time_format (d, "%d.%m. %H:%M");
  g_date_time_unref (d); g_date_time_unref (h);
  return t;
}

static void
log_aufruf (const char *methode, GVariant *param)
{
  if (!mz.sitzung) return;
  GVariant *r = g_dbus_connection_call_sync (mz.sitzung, "org.xfce.Notifyd", "/org/xfce/Notifyd", "org.xfce.Notifyd.Log",
                                             methode, param, NULL, 0, 2000, NULL, NULL);
  if (r) g_variant_unref (r);
}

static void
eine_weg (GtkButton *b, gpointer u)
{
  (void) u;
  const char *id = g_object_get_data (G_OBJECT (b), "id");
  const char *ids[] = { id, NULL };
  log_aufruf ("Delete", g_variant_new ("(^as)", ids));
  mitteilungen_fuellen ();
}

static void
alle_weg (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  log_aufruf ("Clear", NULL);
  mitteilungen_fuellen ();
}

static GtkWidget *
symbol_fuer (const char *icon_id, const char *app_id)
{
  GdkPixbuf *pb = NULL;
  if (icon_id && *icon_id)
    {
      if (g_path_is_absolute (icon_id))
        pb = gdk_pixbuf_new_from_file_at_scale (icon_id, 32, 32, TRUE, NULL);
      else
        {
          gchar *f = g_build_filename (g_get_user_cache_dir (), "xfce4", "notifyd", "icons", icon_id, NULL);
          gchar *f2 = g_strconcat (f, ".png", NULL);
          pb = gdk_pixbuf_new_from_file_at_scale (f2, 32, 32, TRUE, NULL);
          g_free (f); g_free (f2);
          if (!pb && gtk_icon_theme_has_icon (gtk_icon_theme_get_default (), icon_id))
            return gtk_image_new_from_icon_name (icon_id, GTK_ICON_SIZE_DND);
        }
    }
  if (pb)
    {
      GtkWidget *i = gtk_image_new_from_pixbuf (pb);
      g_object_unref (pb);
      return i;
    }
  if (app_id && *app_id && gtk_icon_theme_has_icon (gtk_icon_theme_get_default (), app_id))
    return gtk_image_new_from_icon_name (app_id, GTK_ICON_SIZE_DND);
  return gtk_image_new_from_icon_name ("dialog-information", GTK_ICON_SIZE_DND);
}

static void
mitteilungen_fuellen (void)
{
  gtk_container_foreach (GTK_CONTAINER (mz.liste), (GtkCallback) gtk_widget_destroy, NULL);
  GVariant *r = mz.sitzung ? g_dbus_connection_call_sync (mz.sitzung, "org.xfce.Notifyd", "/org/xfce/Notifyd", "org.xfce.Notifyd.Log",
                                                          "List", g_variant_new ("(sub)", "", 25, FALSE),
                                                          G_VARIANT_TYPE ("(a(sxssssssa(ss)ib))"), 0, 2000, NULL, NULL) : NULL;
  int n = 0;
  if (r)
    {
      GVariantIter *it;
      const char *id, *tz, *app_id, *app, *icon, *titel, *text;
      gint64 zeit;
      GVariantIter *akt;
      gint32 ablauf;
      gboolean gelesen;
      g_variant_get (r, "(a(sxssssssa(ss)ib))", &it);
      while (g_variant_iter_next (it, "(&sx&s&s&s&s&s&sa(ss)ib)", &id, &zeit, &tz, &app_id, &app, &icon, &titel, &text,
                                  &akt, &ablauf, &gelesen))
        {
          g_variant_iter_free (akt);
          GtkWidget *k = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 10);
          gtk_style_context_add_class (gtk_widget_get_style_context (k), "mitteilung");
          GtkWidget *bild = symbol_fuer (icon, app_id);
          gtk_widget_set_valign (bild, GTK_ALIGN_START);
          gtk_box_pack_start (GTK_BOX (k), bild, FALSE, FALSE, 0);
          GtkWidget *sp = gtk_box_new (GTK_ORIENTATION_VERTICAL, 2);
          GtkWidget *kopf = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
          GtkWidget *an = gtk_label_new (app && *app ? app : "");
          gchar *w = wann (zeit);
          GtkWidget *wl = gtk_label_new (w);
          g_free (w);
          gtk_style_context_add_class (gtk_widget_get_style_context (an), "klein");
          gtk_style_context_add_class (gtk_widget_get_style_context (wl), "klein");
          gtk_label_set_xalign (GTK_LABEL (an), 0);
          gtk_label_set_ellipsize (GTK_LABEL (an), PANGO_ELLIPSIZE_END);
          gtk_box_pack_start (GTK_BOX (kopf), an, TRUE, TRUE, 0);
          gtk_box_pack_start (GTK_BOX (kopf), wl, FALSE, FALSE, 0);
          GtkWidget *x = gtk_button_new_from_icon_name ("window-close-symbolic", GTK_ICON_SIZE_MENU);
          gtk_style_context_add_class (gtk_widget_get_style_context (x), "flach");
          gtk_widget_set_tooltip_text (x, _("Entfernen"));
          g_object_set_data_full (G_OBJECT (x), "id", g_strdup (id), g_free);
          g_signal_connect (x, "clicked", G_CALLBACK (eine_weg), NULL);
          gtk_box_pack_start (GTK_BOX (kopf), x, FALSE, FALSE, 0);
          gtk_box_pack_start (GTK_BOX (sp), kopf, FALSE, FALSE, 0);
          GtkWidget *t = gtk_label_new (titel);
          gtk_style_context_add_class (gtk_widget_get_style_context (t), "titel");
          gtk_label_set_xalign (GTK_LABEL (t), 0);
          gtk_label_set_line_wrap (GTK_LABEL (t), TRUE);
          gtk_label_set_max_width_chars (GTK_LABEL (t), 30);
          gtk_box_pack_start (GTK_BOX (sp), t, FALSE, FALSE, 0);
          if (text && *text)
            {
              /* Mitteilungen duerfen einfaches Markup haben; was nicht passt, als reiner Text */
              GtkWidget *b = gtk_label_new (NULL);
              if (pango_parse_markup (text, -1, 0, NULL, NULL, NULL, NULL)) gtk_label_set_markup (GTK_LABEL (b), text);
              else gtk_label_set_text (GTK_LABEL (b), text);
              gtk_label_set_xalign (GTK_LABEL (b), 0);
              gtk_label_set_line_wrap (GTK_LABEL (b), TRUE);
              gtk_label_set_lines (GTK_LABEL (b), 4);
              gtk_label_set_ellipsize (GTK_LABEL (b), PANGO_ELLIPSIZE_END);
              gtk_label_set_max_width_chars (GTK_LABEL (b), 34);
              gtk_box_pack_start (GTK_BOX (sp), b, FALSE, FALSE, 0);
            }
          gtk_box_pack_start (GTK_BOX (k), sp, TRUE, TRUE, 0);
          gtk_box_pack_start (GTK_BOX (mz.liste), k, FALSE, FALSE, 0);
          n++;
        }
      g_variant_iter_free (it);
      g_variant_unref (r);
      log_aufruf ("MarkAllRead", NULL);
    }
  if (!n)
    {
      GtkWidget *l = gtk_label_new (_("Keine Mitteilungen"));
      gtk_style_context_add_class (gtk_widget_get_style_context (l), "klein");
      gtk_widget_set_margin_top (l, 8);
      gtk_widget_set_margin_bottom (l, 8);
      gtk_box_pack_start (GTK_BOX (mz.liste), l, FALSE, FALSE, 0);
    }
  else
    {
      GtkWidget *b = gtk_button_new_with_label (_("Alle löschen"));
      gtk_style_context_add_class (gtk_widget_get_style_context (b), "flach");
      gtk_widget_set_halign (b, GTK_ALIGN_END);
      g_signal_connect (b, "clicked", G_CALLBACK (alle_weg), NULL);
      gtk_box_pack_start (GTK_BOX (mz.liste), b, FALSE, FALSE, 0);
    }
  gtk_widget_show_all (mz.liste);
}

/* ---------- Wetter (Open-Meteo, frei, ohne Konto; Daten werden 30 Minuten zwischengespeichert) ---------- */
static const char *
wetter_wort (int code, const char **symbol)
{
  if (code == 0) { *symbol = "weather-clear"; return _("Klar"); }
  if (code <= 2) { *symbol = "weather-few-clouds"; return _("Leicht bewölkt"); }
  if (code == 3) { *symbol = "weather-overcast"; return _("Bedeckt"); }
  if (code <= 48) { *symbol = "weather-fog"; return _("Nebel"); }
  if (code <= 57) { *symbol = "weather-showers-scattered"; return _("Nieselregen"); }
  if (code <= 67) { *symbol = "weather-showers"; return _("Regen"); }
  if (code <= 77) { *symbol = "weather-snow"; return _("Schnee"); }
  if (code <= 82) { *symbol = "weather-showers"; return _("Regenschauer"); }
  if (code <= 86) { *symbol = "weather-snow"; return _("Schneeschauer"); }
  *symbol = "weather-storm"; return _("Gewitter");
}

static double
json_zahl (const char *json, const char *block, const char *name, int index)
{
  /* "block":{ ... "name":wert ...}  bzw. "name":[a,b,...] -- reicht fuer die feste Antwort von Open-Meteo */
  const char *b = block ? strstr (json, block) : json;
  if (!b) return NAN;
  gchar *such = g_strdup_printf ("\"%s\":", name);
  const char *p = strstr (b, such);
  g_free (such);
  if (!p) return NAN;
  p = strchr (p, ':') + 1;
  if (*p == '[')
    {
      p++;
      for (int i = 0; i < index && p; i++) { p = strchr (p, ','); if (p) p++; }
      if (!p) return NAN;
    }
  return g_ascii_strtod (p, NULL);
}

static void
wetter_zeigen (const char *json)
{
  gtk_container_foreach (GTK_CONTAINER (mz.wetter_box), (GtkCallback) gtk_widget_destroy, NULL);
  double temp = json ? json_zahl (json, "\"current\":{", "temperature_2m", 0) : NAN;
  double code = json ? json_zahl (json, "\"current\":{", "weather_code", 0) : NAN;
  double hoch = json ? json_zahl (json, "\"daily\":{", "temperature_2m_max", 0) : NAN;
  double tief = json ? json_zahl (json, "\"daily\":{", "temperature_2m_min", 0) : NAN;
  GtkWidget *kopf = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  gtk_box_pack_start (GTK_BOX (kopf), ueberschrift (mz.ort_name ? mz.ort_name : _("Wetter")), TRUE, TRUE, 0);
  GtkWidget *ort = gtk_button_new_from_icon_name ("find-location-symbolic", GTK_ICON_SIZE_MENU);
  gtk_style_context_add_class (gtk_widget_get_style_context (ort), "flach");
  gtk_widget_set_tooltip_text (ort, _("Ort ändern"));
  g_object_set_data (G_OBJECT (ort), "ort", GINT_TO_POINTER (1));
  gtk_box_pack_start (GTK_BOX (kopf), ort, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (mz.wetter_box), kopf, FALSE, FALSE, 0);
  g_signal_connect (ort, "clicked", G_CALLBACK (ort_aendern), NULL);
  if (isnan (temp))
    {
      GtkWidget *l = gtk_label_new (json ? _("Keine Wetterdaten") : _("Lädt …"));
      gtk_style_context_add_class (gtk_widget_get_style_context (l), "klein");
      gtk_label_set_xalign (GTK_LABEL (l), 0);
      gtk_box_pack_start (GTK_BOX (mz.wetter_box), l, FALSE, FALSE, 0);
    }
  else
    {
      const char *symbol;
      const char *wort = wetter_wort ((int) code, &symbol);
      GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 10);
      GtkWidget *bild = gtk_image_new_from_icon_name (symbol, GTK_ICON_SIZE_DIALOG);
      gchar *t = g_strdup_printf ("%.0f°", temp);
      GtkWidget *gl = gtk_label_new (t);
      g_free (t);
      gtk_style_context_add_class (gtk_widget_get_style_context (gl), "gross");
      GtkWidget *sp = gtk_box_new (GTK_ORIENTATION_VERTICAL, 2);
      GtkWidget *wl = gtk_label_new (wort);
      t = g_strdup_printf (_("H: %.0f°  T: %.0f°"), hoch, tief);
      GtkWidget *hl = gtk_label_new (t);
      g_free (t);
      gtk_style_context_add_class (gtk_widget_get_style_context (hl), "klein");
      gtk_label_set_xalign (GTK_LABEL (wl), 0);
      gtk_label_set_xalign (GTK_LABEL (hl), 0);
      gtk_box_pack_start (GTK_BOX (sp), wl, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (sp), hl, FALSE, FALSE, 0);
      gtk_widget_set_valign (sp, GTK_ALIGN_CENTER);
      gtk_box_pack_start (GTK_BOX (z), bild, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), gl, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), sp, TRUE, TRUE, 0);
      gtk_box_pack_start (GTK_BOX (mz.wetter_box), z, FALSE, FALSE, 0);
      GtkWidget *q = gtk_label_new (_("Wetterdaten: Open-Meteo.com"));
      gtk_style_context_add_class (gtk_widget_get_style_context (q), "klein");
      gtk_label_set_xalign (GTK_LABEL (q), 1);
      gtk_box_pack_start (GTK_BOX (mz.wetter_box), q, FALSE, FALSE, 0);
    }
  gtk_widget_show_all (mz.wetter_box);
}

static gchar *
wetter_cache (void)
{
  return g_build_filename (g_get_user_cache_dir (), "boskoop", "wetter.json", NULL);
}

static void
wetter_da (GObject *o, GAsyncResult *r, gpointer u)
{
  (void) u;
  gchar *aus = NULL;
  if (g_subprocess_communicate_utf8_finish (G_SUBPROCESS (o), r, &aus, NULL, NULL) && aus && strstr (aus, "\"current\""))
    {
      gchar *c = wetter_cache (), *d = g_path_get_dirname (c);
      gchar *mit = g_strdup_printf ("%f,%f\n%s", mz.breite, mz.laenge, aus);
      g_mkdir_with_parents (d, 0755);
      g_file_set_contents (c, mit, -1, NULL);
      g_free (c); g_free (d); g_free (mit);
      if (mz.wetter_box) wetter_zeigen (aus);
    }
  else if (mz.wetter_box)
    wetter_zeigen ("{}");
  g_free (aus);
}

static void
wetter_holen (gboolean frisch)
{
  gchar *c = wetter_cache (), *alt = NULL;
  GStatBuf st;
  if (!frisch && g_stat (c, &st) == 0 && time (NULL) - st.st_mtime < 30 * 60 && g_file_get_contents (c, &alt, NULL, NULL))
    {
      gchar *nl = strchr (alt, '\n');
      double b = g_ascii_strtod (alt, NULL), l = nl ? 0 : 0;
      const char *k = strchr (alt, ',');
      if (k) l = g_ascii_strtod (k + 1, NULL);
      if (nl && fabs (b - mz.breite) < 0.01 && fabs (l - mz.laenge) < 0.01)
        {
          wetter_zeigen (nl + 1);
          g_free (alt); g_free (c);
          return;
        }
    }
  g_free (alt); g_free (c);
  wetter_zeigen (NULL);
  gchar *url = g_strdup_printf ("https://api.open-meteo.com/v1/forecast?latitude=%.3f&longitude=%.3f"
                                "&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min"
                                "&timezone=auto&forecast_days=1", mz.breite, mz.laenge);
  for (char *p = url; *p; p++) if (*p == ',' && p[-1] >= '0' && p[-1] <= '9' && p[1] >= '0' && p[1] <= '9') *p = '.';
  GSubprocess *p = g_subprocess_new (G_SUBPROCESS_FLAGS_STDOUT_PIPE | G_SUBPROCESS_FLAGS_STDERR_SILENCE, NULL,
                                     "curl", "-s", "-m", "8", url, NULL);
  g_free (url);
  if (p) g_subprocess_communicate_utf8_async (p, NULL, NULL, wetter_da, NULL);
}

/* Ort: eigene Einstellung, sonst die Stadt der Zeitzone (Koordinaten aus zone.tab, kein Netz noetig) */
static void
ort_bestimmen (void)
{
  gchar *o = einst_lesen ("ort");
  if (o)
    {
      gchar **t = g_strsplit (o, ";", 3);
      if (g_strv_length (t) == 3)
        {
          mz.ort_name = g_strdup (t[0]);
          mz.breite = g_ascii_strtod (t[1], NULL);
          mz.laenge = g_ascii_strtod (t[2], NULL);
        }
      g_strfreev (t); g_free (o);
      if (mz.ort_name) return;
    }
  const char *zone = g_getenv ("TZ");
  gchar *z = NULL;
  if (!zone || !*zone)
    {
      gchar *l = g_file_read_link ("/etc/localtime", NULL);
      if (l && strstr (l, "zoneinfo/")) z = g_strdup (strstr (l, "zoneinfo/") + 9);
      g_free (l);
      zone = z;
    }
  gchar *tab = NULL;
  if (zone && g_file_get_contents ("/usr/share/zoneinfo/zone.tab", &tab, NULL, NULL))
    {
      gchar **zeilen = g_strsplit (tab, "\n", -1);
      for (int i = 0; zeilen[i]; i++)
        {
          gchar **f = g_strsplit (zeilen[i], "\t", 4);
          if (g_strv_length (f) >= 3 && !strcmp (f[2], zone))
            {
              /* +DDMM+DDDMM oder +DDMMSS+DDDMMSS */
              const char *k = f[1];
              const char *zw = k + 1;
              while (*zw && *zw != '+' && *zw != '-') zw++;
              int lb = zw - k - 1;
              double g[2];
              const char *teil[2] = { k, zw };
              int len[2] = { lb, (int) strlen (zw) - 1 }, gr[2] = { 2, 3 };
              for (int j = 0; j < 2; j++)
                {
                  char a[8] = "", b[4] = "", c[4] = "0";
                  memcpy (a, teil[j] + 1, gr[j]);
                  memcpy (b, teil[j] + 1 + gr[j], 2);
                  if (len[j] > gr[j] + 2) memcpy (c, teil[j] + 3 + gr[j], 2);
                  g[j] = atof (a) + atof (b) / 60.0 + atof (c) / 3600.0;
                  if (teil[j][0] == '-') g[j] = -g[j];
                }
              mz.breite = g[0]; mz.laenge = g[1];
              const char *stadt = strrchr (zone, '/');
              mz.ort_name = g_strdelimit (g_strdup (stadt ? stadt + 1 : zone), "_", ' ');
              /* Zeitzonen heissen englisch ("Vienna"): auf Deutsch die ueblichen Namen zeigen */
              if (g_str_has_prefix (setlocale (LC_MESSAGES, NULL) ? setlocale (LC_MESSAGES, NULL) : "", "de"))
                {
                  static const char *deutsch[][2] = {
                    { "Vienna", "Wien" }, { "Zurich", "Zürich" }, { "Prague", "Prag" }, { "Rome", "Rom" },
                    { "Brussels", "Brüssel" }, { "Warsaw", "Warschau" }, { "Copenhagen", "Kopenhagen" },
                    { "Lisbon", "Lissabon" }, { "Athens", "Athen" }, { "Moscow", "Moskau" },
                    { "Belgrade", "Belgrad" }, { "Bucharest", "Bukarest" }, { "Luxembourg", "Luxemburg" },
                    { "Kyiv", "Kiew" }, { "Kiev", "Kiew" }, { "Vatican", "Vatikan" }, { "Ljubljana", "Ljubljana" },
                    { "Istanbul", "Istanbul" }, { "Sofia", "Sofia" }, { "Busingen", "Büsingen" }, { NULL, NULL } };
                  for (int d = 0; deutsch[d][0]; d++)
                    if (!strcmp (mz.ort_name, deutsch[d][0]))
                      { g_free (mz.ort_name); mz.ort_name = g_strdup (deutsch[d][1]); break; }
                }
            }
          g_strfreev (f);
        }
      g_strfreev (zeilen);
    }
  g_free (tab); g_free (z);
}

static void
ort_gefunden (GObject *o, GAsyncResult *r, gpointer u)
{
  (void) u;
  gchar *aus = NULL;
  if (g_subprocess_communicate_utf8_finish (G_SUBPROCESS (o), r, &aus, NULL, NULL) && aus && strstr (aus, "\"latitude\""))
    {
      double b = json_zahl (aus, "\"results\"", "latitude", 0), l = json_zahl (aus, "\"results\"", "longitude", 0);
      const char *n = strstr (aus, "\"name\":\"");
      gchar *name = NULL;
      if (n) { n += 8; name = g_strndup (n, strcspn (n, "\"")); }
      if (!isnan (b) && !isnan (l) && name)
        {
          gchar bs[32], ls[32];
          g_ascii_dtostr (bs, sizeof bs, b);
          g_ascii_dtostr (ls, sizeof ls, l);
          gchar *wert = g_strdup_printf ("%s;%s;%s", name, bs, ls);
          einst_schreiben ("ort", wert);
          g_free (wert);
          g_free (mz.ort_name);
          mz.ort_name = name; name = NULL;
          mz.breite = b; mz.laenge = l;
          if (mz.wetter_box) wetter_holen (TRUE);
        }
      g_free (name);
    }
  else if (mz.wetter_box)
    {
      gtk_container_foreach (GTK_CONTAINER (mz.wetter_box), (GtkCallback) gtk_widget_destroy, NULL);
      gtk_box_pack_start (GTK_BOX (mz.wetter_box), gtk_label_new (_("Ort nicht gefunden")), FALSE, FALSE, 0);
      gtk_widget_show_all (mz.wetter_box);
      wetter_holen (FALSE);
    }
  g_free (aus);
}

static void
ort_eingabe (GtkEntry *e, gpointer u)
{
  (void) u;
  gchar *n = g_uri_escape_string (gtk_entry_get_text (e), NULL, FALSE);
  const char *sprache = g_str_has_prefix (setlocale (LC_MESSAGES, NULL) ? setlocale (LC_MESSAGES, NULL) : "", "de") ? "de" : "en";
  gchar *url = g_strdup_printf ("https://geocoding-api.open-meteo.com/v1/search?name=%s&count=1&language=%s&format=json", n, sprache);
  GSubprocess *p = g_subprocess_new (G_SUBPROCESS_FLAGS_STDOUT_PIPE | G_SUBPROCESS_FLAGS_STDERR_SILENCE, NULL,
                                     "curl", "-s", "-m", "8", url, NULL);
  if (p) g_subprocess_communicate_utf8_async (p, NULL, NULL, ort_gefunden, NULL);
  g_free (n); g_free (url);
}

void
ort_aendern (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  gtk_container_foreach (GTK_CONTAINER (mz.wetter_box), (GtkCallback) gtk_widget_destroy, NULL);
  gtk_box_pack_start (GTK_BOX (mz.wetter_box), ueberschrift (_("Wetter")), FALSE, FALSE, 0);
  GtkWidget *e = gtk_entry_new ();
  gtk_style_context_add_class (gtk_widget_get_style_context (e), "zentrale");
  gtk_entry_set_placeholder_text (GTK_ENTRY (e), _("Ort eingeben, dann ⏎"));
  g_signal_connect (e, "activate", G_CALLBACK (ort_eingabe), NULL);
  gtk_box_pack_start (GTK_BOX (mz.wetter_box), e, FALSE, FALSE, 0);
  gtk_widget_show_all (mz.wetter_box);
  gtk_widget_grab_focus (e);
}

/* ---------- Erinnerungen (einfache Liste in ~/.local/share/boskoop/erinnerungen.txt) ---------- */
static void erinnerungen_fuellen (void);

static gchar *
erinn_pfad (void)
{
  return g_build_filename (g_get_user_data_dir (), "boskoop", "erinnerungen.txt", NULL);
}

static gchar **
erinn_lesen (void)
{
  gchar *p = erinn_pfad (), *t = NULL;
  gchar **z;
  if (!g_file_get_contents (p, &t, NULL, NULL)) t = g_strdup ("");
  z = g_strsplit (t, "\n", -1);
  g_free (p); g_free (t);
  return z;
}

static void
erinn_schreiben (gchar **z)
{
  gchar *p = erinn_pfad (), *d = g_path_get_dirname (p);
  GString *s = g_string_new (NULL);
  for (int i = 0; z[i]; i++) if (*z[i]) g_string_append_printf (s, "%s\n", z[i]);
  g_mkdir_with_parents (d, 0755);
  g_file_set_contents (p, s->str, -1, NULL);
  g_free (p); g_free (d); g_string_free (s, TRUE);
}

static gboolean
erinn_erledigt_weg (gpointer u)
{
  gchar *text = u;
  gchar **z = erinn_lesen ();
  GPtrArray *neu = g_ptr_array_new ();
  gboolean einmal = FALSE;
  for (int i = 0; z[i]; i++)
    if (!einmal && !strcmp (z[i], text)) einmal = TRUE;
    else g_ptr_array_add (neu, z[i]);
  g_ptr_array_add (neu, NULL);
  erinn_schreiben ((gchar **) neu->pdata);
  g_ptr_array_free (neu, TRUE);
  g_strfreev (z);
  g_free (text);
  if (mz.erinn_box) erinnerungen_fuellen ();
  return G_SOURCE_REMOVE;
}

static void
erinn_haken (GtkToggleButton *t, gpointer u)
{
  (void) u;
  if (gtk_toggle_button_get_active (t))
    g_timeout_add (700, erinn_erledigt_weg, g_strdup (g_object_get_data (G_OBJECT (t), "text")));
}

static void
erinn_neu (GtkEntry *e, gpointer u)
{
  (void) u;
  const char *t = gtk_entry_get_text (e);
  if (!*t) return;
  gchar **z = erinn_lesen ();
  guint n = g_strv_length (z);
  z = g_renew (gchar *, z, n + 2);
  z[n] = g_strdelimit (g_strdup (t), "\n", ' ');
  z[n + 1] = NULL;
  erinn_schreiben (z);
  g_strfreev (z);
  gtk_entry_set_text (e, "");
  erinnerungen_fuellen ();
}

static void
erinnerungen_fuellen (void)
{
  GList *k = gtk_container_get_children (GTK_CONTAINER (mz.erinn_box));
  for (GList *l = k; l; l = l->next)
    if (l->data != mz.erinn_eingabe && !g_object_get_data (G_OBJECT (l->data), "kopf")) gtk_widget_destroy (l->data);
  g_list_free (k);
  gchar **z = erinn_lesen ();
  int pos = 1;
  for (int i = 0; z[i]; i++)
    {
      if (!*z[i]) continue;
      GtkWidget *c = gtk_check_button_new_with_label (z[i]);
      g_object_set_data_full (G_OBJECT (c), "text", g_strdup (z[i]), g_free);
      g_signal_connect (c, "toggled", G_CALLBACK (erinn_haken), NULL);
      gtk_box_pack_start (GTK_BOX (mz.erinn_box), c, FALSE, FALSE, 0);
      gtk_box_reorder_child (GTK_BOX (mz.erinn_box), c, pos++);
    }
  g_strfreev (z);
  gtk_widget_show_all (mz.erinn_box);
}

/* ---------- Fenster ---------- */
static gboolean
hereingleiten (gpointer u)
{
  (void) u;
  if (!mz.fenster) return G_SOURCE_REMOVE;
  mz.schritt++;
  double t = MIN (1.0, mz.schritt / 10.0);
  t = 1 - (1 - t) * (1 - t) * (1 - t);
  int x = mz.start_x + (int) lround ((mz.ziel_x - mz.start_x) * t);
  int y;
  gtk_window_get_position (GTK_WINDOW (mz.fenster), NULL, &y);
  gtk_window_move (GTK_WINDOW (mz.fenster), x, y);
  return mz.schritt < 10 ? G_SOURCE_CONTINUE : G_SOURCE_REMOVE;
}

static void
fenster_weg (GtkWidget *w, gpointer u)
{
  (void) w; (void) u;
  mz.fenster = mz.liste = mz.wetter_box = mz.erinn_box = mz.erinn_eingabe = NULL;
}

static GtkWidget *
widget_kachel (void)
{
  GtkWidget *k = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_style_context_add_class (gtk_widget_get_style_context (k), "kachel");
  return k;
}

static void
aufbauen (GtkApplication *app)
{
  mz.fenster = zentrale_fenster (app);
  g_signal_connect (mz.fenster, "destroy", G_CALLBACK (fenster_weg), NULL);
  GdkRectangle r;
  zentrale_flaeche (&r, NULL);
  int breite = 380;

  GtkWidget *rahmen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_style_context_add_class (gtk_widget_get_style_context (rahmen), "rahmen");
  g_object_set (rahmen, "margin", 8, NULL);
  GtkWidget *rollen = gtk_scrolled_window_new (NULL, NULL);
  gtk_scrolled_window_set_policy (GTK_SCROLLED_WINDOW (rollen), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
  GtkWidget *innen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 10);
  gtk_container_set_border_width (GTK_CONTAINER (innen), 12);
  gtk_container_add (GTK_CONTAINER (rollen), innen);
  gtk_box_pack_start (GTK_BOX (rahmen), rollen, TRUE, TRUE, 0);
  gtk_container_add (GTK_CONTAINER (mz.fenster), rahmen);

  /* Datum gross, wie am Mac */
  GDateTime *jetzt = g_date_time_new_now_local ();
  gchar *datum = g_date_time_format (jetzt, _("%A, %e. %B"));
  GtkWidget *dl = gtk_label_new (datum);
  g_free (datum);
  gtk_style_context_add_class (gtk_widget_get_style_context (dl), "gross");
  gtk_label_set_xalign (GTK_LABEL (dl), 0);
  gtk_box_pack_start (GTK_BOX (innen), dl, FALSE, FALSE, 0);

  /* Mitteilungen */
  GtkWidget *mk = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  gtk_box_pack_start (GTK_BOX (mk), ueberschrift (_("Mitteilungen")), TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (innen), mk, FALSE, FALSE, 0);
  mz.liste = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_box_pack_start (GTK_BOX (innen), mz.liste, FALSE, FALSE, 0);
  mitteilungen_fuellen ();

  /* Kalender */
  GtkWidget *kk = widget_kachel ();
  gtk_box_pack_start (GTK_BOX (kk), ueberschrift (_("Kalender")), FALSE, FALSE, 0);
  GtkWidget *kal = gtk_calendar_new ();
  gtk_calendar_mark_day (GTK_CALENDAR (kal), g_date_time_get_day_of_month (jetzt));
  gtk_box_pack_start (GTK_BOX (kk), kal, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (innen), kk, FALSE, FALSE, 0);
  g_date_time_unref (jetzt);

  /* Wetter */
  gchar *w = einst_lesen ("wetter");
  if (!w || strcmp (w, "aus") != 0)
    {
      mz.wetter_box = widget_kachel ();
      gtk_box_pack_start (GTK_BOX (innen), mz.wetter_box, FALSE, FALSE, 0);
      if (!mz.ort_name) ort_bestimmen ();
      if (mz.ort_name) wetter_holen (FALSE); else ort_aendern (NULL, NULL);
    }
  g_free (w);

  /* Erinnerungen */
  mz.erinn_box = widget_kachel ();
  GtkWidget *ek = ueberschrift (_("Erinnerungen"));
  g_object_set_data (G_OBJECT (ek), "kopf", GINT_TO_POINTER (1));
  gtk_box_pack_start (GTK_BOX (mz.erinn_box), ek, FALSE, FALSE, 0);
  mz.erinn_eingabe = gtk_entry_new ();
  gtk_style_context_add_class (gtk_widget_get_style_context (mz.erinn_eingabe), "zentrale");
  gtk_entry_set_placeholder_text (GTK_ENTRY (mz.erinn_eingabe), _("Neue Erinnerung, dann ⏎"));
  g_signal_connect (mz.erinn_eingabe, "activate", G_CALLBACK (erinn_neu), NULL);
  gtk_box_pack_end (GTK_BOX (mz.erinn_box), mz.erinn_eingabe, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (innen), mz.erinn_box, FALSE, FALSE, 0);
  erinnerungen_fuellen ();

  gtk_window_set_default_size (GTK_WINDOW (mz.fenster), breite, r.height);
  gtk_widget_set_size_request (mz.fenster, breite, r.height);
  mz.ziel_x = r.x + r.width - breite;
  mz.start_x = r.x + r.width - 40;
  mz.schritt = 0;
  gtk_window_move (GTK_WINDOW (mz.fenster), mz.start_x, r.y);
  gtk_widget_show_all (mz.fenster);
  gtk_window_present (GTK_WINDOW (mz.fenster));
  gtk_widget_grab_focus (rollen);
  g_timeout_add (15, hereingleiten, NULL);
}

/* ---------- ⌥-Klick auf die Uhr: "Nicht stören" umschalten wie am Mac ---------- */
static GtkWidget *hinweis;
static guint hinweis_uhr;

static gboolean
hinweis_weg (gpointer u)
{
  (void) u;
  hinweis_uhr = 0;
  gtk_widget_destroy (hinweis);
  hinweis = NULL;
  return G_SOURCE_REMOVE;
}

static void
nicht_stoeren_umschalten (GtkApplication *app)
{
  GVariant *r = mz.sitzung ? g_dbus_connection_call_sync (mz.sitzung, "org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf",
                                                          "GetProperty", g_variant_new ("(ss)", "xfce4-notifyd", "/do-not-disturb"),
                                                          G_VARIANT_TYPE ("(v)"), 0, 800, NULL, NULL) : NULL;
  gboolean an = TRUE;
  if (r)
    {
      GVariant *v;
      g_variant_get (r, "(v)", &v);
      if (g_variant_is_of_type (v, G_VARIANT_TYPE_BOOLEAN)) an = !g_variant_get_boolean (v);
      g_variant_unref (v); g_variant_unref (r);
    }
  if (!mz.sitzung) return;
  g_dbus_connection_call (mz.sitzung, "org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf", "SetProperty",
                          g_variant_new ("(ssv)", "xfce4-notifyd", "/do-not-disturb", g_variant_new_boolean (an)),
                          NULL, 0, 2000, NULL, NULL, NULL);

  /* kurz sagen, was jetzt gilt: Mitteilungen selbst kaemen ja nicht mehr durch */
  if (hinweis_uhr) { g_source_remove (hinweis_uhr); hinweis_weg (NULL); }
  hinweis = gtk_window_new (GTK_WINDOW_POPUP);
  gtk_window_set_application (GTK_WINDOW (hinweis), app);
  gtk_window_set_type_hint (GTK_WINDOW (hinweis), GDK_WINDOW_TYPE_HINT_NOTIFICATION);
  zentrale_stil (hinweis);
  GtkWidget *rahmen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_style_context_add_class (gtk_widget_get_style_context (rahmen), "rahmen");
  GtkWidget *l = gtk_label_new (an ? _("Nicht stören ist jetzt ein") : _("Nicht stören ist jetzt aus"));
  g_object_set (l, "margin", 14, NULL);
  gtk_container_add (GTK_CONTAINER (rahmen), l);
  gtk_container_add (GTK_CONTAINER (hinweis), rahmen);
  gtk_widget_show_all (rahmen);
  GdkRectangle f;
  GtkRequisition g;
  zentrale_flaeche (&f, NULL);
  gtk_widget_get_preferred_size (hinweis, NULL, &g);
  gtk_window_move (GTK_WINDOW (hinweis), f.x + f.width - g.width - 10, f.y + 8);
  gtk_widget_show (hinweis);
  hinweis_uhr = g_timeout_add (1600, hinweis_weg, NULL);
}

static void
aktivieren (GtkApplication *app, gpointer u)
{
  (void) u;
  /* am Zeiger nachfragen: die Tastatur-Auskunft von GTK ist gleich nach dem Start noch leer */
  GdkDisplay *d = gdk_display_get_default ();
  GdkModifierType gehalten = 0;
  gdk_window_get_device_position (gdk_screen_get_root_window (gdk_screen_get_default ()),
                                  gdk_seat_get_pointer (gdk_display_get_default_seat (d)), NULL, NULL, &gehalten);
  if (gehalten & (GDK_MOD1_MASK | GDK_MOD5_MASK)) { nicht_stoeren_umschalten (app); return; }
  if (mz.fenster) { gtk_widget_destroy (mz.fenster); return; }
  if (overlay_gerade_zu ()) { overlay_leiste_zu = 0; return; }   /* Klick aufs Symbol hat es eben schon geschlossen */
  aufbauen (app);
}

static int
befehlszeile (GApplication *app, GApplicationCommandLine *cl, gpointer u)
{
  (void) u;
  int argc;
  gchar **argv = g_application_command_line_get_arguments (cl, &argc);
  gboolean dienst = argc > 1 && !strcmp (argv[1], "--dienst");
  g_strfreev (argv);
  if (dienst)
    {
      /* im Hintergrund bereitstehen (Autostart boskoop-zentrale-bereit): ein Klick auf die Uhr baut dann
       * nur noch das Fenster, GTK und Thema sind schon geladen */
      static gboolean gehalten;
      if (!gehalten)
        g_application_hold (app);
      gehalten = TRUE;
      return 0;
    }
  g_application_activate (app);
  return 0;
}

int
main (int argc, char **argv)
{
  zentrale_sprache ();
  if (argc > 1 && !strcmp (argv[1], "--uhr"))
    {
      /* fuer das Genmon-Feld in der Menueleiste: "Mi. 10. Dez.  00:51", Klick oeffnet die Zentrale */
      GDateTime *d = g_date_time_new_now_local ();
      gchar *t = g_date_time_format (d, argc > 2 ? argv[2] : "%a %e. %b  %H:%M");
      gchar *e = g_markup_escape_text (t, -1);
      printf ("<txt> %s </txt><txtclick>boskoop-mitteilungen</txtclick><tool></tool>\n", e);
      g_free (t); g_free (e);
      g_date_time_unref (d);
      return 0;
    }
  g_set_prgname ("boskoop-mitteilungen");      /* Fensterklasse wie frueher, auch als ...-fenster */
  mz.sitzung = g_bus_get_sync (G_BUS_TYPE_SESSION, NULL, NULL);
  GtkApplication *app = gtk_application_new ("at.macfixer.boskoop.Mitteilungen", G_APPLICATION_HANDLES_COMMAND_LINE);
  g_signal_connect (app, "activate", G_CALLBACK (aktivieren), NULL);
  g_signal_connect (app, "command-line", G_CALLBACK (befehlszeile), NULL);
  int r = g_application_run (G_APPLICATION (app), argc, argv);
  g_object_unref (app);
  return r;
}
