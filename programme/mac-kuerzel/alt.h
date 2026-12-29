/* boskoop: ⌥ (alt) in offenen Menues wie am Mac: solange die Taste gedrueckt ist, stehen dort andere Punkte
 * ("In den Papierkorb" -> "Sofort löschen …"), beim Loslassen wieder die normalen.
 *
 * So meldet ein Programm einen solchen Punkt: Es legt ihn als ganz normalen Menuepunkt an, dessen Text mit dem
 * unsichtbaren Zeichen U+2063 beginnt. Einmal = ersetzt den Punkt direkt davor, zweimal = kommt zusaetzlich dazu
 * (wie "Library" im Finder-Menue "Gehe zu"). Der Text geht unveraendert ueber den D-Bus, darum klappt es genauso in
 * der Menueleiste oben, wo ein anderes Programm (die Leiste) das Menue zeichnet. Programme fragen vorher mit der
 * Angabe _BOSKOOP_ALT_MENUE am Wurzelfenster, ob die laufende Leiste das schon kann; sonst staenden beide Punkte da.
 *
 * Ausserdem in der Menueleiste oben fuer fremde Programme: "Schließen" / "Fenster schließen" -> alle Fenster des
 * Programms schliessen.
 *
 * Option key in open menus, like on a Mac: an item whose label starts with U+2063 replaces the item before it while
 * the key is held (twice U+2063: extra item). The label travels over D-Bus, so the global menu bar works the same way.
 * Abschalten / off: Datei ~/.config/boskoop/menue-ohne-alt anlegen. */
#pragma once
#include <gtk/gtk.h>
#include <string.h>
#include <sys/stat.h>
#ifdef GDK_WINDOWING_X11
#include <gdk/gdkx.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#endif

#define ALT_ZEICHEN "\xe2\x81\xa3"   /* U+2063 */
enum { ALT_NICHT, ALT_STATT, ALT_ZUSATZ };

static gboolean alt_gedrueckt, alt_leiste;
static void (*alt_breite_vorher) (GtkWidget *, gint *, gint *);
static void (*alt_hoehe_vorher) (GtkWidget *, gint *, gint *);

static gboolean
alt_aus (void)
{
  static gchar *pfad;
  struct stat st;
  if (!pfad) pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "menue-ohne-alt", NULL);
  return stat (pfad, &st) == 0;
}

/* linke und rechte ⌥: die rechte ist auf der Mac-Belegung die dritte Ebene (Mod5) */
static gboolean
alt_unten (GdkDisplay *anzeige)
{
  return (gdk_keymap_get_modifier_state (gdk_keymap_get_for_display (anzeige)) & (GDK_MOD1_MASK | GDK_MOD5_MASK)) != 0
         && !alt_aus ();
}

static GtkLabel *
alt_schild (GtkWidget *w)
{
  GtkLabel *s = NULL;
  GList *kinder;
  if (GTK_IS_LABEL (w)) return GTK_LABEL (w);
  if (!GTK_IS_CONTAINER (w)) return NULL;
  kinder = gtk_container_get_children (GTK_CONTAINER (w));
  for (GList *l = kinder; l && !s; l = l->next) s = alt_schild (l->data);
  g_list_free (kinder);
  return s;
}

static int
alt_art (GtkWidget *punkt)
{
  GtkLabel *s = GTK_IS_SEPARATOR_MENU_ITEM (punkt) ? NULL : alt_schild (punkt);
  const gchar *t = s ? gtk_label_get_label (s) : NULL;
  if (!t || !g_str_has_prefix (t, ALT_ZEICHEN)) return ALT_NICHT;
  return g_str_has_prefix (t + strlen (ALT_ZEICHEN), ALT_ZEICHEN) ? ALT_ZUSATZ : ALT_STATT;
}

/* ---- Menueleiste oben, fremde Programme: "Schließen" -> "Alle schließen" ---- */
#ifdef GDK_WINDOWING_X11
static const struct { const gchar *normal, *alle; } ALT_SCHLIESSEN[] = {
  { "Schließen", "Alle schließen" }, { "Fenster schließen", "Alle Fenster schließen" },
  { "Close", "Close All" }, { "Close Window", "Close All Windows" },
};

