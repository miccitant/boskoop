/* boskoop: WLAN-Menue. Ein/Aus, verbundenes Netz oben, andere Netze darunter (bekannte zuerst,
 * dann nach Empfang), mit einem Klick verbinden. Spricht direkt mit NetworkManager (libnm).
 * Passwoerter fuer neue Netze fragt weiter das Netzwerk-Programm im Hintergrund ab (nm-applet). */
#pragma once
#include <NetworkManager.h>
#include "menue.h"

typedef struct {
  Teil teil;
  NMClient *nm;
  NMDeviceWifi *wifi;
  GtkWidget *schalter, *liste;
  guint neu_id;
  gboolean scan_gewuenscht;
} Wlan;

static void wlan_liste_bauen (Wlan *w);

static NMDeviceWifi *
wlan_geraet (NMClient *nm)
{
  const GPtrArray *d = nm_client_get_devices (nm);
  for (guint i = 0; d && i < d->len; i++)
    if (NM_IS_DEVICE_WIFI (d->pdata[i]) && nm_device_get_managed (d->pdata[i])) return d->pdata[i];
  return NULL;
}

static char *
ap_name (NMAccessPoint *ap)
{
  GBytes *s = nm_access_point_get_ssid (ap);
  if (!s) return NULL;
  return nm_utils_ssid_to_utf8 (g_bytes_get_data (s, NULL), g_bytes_get_size (s));
}

static gboolean
ap_gesichert (NMAccessPoint *ap)
{
  return (nm_access_point_get_flags (ap) & NM_802_11_AP_FLAGS_PRIVACY)
         || nm_access_point_get_wpa_flags (ap) || nm_access_point_get_rsn_flags (ap);
}

static gboolean
ap_firma (NMAccessPoint *ap)  /* 802.1X (Firmen-/Uni-Netz) */
{
  return ((nm_access_point_get_wpa_flags (ap) | nm_access_point_get_rsn_flags (ap)) & NM_802_11_AP_SEC_KEY_MGMT_802_1X) != 0;
}

static NMRemoteConnection *
ap_bekannt (Wlan *w, NMAccessPoint *ap)
{
  const GPtrArray *alle = nm_client_get_connections (w->nm);
  GPtrArray *pass = nm_access_point_filter_connections (ap, alle);
  NMRemoteConnection *c = pass && pass->len ? g_object_ref (pass->pdata[0]) : NULL;
  if (pass) g_ptr_array_unref (pass);
  return c;
}

/* Empfang als 1-4 Striche */
static int
striche (guint8 s)
{
  return s >= 75 ? 4 : s >= 50 ? 3 : s >= 25 ? 2 : 1;
}

static gboolean
striche_malen (GtkWidget *d, cairo_t *cr, gpointer u)
{
  (void) u;
  int n = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (d), "n"));
  double h = gtk_widget_get_allocated_height (d);
  for (int i = 0; i < 4; i++)
    {
      double bh = 4 + i * 3;
      cairo_rectangle (cr, i * 4, (h - 13) / 2 + 13 - bh, 2, bh);
      cairo_set_source_rgba (cr, 0.953, 0.937, 0.906, i < n ? 0.85 : 0.22);
      cairo_fill (cr);
    }
  return FALSE;
}

static gboolean
schloss_malen (GtkWidget *d, cairo_t *cr, gpointer u)
{
  (void) u;
  cairo_set_source_rgba (cr, 0.953, 0.937, 0.906, 0.6);
  pixel_malen (cr, "schloss", 0, 0, gtk_widget_get_allocated_width (d), gtk_widget_get_allocated_height (d), 1.5);
  return FALSE;
}

