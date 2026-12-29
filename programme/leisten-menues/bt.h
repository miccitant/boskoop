/* boskoop: Bluetooth-Menue. Ein/Aus, gekoppelte Geraete mit einem Klick verbinden oder trennen,
 * Akkustand der Geraete (wenn sie ihn melden). Spricht direkt mit BlueZ ueber D-Bus.
 * Koppeln neuer Geraete und PIN-Abfragen macht weiter blueman (laeuft im Hintergrund). */
#pragma once
#include <gio/gio.h>
#include "menue.h"

typedef struct {
  Teil teil;
  GDBusObjectManager *om;
  char *adapter;              /* Objektpfad des ersten Adapters */
  gboolean an, verbunden_irgendwas;
  GHashTable *warten;         /* Pfad -> 1 waehrend Verbinden/Trennen */
  GtkWidget *schalter, *liste;
  guint neu_id;
} Bt;

static GVariant *
bt_wert (GDBusObject *o, const char *iface, const char *name)
{
  GDBusInterface *i = g_dbus_object_get_interface (o, iface);
  if (!i) return NULL;
  GVariant *v = g_dbus_proxy_get_cached_property (G_DBUS_PROXY (i), name);
  g_object_unref (i);
  return v;
}

static gboolean
bt_bool (GDBusObject *o, const char *iface, const char *name)
{
  GVariant *v = bt_wert (o, iface, name);
  gboolean b = v && g_variant_get_boolean (v);
  if (v) g_variant_unref (v);
  return b;
}

static char *
bt_text (GDBusObject *o, const char *iface, const char *name)
{
  GVariant *v = bt_wert (o, iface, name);
  char *s = v ? g_variant_dup_string (v, NULL) : NULL;
  if (v) g_variant_unref (v);
  return s;
}

static void
bt_lesen (Bt *b)
{
  g_clear_pointer (&b->adapter, g_free);
  b->an = FALSE;
  b->verbunden_irgendwas = FALSE;
  if (!b->om) return;
  GList *objs = g_dbus_object_manager_get_objects (b->om);
  for (GList *l = objs; l; l = l->next)
    {
      GDBusObject *o = l->data;
      GDBusInterface *ad = g_dbus_object_get_interface (o, "org.bluez.Adapter1");
      if (ad && !b->adapter)
        {
          b->adapter = g_strdup (g_dbus_object_get_object_path (o));
          b->an = bt_bool (o, "org.bluez.Adapter1", "Powered");
        }
      if (ad) g_object_unref (ad);
      if (bt_bool (o, "org.bluez.Device1", "Connected")) b->verbunden_irgendwas = TRUE;
    }
  g_list_free_full (objs, g_object_unref);
}

static const char *
bt_symbol_fuer (const char *icon)
{
  if (!icon) return "box";
  if (g_str_has_prefix (icon, "audio-head")) return "hoerer";
  if (g_str_has_prefix (icon, "audio")) return "box";
  if (g_str_has_prefix (icon, "input-gaming")) return "pad";
  if (g_str_has_prefix (icon, "input-mouse") || g_str_has_prefix (icon, "input-tablet")) return "maus";
  if (g_str_has_prefix (icon, "input-keyboard")) return "tasten";
  if (g_str_has_prefix (icon, "phone")) return "handy";
  if (g_str_has_prefix (icon, "computer")) return "laptop";
  return "box";
}

static void bt_liste_bauen (Bt *b);

static void
bt_fertig (GObject *q, GAsyncResult *r, gpointer u)
{
  Bt *b = u;
  GError *e = NULL;
  GVariant *v = g_dbus_proxy_call_finish (G_DBUS_PROXY (q), r, &e);
  if (v) g_variant_unref (v);
  g_hash_table_remove (b->warten, g_dbus_proxy_get_object_path (G_DBUS_PROXY (q)));
  if (e)
    {
      g_object_set_data_full (q, "fehler", g_strdup (_("Nicht erreichbar")), g_free);
      g_error_free (e);
    }
  bt_liste_bauen (b);
}

