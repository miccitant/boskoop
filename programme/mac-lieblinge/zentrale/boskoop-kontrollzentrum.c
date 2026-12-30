/* boskoop-kontrollzentrum: Kontrollzentrum wie am Mac (Symbol oben rechts in der Menueleiste).
 * WLAN, Bluetooth, LocalSend (statt AirDrop), Nicht stoeren, Night Shift, Bildschirmhelligkeit,
 * Tastaturlicht, Lautstaerke, Akku.  Laeuft nur, solange es offen ist; zweiter Klick schliesst.
 *   boskoop-kontrollzentrum              oeffnen/schliessen
 *   boskoop-kontrollzentrum --nachtschicht   Night Shift-Einstellungen
 *   boskoop-kontrollzentrum --dienst         im Hintergrund bereitstehen (Autostart boskoop-zentrale-bereit)
 * Installiert als boskoop-kontrollzentrum-fenster; boskoop-kontrollzentrum ist ein kleines Startskript, das ein
 * bereitstehendes Kontrollzentrum per D-Bus oeffnet (boskoop-kontrollzentrum.sh).
 * Bauen: cc -O2 -o boskoop-kontrollzentrum boskoop-kontrollzentrum.c $(pkg-config --cflags --libs gtk+-3.0) */
#include "zentrale.h"
#include <math.h>

typedef struct {
  GtkWidget *fenster;
  GDBusConnection *system, *sitzung;
  GtkWidget *wlan_knopf, *wlan_text, *bt_knopf, *bt_text, *dnd_knopf, *dnd_text, *ns_knopf, *ns_text;
  GtkWidget *wlan_liste_box;
  gchar *licht_name, *tastatur_name;
  int licht_max, tastatur_max;
  guint ton_timer, licht_timer;
  int ton_wert, licht_wert, tastatur_wert;
  GtkWidget *licht_r, *tastatur_r, *ton_r;   /* Regler: die Sondertasten bewegen sie */
  int ton_vorher;                            /* fuer die Stumm-Taste */
  GtkWidget *aufnahme_box;                   /* Kamera/Mikrofon gerade oder kuerzlich (boskoop-aufnahmepunkt) */
  GFileMonitor *aufnahme_mon;
} KZ;

static KZ kz;

/* ---------- kleine Helfer ---------- */
static GVariant *
prop_holen (GDBusConnection *c, const char *name, const char *pfad, const char *iface, const char *prop)
{
  GVariant *r = g_dbus_connection_call_sync (c, name, pfad, "org.freedesktop.DBus.Properties", "Get",
                                             g_variant_new ("(ss)", iface, prop), G_VARIANT_TYPE ("(v)"),
                                             G_DBUS_CALL_FLAGS_NONE, 800, NULL, NULL);
  GVariant *v = NULL;
  if (r) { g_variant_get (r, "(v)", &v); g_variant_unref (r); }
  return v;
}

static void
prop_setzen (GDBusConnection *c, const char *name, const char *pfad, const char *iface, const char *prop, GVariant *wert)
{
  g_dbus_connection_call (c, name, pfad, "org.freedesktop.DBus.Properties", "Set",
                          g_variant_new ("(ssv)", iface, prop, wert), NULL, G_DBUS_CALL_FLAGS_NONE, 3000, NULL, NULL, NULL);
}

static void
knopf_zustand (GtkWidget *k, gboolean an)
{
  GtkStyleContext *c = gtk_widget_get_style_context (k);
  if (an) gtk_style_context_add_class (c, "an"); else gtk_style_context_remove_class (c, "an");
}

static gboolean
knopf_ist_an (GtkWidget *k)
{
  return gtk_style_context_has_class (gtk_widget_get_style_context (k), "an");
}

static GtkWidget *
rund_knopf (const char *symbol)
{
  GtkWidget *b = gtk_button_new_from_icon_name (symbol, GTK_ICON_SIZE_BUTTON);
  gtk_style_context_add_class (gtk_widget_get_style_context (b), "rund");
  gtk_widget_set_valign (b, GTK_ALIGN_CENTER);
  gtk_widget_set_size_request (b, 30, 30);
  return b;
}

static GtkWidget *
kachel (void)
{
  GtkWidget *b = gtk_box_new (GTK_ORIENTATION_VERTICAL, 8);
  gtk_style_context_add_class (gtk_widget_get_style_context (b), "kachel");
  return b;
}

/* Knopf, der ein anderes Fenster oeffnet (Einstellungen, LocalSend …): wie am Mac geht das Kontrollzentrum
 * dabei zu, sonst laege es ueber dem neuen Fenster und hielte Tastatur und Maus fest. Das Programm kommt
 * nach vorn, auch wenn es schon laeuft. Schalter und Regler lassen das Kontrollzentrum offen. */
static void
kz_oeffnen (GtkWidget *knopf, gpointer befehl)
{
  const char *wahl = g_object_get_data (G_OBJECT (knopf), "nach-vorn");
  if (kz.fenster) gtk_widget_destroy (kz.fenster);
  zentrale_oeffnen (wahl, befehl);
}

/* Zeile: runder Knopf, daneben Titel und kleiner Untertitel. Wie am Mac ist auch der Text ein Knopf (*text):
 * der runde Knopf schaltet, ein Klick auf den Text oeffnet die Einzelheiten (Netze, Geraete, Einstellungen). */
static GtkWidget *
schalter_zeile (const char *symbol, const char *titel, GtkWidget **knopf, GtkWidget **unter, GtkWidget **text)
{
  GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 8);
  GtkWidget *t = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  GtkWidget *tk = gtk_button_new ();
  GtkWidget *l = gtk_label_new (titel);
  *knopf = rund_knopf (symbol);
  *unter = gtk_label_new ("");
  gtk_style_context_add_class (gtk_widget_get_style_context (l), "titel");
  gtk_style_context_add_class (gtk_widget_get_style_context (*unter), "klein");
  gtk_label_set_xalign (GTK_LABEL (l), 0);
  gtk_label_set_xalign (GTK_LABEL (*unter), 0);
  gtk_label_set_ellipsize (GTK_LABEL (*unter), PANGO_ELLIPSIZE_END);
  gtk_label_set_max_width_chars (GTK_LABEL (*unter), 14);
  gtk_box_pack_start (GTK_BOX (t), l, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (t), *unter, FALSE, FALSE, 0);
  gtk_widget_set_valign (t, GTK_ALIGN_CENTER);
  gtk_container_add (GTK_CONTAINER (tk), t);
  gtk_style_context_add_class (gtk_widget_get_style_context (tk), "zeile");
  gtk_box_pack_start (GTK_BOX (z), *knopf, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (z), tk, TRUE, TRUE, 0);
  *text = tk;
  return z;
}

static GtkWidget *
regler_kachel (const char *titel, const char *symbol, int wert, GCallback cb, GtkWidget **regler, const char *befehl)
{
  GtkWidget *k = kachel ();
  GtkWidget *l = gtk_label_new (titel), *lk = gtk_button_new ();
  GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  GtkWidget *s = gtk_scale_new_with_range (GTK_ORIENTATION_HORIZONTAL, 0, 100, 1);
  gtk_style_context_add_class (gtk_widget_get_style_context (l), "titel");
  gtk_label_set_xalign (GTK_LABEL (l), 0);
  gtk_scale_set_draw_value (GTK_SCALE (s), FALSE);
  gtk_range_set_value (GTK_RANGE (s), wert);
  g_signal_connect (s, "value-changed", cb, NULL);
  gtk_box_pack_start (GTK_BOX (z), gtk_image_new_from_icon_name (symbol, GTK_ICON_SIZE_MENU), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (z), s, TRUE, TRUE, 0);
  /* Titel: Klick oeffnet die passenden Einstellungen (wie am Mac der Name eines Moduls) */
  gtk_container_add (GTK_CONTAINER (lk), l);
  gtk_style_context_add_class (gtk_widget_get_style_context (lk), "zeile");
  gtk_widget_set_halign (lk, GTK_ALIGN_START);
  if (befehl) g_signal_connect (lk, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) befehl);
  else gtk_widget_set_sensitive (lk, FALSE);
  gtk_box_pack_start (GTK_BOX (k), lk, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (k), z, FALSE, FALSE, 0);
  if (regler) *regler = s;
  return k;
}