static gboolean
alt_klasse (Display *d, Window w, gchar **klasse)
{
  XClassHint h = { NULL, NULL };
  *klasse = NULL;
  if (XGetClassHint (d, w, &h)) *klasse = g_strdup (h.res_class);
  if (h.res_name) XFree (h.res_name);
  if (h.res_class) XFree (h.res_class);
  return *klasse != NULL;
}

static gulong *
alt_fenster (GdkDisplay *anzeige, const char *was, gulong *n)
{
  Display *d = GDK_DISPLAY_XDISPLAY (anzeige);
  Atom typ;
  int format;
  gulong rest;
  guchar *daten = NULL;
  *n = 0;
  if (XGetWindowProperty (d, DefaultRootWindow (d), gdk_x11_get_xatom_by_name_for_display (anzeige, was), 0, 4096, False,
                          XA_WINDOW, &typ, &format, n, &rest, &daten) != Success || typ != XA_WINDOW || format != 32)
    {
      if (daten) XFree (daten);
      *n = 0;
      return NULL;
    }
  return (gulong *) daten;
}

/* alle Fenster des Programms, das gerade vorne ist: jedes fragt wie sonst auch, ob es sichern soll */
static void
alt_alle_schliessen (GtkMenuItem *punkt, gpointer u)
{
  GdkDisplay *anzeige = gtk_widget_get_display (GTK_WIDGET (punkt));
  Display *d = GDK_DISPLAY_XDISPLAY (anzeige);
  gulong n, m;
  gulong *vorne = alt_fenster (anzeige, "_NET_ACTIVE_WINDOW", &n), *alle = alt_fenster (anzeige, "_NET_CLIENT_LIST", &m);
  gchar *klasse = NULL, *k;
  (void) u;
  gdk_x11_display_error_trap_push (anzeige);
  if (vorne && n && alle && alt_klasse (d, vorne[0], &klasse))
    for (gulong i = 0; i < m; i++)
      {
        if (alt_klasse (d, alle[i], &k) && g_str_equal (k, klasse))
          {
            XEvent e = { 0 };
            e.xclient.type = ClientMessage;
            e.xclient.window = alle[i];
            e.xclient.message_type = gdk_x11_get_xatom_by_name_for_display (anzeige, "_NET_CLOSE_WINDOW");
            e.xclient.format = 32;
            e.xclient.data.l[0] = gtk_get_current_event_time ();
            e.xclient.data.l[1] = 2;
            XSendEvent (d, DefaultRootWindow (d), False, SubstructureRedirectMask | SubstructureNotifyMask, &e);
          }
        g_free (k);
      }
  XFlush (d);
  gdk_x11_display_error_trap_pop_ignored (anzeige);
  if (vorne) XFree (vorne);
  if (alle) XFree (alle);
  g_free (klasse);
}

/* Diese Punkte gehoeren dem Menue-Modell des Programms: kein eigener Punkt daneben (GTK zaehlt die Stellen), sondern
 * Text und Wirkung desselben Punkts tauschen, solange ⌥ gedrueckt ist */