static void
bt_geraet_klick (GtkButton *k, gpointer u)
{
  Bt *b = u;
  const char *pfad = g_object_get_data (G_OBJECT (k), "pfad");
  if (!pfad || g_hash_table_contains (b->warten, pfad)) return;
  GDBusInterface *i = g_dbus_object_manager_get_interface (b->om, pfad, "org.bluez.Device1");
  if (!i) return;
  GDBusObject *o = g_dbus_object_manager_get_object (b->om, pfad);
  gboolean verb = bt_bool (o, "org.bluez.Device1", "Connected");
  g_object_unref (o);
  g_object_set_data (G_OBJECT (i), "fehler", NULL);
  g_hash_table_insert (b->warten, g_strdup (pfad), GINT_TO_POINTER (1));
  g_dbus_proxy_call (G_DBUS_PROXY (i), verb ? "Disconnect" : "Connect", NULL, G_DBUS_CALL_FLAGS_NONE,
                     30000, NULL, bt_fertig, b);
  g_object_unref (i);
  bt_liste_bauen (b);
}

static gboolean
bt_schalter_klick (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) w; (void) e;
  Bt *b = u;
  if (!b->adapter) return TRUE;
  gboolean neu = !b->an;
  if (neu)  /* falls per Funk-Sperre aus: freigeben (darf die angemeldete Person) */
    g_spawn_command_line_async ("rfkill unblock bluetooth", NULL);
  GDBusConnection *c = g_dbus_object_manager_client_get_connection (G_DBUS_OBJECT_MANAGER_CLIENT (b->om));
  g_dbus_connection_call (c, "org.bluez", b->adapter, "org.freedesktop.DBus.Properties", "Set",
                          g_variant_new ("(ssv)", "org.bluez.Adapter1", "Powered", g_variant_new_boolean (neu)),
                          NULL, G_DBUS_CALL_FLAGS_NONE, 10000, NULL, NULL, NULL);
  b->an = neu;
  menue_schalter_setzen (b->schalter, neu);
  return TRUE;
}

static void
bt_koppeln (GtkButton *k, gpointer u)
{
  (void) k;
  Bt *b = u;
  gchar *bm = g_find_program_in_path ("blueman-manager");
  menue_starten (&b->teil.menue, bm ? "blueman-manager" : "boskoop-einstellungen bluetooth");
  g_free (bm);
}

static void
bt_einstellungen (GtkButton *k, gpointer u)
{
  (void) k;
  Bt *b = u;
  gchar *e = g_find_program_in_path ("boskoop-einstellungen");
  menue_starten (&b->teil.menue, e ? "boskoop-einstellungen bluetooth" : "blueman-manager");
  g_free (e);
}

static gint
bt_ordnen (gconstpointer x, gconstpointer y)
{
  GDBusObject *a = *(GDBusObject **) x, *b = *(GDBusObject **) y;
  gboolean ca = bt_bool (a, "org.bluez.Device1", "Connected"), cb = bt_bool (b, "org.bluez.Device1", "Connected");
  if (ca != cb) return ca ? -1 : 1;
  char *na = bt_text (a, "org.bluez.Device1", "Alias"), *nb = bt_text (b, "org.bluez.Device1", "Alias");
  gint r = g_utf8_collate (na ? na : "", nb ? nb : "");
  g_free (na); g_free (nb);
  return r;
}