/* ---------- WLAN (NetworkManager) ---------- */
static void
wlan_lesen (void)
{
  GVariant *v = kz.system ? prop_holen (kz.system, "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager",
                                        "org.freedesktop.NetworkManager", "WirelessEnabled") : NULL;
  gboolean an = v && g_variant_get_boolean (v);
  if (v) g_variant_unref (v);
  knopf_zustand (kz.wlan_knopf, an);
  gchar *name = NULL;
  if (an && kz.system)
    {
      GVariant *p = prop_holen (kz.system, "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager",
                                "org.freedesktop.NetworkManager", "PrimaryConnection");
      if (p)
        {
          const char *pfad = g_variant_get_string (p, NULL);
          if (pfad && strcmp (pfad, "/") != 0)
            {
              GVariant *id = prop_holen (kz.system, "org.freedesktop.NetworkManager", pfad,
                                         "org.freedesktop.NetworkManager.Connection.Active", "Id");
              if (id) { name = g_variant_dup_string (id, NULL); g_variant_unref (id); }
            }
          g_variant_unref (p);
        }
    }
  gtk_label_set_text (GTK_LABEL (kz.wlan_text), an ? (name ? name : _("Nicht verbunden")) : _("Aus"));
  g_free (name);
}

static gboolean
spaeter_wlan (gpointer u) { (void) u; if (kz.fenster) wlan_lesen (); return G_SOURCE_REMOVE; }

static void
wlan_klick (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  gboolean neu = !knopf_ist_an (kz.wlan_knopf);
  prop_setzen (kz.system, "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager",
               "org.freedesktop.NetworkManager", "WirelessEnabled", g_variant_new_boolean (neu));
  knopf_zustand (kz.wlan_knopf, neu);
  gtk_label_set_text (GTK_LABEL (kz.wlan_text), neu ? _("Sucht …") : _("Aus"));
  g_timeout_add (2500, spaeter_wlan, NULL);
  g_timeout_add (6000, spaeter_wlan, NULL);
}

/* Netzliste: nmcli liefert die sichtbaren Netze; Klick verbindet (bei neuem Netz mit Passwort) */
static void wlan_liste_fuellen (void);

static void
verbinden_fertig (GObject *o, GAsyncResult *r, gpointer u)
{
  GError *e = NULL;
  gchar *ssid = u;
  if (!kz.fenster)          /* Fenster inzwischen zu (im Hintergrund-Dienst laeuft der Prozess weiter) */
    {
      g_subprocess_wait_check_finish (G_SUBPROCESS (o), r, NULL);
      g_free (ssid);
      return;
    }
  if (!g_subprocess_wait_check_finish (G_SUBPROCESS (o), r, &e))
    {
      /* braucht ein Passwort: kleines Eingabefeld */
      GtkWidget *d = gtk_dialog_new_with_buttons (_("WLAN-Passwort"), GTK_WINDOW (kz.fenster), GTK_DIALOG_MODAL,
                                                  _("Abbrechen"), GTK_RESPONSE_CANCEL, _("Verbinden"), GTK_RESPONSE_OK, NULL);
      GtkWidget *eing = gtk_entry_new ();
      gchar *t = g_strdup_printf (_("Passwort für „%s“:"), ssid);
      GtkWidget *l = gtk_label_new (t);
      g_free (t);
      gtk_entry_set_visibility (GTK_ENTRY (eing), FALSE);
      gtk_entry_set_activates_default (GTK_ENTRY (eing), TRUE);
      gtk_dialog_set_default_response (GTK_DIALOG (d), GTK_RESPONSE_OK);
      GtkWidget *ca = gtk_dialog_get_content_area (GTK_DIALOG (d));
      gtk_container_set_border_width (GTK_CONTAINER (ca), 12);
      gtk_box_pack_start (GTK_BOX (ca), l, FALSE, FALSE, 6);
      gtk_box_pack_start (GTK_BOX (ca), eing, FALSE, FALSE, 6);
      overlay_pause (kz.fenster, TRUE);
      gtk_window_set_position (GTK_WINDOW (d), GTK_WIN_POS_CENTER);
      gtk_widget_show_all (d);
      if (gtk_dialog_run (GTK_DIALOG (d)) == GTK_RESPONSE_OK)
        {
          const char *argv[] = { "nmcli", "device", "wifi", "connect", ssid, "password",
                                 gtk_entry_get_text (GTK_ENTRY (eing)), NULL };
          g_spawn_async (NULL, (gchar **) argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                         NULL, NULL, NULL, NULL);
        }
      gtk_widget_destroy (d);
      overlay_pause (kz.fenster, FALSE);
      g_clear_error (&e);
    }
  g_timeout_add (3000, spaeter_wlan, NULL);
  g_free (ssid);
}

static void
netz_klick (GtkButton *b, gpointer u)
{
  (void) u;
  const char *ssid = g_object_get_data (G_OBJECT (b), "ssid");
  GSubprocess *p = g_subprocess_new (G_SUBPROCESS_FLAGS_STDOUT_SILENCE | G_SUBPROCESS_FLAGS_STDERR_SILENCE, NULL,
                                     "nmcli", "--wait", "20", "device", "wifi", "connect", ssid, NULL);
  gtk_label_set_text (GTK_LABEL (kz.wlan_text), _("Verbindet …"));
  if (p) g_subprocess_wait_check_async (p, NULL, verbinden_fertig, g_strdup (ssid));
}

/* Netzliste zeigen. Sie ist "no-show-all" (bleibt beim Aufbau versteckt), darum zeigt gtk_widget_show_all sie
 * nicht: Inhalt und Kasten einzeln zeigen. */
static void
liste_zeigen (void)
{
  gtk_container_foreach (GTK_CONTAINER (kz.wlan_liste_box), (GtkCallback) gtk_widget_show_all, NULL);
  gtk_widget_show (kz.wlan_liste_box);
}

static void
liste_fertig (GObject *o, GAsyncResult *r, gpointer u)
{
  (void) u;
  gchar *aus = NULL;
  if (!g_subprocess_communicate_utf8_finish (G_SUBPROCESS (o), r, &aus, NULL, NULL) || !kz.wlan_liste_box
      || !gtk_widget_get_visible (kz.wlan_liste_box))   /* inzwischen wieder zugeklappt */
    {
      g_free (aus);
      return;
    }
  gtk_container_foreach (GTK_CONTAINER (kz.wlan_liste_box), (GtkCallback) gtk_widget_destroy, NULL);
  gchar **z = g_strsplit (aus ? aus : "", "\n", -1);
  /* jedes Netz nur einmal (nmcli nennt jeden Sender, auch Verstaerker), das verbundene zuerst */
  GHashTable *schon = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);
  int n = 0;
  for (int runde = 0; runde < 2; runde++)
  for (int i = 0; z[i] && n < 8; i++)
    {
      if ((z[i][0] == '*') != (runde == 0)) continue;
      /* IN-USE:SSID:SIGNAL:SECURITY, ":" in Namen ist als "\:" maskiert */
      gchar **f = g_regex_split_simple ("(?<!\\\\):", z[i], 0, 0);
      if (g_strv_length (f) >= 4 && *f[1] && !g_hash_table_contains (schon, f[1]))
        {
          gchar *ssid = g_strcompress (f[1]);
          gchar *t = g_strdup_printf ("%s%s  %s", *f[0] == '*' ? "✓ " : "", ssid, *f[3] ? "🔒" : "");
          GtkWidget *b = gtk_button_new_with_label (t);
          gtk_style_context_add_class (gtk_widget_get_style_context (b), "flach");
          gtk_label_set_xalign (GTK_LABEL (gtk_bin_get_child (GTK_BIN (b))), 0);
          g_object_set_data_full (G_OBJECT (b), "ssid", ssid, g_free);
          g_signal_connect (b, "clicked", G_CALLBACK (netz_klick), NULL);
          gtk_box_pack_start (GTK_BOX (kz.wlan_liste_box), b, FALSE, FALSE, 0);
          g_hash_table_add (schon, g_strdup (f[1]));
          g_free (t);
          n++;
        }
      g_strfreev (f);
    }
  if (!n)
    gtk_box_pack_start (GTK_BOX (kz.wlan_liste_box), gtk_label_new (_("Keine Netze gefunden")), FALSE, FALSE, 0);
  GtkWidget *mehr = gtk_button_new_with_label (_("Netzwerkeinstellungen …"));
  gtk_style_context_add_class (gtk_widget_get_style_context (mehr), "flach");
  g_signal_connect (mehr, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "nm-connection-editor");
  gtk_box_pack_start (GTK_BOX (kz.wlan_liste_box), mehr, FALSE, FALSE, 0);
  liste_zeigen ();
  g_hash_table_destroy (schon);
  g_strfreev (z);
  g_free (aus);
}