static void
alt_schliessen_tauschen (GtkWidget *punkt, gboolean an)
{
  gboolean ist = g_object_get_data (G_OBJECT (punkt), "boskoop-alt-alle") != NULL;
  guint signal = g_signal_lookup ("activate", GTK_TYPE_MENU_ITEM);
  GtkLabel *s = alt_schild (punkt);
  if (!s || ist == an) return;
  for (guint i = 0; i < G_N_ELEMENTS (ALT_SCHLIESSEN); i++)
    {
      if (!g_str_equal (gtk_label_get_text (s), an ? ALT_SCHLIESSEN[i].normal : ALT_SCHLIESSEN[i].alle)) continue;
      if (an)
        {
          g_object_set_data_full (G_OBJECT (punkt), "boskoop-alt-alle", g_strdup (gtk_label_get_label (s)), g_free);
          g_signal_handlers_block_matched (punkt, G_SIGNAL_MATCH_ID, signal, 0, NULL, NULL, NULL);
          g_signal_connect (punkt, "activate", G_CALLBACK (alt_alle_schliessen), NULL);
          gtk_label_set_text (s, ALT_SCHLIESSEN[i].alle);
        }
      else
        {
          g_signal_handlers_disconnect_by_func (punkt, alt_alle_schliessen, NULL);
          g_signal_handlers_unblock_matched (punkt, G_SIGNAL_MATCH_ID, signal, 0, NULL, NULL, NULL);
          gtk_label_set_text_with_mnemonic (s, g_object_get_data (G_OBJECT (punkt), "boskoop-alt-alle"));
          g_object_set_data (G_OBJECT (punkt), "boskoop-alt-alle", NULL);
        }
      return;
    }
}

static void
alt_schliessen (GList *kinder, gboolean an)
{
  /* bietet das Programm "Alle schließen" selbst an, bleibt alles, wie es ist */
  for (GList *l = kinder; an && l; l = l->next)
    {
      GtkLabel *s = GTK_IS_SEPARATOR_MENU_ITEM (l->data) ? NULL : alt_schild (l->data);
      for (guint i = 0; s && i < G_N_ELEMENTS (ALT_SCHLIESSEN); i++)
        {
          const gchar *t = gtk_label_get_text (s);
          while (g_str_has_prefix (t, ALT_ZEICHEN)) t += strlen (ALT_ZEICHEN);
          if (g_str_equal (t, ALT_SCHLIESSEN[i].alle) && !g_object_get_data (l->data, "boskoop-alt-alle")) return;
        }
    }
  for (GList *l = kinder; l; l = l->next)
    if (g_str_equal (G_OBJECT_TYPE_NAME (l->data), "GtkModelMenuItem")) alt_schliessen_tauschen (l->data, an);
}
#endif

/* zu: beim naechsten Oeffnen misst GTK die Groesse wieder selbst */
static void
alt_zu (GtkWidget *menue, gpointer u)
{
  (void) u;
  g_signal_handlers_disconnect_by_func (menue, alt_zu, NULL);
  gtk_window_set_resizable (GTK_WINDOW (gtk_widget_get_toplevel (menue)), FALSE);
}

/* ein Punkt mehr oder weniger: GTK haelt die Groesse eines offenen Menues fest, es bekaeme sonst Pfeile zum Rollen */
static void
alt_groesse (GtkWidget *menue)
{
  GtkWidget *oben = gtk_widget_get_toplevel (menue);
  GtkWidget *bei = gtk_menu_get_attach_widget (GTK_MENU (menue));
  GtkRequisition g;
  GdkRectangle platz;
  gint x, y, leiste, alt = gdk_window_get_height (gtk_widget_get_window (oben));

  gtk_widget_get_preferred_size (oben, NULL, &g);
  gdk_window_get_origin (gtk_widget_get_window (oben), &x, &y);
  /* Dock unten: das Menue steht darueber und waechst nach oben, nicht ueber die Symbole */
  bei = bei ? gtk_widget_get_toplevel (bei) : NULL;
  if (bei && GTK_IS_WINDOW (bei) && gtk_widget_get_window (bei)
      && gtk_window_get_type_hint (GTK_WINDOW (bei)) == GDK_WINDOW_TYPE_HINT_DOCK)
    {
      gdk_window_get_origin (gtk_widget_get_window (bei), NULL, &leiste);
      if (leiste + gdk_window_get_height (gtk_widget_get_window (bei)) > y + alt)
        {
          y += alt - g.height;
          gtk_window_move (GTK_WINDOW (oben), x, y);
        }
    }
  gdk_monitor_get_workarea (gdk_display_get_monitor_at_window (gtk_widget_get_display (oben), gtk_widget_get_window (oben)),
                            &platz);
  if (y + g.height > platz.y + platz.height) return;
  if (!gtk_window_get_resizable (GTK_WINDOW (oben)))
    {
      gtk_window_set_resizable (GTK_WINDOW (oben), TRUE);
      g_signal_connect (menue, "unmap", G_CALLBACK (alt_zu), NULL);
    }
  gtk_window_resize (GTK_WINDOW (oben), g.width, g.height);
}