static void
bt_liste_bauen (Bt *b)
{
  if (!b->liste) return;
  menue_leeren (b->liste);
  if (!b->adapter)
    menue_hinweis (b->liste, _("Kein Bluetooth gefunden."));
  else if (!b->an)
    menue_hinweis (b->liste, _("Bluetooth ist aus."));
  else
    {
      GPtrArray *g = g_ptr_array_new ();
      GList *objs = g_dbus_object_manager_get_objects (b->om);
      gboolean mehr = menue_alt (b->liste);      /* ⌥: Einzelheiten wie am Mac */
      GDBusObject *ad = mehr ? g_dbus_object_manager_get_object (b->om, b->adapter) : NULL;
      if (ad)
        {
          GtkWidget *e = menue_einzelheiten (b->liste);
          char *name = bt_text (ad, "org.bluez.Adapter1", "Alias"), *adr = bt_text (ad, "org.bluez.Adapter1", "Address");
          gtk_widget_set_margin_start (e, 8);
          menue_einzelheit (e, _("Name"), name);
          menue_einzelheit (e, _("Eigene Adresse"), adr);
          menue_einzelheit (e, _("Für andere sichtbar"), bt_bool (ad, "org.bluez.Adapter1", "Discoverable") ? _("Ja") : _("Nein"));
          g_free (name); g_free (adr);
          g_object_unref (ad);
        }
      for (GList *l = objs; l; l = l->next)
        if (bt_bool (l->data, "org.bluez.Device1", "Paired")) g_ptr_array_add (g, l->data);
      g_ptr_array_sort (g, bt_ordnen);
      if (g->len) menue_abschnitt (b->liste, _("Meine Geräte"));
      else menue_hinweis (b->liste, _("Noch kein Gerät gekoppelt."));
      for (guint i = 0; i < g->len; i++)
        {
          GDBusObject *o = g->pdata[i];
          const char *pfad = g_dbus_object_get_object_path (o);
          char *name = bt_text (o, "org.bluez.Device1", "Alias"), *icon = bt_text (o, "org.bluez.Device1", "Icon");
          gboolean verb = bt_bool (o, "org.bluez.Device1", "Connected");
          GVariant *akku = bt_wert (o, "org.bluez.Battery1", "Percentage");
          GDBusInterface *di = g_dbus_object_get_interface (o, "org.bluez.Device1");
          const char *fehler = di ? g_object_get_data (G_OBJECT (di), "fehler") : NULL;
          char *unter;
          if (g_hash_table_contains (b->warten, pfad)) unter = g_strdup (verb ? _("Trennen …") : _("Verbinden …"));
          else if (fehler && !verb) unter = g_strdup (fehler);
          else if (verb && akku) unter = g_strdup_printf (_("Verbunden · %d %%"), g_variant_get_byte (akku));
          else unter = g_strdup (verb ? _("Verbunden") : _("Nicht verbunden"));
          GtkWidget *z = menue_zeile (bt_symbol_fuer (icon), name ? name : "?", unter, verb);
          g_object_set_data_full (G_OBJECT (z), "pfad", g_strdup (pfad), g_free);
          g_signal_connect (z, "clicked", G_CALLBACK (bt_geraet_klick), b);
          gtk_box_pack_start (GTK_BOX (b->liste), z, FALSE, FALSE, 0);
          if (mehr)
            {
              GtkWidget *e = menue_einzelheiten (b->liste);
              char *adr = bt_text (o, "org.bluez.Device1", "Address");
              GVariant *staerke = bt_wert (o, "org.bluez.Device1", "RSSI");
              char *dbm = staerke ? g_strdup_printf ("%d dBm", g_variant_get_int16 (staerke)) : NULL;
              menue_einzelheit (e, _("Adresse"), adr);
              menue_einzelheit (e, _("Empfang"), dbm);
              menue_einzelheit (e, _("Verbindet von selbst"), bt_bool (o, "org.bluez.Device1", "Trusted") ? _("Ja") : _("Nein"));
              g_free (adr); g_free (dbm);
              if (staerke) g_variant_unref (staerke);
            }
          g_free (name); g_free (icon); g_free (unter);
          if (akku) g_variant_unref (akku);
          if (di) g_object_unref (di);
        }
      g_ptr_array_unref (g);
      g_list_free_full (objs, g_object_unref);
    }
  gtk_widget_show_all (b->liste);
  menue_einpassen (&b->teil.menue);
}

static void
bt_menue_zu (gpointer u)
{
  Bt *b = u;
  b->schalter = b->liste = NULL;
}

static void
bt_menue_oeffnen (Bt *b, GtkWidget *anker)
{
  Menue *m = &b->teil.menue;
  m->anker = anker;
  m->zu = bt_menue_zu;
  m->daten = b;
  menue_neu (m);
  bt_lesen (b);
  GtkWidget *k = menue_kopf (m, "Bluetooth", NULL);
  if (b->adapter)
    {
      b->schalter = menue_schalter (b->an, G_CALLBACK (bt_schalter_klick), b);
      gtk_box_pack_end (GTK_BOX (k), b->schalter, FALSE, FALSE, 0);
    }
  b->liste = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_box_pack_start (GTK_BOX (m->inhalt), b->liste, FALSE, FALSE, 0);
  bt_liste_bauen (b);
  menue_alt_folgen (m, (void (*) (gpointer)) (void (*) (void)) bt_liste_bauen, b);
  menue_trenner (m->inhalt);
  GtkWidget *e = menue_textzeile (_("Neues Gerät koppeln …"));
  g_signal_connect (e, "clicked", G_CALLBACK (bt_koppeln), b);
  gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
  e = menue_textzeile (_("Bluetooth-Einstellungen …"));
  g_signal_connect (e, "clicked", G_CALLBACK (bt_einstellungen), b);
  gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
  menue_zeigen (m);
}