static void
wlan_liste_fuellen (void)
{
  GSubprocess *p = g_subprocess_new (G_SUBPROCESS_FLAGS_STDOUT_PIPE | G_SUBPROCESS_FLAGS_STDERR_SILENCE, NULL,
                                     "nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", NULL);
  if (p) g_subprocess_communicate_utf8_async (p, NULL, NULL, liste_fertig, NULL);
}

static void
wlan_pfeil (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  if (gtk_widget_get_visible (kz.wlan_liste_box)) { gtk_widget_hide (kz.wlan_liste_box); return; }
  gtk_container_foreach (GTK_CONTAINER (kz.wlan_liste_box), (GtkCallback) gtk_widget_destroy, NULL);
  gtk_box_pack_start (GTK_BOX (kz.wlan_liste_box), gtk_label_new (_("Sucht Netze …")), FALSE, FALSE, 0);
  liste_zeigen ();
  wlan_liste_fuellen ();
}

/* ---------- Bluetooth (BlueZ) ---------- */
static void
bt_lesen (void)
{
  GVariant *v = kz.system ? prop_holen (kz.system, "org.bluez", "/org/bluez/hci0", "org.bluez.Adapter1", "Powered") : NULL;
  gboolean da = v != NULL, an = v && g_variant_get_boolean (v);
  if (v) g_variant_unref (v);
  knopf_zustand (kz.bt_knopf, an);
  gtk_label_set_text (GTK_LABEL (kz.bt_text), !da ? _("Nicht verfügbar") : an ? _("Ein") : _("Aus"));
}

static gboolean spaeter_bt (gpointer u) { (void) u; if (kz.fenster) bt_lesen (); return G_SOURCE_REMOVE; }

static void
bt_klick (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  gboolean neu = !knopf_ist_an (kz.bt_knopf);
  /* rfkill-Sperre zuerst loesen (macht auch das Bluetooth-Symbol), dann einschalten */
  if (neu) zentrale_starten ("sh -c 'rfkill unblock bluetooth 2>/dev/null; sleep 1; bluetoothctl power on'");
  else zentrale_starten ("bluetoothctl power off");
  knopf_zustand (kz.bt_knopf, neu);
  gtk_label_set_text (GTK_LABEL (kz.bt_text), neu ? _("Ein") : _("Aus"));
  g_timeout_add (2500, spaeter_bt, NULL);
}

/* ---------- Nicht stoeren (xfce4-notifyd ueber Xfconf) ---------- */
static gboolean
dnd_lesen (void)
{
  GVariant *r = kz.sitzung ? g_dbus_connection_call_sync (kz.sitzung, "org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf",
                                                          "GetProperty", g_variant_new ("(ss)", "xfce4-notifyd", "/do-not-disturb"),
                                                          G_VARIANT_TYPE ("(v)"), 0, 800, NULL, NULL) : NULL;
  gboolean an = FALSE;
  if (r)
    {
      GVariant *v; g_variant_get (r, "(v)", &v);
      if (g_variant_is_of_type (v, G_VARIANT_TYPE_BOOLEAN)) an = g_variant_get_boolean (v);
      g_variant_unref (v); g_variant_unref (r);
    }
  knopf_zustand (kz.dnd_knopf, an);
  gtk_label_set_text (GTK_LABEL (kz.dnd_text), an ? _("Ein") : _("Aus"));
  return an;
}

static void
dnd_klick (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  gboolean neu = !knopf_ist_an (kz.dnd_knopf);
  if (kz.sitzung)
    g_dbus_connection_call (kz.sitzung, "org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf", "SetProperty",
                            g_variant_new ("(ssv)", "xfce4-notifyd", "/do-not-disturb", g_variant_new_boolean (neu)),
                            NULL, 0, 2000, NULL, NULL, NULL);
  knopf_zustand (kz.dnd_knopf, neu);
  gtk_label_set_text (GTK_LABEL (kz.dnd_text), neu ? _("Ein") : _("Aus"));
}

/* ---------- Night Shift ---------- */
static void
ns_lesen (void)
{
  gchar *s = zentrale_befehl ("boskoop-nachtschicht status");
  gboolean an = s && !strcmp (s, "an");
  knopf_zustand (kz.ns_knopf, an);
  gtk_label_set_text (GTK_LABEL (kz.ns_text), an ? _("Ein bis morgen") : _("Aus"));
  g_free (s);
}

static gboolean spaeter_ns (gpointer u) { (void) u; if (kz.fenster) ns_lesen (); return G_SOURCE_REMOVE; }

static void
ns_klick (GtkButton *b, gpointer u)
{
  (void) b; (void) u;
  zentrale_befehl ("boskoop-nachtschicht umschalten");
  g_timeout_add (100, spaeter_ns, NULL);
}