static void
zeile_rechts (GtkWidget *knopf, NMAccessPoint *ap)
{
  GtkWidget *box = gtk_bin_get_child (GTK_BIN (knopf));
  GtkWidget *s = gtk_drawing_area_new ();
  gtk_widget_set_size_request (s, 16, 20);
  g_object_set_data (G_OBJECT (s), "n", GINT_TO_POINTER (striche (nm_access_point_get_strength (ap))));
  g_signal_connect (s, "draw", G_CALLBACK (striche_malen), NULL);
  gtk_box_pack_end (GTK_BOX (box), s, FALSE, FALSE, 0);
  if (ap_gesichert (ap))
    {
      GtkWidget *l = gtk_drawing_area_new ();
      gtk_widget_set_size_request (l, 12, 20);
      g_signal_connect (l, "draw", G_CALLBACK (schloss_malen), NULL);
      gtk_box_pack_end (GTK_BOX (box), l, FALSE, FALSE, 0);
    }
}

static void
wlan_aktiviert (GObject *q, GAsyncResult *r, gpointer u)
{
  (void) u;
  GError *e = NULL;
  NMActiveConnection *a = nm_client_activate_connection_finish (NM_CLIENT (q), r, &e);
  if (a) g_object_unref (a);
  if (e) { g_message ("WLAN: %s", e->message); g_error_free (e); }
}

static void
wlan_neu_aktiviert (GObject *q, GAsyncResult *r, gpointer u)
{
  (void) u;
  GError *e = NULL;
  NMActiveConnection *a = nm_client_add_and_activate_connection_finish (NM_CLIENT (q), r, &e);
  if (a) g_object_unref (a);
  if (e) { g_message ("WLAN: %s", e->message); g_error_free (e); }
}

static void
wlan_netz_klick (GtkButton *k, gpointer u)
{
  Wlan *w = u;
  const char *pfad = g_object_get_data (G_OBJECT (k), "ap");
  if (!w->wifi || !pfad) return;
  NMAccessPoint *ap = NULL;
  const GPtrArray *aps = nm_device_wifi_get_access_points (w->wifi);
  for (guint i = 0; aps && i < aps->len; i++)
    if (g_str_equal (nm_object_get_path (aps->pdata[i]), pfad)) ap = aps->pdata[i];
  if (!ap) return;
  NMRemoteConnection *c = ap_bekannt (w, ap);
  if (c)
    {
      nm_client_activate_connection_async (w->nm, NM_CONNECTION (c), NM_DEVICE (w->wifi), pfad, NULL, wlan_aktiviert, w);
      g_object_unref (c);
      wlan_liste_bauen (w);
      return;
    }
  if (ap_firma (ap))  /* braucht Benutzername/Zertifikat: in den Einstellungen */
    {
      menue_starten (&w->teil.menue, "nm-connection-editor --create --type=802-11-wireless");
      return;
    }
  /* neues Netz: NetworkManager ergaenzt den Rest; das Passwort fragt das Netzwerk-Programm ab.
   * Menue vorher zu, damit das Passwortfenster nicht dahinter liegt. */
  nm_client_add_and_activate_connection_async (w->nm, NULL, NM_DEVICE (w->wifi), pfad, NULL, wlan_neu_aktiviert, w);
  menue_schliessen (&w->teil.menue);
}

static gboolean
wlan_schalter_klick (GtkWidget *s, GdkEventButton *e, gpointer u)
{
  (void) s; (void) e;
  Wlan *w = u;
  gboolean neu = !nm_client_wireless_get_enabled (w->nm);
  if (neu) g_spawn_command_line_async ("rfkill unblock wifi", NULL);
  nm_client_dbus_set_property (w->nm, NM_DBUS_PATH, NM_DBUS_INTERFACE, "WirelessEnabled",
                               g_variant_new_boolean (neu), -1, NULL, NULL, NULL);
  menue_schalter_setzen (w->schalter, neu);
  return TRUE;
}

static void
wlan_einstellungen (GtkButton *k, gpointer u)
{
  (void) k;
  Wlan *w = u;
  gchar *e = g_find_program_in_path ("boskoop-einstellungen");
  menue_starten (&w->teil.menue, e ? "boskoop-einstellungen wlan" : "nm-connection-editor");
  g_free (e);
}

