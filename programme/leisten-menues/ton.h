/* boskoop: Ton-Menue. Lautstaerke als 16-Stufen-Regler, Ausgabe- und Eingabegeraete mit einem Klick
 * wechseln (alle laufenden Toene ziehen mit). Spricht direkt mit PipeWire/PulseAudio (libpulse),
 * merkt Aenderungen sofort (auch von den Lautstaerketasten) und braucht keine Abfrage im Takt. */
#pragma once
#include <pulse/pulseaudio.h>
#include <pulse/glib-mainloop.h>
#include "menue.h"

typedef struct {
  guint32 index;
  char *name, *titel, *unter, *symbol;
  gboolean eingang;
} TonGeraet;

typedef struct {
  Teil teil;                      /* muss vorne stehen */
  pa_glib_mainloop *schleife;
  pa_context *ctx;
  gboolean bereit;
  GPtrArray *ausgaenge, *eingaenge, *neu_aus, *neu_ein;
  char *std_aus, *std_ein, *neu_std_aus, *neu_std_ein;
  int offen;                      /* laufende Abfragen */
  pa_cvolume lautstaerke;
  gboolean stumm;
  double wert;                    /* 0..1 der Standard-Ausgabe */
  guint nachladen_id, setzen_id, wieder_id;
  Regler regler;
  GtkWidget *regler_w, *prozent, *liste;
} Ton;

static void ton_nachladen (Ton *t);
static void ton_liste_bauen (Ton *t);

static void
geraet_frei (gpointer p)
{
  TonGeraet *g = p;
  g_free (g->name); g_free (g->titel); g_free (g->unter); g_free (g->symbol);
  g_free (g);
}

/* Name, Untertitel und Symbol, die ein Mensch versteht */
static TonGeraet *
geraet_neu (guint32 index, const char *name, const char *beschr, pa_proplist *pl,
            const char *port, int kanaele, gboolean eingang)
{
  TonGeraet *g = g_new0 (TonGeraet, 1);
  g->index = index;
  g->name = g_strdup (name);
  g->eingang = eingang;
  const char *bus = pa_proplist_gets (pl, PA_PROP_DEVICE_BUS);
  const char *form = pa_proplist_gets (pl, PA_PROP_DEVICE_FORM_FACTOR);
  const char *produkt = pa_proplist_gets (pl, "device.product.name");
  gboolean hoerer = form && (g_str_equal (form, "headphone") || g_str_equal (form, "headset"));
  gboolean klinke = port && (strstr (port, "headphone") || strstr (port, "headset"));
  gboolean hdmi = (port && (strstr (port, "hdmi") || strstr (port, "iec958")))
                  || (beschr && (strstr (beschr, "HDMI") || strstr (beschr, "DisplayPort")));
  if (bus && g_str_equal (bus, "bluetooth"))
    {
      g->titel = g_strdup (beschr);
      g->unter = g_strdup ("Bluetooth");
      g->symbol = g_strdup (hoerer || eingang ? "hoerer" : "box");
    }
  else if (bus && g_str_equal (bus, "usb"))
    {
      g->titel = g_strdup (produkt && *produkt ? produkt : beschr);
      if (hoerer) { g->unter = g_strdup ("USB"); g->symbol = g_strdup ("hoerer"); }
      else
        {
          g->unter = kanaele > 2 ? g_strdup_printf (_("USB · %d Kanäle"), kanaele) : g_strdup ("USB");
          g->symbol = g_strdup ("pult");
        }
    }
  else if (hdmi && !eingang)
    {
      g->titel = g_strdup (_("Bildschirm"));
      g->unter = g_strdup (port && strstr (port, "iec958") ? _("Digital") : "HDMI / DisplayPort");
      g->symbol = g_strdup ("schirm");
    }
  else if (eingang)
    {
      if (klinke) { g->titel = g_strdup (_("Headset-Mikrofon")); g->symbol = g_strdup ("hoerer"); }
      else if (bus && g_str_equal (bus, "pci")) { g->titel = g_strdup (_("Eingebautes Mikrofon")); g->symbol = g_strdup ("mikro"); }
      else { g->titel = g_strdup (beschr); g->symbol = g_strdup ("mikro"); }
    }
  else if (klinke)
    {
      g->titel = g_strdup (_("Kopfhörer"));
      g->unter = g_strdup (_("Kopfhörer-Buchse"));
      g->symbol = g_strdup ("hoerer");
    }
  else if (bus && g_str_equal (bus, "pci"))
    {
      g->titel = g_strdup (_("Eingebaute Lautsprecher"));
      g->symbol = g_strdup ("laptop");
    }
  else
    {
      g->titel = g_strdup (beschr ? beschr : name);
      g->symbol = g_strdup ("box");
    }
  return g;
}