static gboolean
bt_neu_jetzt (gpointer u)
{
  Bt *b = u;
  b->neu_id = 0;
  gboolean war = b->an;
  bt_lesen (b);
  if (b->schalter && war != b->an) menue_schalter_setzen (b->schalter, b->an);
  bt_liste_bauen (b);
  teil_neu (&b->teil);
  return G_SOURCE_REMOVE;
}

static void
bt_etwas_neu (Bt *b)
{
  if (!b->neu_id) b->neu_id = g_timeout_add (80, bt_neu_jetzt, b);
}

static void bt_ev_obj (GDBusObjectManager *m, GDBusObject *o, gpointer u) { (void) m; (void) o; bt_etwas_neu (u); }
static void bt_ev_eig (GDBusObjectManagerClient *m, GDBusObjectProxy *o, GDBusProxy *i, GVariant *c, GStrv w, gpointer u)
{ (void) m; (void) o; (void) i; (void) c; (void) w; bt_etwas_neu (u); }
static void bt_ev_besitzer (GObject *o, GParamSpec *p, gpointer u) { (void) o; (void) p; bt_etwas_neu (u); }

static const char *
bt_teil_symbol (Teil *t)
{
  Bt *b = (Bt *) t;
  if (!b->an) return "bluetooth-disabled-symbolic";
  return "bluetooth-active-symbolic";
}

static char *
bt_teil_tipp (Teil *t)
{
  Bt *b = (Bt *) t;
  return g_strdup_printf ("Bluetooth: %s", b->an ? (b->verbunden_irgendwas ? _("Verbunden") : _("Ein")) : _("Aus"));
}

static void bt_teil_oeffnen (Teil *t, GtkWidget *w) { bt_menue_oeffnen ((Bt *) t, w); }
static gboolean bt_teil_da (Teil *t) { return ((Bt *) t)->adapter != NULL; }
static gboolean bt_teil_aktiv (Teil *t) { return ((Bt *) t)->an && ((Bt *) t)->verbunden_irgendwas; }

static Teil *
bt_neu (void)
{
  Bt *b = g_new0 (Bt, 1);
  b->teil.symbol = bt_teil_symbol;
  b->teil.tipp = bt_teil_tipp;
  b->teil.oeffnen = bt_teil_oeffnen;
  b->teil.da = bt_teil_da;
  b->teil.aktiv = bt_teil_aktiv;
  b->warten = g_hash_table_new_full (g_str_hash, g_str_equal, g_free, NULL);
  /* bluetoothd nicht selbst starten: ohne Bluetooth-Adapter geht er nicht an, und die ganze Leiste stuende hier
   * 25 Sekunden still. Kommt ein Adapter, startet ihn das System, dann meldet sich "name-owner" */
  b->om = g_dbus_object_manager_client_new_for_bus_sync (G_BUS_TYPE_SYSTEM, G_DBUS_OBJECT_MANAGER_CLIENT_FLAGS_DO_NOT_AUTO_START,
                                                         "org.bluez", "/", NULL, NULL, NULL, NULL, NULL);
  if (b->om)
    {
      g_signal_connect (b->om, "object-added", G_CALLBACK (bt_ev_obj), b);
      g_signal_connect (b->om, "object-removed", G_CALLBACK (bt_ev_obj), b);
      g_signal_connect (b->om, "interface-proxy-properties-changed", G_CALLBACK (bt_ev_eig), b);
      g_signal_connect (b->om, "notify::name-owner", G_CALLBACK (bt_ev_besitzer), b);
    }
  bt_lesen (b);
  return &b->teil;
}