/* ---------- Helligkeit (logind: darf die angemeldete Person ohne Passwort) ---------- */
static gchar *
licht_suchen (const char *klasse, int *max, int *wert, const char *bevorzugt)
{
  gchar *d = g_build_filename ("/sys/class", klasse, NULL);
  GDir *dir = g_dir_open (d, 0, NULL);
  const char *n;
  gchar *gefunden = NULL;
  int bester = -1;
  /* Rangfolge wie xfce4-power-manager: firmware > platform > raw */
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

static void
licht_setzen (const char *klasse, const char *name, int wert)
{
  if (!kz.system || !name) return;
  g_dbus_connection_call (kz.system, "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                          "org.freedesktop.login1.Session", "SetBrightness", g_variant_new ("(ssu)", klasse, name, (guint32) wert),
                          NULL, 0, 2000, NULL, NULL, NULL);
}

static gboolean
licht_jetzt (gpointer u)
{
  (void) u;
  kz.licht_timer = 0;
  licht_setzen ("backlight", kz.licht_name, kz.licht_wert);
  return G_SOURCE_REMOVE;
}

static void
licht_regler (GtkRange *r, gpointer u)
{
  (void) u;
  /* nie ganz dunkel, wie am Mac */
  double p = MAX (gtk_range_get_value (r), 1) / 100.0;
  kz.licht_wert = MAX (1, (int) lround (p * kz.licht_max));
  if (!kz.licht_timer) kz.licht_timer = g_timeout_add (40, licht_jetzt, NULL);
}

static void
tastatur_regler (GtkRange *r, gpointer u)
{
  (void) u;
  kz.tastatur_wert = (int) lround (gtk_range_get_value (r) / 100.0 * kz.tastatur_max);
  licht_setzen ("leds", kz.tastatur_name, kz.tastatur_wert);
}

/* ---------- Ton (PipeWire/PulseAudio ueber pactl) ---------- */
static gboolean
ton_jetzt (gpointer u)
{
  (void) u;
  kz.ton_timer = 0;
  gchar *b = g_strdup_printf ("pactl set-sink-volume @DEFAULT_SINK@ %d%%", kz.ton_wert);
  zentrale_starten (b);
  g_free (b);
  if (kz.ton_wert > 0) zentrale_starten ("pactl set-sink-mute @DEFAULT_SINK@ 0");
  return G_SOURCE_REMOVE;
}

static void
ton_regler (GtkRange *r, gpointer u)
{
  (void) u;
  kz.ton_wert = (int) lround (gtk_range_get_value (r));
  if (!kz.ton_timer) kz.ton_timer = g_timeout_add (60, ton_jetzt, NULL);
}

static int
ton_lesen (void)
{
  gchar *s = zentrale_befehl ("pactl get-sink-volume @DEFAULT_SINK@");
  gchar *m = zentrale_befehl ("pactl get-sink-mute @DEFAULT_SINK@");
  int v = 50;
  if (s)
    {
      char *p = strchr (s, '%');
      if (p) { while (p > s && g_ascii_isdigit (p[-1])) p--; v = atoi (p); }
    }
  if (m && strstr (m, "yes")) v = 0;
  g_free (s); g_free (m);
  return CLAMP (v, 0, 100);
}

/* ---------- Akku ---------- */
/* steckt ein Netzteil? (irgendein "Mains" mit online=1) */
static gboolean
netzteil_steckt (void)
{
  GDir *d = g_dir_open ("/sys/class/power_supply", 0, NULL);
  const char *n;
  gboolean an = FALSE;
  while (d && (n = g_dir_read_name (d)) && !an)
    {
      gchar *t = g_build_filename ("/sys/class/power_supply", n, "type", NULL), *o = g_build_filename ("/sys/class/power_supply", n, "online", NULL);
      gchar *tw = NULL, *ow = NULL;
      if (g_file_get_contents (t, &tw, NULL, NULL) && g_str_has_prefix (tw, "Mains") && g_file_get_contents (o, &ow, NULL, NULL))
        an = atoi (ow) == 1;
      g_free (t); g_free (o); g_free (tw); g_free (ow);
    }
  if (d) g_dir_close (d);
  return an;
}

/* Ladestand wie im Akku-Menue und in den Systemeinstellungen (upower), sonst der Wert des Akkus selbst: Smart
 * Batteries der MacBooks 2006-2008 melden selbst z. B. 83 %, wenn upower aus Ladung/Voll 85 % rechnet. */
static int
akku_prozent (const char *selbst)
{
  int p = atoi (selbst);
  GDBusConnection *c = g_bus_get_sync (G_BUS_TYPE_SYSTEM, NULL, NULL);
  if (!c) return p;
  GVariant *a = g_dbus_connection_call_sync (c, "org.freedesktop.UPower", "/org/freedesktop/UPower/devices/DisplayDevice",
                                             "org.freedesktop.DBus.Properties", "Get",
                                             g_variant_new ("(ss)", "org.freedesktop.UPower.Device", "Percentage"),
                                             G_VARIANT_TYPE ("(v)"), G_DBUS_CALL_FLAGS_NO_AUTO_START, 300, NULL, NULL);
  if (a)
    {
      GVariant *v = NULL;
      g_variant_get (a, "(v)", &v);
      if (g_variant_is_of_type (v, G_VARIANT_TYPE_DOUBLE) && g_variant_get_double (v) > 0)
        p = (int) lround (g_variant_get_double (v));
      g_variant_unref (v);
      g_variant_unref (a);
    }
  g_object_unref (c);
  return p;
}

static gchar *
akku_text (void)
{
  GDir *d = g_dir_open ("/sys/class/power_supply", 0, NULL);
  const char *n;
  gchar *aus = NULL;
  while (d && (n = g_dir_read_name (d)) && !aus)
    {
      if (!g_str_has_prefix (n, "BAT")) continue;
      gchar *f = g_build_filename ("/sys/class/power_supply", n, "capacity", NULL), *k = NULL, *s = NULL;
      gchar *f2 = g_build_filename ("/sys/class/power_supply", n, "status", NULL);
      if (g_file_get_contents (f, &k, NULL, NULL))
        {
          g_file_get_contents (f2, &s, NULL, NULL);
          if (s) g_strstrip (s);
          int pz = akku_prozent (k);
          aus = g_strdup_printf ("%d %%  ·  %s", pz,
                                 !s ? "" : !strcmp (s, "Charging") ? _("Lädt") : (!strcmp (s, "Full") && pz >= 95) ? _("Voll")
                                 : (!strcmp (s, "Not charging") || !strcmp (s, "Full")) ? _("Am Netzteil")
                                 : netzteil_steckt () ? _("Netzteil reicht nicht") : _("Akku"));
        }
      g_free (f); g_free (f2); g_free (k); g_free (s);
    }
  if (d) g_dir_close (d);
  return aus;
}

static void
ns_speichern (GtkWidget *fenster)
{
  const char *pl = gtk_combo_box_get_active_id (GTK_COMBO_BOX (g_object_get_data (G_OBJECT (fenster), "wahl")));
  int k = (int) gtk_range_get_value (GTK_RANGE (g_object_get_data (G_OBJECT (fenster), "regler")));
  const char *p = g_object_get_data (G_OBJECT (fenster), "pfad");
  /* bestehende Zeilen (ort=, manuell=) behalten */
  gchar *alt = NULL, **zeilen;
  GString *neu = g_string_new (NULL);
  g_file_get_contents (p, &alt, NULL, NULL);
  zeilen = g_strsplit (alt ? alt : "", "\n", -1);
  for (int i = 0; zeilen[i]; i++)
    if (*zeilen[i] && !g_str_has_prefix (zeilen[i], "plan=") && !g_str_has_prefix (zeilen[i], "von=")
        && !g_str_has_prefix (zeilen[i], "bis=") && !g_str_has_prefix (zeilen[i], "waerme="))
      g_string_append_printf (neu, "%s\n", zeilen[i]);
  g_string_append_printf (neu, "plan=%s\nvon=%s\nbis=%s\nwaerme=%d\n", pl ? pl : "sonne",
                          gtk_entry_get_text (GTK_ENTRY (g_object_get_data (G_OBJECT (fenster), "von"))),
                          gtk_entry_get_text (GTK_ENTRY (g_object_get_data (G_OBJECT (fenster), "bis"))), k);
  gchar *ordner = g_path_get_dirname (p);
  g_mkdir_with_parents (ordner, 0755);
  g_file_set_contents (p, neu->str, -1, NULL);
  g_free (ordner); g_strfreev (zeilen); g_free (alt); g_string_free (neu, TRUE);
}

/* Vorschau beim Ziehen: nur die Kelvin an den Hintergrunddienst geben (Eigenschaft am Wurzelfenster),
 * der gleitet weich dorthin.  Kein eigenes Programm je Reglerschritt mehr: die kaempften frueher
 * gegeneinander und sprangen nach 2 s zurueck -> Flackern. */
static gboolean ns_gedrueckt;
static guint ns_halten;

static void
ns_vorschau_senden (int k)
{
  long v = k;
  GdkDisplay *d = gdk_display_get_default ();
  gdk_property_change (gdk_get_default_root_window (), gdk_atom_intern_static_string ("_BOSKOOP_NACHTSCHICHT_VORSCHAU"),
                       gdk_atom_intern_static_string ("CARDINAL"), 32, GDK_PROP_MODE_REPLACE, (const guchar *) &v, 1);
  gdk_display_flush (d);
}

static gboolean
ns_halten_tick (gpointer r)
{
  /* Finger noch auf dem Regler: Vorschau stehen lassen (der Dienst laesst sie sonst nach 2 s los) */
  if (!ns_gedrueckt) { ns_halten = 0; return G_SOURCE_REMOVE; }
  ns_vorschau_senden ((int) gtk_range_get_value (GTK_RANGE (r)));
  return G_SOURCE_CONTINUE;
}

static gboolean
ns_druck (GtkWidget *r, GdkEventButton *e, gpointer u)
{
  (void) u;
  ns_gedrueckt = e->type == GDK_BUTTON_PRESS;
  if (ns_gedrueckt)
    {
      ns_vorschau_senden ((int) gtk_range_get_value (GTK_RANGE (r)));
      if (!ns_halten) ns_halten = g_timeout_add (1000, ns_halten_tick, r);
    }
  return FALSE;
}

static void
ns_vorschau (GtkRange *r, gpointer u)
{
  (void) u;
  ns_vorschau_senden ((int) gtk_range_get_value (r));
}

static void
ns_vorschau_ende (void)
{
  ns_gedrueckt = FALSE;
  if (ns_halten) { g_source_remove (ns_halten); ns_halten = 0; }
  gdk_property_delete (gdk_get_default_root_window (), gdk_atom_intern_static_string ("_BOSKOOP_NACHTSCHICHT_VORSCHAU"));
  gdk_display_flush (gdk_display_get_default ());
}

static void
ns_fertig (GtkWidget *b, GtkWidget *fenster)
{
  (void) b;
  ns_speichern (fenster);
  ns_vorschau_ende ();       /* Dienst gleitet vom Vorschauwert weich zum gespeicherten Stand */
  gtk_widget_destroy (fenster);
}

static gboolean
ns_zu (GtkWidget *fenster, GdkEvent *e, gpointer u)
{
  (void) e; (void) u;
  ns_speichern (fenster);
  ns_vorschau_ende ();
  return FALSE;
}

/* ---------- Night Shift-Einstellungen ---------- */
static void
ns_einstellungen (GtkApplication *app)
{
  /* Der Hintergrunddienst zeigt die Vorschau; laeuft er nicht (von Hand beendet), jetzt starten.
   * Laeuft er schon, beendet sich der zweite sofort. */
  zentrale_starten ("boskoop-nachtschicht");
  GtkWidget *w = gtk_application_window_new (app);
  gtk_window_set_title (GTK_WINDOW (w), _("Kerzenlicht"));
  /* gehoert zu Kontrollzentrum und Einstellungen: kein eigenes Symbol im Dock, dafuer immer vorne, damit es nicht
   * hinter anderen Fenstern verloren geht */
  gtk_window_set_skip_taskbar_hint (GTK_WINDOW (w), TRUE);
  gtk_window_set_skip_pager_hint (GTK_WINDOW (w), TRUE);
  gtk_window_set_keep_above (GTK_WINDOW (w), TRUE);
  gtk_window_set_position (GTK_WINDOW (w), GTK_WIN_POS_CENTER);
  gtk_window_set_resizable (GTK_WINDOW (w), FALSE);
  gtk_window_set_icon_name (GTK_WINDOW (w), "boskoop-kontrollzentrum");
  GtkWidget *g = gtk_grid_new ();
  gtk_grid_set_row_spacing (GTK_GRID (g), 12);
  gtk_grid_set_column_spacing (GTK_GRID (g), 12);
  gtk_container_set_border_width (GTK_CONTAINER (g), 18);
  GtkWidget *info = gtk_label_new (_("Kerzenlicht macht die Bildschirmfarben nachts wärmer. Das ist angenehmer für die Augen."));
  gtk_label_set_line_wrap (GTK_LABEL (info), TRUE);
  gtk_label_set_max_width_chars (GTK_LABEL (info), 46);
  gtk_label_set_xalign (GTK_LABEL (info), 0);
  gtk_grid_attach (GTK_GRID (g), info, 0, 0, 3, 1);

  gchar *pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "nachtschicht.conf", NULL);
  GKeyFile *kf = g_key_file_new ();
  gchar *inhalt = NULL;
  if (g_file_get_contents (pfad, &inhalt, NULL, NULL))
    {
      gchar *mit = g_strconcat ("[n]\n", inhalt, NULL);
      g_key_file_load_from_data (kf, mit, -1, 0, NULL);
      g_free (mit);
    }
  gchar *plan = g_key_file_get_string (kf, "n", "plan", NULL);
  gchar *von = g_key_file_get_string (kf, "n", "von", NULL);
  gchar *bis = g_key_file_get_string (kf, "n", "bis", NULL);
  int waerme = g_key_file_has_key (kf, "n", "waerme", NULL) ? g_key_file_get_integer (kf, "n", "waerme", NULL) : 3400;

  GtkWidget *l = gtk_label_new (_("Zeitplan:"));
  gtk_label_set_xalign (GTK_LABEL (l), 1);
  GtkWidget *wahl = gtk_combo_box_text_new ();
  gtk_combo_box_text_append (GTK_COMBO_BOX_TEXT (wahl), "sonne", _("Sonnenuntergang bis Sonnenaufgang"));
  gtk_combo_box_text_append (GTK_COMBO_BOX_TEXT (wahl), "zeiten", _("Eigener Zeitplan"));
  gtk_combo_box_text_append (GTK_COMBO_BOX_TEXT (wahl), "aus", _("Aus"));
  gtk_combo_box_set_active_id (GTK_COMBO_BOX (wahl), plan ? plan : "sonne");
  gtk_grid_attach (GTK_GRID (g), l, 0, 1, 1, 1);
  gtk_grid_attach (GTK_GRID (g), wahl, 1, 1, 2, 1);

  GtkWidget *lv = gtk_label_new (_("Von / bis:"));
  gtk_label_set_xalign (GTK_LABEL (lv), 1);
  GtkWidget *ev = gtk_entry_new (), *eb = gtk_entry_new ();
  gtk_entry_set_text (GTK_ENTRY (ev), von ? von : "22:00");
  gtk_entry_set_text (GTK_ENTRY (eb), bis ? bis : "07:00");
  gtk_entry_set_width_chars (GTK_ENTRY (ev), 6);
  gtk_entry_set_width_chars (GTK_ENTRY (eb), 6);
  gtk_grid_attach (GTK_GRID (g), lv, 0, 2, 1, 1);
  gtk_grid_attach (GTK_GRID (g), ev, 1, 2, 1, 1);
  gtk_grid_attach (GTK_GRID (g), eb, 2, 2, 1, 1);

  GtkWidget *lw = gtk_label_new (_("Farbtemperatur:"));
  gtk_label_set_xalign (GTK_LABEL (lw), 1);
  GtkWidget *s = gtk_scale_new_with_range (GTK_ORIENTATION_HORIZONTAL, 2700, 5800, 100);
  gtk_scale_set_draw_value (GTK_SCALE (s), FALSE);
  gtk_range_set_inverted (GTK_RANGE (s), TRUE);
  gtk_range_set_value (GTK_RANGE (s), waerme);
  gtk_scale_add_mark (GTK_SCALE (s), 5800, GTK_POS_BOTTOM, _("Weniger warm"));
  gtk_scale_add_mark (GTK_SCALE (s), 2700, GTK_POS_BOTTOM, _("Wärmer"));
  gtk_widget_set_size_request (s, 260, -1);
  gtk_grid_attach (GTK_GRID (g), lw, 0, 3, 1, 1);
  gtk_grid_attach (GTK_GRID (g), s, 1, 3, 2, 1);

  GtkWidget *ok = gtk_button_new_with_label (_("Fertig"));
  gtk_widget_set_halign (ok, GTK_ALIGN_END);
  gtk_grid_attach (GTK_GRID (g), ok, 2, 4, 1, 1);
  gtk_container_add (GTK_CONTAINER (w), g);

  g_object_set_data (G_OBJECT (w), "wahl", wahl);
  g_object_set_data (G_OBJECT (w), "von", ev);
  g_object_set_data (G_OBJECT (w), "bis", eb);
  g_object_set_data (G_OBJECT (w), "regler", s);
  g_object_set_data_full (G_OBJECT (w), "pfad", pfad, g_free);

  g_signal_connect (s, "value-changed", G_CALLBACK (ns_vorschau), NULL);
  g_signal_connect (s, "button-press-event", G_CALLBACK (ns_druck), NULL);
  g_signal_connect (s, "button-release-event", G_CALLBACK (ns_druck), NULL);
  g_signal_connect (ok, "clicked", G_CALLBACK (ns_fertig), w);
  g_signal_connect (w, "delete-event", G_CALLBACK (ns_zu), NULL);
  /* nicht minimierbar: ohne Symbol im Dock kaeme es nicht wieder */
  gtk_widget_realize (w);
  gdk_window_set_functions (gtk_widget_get_window (w), GDK_FUNC_MOVE | GDK_FUNC_CLOSE);
  gtk_widget_show_all (w);
  gtk_window_present_with_time (GTK_WINDOW (w), gtk_get_current_event_time ());
  g_free (plan); g_free (von); g_free (bis); g_free (inhalt);
  g_key_file_free (kf);
}