/* Sichtbarkeit aller Punkte an den Stand der Taste anpassen; mehrfach aufrufen schadet nicht */
static void
alt_anwenden (GtkWidget *menue, gboolean an)
{
  GList *kinder = gtk_container_get_children (GTK_CONTAINER (menue));
  gboolean hoeher = FALSE;
  GtkWidget *davor = NULL, *gewaehlt = gtk_menu_shell_get_selected_item (GTK_MENU_SHELL (menue)), *neu = NULL;

#ifdef GDK_WINDOWING_X11
  if (alt_leiste) alt_schliessen (kinder, an);
#endif
  for (GList *l = kinder; l; l = l->next)
    {
      GtkWidget *w = l->data;
      int art = alt_art (w);
      if (art == ALT_NICHT) { davor = w; continue; }
      if (art == ALT_STATT && davor)
        {
          gboolean weg = g_object_get_data (G_OBJECT (davor), "boskoop-alt-weg") != NULL;
          if (!weg && !gtk_widget_get_visible (davor))   /* das Programm blendet den Punkt selbst aus */
            {
              gtk_widget_hide (w);
              davor = NULL;
              continue;
            }
          if (an && !weg)
            {
              g_object_set_data (G_OBJECT (davor), "boskoop-alt-weg", GINT_TO_POINTER (1));
              gtk_widget_hide (davor);
            }
          else if (!an && weg)
            {
              g_object_set_data (G_OBJECT (davor), "boskoop-alt-weg", NULL);
              gtk_widget_show (davor);
            }
          if (gewaehlt && gewaehlt == (an ? davor : w)) neu = an ? w : davor;
          davor = NULL;
        }
      else if (gewaehlt == w && !an)
        gtk_menu_shell_deselect (GTK_MENU_SHELL (menue));
      if (gtk_widget_get_visible (w) != an)
        {
          gtk_widget_set_visible (w, an);
          hoeher |= art == ALT_ZUSATZ;
        }
    }
  g_list_free (kinder);
  /* der Punkt unter dem Zeiger bleibt markiert, auch wenn er gerade ein anderer geworden ist */
  if (neu && gtk_widget_get_sensitive (neu))
    {
      /* gleich an die Stelle des alten: sonst rollt GTK das Menue zu der Stelle, an der er noch gar nicht liegt */
      GtkAllocation stelle;
      gtk_widget_get_allocation (gewaehlt, &stelle);
      gtk_widget_size_allocate (neu, &stelle);
      gtk_menu_shell_select_item (GTK_MENU_SHELL (menue), neu);
    }
  else if (neu) gtk_menu_shell_deselect (GTK_MENU_SHELL (menue));
  if (hoeher && gtk_widget_get_mapped (menue)) alt_groesse (menue);
}

/* GTK misst ein Menue, bevor es erscheint und immer wenn Punkte dazukommen (oben fuellt das Programm es erst nach dem
 * Oeffnen). Genau dann einrichten. Ein Menue, das nur ueber den D-Bus gezeigt wird, misst niemand: dort bleiben alle
 * Punkte sichtbar und kommen so bei der Leiste an. */
static void
alt_messen (GtkWidget *menue)
{
  if (!gtk_widget_get_mapped (menue)) alt_gedrueckt = alt_unten (gtk_widget_get_display (menue));
  alt_anwenden (menue, alt_gedrueckt);
}

/* Breite fuer beide Fassungen zugleich, damit das Menue beim Druecken nicht springt. GTK misst verborgene Punkte mit 0,
 * darum ihren Inhalt messen und den Rand eines sichtbaren Punkts dazurechnen */