static void
wlan_anderes (GtkButton *k, gpointer u)
{
  (void) k;
  Wlan *w = u;
  menue_starten (&w->teil.menue, "nm-connection-editor --create --type=802-11-wireless");
}

static gint
ap_ordnen (gconstpointer x, gconstpointer y, gpointer u)
{
  Wlan *w = u;
  NMAccessPoint *a = *(NMAccessPoint **) x, *b = *(NMAccessPoint **) y;
  NMRemoteConnection *ca = ap_bekannt (w, a), *cb = ap_bekannt (w, b);
  int ka = ca != NULL, kb = cb != NULL;
  if (ca) g_object_unref (ca);
  if (cb) g_object_unref (cb);
  if (ka != kb) return kb - ka;
  return (int) nm_access_point_get_strength (b) - (int) nm_access_point_get_strength (a);
}

/* ---------- ⌥: Einzelheiten zur Verbindung wie am Mac ---------- */
static char *
ap_schutz (NMAccessPoint *ap)
{
  NM80211ApSecurityFlags f = nm_access_point_get_wpa_flags (ap) | nm_access_point_get_rsn_flags (ap);
  if (!ap_gesichert (ap)) return g_strdup (_("Keine"));
  if (ap_firma (ap)) return g_strdup ("WPA2/WPA3 Enterprise");
  if (f & NM_802_11_AP_SEC_KEY_MGMT_SAE)
    return g_strdup (f & NM_802_11_AP_SEC_KEY_MGMT_PSK ? "WPA2/WPA3 Personal" : "WPA3 Personal");
  if (nm_access_point_get_rsn_flags (ap)) return g_strdup ("WPA2 Personal");
  return g_strdup (f ? "WPA" : "WEP");
}

static char *
ap_kanal (NMAccessPoint *ap)
{
  guint32 mhz = nm_access_point_get_frequency (ap);
  return g_strdup_printf ("%u (%s GHz)", nm_utils_wifi_freq_to_channel (mhz), mhz < 3000 ? _("2,4") : mhz < 5925 ? "5" : "6");
}

static char *
wlan_erste_adresse (NMIPConfig *c)
{
  GPtrArray *a = c ? nm_ip_config_get_addresses (c) : NULL;
  return a && a->len ? g_strdup (nm_ip_address_get_address (a->pdata[0])) : NULL;
}

static void
wlan_einzelheiten (Wlan *w, NMAccessPoint *ap)
{
  NMDevice *d = NM_DEVICE (w->wifi);
  NMIPConfig *ip4 = nm_device_get_ip4_config (d);
  GtkWidget *g = menue_einzelheiten (w->liste);
  const char * const *dns = ip4 ? nm_ip_config_get_nameservers (ip4) : NULL;
  char *ip = wlan_erste_adresse (ip4), *ip6 = wlan_erste_adresse (nm_device_get_ip6_config (d));
  char *server = dns ? g_strjoinv (", ", (char **) dns) : NULL;
  char *schutz = ap_schutz (ap), *kanal = ap_kanal (ap);
  char *tempo = g_strdup_printf ("%u Mbit/s", nm_device_wifi_get_bitrate (w->wifi) / 1000);
  char *empfang = g_strdup_printf ("%d %%", nm_access_point_get_strength (ap));
  menue_einzelheit (g, _("IP-Adresse"), ip ? ip : ip6);
  menue_einzelheit (g, _("Router"), ip4 ? nm_ip_config_get_gateway (ip4) : NULL);
  menue_einzelheit (g, "DNS", server);
  menue_einzelheit (g, _("Sicherheit"), schutz);
  menue_einzelheit (g, _("Kanal"), kanal);
  menue_einzelheit (g, _("Empfang"), empfang);
  menue_einzelheit (g, _("Geschwindigkeit"), tempo);
  menue_einzelheit (g, "BSSID", nm_access_point_get_bssid (ap));
  menue_einzelheit (g, _("Anschluss"), nm_device_get_iface (d));
  menue_einzelheit (g, _("Eigene Adresse"), nm_device_get_hw_address (d));
  g_free (ip); g_free (ip6); g_free (server); g_free (schutz); g_free (kanal); g_free (tempo); g_free (empfang);
}