/* ---------- Lesen ---------- */
static void
ton_fertig (Ton *t)
{
  if (--t->offen > 0) return;
  g_ptr_array_unref (t->ausgaenge); t->ausgaenge = t->neu_aus; t->neu_aus = NULL;
  g_ptr_array_unref (t->eingaenge); t->eingaenge = t->neu_ein; t->neu_ein = NULL;
  g_free (t->std_aus); t->std_aus = t->neu_std_aus; t->neu_std_aus = NULL;
  g_free (t->std_ein); t->std_ein = t->neu_std_ein; t->neu_std_ein = NULL;
  teil_neu (&t->teil);
  if (t->teil.menue.fenster)
    {
      if (!t->regler.zieht && !t->setzen_id)
        {
          t->regler.wert = t->stumm ? 0 : t->wert;
          if (t->regler_w) gtk_widget_queue_draw (t->regler_w);
        }
      ton_liste_bauen (t);
    }
}

static void
ton_server (pa_context *c, const pa_server_info *i, void *u)
{
  (void) c;
  Ton *t = u;
  if (i)
    {
      t->neu_std_aus = g_strdup (i->default_sink_name);
      t->neu_std_ein = g_strdup (i->default_source_name);
    }
  ton_fertig (t);
}

static gboolean
port_fehlt (const pa_sink_port_info *p)
{
  return p && p->available == PA_PORT_AVAILABLE_NO;
}

static void
ton_senke (pa_context *c, const pa_sink_info *i, int ende, void *u)
{
  (void) c;
  Ton *t = u;
  if (ende) { ton_fertig (t); return; }
  if (!i) return;
  gboolean standard = t->neu_std_aus && g_str_equal (t->neu_std_aus, i->name);
  if (port_fehlt (i->active_port) && !standard) return;
  if (g_str_has_prefix (i->name, "auto_null")) return;
  g_ptr_array_add (t->neu_aus, geraet_neu (i->index, i->name, i->description, i->proplist,
                                           i->active_port ? i->active_port->name : NULL,
                                           i->channel_map.channels, FALSE));
}

static void
ton_quelle (pa_context *c, const pa_source_info *i, int ende, void *u)
{
  (void) c;
  Ton *t = u;
  if (ende) { ton_fertig (t); return; }
  if (!i || i->monitor_of_sink != PA_INVALID_INDEX) return;
  if (i->active_port && i->active_port->available == PA_PORT_AVAILABLE_NO
      && !(t->neu_std_ein && g_str_equal (t->neu_std_ein, i->name))) return;
  g_ptr_array_add (t->neu_ein, geraet_neu (i->index, i->name, i->description, i->proplist,
                                           i->active_port ? i->active_port->name : NULL,
                                           i->channel_map.channels, TRUE));
}

/* Lautstaerke der Standard-Ausgabe (eigene Abfrage nach dem Namen) */
static void
ton_std_senke (pa_context *c, const pa_sink_info *i, int ende, void *u)
{
  (void) c;
  Ton *t = u;
  if (ende || !i) return;
  t->lautstaerke = i->volume;
  t->stumm = i->mute;
  t->wert = CLAMP ((double) pa_cvolume_max (&i->volume) / PA_VOLUME_NORM, 0, 1);
  teil_neu (&t->teil);
  if (t->teil.menue.fenster && !t->regler.zieht && !t->setzen_id)
    {
      t->regler.wert = t->stumm ? 0 : t->wert;
      if (t->regler_w) gtk_widget_queue_draw (t->regler_w);
    }
  if (t->prozent)
    {
      char p[16];
      g_snprintf (p, sizeof p, "%d %%", (int) lround ((t->stumm ? 0 : t->wert) * 100));
      gtk_label_set_text (GTK_LABEL (t->prozent), p);
    }
}