static void
ns_mehr (GtkButton *b, gpointer u)
{
  (void) b;
  /* erst das Kontrollzentrum zu (es haelt Tastatur und Maus), dann das Fenster: so liegt es vorn und hat die Tastatur */
  if (kz.fenster) gtk_widget_destroy (kz.fenster);
  ns_einstellungen (GTK_APPLICATION (u));
}

/* ---------- Kamera und Mikrofon: wer benutzt sie gerade, wer hat sie kuerzlich benutzt ----------
 * Den Zustand schreibt boskoop-aufnahmepunkt nach $XDG_RUNTIME_DIR/boskoop-aufnahmepunkt.zustand; der setzt auch den
 * Punkt am Symbol oben rechts. Gruen = gerade an, orange = kuerzlich (eine Stunde lang hier zu sehen). */
#define AUFNAHME_KUERZLICH 3600

static void
aufnahme_zeile (GKeyFile *k, const char *gruppe, const char *symbol, const char *titel)
{
  gchar **jetzt = g_key_file_get_string_list (k, gruppe, "jetzt", NULL, NULL);
  gchar *zuletzt = g_key_file_get_string (k, gruppe, "zuletzt", NULL);
  gint64 ende = g_key_file_get_int64 (k, gruppe, "ende", NULL);
  gint64 nun = g_get_real_time () / G_USEC_PER_SEC;
  gboolean an = jetzt && jetzt[0];
  if (an || (ende > 0 && nun - ende < AUFNAHME_KUERZLICH))
    {
      GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 8);
      GtkWidget *t = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
      GtkWidget *punkt = gtk_label_new (NULL);
      gtk_label_set_markup (GTK_LABEL (punkt), an ? "<span foreground='#30c552'>●</span>"
                                                  : "<span foreground='#ff9500'>●</span>");
      GtkWidget *l = gtk_label_new (titel);
      gtk_style_context_add_class (gtk_widget_get_style_context (l), "titel");
      gchar *wer;
      if (an)
        {
          GString *w = g_string_new ("");
          for (int i = 0; jetzt[i]; i++)
            g_string_append_printf (w, "%s%s", i ? ", " : "", *jetzt[i] ? jetzt[i] : _("ein Programm"));
          wer = g_strdup_printf ("%s · %s", w->str, _("gerade an"));
          g_string_free (w, TRUE);
        }
      else
        {
          int min = (int) ((nun - ende) / 60);
          gchar *wann = min < 1 ? g_strdup (_("gerade eben")) : g_strdup_printf (_("vor %d Min."), min);
          wer = g_strdup_printf ("%s · %s", zuletzt && *zuletzt ? zuletzt : _("ein Programm"), wann);
          g_free (wann);
        }
      GtkWidget *u = gtk_label_new (wer);
      g_free (wer);
      gtk_style_context_add_class (gtk_widget_get_style_context (u), "klein");
      gtk_label_set_xalign (GTK_LABEL (l), 0);
      gtk_label_set_xalign (GTK_LABEL (u), 0);
      gtk_label_set_ellipsize (GTK_LABEL (u), PANGO_ELLIPSIZE_END);
      gtk_box_pack_start (GTK_BOX (t), l, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (t), u, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), punkt, FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), gtk_image_new_from_icon_name (symbol, GTK_ICON_SIZE_MENU), FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), t, TRUE, TRUE, 0);
      gtk_box_pack_start (GTK_BOX (kz.aufnahme_box), z, FALSE, FALSE, 0);
    }
  g_strfreev (jetzt);
  g_free (zuletzt);
}