static void
wlan_liste_bauen (Wlan *w)
{
  if (!w->liste) return;
  menue_leeren (w->liste);
  if (!w->nm || !nm_client_get_nm_running (w->nm))
    menue_hinweis (w->liste, _("Das Netzwerk-Programm läuft gerade nicht."));
  else if (!w->wifi)
    {
      NMActiveConnection *p = nm_client_get_primary_connection (w->nm);
      menue_hinweis (w->liste, p ? _("Kein WLAN-Gerät, aber mit dem Internet verbunden (Kabel).")
                                 : _("Kein WLAN-Gerät gefunden."));
    }
  else if (!nm_client_wireless_get_enabled (w->nm))
    menue_hinweis (w->liste, _("WLAN ist aus."));
  else
    {
      NMAccessPoint *aktiv = nm_device_wifi_get_active_access_point (w->wifi);
      NMDeviceState st = nm_device_get_state (NM_DEVICE (w->wifi));
      char *aktiv_name = aktiv ? ap_name (aktiv) : NULL;
      if (aktiv && aktiv_name)
        {
          const char *unter = st == NM_DEVICE_STATE_ACTIVATED ? _("Verbunden") : _("Verbinde …");
          GtkWidget *z = menue_zeile ("wlan", aktiv_name, unter, st == NM_DEVICE_STATE_ACTIVATED);
          g_object_set_data_full (G_OBJECT (z), "ap", g_strdup (nm_object_get_path (NM_OBJECT (aktiv))), g_free);
          zeile_rechts (z, aktiv);
          gtk_box_pack_start (GTK_BOX (w->liste), z, FALSE, FALSE, 0);
          if (menue_alt (w->liste)) wlan_einzelheiten (w, aktiv);
        }
      /* je Name nur das staerkste, ohne versteckte Netze */
      GHashTable *beste = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);
      const GPtrArray *aps = nm_device_wifi_get_access_points (w->wifi);
      for (guint i = 0; aps && i < aps->len; i++)
        {
          NMAccessPoint *ap = aps->pdata[i];
          char *n = ap_name (ap);
          if (!n || !*n || (aktiv_name && g_str_equal (n, aktiv_name))) { g_free (n); continue; }
          NMAccessPoint *alt = g_hash_table_lookup (beste, n);
          if (!alt || nm_access_point_get_strength (ap) > nm_access_point_get_strength (alt))
            g_hash_table_replace (beste, n, ap);
          else g_free (n);
        }
      GPtrArray *liste = g_ptr_array_new ();
      GHashTableIter it;
      gpointer k, v;
      g_hash_table_iter_init (&it, beste);
      while (g_hash_table_iter_next (&it, &k, &v)) g_ptr_array_add (liste, v);
      g_ptr_array_sort_with_data (liste, ap_ordnen, w);
      if (liste->len) menue_abschnitt (w->liste, aktiv ? _("Andere Netzwerke") : _("Netzwerke"));
      else if (!aktiv) menue_hinweis (w->liste, _("Suche Netzwerke …"));
      for (guint i = 0; i < liste->len && i < 9; i++)
        {
          NMAccessPoint *ap = liste->pdata[i];
          char *n = ap_name (ap);
          gboolean telefon = n && (strstr (n, "iPhone") || strstr (n, "Android") || strstr (n, "Galaxy"));
          char *mehr = NULL;
          if (menue_alt (w->liste))
            {
              char *kanal = ap_kanal (ap), *schutz = ap_schutz (ap);
              mehr = g_strdup_printf (_("Kanal %s · %s · %d %%"), kanal, schutz, nm_access_point_get_strength (ap));
              g_free (kanal); g_free (schutz);
            }
          GtkWidget *z = menue_zeile (telefon ? "handy" : "wlan", n, mehr, FALSE);
          g_free (mehr);
          g_object_set_data_full (G_OBJECT (z), "ap", g_strdup (nm_object_get_path (NM_OBJECT (ap))), g_free);
          zeile_rechts (z, ap);
          g_signal_connect (z, "clicked", G_CALLBACK (wlan_netz_klick), w);
          gtk_box_pack_start (GTK_BOX (w->liste), z, FALSE, FALSE, 0);
          g_free (n);
        }
      g_ptr_array_unref (liste);
      g_hash_table_unref (beste);
      g_free (aktiv_name);
    }
  gtk_widget_show_all (w->liste);
  menue_einpassen (&w->teil.menue);
}