static void
ton_server_fuer_vol (pa_context *c, const pa_server_info *i, void *u)
{
  if (i && i->default_sink_name)
    pa_operation_unref (pa_context_get_sink_info_by_name (c, i->default_sink_name, ton_std_senke, u));
}

static gboolean
ton_nachladen_jetzt (gpointer u)
{
  Ton *t = u;
  t->nachladen_id = 0;
  if (!t->bereit) return G_SOURCE_REMOVE;
  if (t->offen > 0) { t->nachladen_id = g_timeout_add (60, ton_nachladen_jetzt, t); return G_SOURCE_REMOVE; }
  t->neu_aus = g_ptr_array_new_with_free_func (geraet_frei);
  t->neu_ein = g_ptr_array_new_with_free_func (geraet_frei);
  t->offen = 3;
  /* zuerst die Standardgeraete, dann die Listen (Reihenfolge bleibt im Server erhalten) */
  pa_operation_unref (pa_context_get_server_info (t->ctx, ton_server, t));
  pa_operation_unref (pa_context_get_sink_info_list (t->ctx, ton_senke, t));
  pa_operation_unref (pa_context_get_source_info_list (t->ctx, ton_quelle, t));
  pa_operation_unref (pa_context_get_server_info (t->ctx, ton_server_fuer_vol, t));
  return G_SOURCE_REMOVE;
}

static void
ton_nachladen (Ton *t)
{
  if (!t->nachladen_id) t->nachladen_id = g_timeout_add (40, ton_nachladen_jetzt, t);
}

static void
ton_ereignis (pa_context *c, pa_subscription_event_type_t e, uint32_t idx, void *u)
{
  (void) c; (void) e; (void) idx;
  ton_nachladen (u);
}

static gboolean ton_verbinden (gpointer u);

static void
ton_zustand (pa_context *c, void *u)
{
  Ton *t = u;
  switch (pa_context_get_state (c))
    {
    case PA_CONTEXT_READY:
      t->bereit = TRUE;
      pa_context_set_subscribe_callback (c, ton_ereignis, t);
      pa_operation_unref (pa_context_subscribe (c, PA_SUBSCRIPTION_MASK_SINK | PA_SUBSCRIPTION_MASK_SOURCE
                                                   | PA_SUBSCRIPTION_MASK_SERVER | PA_SUBSCRIPTION_MASK_CARD, NULL, NULL));
      ton_nachladen (t);
      break;
    case PA_CONTEXT_FAILED:
    case PA_CONTEXT_TERMINATED:
      t->bereit = FALSE;
      t->offen = 0;
      if (t->ctx == c)
        {
          pa_context_unref (c);
          t->ctx = NULL;
          /* Tondienst neu gestartet (z. B. nach Update): spaeter wieder verbinden */
          if (!t->wieder_id) t->wieder_id = g_timeout_add_seconds (2, ton_verbinden, t);
        }
      teil_neu (&t->teil);
      break;
    default:
      break;
    }
}

static gboolean
ton_verbinden (gpointer u)
{
  Ton *t = u;
  t->wieder_id = 0;
  pa_proplist *pl = pa_proplist_new ();
  pa_proplist_sets (pl, PA_PROP_APPLICATION_NAME, "boskoop-leiste");
  pa_proplist_sets (pl, PA_PROP_APPLICATION_ID, "at.macfixer.boskoop.leiste");
  t->ctx = pa_context_new_with_proplist (pa_glib_mainloop_get_api (t->schleife), "boskoop-leiste", pl);
  pa_proplist_free (pl);
  pa_context_set_state_callback (t->ctx, ton_zustand, t);
  if (pa_context_connect (t->ctx, NULL, PA_CONTEXT_NOFAIL, NULL) < 0)
    {
      pa_context_unref (t->ctx);
      t->ctx = NULL;
      t->wieder_id = g_timeout_add_seconds (5, ton_verbinden, t);
    }
  return G_SOURCE_REMOVE;
}