static void
aufnahme_lesen (void)
{
  if (!kz.aufnahme_box) return;
  GList *alt = gtk_container_get_children (GTK_CONTAINER (kz.aufnahme_box));
  for (GList *l = alt; l; l = l->next) gtk_widget_destroy (l->data);
  g_list_free (alt);
  gchar *p = g_build_filename (g_get_user_runtime_dir (), "boskoop-aufnahmepunkt.zustand", NULL);
  GKeyFile *k = g_key_file_new ();
  if (g_key_file_load_from_file (k, p, G_KEY_FILE_NONE, NULL))
    {
      aufnahme_zeile (k, "kamera", "camera-web-symbolic", _("Kamera"));
      aufnahme_zeile (k, "mikrofon", "audio-input-microphone-symbolic", _("Mikrofon"));
    }
  g_key_file_free (k);
  g_free (p);
  GList *neu = gtk_container_get_children (GTK_CONTAINER (kz.aufnahme_box));
  gtk_widget_set_visible (kz.aufnahme_box, neu != NULL);
  for (GList *l = neu; l; l = l->next) gtk_widget_show_all (l->data);
  g_list_free (neu);
}

static void aufnahme_gesehen (void);

static void
aufnahme_geaendert (GFileMonitor *m, GFile *f, GFile *o, GFileMonitorEvent e, gpointer u)
{
  (void) m; (void) f; (void) o; (void) u;
  if (e == G_FILE_MONITOR_EVENT_CHANGES_DONE_HINT || e == G_FILE_MONITOR_EVENT_CREATED || e == G_FILE_MONITOR_EVENT_DELETED)
    {
      aufnahme_lesen ();
      aufnahme_gesehen ();   /* was hier offen zu sehen ist, braucht oben keinen orangen Punkt */
    }
}

/* Kontrollzentrum ist offen: der orange Punkt oben ist damit gesehen und geht weg */
static void
aufnahme_gesehen (void)
{
  gchar *p = g_build_filename (g_get_user_runtime_dir (), "boskoop-aufnahmepunkt-gesehen", NULL);
  g_file_set_contents (p, "", 0, NULL);
  g_free (p);
}

/* ---------- Aufbau ---------- */
static void
fenster_weg (GtkWidget *w, gpointer u)
{
  (void) w; (void) u;
  kz.fenster = NULL;
  kz.wlan_liste_box = NULL;
  kz.wlan_knopf = kz.wlan_text = kz.bt_knopf = kz.bt_text = NULL;
  kz.dnd_knopf = kz.dnd_text = kz.ns_knopf = kz.ns_text = NULL;
  kz.licht_r = kz.tastatur_r = kz.ton_r = NULL;
  kz.aufnahme_box = NULL;
  if (kz.aufnahme_mon) { g_file_monitor_cancel (kz.aufnahme_mon); g_clear_object (&kz.aufnahme_mon); }
}

/* Lautstaerke- und Helligkeitstasten bei offenem Kontrollzentrum: die Regler hier bewegen
 * (ohne das Overlay darueber, wie am Mac). Andere Sondertasten an die Kuerzel weiterreichen. */
static gboolean
kz_regler_schritt (GtkWidget *r, double schritt)
{
  if (!r) return FALSE;
  double v = gtk_range_get_value (GTK_RANGE (r));
  gtk_range_set_value (GTK_RANGE (r), CLAMP (v + schritt, 0, 100));
  return TRUE;
}

static gboolean
kz_taste (GtkWidget *w, GdkEventKey *e, gpointer u)
{
  (void) w; (void) u;
  double s = ((e->state & GDK_SHIFT_MASK) && (e->state & GDK_MOD1_MASK)) ? 100.0 / 64 : 100.0 / 16;
  gboolean getan = FALSE;
  switch (e->keyval)
    {
    case GDK_KEY_AudioRaiseVolume: getan = kz_regler_schritt (kz.ton_r, s); break;
    case GDK_KEY_AudioLowerVolume: getan = kz_regler_schritt (kz.ton_r, -s); break;
    case GDK_KEY_AudioMute:
      if (kz.ton_r)
        {
          double v = gtk_range_get_value (GTK_RANGE (kz.ton_r));
          if (v > 0) { kz.ton_vorher = (int) v; gtk_range_set_value (GTK_RANGE (kz.ton_r), 0); }
          else gtk_range_set_value (GTK_RANGE (kz.ton_r), kz.ton_vorher > 0 ? kz.ton_vorher : 50);
          getan = TRUE;
        }
      break;
    case GDK_KEY_MonBrightnessUp: getan = kz_regler_schritt (kz.licht_r, s); break;
    case GDK_KEY_MonBrightnessDown: getan = kz_regler_schritt (kz.licht_r, -s); break;
    case GDK_KEY_KbdBrightnessUp: getan = kz_regler_schritt (kz.tastatur_r, s); break;
    case GDK_KEY_KbdBrightnessDown: getan = kz_regler_schritt (kz.tastatur_r, -s); break;
    default: break;
    }
  return getan || overlay_sondertaste (e);
}