static void
wlan_menue_zu (gpointer u)
{
  Wlan *w = u;
  w->schalter = w->liste = NULL;
}

static void
wlan_menue_oeffnen (Wlan *w, GtkWidget *anker)
{
  Menue *m = &w->teil.menue;
  m->anker = anker;
  m->zu = wlan_menue_zu;
  m->daten = w;
  menue_neu (m);
  GtkWidget *k = menue_kopf (m, _("WLAN"), NULL);
  if (w->wifi)
    {
      w->schalter = menue_schalter (nm_client_wireless_get_enabled (w->nm), G_CALLBACK (wlan_schalter_klick), w);
      gtk_box_pack_end (GTK_BOX (k), w->schalter, FALSE, FALSE, 0);
      nm_device_wifi_request_scan_async (w->wifi, NULL, NULL, NULL);
    }
  w->liste = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_box_pack_start (GTK_BOX (m->inhalt), w->liste, FALSE, FALSE, 0);
  wlan_liste_bauen (w);
  menue_alt_folgen (m, (void (*) (gpointer)) (void (*) (void)) wlan_liste_bauen, w);
  menue_trenner (m->inhalt);
  if (w->wifi)
    {
      GtkWidget *e = menue_textzeile (_("Anderes Netzwerk …"));
      g_signal_connect (e, "clicked", G_CALLBACK (wlan_anderes), w);
      gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
    }
  GtkWidget *e = menue_textzeile (_("WLAN-Einstellungen …"));
  g_signal_connect (e, "clicked", G_CALLBACK (wlan_einstellungen), w);
  gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
  menue_zeigen (m);
}

/* ---------- Ereignisse ---------- */
static gboolean
wlan_neu_jetzt (gpointer u)
{
  Wlan *w = u;
  w->neu_id = 0;
  NMDeviceWifi *alt = w->wifi;
  w->wifi = w->nm ? wlan_geraet (w->nm) : NULL;
  if (alt != w->wifi && w->wifi)
    {
      g_signal_connect_swapped (w->wifi, "notify::active-access-point", G_CALLBACK (wlan_neu_jetzt), w);
      g_signal_connect_swapped (w->wifi, "notify::state", G_CALLBACK (wlan_neu_jetzt), w);
      g_signal_connect_swapped (w->wifi, "access-point-added", G_CALLBACK (wlan_neu_jetzt), w);
      g_signal_connect_swapped (w->wifi, "access-point-removed", G_CALLBACK (wlan_neu_jetzt), w);
    }
  if (w->schalter && w->nm) menue_schalter_setzen (w->schalter, nm_client_wireless_get_enabled (w->nm));
  wlan_liste_bauen (w);
  teil_neu (&w->teil);
  return G_SOURCE_REMOVE;
}

static void
wlan_etwas_neu (Wlan *w)
{
  if (!w->neu_id) w->neu_id = g_timeout_add (150, wlan_neu_jetzt, w);
}