static void
ton_start (Ton *t)
{
  t->schleife = pa_glib_mainloop_new (NULL);
  t->ausgaenge = g_ptr_array_new_with_free_func (geraet_frei);
  t->eingaenge = g_ptr_array_new_with_free_func (geraet_frei);
  ton_verbinden (t);
}

/* ---------- Aendern ---------- */
static gboolean
ton_setzen_jetzt (gpointer u)
{
  Ton *t = u;
  t->setzen_id = 0;
  if (!t->bereit || !t->std_aus) return G_SOURCE_REMOVE;
  pa_cvolume v = t->lautstaerke;
  if (v.channels == 0) pa_cvolume_init (&v), v.channels = 2;
  pa_volume_t neu = (pa_volume_t) lround (t->regler.wert * PA_VOLUME_NORM);
  pa_cvolume_scale (&v, neu);
  if (pa_cvolume_max (&t->lautstaerke) == PA_VOLUME_MUTED || v.channels == 0) pa_cvolume_set (&v, v.channels ? v.channels : 2, neu);
  pa_operation_unref (pa_context_set_sink_volume_by_name (t->ctx, t->std_aus, &v, NULL, NULL));
  pa_operation_unref (pa_context_set_sink_mute_by_name (t->ctx, t->std_aus, t->regler.wert <= 0, NULL, NULL));
  t->lautstaerke = v;
  return G_SOURCE_REMOVE;
}

static void
ton_regler_geaendert (double v, gpointer u)
{
  Ton *t = u;
  if (t->prozent)
    {
      char p[16];
      g_snprintf (p, sizeof p, "%d %%", (int) lround (v * 100));
      gtk_label_set_text (GTK_LABEL (t->prozent), p);
    }
  if (t->teil.menue.fenster) gtk_widget_queue_draw (t->teil.menue.fenster);
  if (!t->setzen_id) t->setzen_id = g_timeout_add (40, ton_setzen_jetzt, t);
}

/* Laufende Toene auf das neue Geraet umziehen (PulseAudio tut das nicht immer selbst) */
static void
ton_umziehen_aus (pa_context *c, const pa_sink_input_info *i, int ende, void *u)
{
  if (ende || !i) return;
  /* Ausgaenge von Loopback- und Filter-Geraeten (z. B. "Lautsprecher nur links", Mono-Ton) gehoeren
     fest zu ihrem Geraet. Zogen sie mit um, landete der interne Lautsprecher auf dem USB-Interface. */
  if (pa_proplist_gets (i->proplist, "node.link-group")) return;
  const char *passiv = pa_proplist_gets (i->proplist, "node.passive");
  if (passiv && !strcmp (passiv, "true")) return;
  pa_operation_unref (pa_context_move_sink_input_by_name (c, i->index, u, NULL, NULL));
}

static void
ton_umziehen_ein (pa_context *c, const pa_source_output_info *i, int ende, void *u)
{
  if (ende || !i) return;
  const char *id = pa_proplist_gets (i->proplist, PA_PROP_APPLICATION_ID);
  if (id && strstr (id, "pavucontrol")) return;
  if (pa_proplist_gets (i->proplist, "node.link-group")) return;
  pa_operation_unref (pa_context_move_source_output_by_name (c, i->index, u, NULL, NULL));
}

static void
ton_geraet_klick (GtkButton *b, gpointer u)
{
  Ton *t = u;
  TonGeraet *g = g_object_get_data (G_OBJECT (b), "geraet");
  if (!g || !t->bereit) return;
  /* Name bleibt bis zum Ende der Abfragen gueltig */
  char *name = g_strdup (g->name);
  g_object_set_data_full (G_OBJECT (t->teil.menue.fenster), g->eingang ? "neu-ein" : "neu-aus", name, g_free);
  if (g->eingang)
    {
      pa_operation_unref (pa_context_set_default_source (t->ctx, name, NULL, NULL));
      pa_operation_unref (pa_context_get_source_output_info_list (t->ctx, ton_umziehen_ein, name));
    }
  else
    {
      pa_operation_unref (pa_context_set_default_sink (t->ctx, name, NULL, NULL));
      pa_operation_unref (pa_context_get_sink_input_info_list (t->ctx, ton_umziehen_aus, name));
    }
  /* sofort zeigen, was gewaehlt ist; das Menue bleibt offen */
  g_free (g->eingang ? t->std_ein : t->std_aus);
  if (g->eingang) t->std_ein = g_strdup (g->name); else t->std_aus = g_strdup (g->name);
  ton_liste_bauen (t);
}