static void
aufbauen (GtkApplication *app)
{
  kz.fenster = zentrale_fenster (app);
  kz.licht_r = kz.tastatur_r = kz.ton_r = NULL;
  g_object_set_data (G_OBJECT (kz.fenster), "tasten-selbst", GINT_TO_POINTER (1));
  g_signal_connect (kz.fenster, "key-press-event", G_CALLBACK (kz_taste), NULL);
  g_signal_connect (kz.fenster, "destroy", G_CALLBACK (fenster_weg), NULL);
  GtkWidget *rahmen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 10);
  gtk_style_context_add_class (gtk_widget_get_style_context (rahmen), "rahmen");
  g_object_set (rahmen, "margin", 10, NULL);
  GtkWidget *innen = gtk_box_new (GTK_ORIENTATION_VERTICAL, 10);
  gtk_container_set_border_width (GTK_CONTAINER (innen), 10);
  gtk_box_pack_start (GTK_BOX (rahmen), innen, TRUE, TRUE, 0);
  gtk_container_add (GTK_CONTAINER (kz.fenster), rahmen);

  /* ganz oben, nur wenn es etwas zu sagen gibt: Kamera/Mikrofon gerade an (gruen) oder kuerzlich (orange) */
  kz.aufnahme_box = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  gtk_style_context_add_class (gtk_widget_get_style_context (kz.aufnahme_box), "kachel");
  gtk_widget_set_no_show_all (kz.aufnahme_box, TRUE);
  gtk_box_pack_start (GTK_BOX (innen), kz.aufnahme_box, FALSE, FALSE, 0);
  aufnahme_lesen ();
  gchar *ap = g_build_filename (g_get_user_runtime_dir (), "boskoop-aufnahmepunkt.zustand", NULL);
  GFile *af = g_file_new_for_path (ap);
  kz.aufnahme_mon = g_file_monitor_file (af, G_FILE_MONITOR_NONE, NULL, NULL);
  if (kz.aufnahme_mon) g_signal_connect (kz.aufnahme_mon, "changed", G_CALLBACK (aufnahme_geaendert), NULL);
  g_object_unref (af);
  g_free (ap);
  aufnahme_gesehen ();

  /* obere Reihe: links Netz (WLAN, Bluetooth, LocalSend), rechts Nicht stoeren + Night Shift */
  GtkWidget *reihe = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_box_set_homogeneous (GTK_BOX (reihe), TRUE);
  GtkWidget *netz = kachel ();
  GtkWidget *wt, *bt, *dt, *nt;
  GtkWidget *wz = schalter_zeile ("network-wireless-symbolic", _("WLAN"), &kz.wlan_knopf, &kz.wlan_text, &wt);
  GtkWidget *pfeil = gtk_button_new_from_icon_name ("pan-end-symbolic", GTK_ICON_SIZE_MENU);
  gtk_style_context_add_class (gtk_widget_get_style_context (pfeil), "flach");
  gtk_widget_set_tooltip_text (pfeil, _("Netze anzeigen"));
  gtk_box_pack_end (GTK_BOX (wz), pfeil, FALSE, FALSE, 0);
  g_signal_connect (pfeil, "clicked", G_CALLBACK (wlan_pfeil), NULL);
  g_signal_connect (wt, "clicked", G_CALLBACK (wlan_pfeil), NULL);
  gtk_widget_set_tooltip_text (wt, _("Netze anzeigen"));
  gtk_box_pack_start (GTK_BOX (netz), wz, FALSE, FALSE, 0);
  g_signal_connect (kz.wlan_knopf, "clicked", G_CALLBACK (wlan_klick), NULL);

  GtkWidget *bz = schalter_zeile ("bluetooth-symbolic", _("Bluetooth"), &kz.bt_knopf, &kz.bt_text, &bt);
  GtkWidget *bpf = gtk_button_new_from_icon_name ("pan-end-symbolic", GTK_ICON_SIZE_MENU);
  gtk_style_context_add_class (gtk_widget_get_style_context (bpf), "flach");
  gtk_widget_set_tooltip_text (bpf, _("Geräte anzeigen"));
  g_signal_connect (bpf, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "blueman-manager");
  g_signal_connect (bt, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "blueman-manager");
  gtk_widget_set_tooltip_text (bt, _("Geräte anzeigen"));
  gtk_box_pack_end (GTK_BOX (bz), bpf, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (netz), bz, FALSE, FALSE, 0);
  g_signal_connect (kz.bt_knopf, "clicked", G_CALLBACK (bt_klick), NULL);

  gchar *ls = g_find_program_in_path ("flatpak");
  if (ls && g_file_test ("/var/lib/flatpak/app/org.localsend.localsend_app", G_FILE_TEST_IS_DIR))
    {
      GtkWidget *k, *t, *lt;
      GtkWidget *lz = schalter_zeile ("send-to-symbolic", _("Brieftaube"), &k, &t, &lt);
      gtk_label_set_text (GTK_LABEL (t), _("Statt AirDrop"));
      /* laeuft LocalSend schon, nur sein Fenster nach vorn (es ginge sonst ein zweites Mal auf) */
      g_object_set_data (G_OBJECT (k), "nach-vorn", (gpointer) "-e -k org.localsend.localsend_app");
      g_object_set_data (G_OBJECT (lt), "nach-vorn", (gpointer) "-e -k org.localsend.localsend_app");
      g_signal_connect (k, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "flatpak run org.localsend.localsend_app");
      g_signal_connect (lt, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "flatpak run org.localsend.localsend_app");
      gtk_box_pack_start (GTK_BOX (netz), lz, FALSE, FALSE, 0);
    }
  g_free (ls);
  gtk_box_pack_start (GTK_BOX (reihe), netz, TRUE, TRUE, 0);

  GtkWidget *rechts = gtk_box_new (GTK_ORIENTATION_VERTICAL, 10);
  GtkWidget *k1 = kachel (), *k2 = kachel ();
  gtk_box_pack_start (GTK_BOX (k1), schalter_zeile ("weather-clear-night-symbolic", _("Nicht stören"), &kz.dnd_knopf, &kz.dnd_text, &dt), TRUE, TRUE, 0);
  GtkWidget *nz = schalter_zeile ("display-brightness-symbolic", _("Kerzenlicht"), &kz.ns_knopf, &kz.ns_text, &nt);
  /* Text von Nicht stoeren: Fokus-Einstellungen (Zeitplan, Ausnahmen); ohne Einstellungen schaltet er */
  gchar *es = g_find_program_in_path ("boskoop-einstellungen");
  if (es) g_signal_connect (dt, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "boskoop-einstellungen fokus");
  else g_signal_connect (dt, "clicked", G_CALLBACK (dnd_klick), NULL);
  g_signal_connect (nt, "clicked", G_CALLBACK (ns_mehr), app);
  GtkWidget *npf = gtk_button_new_from_icon_name ("pan-end-symbolic", GTK_ICON_SIZE_MENU);
  gtk_style_context_add_class (gtk_widget_get_style_context (npf), "flach");
  gtk_widget_set_tooltip_text (npf, _("Kerzenlicht-Einstellungen"));
  g_signal_connect (npf, "clicked", G_CALLBACK (ns_mehr), app);
  gtk_box_pack_end (GTK_BOX (nz), npf, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (k2), nz, TRUE, TRUE, 0);
  g_signal_connect (kz.dnd_knopf, "clicked", G_CALLBACK (dnd_klick), NULL);
  g_signal_connect (kz.ns_knopf, "clicked", G_CALLBACK (ns_klick), NULL);
  gtk_box_pack_start (GTK_BOX (rechts), k1, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (rechts), k2, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (reihe), rechts, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (innen), reihe, FALSE, FALSE, 0);

  kz.wlan_liste_box = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_style_context_add_class (gtk_widget_get_style_context (kz.wlan_liste_box), "kachel");
  gtk_box_pack_start (GTK_BOX (innen), kz.wlan_liste_box, FALSE, FALSE, 0);
  gtk_widget_set_no_show_all (kz.wlan_liste_box, TRUE);

  /* Regler */
  int lw = 0;
  g_free (kz.licht_name);
  kz.licht_name = licht_suchen ("backlight", &kz.licht_max, &lw, NULL);
  if (kz.licht_name)
    gtk_box_pack_start (GTK_BOX (innen), regler_kachel (_("Bildschirm"), "display-brightness-symbolic",
                                                        (int) lround (100.0 * lw / kz.licht_max), G_CALLBACK (licht_regler), &kz.licht_r,
                                                        es ? "boskoop-einstellungen displays" : NULL),
                        FALSE, FALSE, 0);
  int tw = 0;
  g_free (kz.tastatur_name);
  kz.tastatur_name = licht_suchen ("leds", &kz.tastatur_max, &tw, "kbd_backlight");
  if (kz.tastatur_name)
    gtk_box_pack_start (GTK_BOX (innen), regler_kachel (_("Tastaturbeleuchtung"), "keyboard-brightness-symbolic",
                                                        (int) lround (100.0 * tw / kz.tastatur_max), G_CALLBACK (tastatur_regler), &kz.tastatur_r,
                                                        es ? "boskoop-einstellungen tastatur" : NULL),
                        FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (innen), regler_kachel (_("Ton"), "audio-volume-high-symbolic", ton_lesen (),
                                                      G_CALLBACK (ton_regler), &kz.ton_r,
                                                      es ? "boskoop-einstellungen ton" : "pavucontrol"), FALSE, FALSE, 0);
  g_free (es);

  /* Bedienungshilfen-Kurzbefehle (wie das Modul im Kontrollzentrum am Mac, auch mit ⌥⌘F5) */
  gchar *hilfen = g_find_program_in_path ("boskoop-hilfen");
  if (hilfen)
    {
      GtkWidget *hb = gtk_button_new ();
      GtkWidget *hz = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
      gtk_box_pack_start (GTK_BOX (hz), gtk_image_new_from_icon_name ("preferences-desktop-accessibility-symbolic",
                                                                      GTK_ICON_SIZE_MENU), FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (hz), gtk_label_new (_("Bedienungshilfen")), FALSE, FALSE, 0);
      gtk_container_add (GTK_CONTAINER (hb), hz);
      gtk_style_context_add_class (gtk_widget_get_style_context (hb), "kachelknopf");
      g_object_set_data (G_OBJECT (hb), "nach-vorn", (gpointer) "-e -k boskoop-hilfen");
      g_signal_connect (hb, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "boskoop-hilfen kurzbefehle");
      gtk_box_pack_start (GTK_BOX (innen), hb, FALSE, FALSE, 0);
      g_free (hilfen);
    }

  /* unten: Akku und Toneinstellungen */
  gchar *akku = akku_text ();
  GtkWidget *unten = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 10);
  gtk_box_set_homogeneous (GTK_BOX (unten), TRUE);
  if (akku)
    {
      GtkWidget *b = gtk_button_new ();
      GtkWidget *z = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
      gtk_box_pack_start (GTK_BOX (z), gtk_image_new_from_icon_name ("battery-good-symbolic", GTK_ICON_SIZE_MENU), FALSE, FALSE, 0);
      gtk_box_pack_start (GTK_BOX (z), gtk_label_new (akku), FALSE, FALSE, 0);
      gtk_container_add (GTK_CONTAINER (b), z);
      gtk_style_context_add_class (gtk_widget_get_style_context (b), "kachelknopf");
      g_signal_connect (b, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "xfce4-power-manager-settings");
      gtk_box_pack_start (GTK_BOX (unten), b, TRUE, TRUE, 0);
      g_free (akku);
    }
  GtkWidget *tb = gtk_button_new ();
  GtkWidget *tz = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 6);
  gtk_box_pack_start (GTK_BOX (tz), gtk_image_new_from_icon_name ("audio-speakers-symbolic", GTK_ICON_SIZE_MENU), FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (tz), gtk_label_new (_("Ausgabe …")), FALSE, FALSE, 0);
  gtk_container_add (GTK_CONTAINER (tb), tz);
  gtk_style_context_add_class (gtk_widget_get_style_context (tb), "kachelknopf");
  gchar *einst = g_find_program_in_path ("boskoop-einstellungen");
  g_signal_connect (tb, "clicked", G_CALLBACK (kz_oeffnen),
                    (gpointer) (einst ? "boskoop-einstellungen ton" : "pavucontrol"));
  gtk_box_pack_start (GTK_BOX (unten), tb, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (innen), unten, FALSE, FALSE, 0);
  if (einst)
    {
      GtkWidget *mehr = gtk_button_new_with_label (_("Weitere Einstellungen …"));
      gtk_style_context_add_class (gtk_widget_get_style_context (mehr), "flach");
      gtk_widget_set_halign (mehr, GTK_ALIGN_END);
      g_signal_connect (mehr, "clicked", G_CALLBACK (kz_oeffnen), (gpointer) "boskoop-einstellungen");
      gtk_box_pack_start (GTK_BOX (innen), mehr, FALSE, FALSE, 0);
    }
  g_free (einst);

  wlan_lesen ();
  bt_lesen ();
  dnd_lesen ();
  ns_lesen ();

  /* oben rechts unter der Menueleiste, unter dem Symbol */
  GdkRectangle r;
  int zx;
  zentrale_flaeche (&r, &zx);
  gtk_widget_set_size_request (kz.fenster, 360, -1);
  gtk_widget_show_all (kz.fenster);
  int b, h;
  gtk_window_get_size (GTK_WINDOW (kz.fenster), &b, &h);
  int x = CLAMP (zx - b + 60, r.x, r.x + r.width - b);
  gtk_window_move (GTK_WINDOW (kz.fenster), x, r.y);
  gtk_window_present (GTK_WINDOW (kz.fenster));
}