static void wlan_ev (GObject *o, GParamSpec *p, gpointer u) { (void) o; (void) p; wlan_etwas_neu (u); }
static void wlan_ev_ger (NMClient *c, NMDevice *d, gpointer u) { (void) c; (void) d; wlan_etwas_neu (u); }

/* Staerke des verbundenen Netzes: Symbol in der Leiste nachziehen (selten, nur bei Aenderung) */
static gboolean
wlan_staerke_takt (gpointer u)
{
  Wlan *w = u;
  teil_neu (&w->teil);
  return G_SOURCE_CONTINUE;
}

static void
wlan_bereit (GObject *q, GAsyncResult *r, gpointer u)
{
  (void) q;
  Wlan *w = u;
  w->nm = nm_client_new_finish (r, NULL);
  if (!w->nm) return;
  g_signal_connect (w->nm, "notify::wireless-enabled", G_CALLBACK (wlan_ev), w);
  g_signal_connect (w->nm, "notify::primary-connection", G_CALLBACK (wlan_ev), w);
  g_signal_connect (w->nm, "notify::nm-running", G_CALLBACK (wlan_ev), w);
  g_signal_connect (w->nm, "notify::state", G_CALLBACK (wlan_ev), w);
  g_signal_connect (w->nm, "device-added", G_CALLBACK (wlan_ev_ger), w);
  g_signal_connect (w->nm, "device-removed", G_CALLBACK (wlan_ev_ger), w);
  g_timeout_add_seconds (20, wlan_staerke_takt, w);
  wlan_neu_jetzt (w);
}

static const char *
wlan_teil_symbol (Teil *t)
{
  Wlan *w = (Wlan *) t;
  if (!w->nm || !nm_client_get_nm_running (w->nm)) return "network-offline-symbolic";
  if (!w->wifi)
    return nm_client_get_primary_connection (w->nm) ? "network-wired-symbolic" : "network-offline-symbolic";
  if (!nm_client_wireless_get_enabled (w->nm)) return "network-wireless-disabled-symbolic";
  NMDeviceState st = nm_device_get_state (NM_DEVICE (w->wifi));
  if (st > NM_DEVICE_STATE_DISCONNECTED && st < NM_DEVICE_STATE_ACTIVATED) return "network-wireless-acquiring-symbolic";
  NMAccessPoint *ap = nm_device_wifi_get_active_access_point (w->wifi);
  if (st != NM_DEVICE_STATE_ACTIVATED || !ap)
    return nm_client_get_primary_connection (w->nm) ? "network-wired-symbolic" : "network-wireless-offline-symbolic";
  static const char *s[5] = { "", "network-wireless-signal-weak-symbolic", "network-wireless-signal-ok-symbolic",
                              "network-wireless-signal-good-symbolic", "network-wireless-signal-excellent-symbolic" };
  return s[striche (nm_access_point_get_strength (ap))];
}

static char *
wlan_teil_tipp (Teil *t)
{
  Wlan *w = (Wlan *) t;
  NMAccessPoint *ap = w->wifi ? nm_device_wifi_get_active_access_point (w->wifi) : NULL;
  char *n = ap ? ap_name (ap) : NULL;
  char *r = n ? g_strdup_printf ("%s: %s", _("WLAN"), n) : g_strdup (_("WLAN"));
  g_free (n);
  return r;
}

static void wlan_teil_oeffnen (Teil *t, GtkWidget *a) { wlan_menue_oeffnen ((Wlan *) t, a); }

static Teil *
wlan_neu (void)
{
  Wlan *w = g_new0 (Wlan, 1);
  w->teil.symbol = wlan_teil_symbol;
  w->teil.tipp = wlan_teil_tipp;
  w->teil.oeffnen = wlan_teil_oeffnen;
  nm_client_new_async (NULL, wlan_bereit, w);
  return &w->teil;
}