static void
ton_einstellungen (GtkButton *b, gpointer u)
{
  (void) b;
  Ton *t = u;
  gchar *e = g_find_program_in_path ("boskoop-einstellungen");
  menue_starten (&t->teil.menue, e ? "boskoop-einstellungen ton" : "pavucontrol");
  g_free (e);
}

static void
ton_liste_bauen (Ton *t)
{
  if (!t->liste) return;
  GList *alt = gtk_container_get_children (GTK_CONTAINER (t->liste));
  for (GList *l = alt; l; l = l->next) gtk_widget_destroy (l->data);
  g_list_free (alt);
  GtkWidget *box = t->liste;
  for (int teil = 0; teil < 2; teil++)
    {
      GPtrArray *a = teil ? t->eingaenge : t->ausgaenge;
      const char *std = teil ? t->std_ein : t->std_aus;
      if (!a || a->len == 0) continue;
      menue_abschnitt (box, teil ? _("Eingabe") : _("Ausgabe"));
      for (guint i = 0; i < a->len; i++)
        {
          TonGeraet *g = a->pdata[i];
          gboolean an = std && g_str_equal (std, g->name);
          GtkWidget *z = menue_zeile (g->symbol, g->titel, g->unter, an);
          g_object_set_data (G_OBJECT (z), "geraet", g);
          g_signal_connect (z, "clicked", G_CALLBACK (ton_geraet_klick), t);
          gtk_box_pack_start (GTK_BOX (box), z, FALSE, FALSE, 0);
        }
    }
  if (!t->bereit)
    {
      GtkWidget *l = menue_label (_("Der Tondienst startet gerade …"), "klein");
      gtk_widget_set_margin_start (l, 8);
      gtk_box_pack_start (GTK_BOX (box), l, FALSE, FALSE, 4);
    }
  gtk_widget_show_all (box);
  if (t->teil.menue.fenster) gtk_window_resize (GTK_WINDOW (t->teil.menue.fenster), 1, 1);
}

static gboolean
ton_lautsymbol_malen (GtkWidget *w, cairo_t *cr, gpointer u)
{
  Ton *t = u;
  double v = t->regler.wert;
  cairo_set_source_rgba (cr, 0.953, 0.937, 0.906, 1);
  pixel_malen (cr, v <= 0 ? "stumm" : v < 0.4 ? "leise" : "laut", 0, 0,
               gtk_widget_get_allocated_width (w), gtk_widget_get_allocated_height (w), 2);
  return FALSE;
}

static void
ton_menue_zu (gpointer u)
{
  Ton *t = u;
  t->regler_w = t->prozent = t->liste = NULL;
  t->regler.zieht = FALSE;
}

static void ton_schritt (Ton *t, int richtung);

/* Lautstaerketasten bei offenem Tonmenue: hier selbst, ohne das Overlay (der Regler zeigt es schon) */
static gboolean
ton_menue_taste (gpointer u, GdkEventKey *e)
{
  Ton *t = u;
  if (!t->bereit) return FALSE;
  gboolean fein = (e->state & GDK_SHIFT_MASK) && (e->state & GDK_MOD1_MASK);
  int r = 0;
  if (e->keyval == GDK_KEY_AudioRaiseVolume) r = 1;
  else if (e->keyval == GDK_KEY_AudioLowerVolume) r = -1;
  else if (e->keyval == GDK_KEY_AudioMute)
    {
      if (t->std_aus) pa_operation_unref (pa_context_set_sink_mute_by_name (t->ctx, t->std_aus, !t->stumm, NULL, NULL));
      return TRUE;
    }
  else return FALSE;
  if (!fein) { ton_schritt (t, r); return TRUE; }
  t->regler.wert = CLAMP ((t->stumm ? 0 : t->wert) + r / (4.0 * STUFEN), 0, 1);
  t->wert = t->regler.wert;
  t->stumm = t->wert <= 0;
  ton_setzen_jetzt (t);
  teil_neu (&t->teil);
  return TRUE;
}