static gboolean nur_nachtschicht;

static void
aktivieren (GtkApplication *app, gpointer u)
{
  (void) u;
  if (nur_nachtschicht) { nur_nachtschicht = FALSE; ns_einstellungen (app); return; }
  if (kz.fenster) { gtk_widget_destroy (kz.fenster); return; }   /* zweiter Klick aufs Symbol schliesst */
  if (overlay_gerade_zu ()) { overlay_leiste_zu = 0; return; }   /* ... auch wenn der Klick es schon zugemacht hat */
  aufbauen (app);
}

static int
befehlszeile (GApplication *app, GApplicationCommandLine *cl, gpointer u)
{
  (void) u;
  int argc;
  gchar **argv = g_application_command_line_get_arguments (cl, &argc);
  nur_nachtschicht = argc > 1 && !strcmp (argv[1], "--nachtschicht");
  gboolean dienst = argc > 1 && !strcmp (argv[1], "--dienst");
  g_strfreev (argv);
  if (dienst)
    {
      /* im Hintergrund bereitstehen: GTK, Thema und Symbole sind dann schon geladen, ein Klick aufs
       * Symbol oben rechts baut nur noch das Fenster (wenige Millisekunden statt einer Sekunde) */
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
  g_set_prgname ("boskoop-kontrollzentrum");   /* Fensterklasse wie frueher, auch als ...-fenster */
  kz.system = g_bus_get_sync (G_BUS_TYPE_SYSTEM, NULL, NULL);
  kz.sitzung = g_bus_get_sync (G_BUS_TYPE_SESSION, NULL, NULL);
  GtkApplication *app = gtk_application_new ("at.macfixer.boskoop.Kontrollzentrum", G_APPLICATION_HANDLES_COMMAND_LINE);
  g_signal_connect (app, "activate", G_CALLBACK (aktivieren), NULL);
  g_signal_connect (app, "command-line", G_CALLBACK (befehlszeile), NULL);
  int r = g_application_run (G_APPLICATION (app), argc, argv);
  g_object_unref (app);
  return r;
}