static void
alt_breite (GtkWidget *menue, gint *min, gint *nat)
{
  gint da = 0, weg = 0, rand = 0, n;
  GList *kinder;

  alt_messen (menue);
  alt_breite_vorher (menue, min, nat);
  kinder = gtk_container_get_children (GTK_CONTAINER (menue));
  for (GList *l = kinder; l; l = l->next)
    {
      GtkWidget *inhalt = gtk_bin_get_child (GTK_BIN (l->data));
      gboolean sichtbar = gtk_widget_get_visible (l->data);
      if (!inhalt || GTK_IS_SEPARATOR_MENU_ITEM (l->data)) continue;
      if (!sichtbar && !g_object_get_data (l->data, "boskoop-alt-weg") && alt_art (l->data) == ALT_NICHT) continue;
      gtk_widget_get_preferred_width (inhalt, NULL, &n);
      if (sichtbar)
        {
          gint ganz;
          gtk_widget_get_preferred_width (l->data, NULL, &ganz);
          rand = MAX (rand, ganz - n);
          da = MAX (da, ganz);
        }
      else weg = MAX (weg, n);
    }
  g_list_free (kinder);
  if (weg && weg + rand > da)
    {
      *min += weg + rand - da;
      *nat += weg + rand - da;
    }
}

static void
alt_hoehe (GtkWidget *menue, gint *min, gint *nat)
{
  alt_messen (menue);
  alt_hoehe_vorher (menue, min, nat);
}

/* kommt bei jedem Druck einer Umschalttaste, auch wenn ein anderes Fenster die Tastatur hat */
static void
alt_taste (GdkKeymap *k, gpointer anzeige)
{
  gboolean an = (gdk_keymap_get_modifier_state (k) & (GDK_MOD1_MASK | GDK_MOD5_MASK)) != 0;
  GList *fenster;

  if (an == alt_gedrueckt) return;
  if (an && alt_aus ()) return;
  alt_gedrueckt = an;
  fenster = gtk_window_list_toplevels ();
  g_list_foreach (fenster, (GFunc) (void (*) (void)) g_object_ref, NULL);
  for (GList *l = fenster; l; l = l->next)
    {
      GtkWidget *kind = gtk_widget_get_mapped (l->data) ? gtk_bin_get_child (GTK_BIN (l->data)) : NULL;
      if (kind && GTK_IS_MENU (kind) && gtk_widget_get_mapped (kind)) alt_anwenden (kind, an);
    }
  g_list_free_full (fenster, g_object_unref);
}

static void
menue_alt_anzeige (GdkDisplay *anzeige)
{
  if (alt_leiste && alt_breite_vorher)
    {
      gulong eins = 1;
      gdk_property_change (gdk_screen_get_root_window (gdk_display_get_default_screen (anzeige)),
                           gdk_atom_intern_static_string ("_BOSKOOP_ALT_MENUE"), gdk_atom_intern_static_string ("CARDINAL"),
                           32, GDK_PROP_MODE_REPLACE, (const guchar *) &eins, 1);
    }
  g_signal_connect (gdk_keymap_get_for_display (anzeige), "state-changed", G_CALLBACK (alt_taste), anzeige);
}

static void
menue_alt (void)
{
  GtkWidgetClass *k = g_type_class_ref (GTK_TYPE_MENU);
  gchar *name = NULL;

  if (k->get_preferred_width == alt_breite) return;
  alt_breite_vorher = k->get_preferred_width;
  alt_hoehe_vorher = k->get_preferred_height;
  k->get_preferred_width = alt_breite;
  k->get_preferred_height = alt_hoehe;
  /* nicht /proc/self/comm: die Leiste nennt ihre Teile dort um ("panel-15-appmen") */
  name = g_file_read_link ("/proc/self/exe", NULL);
  if (name) alt_leiste = g_str_has_suffix (name, "/xfce4-panel") || strstr (name, "/panel/wrapper-") != NULL;
  g_free (name);
}