static void
ton_menue_oeffnen (Ton *t, GtkWidget *anker)
{
  Menue *m = &t->teil.menue;
  m->anker = anker;
  m->zu = ton_menue_zu;
  m->taste = ton_menue_taste;
  m->daten = t;
  menue_neu (m);
  menue_kopf (m, _("Ton"), &t->prozent);
  GtkWidget *r = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 8);
  gtk_widget_set_margin_start (r, 8);
  gtk_widget_set_margin_end (r, 8);
  gtk_widget_set_margin_bottom (r, 2);
  GtkWidget *sym = gtk_drawing_area_new ();
  gtk_widget_set_size_request (sym, 20, 22);
  g_object_set_data (G_OBJECT (sym), "symbol", (gpointer) "laut");
  g_signal_connect (sym, "draw", G_CALLBACK (ton_lautsymbol_malen), t);
  gtk_box_pack_start (GTK_BOX (r), sym, FALSE, FALSE, 0);
  t->regler.wert = t->stumm ? 0 : t->wert;
  t->regler.geaendert = ton_regler_geaendert;
  t->regler.daten = t;
  t->regler_w = menue_regler (&t->regler);
  gtk_box_pack_start (GTK_BOX (r), t->regler_w, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (m->inhalt), r, FALSE, FALSE, 0);
  char p[16];
  g_snprintf (p, sizeof p, "%d %%", (int) lround (t->regler.wert * 100));
  gtk_label_set_text (GTK_LABEL (t->prozent), p);
  t->liste = gtk_box_new (GTK_ORIENTATION_VERTICAL, 0);
  gtk_box_pack_start (GTK_BOX (m->inhalt), t->liste, FALSE, FALSE, 0);
  ton_liste_bauen (t);
  menue_trenner (m->inhalt);
  GtkWidget *e = menue_textzeile (_("Ton-Einstellungen …"));
  g_signal_connect (e, "clicked", G_CALLBACK (ton_einstellungen), t);
  gtk_box_pack_start (GTK_BOX (m->inhalt), e, FALSE, FALSE, 0);
  menue_zeigen (m);
  gtk_widget_grab_focus (t->regler_w);
  ton_nachladen (t);
}

/* Name des Symbols fuer die Leiste (Symbolthema, passt zu den anderen Symbolen oben) */
static const char *
ton_symbolname (Ton *t)
{
  if (!t->bereit) return "audio-volume-muted-symbolic";
  if (t->stumm || t->wert <= 0.001) return "audio-volume-muted-symbolic";
  if (t->wert < 0.34) return "audio-volume-low-symbolic";
  if (t->wert < 0.67) return "audio-volume-medium-symbolic";
  return "audio-volume-high-symbolic";
}

/* Mausrad auf dem Symbol: lauter/leiser in 16 Stufen */
static void
ton_schritt (Ton *t, int richtung)
{
  if (!t->bereit) return;
  double v = round ((t->stumm ? 0 : t->wert) * STUFEN) + richtung;
  t->regler.wert = CLAMP (v / STUFEN, 0, 1);
  t->wert = t->regler.wert;
  t->stumm = t->wert <= 0;
  ton_setzen_jetzt (t);
  teil_neu (&t->teil);
}

/* ---------- als Teil der Leiste ---------- */
static const char *ton_teil_symbol (Teil *t) { return ton_symbolname ((Ton *) t); }
static char *
ton_teil_tipp (Teil *t)
{
  Ton *o = (Ton *) t;
  return g_strdup_printf ("%s: %d %%", _("Ton"), (int) lround ((o->stumm ? 0 : o->wert) * 100));
}
static void ton_teil_oeffnen (Teil *t, GtkWidget *a) { ton_menue_oeffnen ((Ton *) t, a); }
static void ton_teil_rad (Teil *t, int r) { ton_schritt ((Ton *) t, r); }

static Teil *
ton_neu (void)
{
  Ton *t = g_new0 (Ton, 1);
  t->teil.symbol = ton_teil_symbol;
  t->teil.tipp = ton_teil_tipp;
  t->teil.oeffnen = ton_teil_oeffnen;
  t->teil.rad = ton_teil_rad;
  ton_start (t);
  return &t->teil;
}
