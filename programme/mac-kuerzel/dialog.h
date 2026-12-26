/* dialog.h: alle Hinweis- und Nachfragefenster (GtkMessageDialog) sehen gleich aus, wie am Mac:
 * Programmsymbol oben, Text mittig, breite Knoepfe (zwei nebeneinander, sonst untereinander mit dem
 * wichtigsten oben), keine Titelleiste, runde Ecken. Gilt fuer jedes GTK-3-Programm, auch fuer die von Mint
 * und Xfce, weil das Modul in alle geladen wird. Eigene Fenster (boskoop-passwort) nutzen dieselben Klassen:
 * "boskoop-hinweis" am Fenster, "boskoop-hinweis-kopf"/"-text" an den Beschriftungen.
 * Aus: Datei ~/.config/boskoop/dialoge-wie-frueher anlegen (gilt fuer neu geoeffnete Fenster).
 * All message and confirmation dialogs of GTK 3 programs look the same, like alerts on a Mac. */
#ifndef BOSKOOP_DIALOG_H
#define BOSKOOP_DIALOG_H
#include <gtk/gtk.h>
#include <sys/stat.h>

#define HINWEIS_BREIT 260
#define HINWEIS_BREIT_LANG 420  /* bei viel Text, sonst wird das Fenster zu hoch */
#define HINWEIS_VIEL_TEXT 280
#define HINWEIS_LUECKE 8
#define HINWEIS_POLSTER 8  /* GtkButtonBox gibt jedem Knopf 2 x 4 Punkte dazu (child-internal-pad-x) */

static const gchar HINWEIS_CSS[] =
  /* Platzhalter in Eingabefeldern grau statt orange (WhiteSur); GTK beachtet hier keine Deckkraft, darum gemischt */
  "@define-color placeholder_text_color mix(@theme_bg_color, @theme_fg_color, 0.5);"
  ".boskoop-hinweis, .boskoop-hinweis > box, .boskoop-hinweis .dialog-vbox,"
  ".boskoop-hinweis .dialog-action-box, .boskoop-hinweis .dialog-action-area {"
  "  background-image: none; background-color: @theme_bg_color; border: none; }"
  ".boskoop-hinweis > box, .boskoop-hinweis .dialog-vbox { border-radius: 12px; }"
  ".boskoop-hinweis decoration { border-radius: 12px; }"
  ".boskoop-hinweis.csd { border-radius: 12px; }"
  ".boskoop-hinweis headerbar.boskoop-leer, .boskoop-hinweis .boskoop-leer {"
  "  min-height: 0; padding: 0; margin: 0; border: none; box-shadow: none; background: none; }"
  ".boskoop-hinweis .boskoop-hinweis-kopf { font-weight: 700; font-size: 1em; }"
  ".boskoop-hinweis .boskoop-hinweis-text { font-size: 0.92em; font-weight: 400; }"
  ".boskoop-hinweis .dialog-action-area { margin: 0; padding: 0; }"
  /* die Knoepfe unten sehen in allen anderen Dialogen (.dialog) genauso aus */
  ".dialog:not(.boskoop-hinweis) .dialog-action-area button { min-width: 60px; }"
  ".boskoop-hinweis .dialog-action-area button, .dialog .dialog-action-area button {"
  "  min-height: 20px; padding: 4px 10px; margin: 0; border: none; border-radius: 7px; box-shadow: none;"
  "  background-image: none; background-color: alpha(@theme_fg_color, 0.12); color: @theme_fg_color; }"
  ".boskoop-hinweis .dialog-action-area button:hover, .dialog .dialog-action-area button:hover { background-color: alpha(@theme_fg_color, 0.18); }"
  ".boskoop-hinweis .dialog-action-area button:active, .dialog .dialog-action-area button:active { background-color: alpha(@theme_fg_color, 0.26); }"
  ".boskoop-hinweis .dialog-action-area button:focus, .dialog .dialog-action-area button:focus {"
  "  outline: 2px solid alpha(@theme_selected_bg_color, 0.6); outline-offset: 0; -gtk-outline-radius: 8px; }"
  ".boskoop-hinweis .dialog-action-area button:disabled, .dialog .dialog-action-area button:disabled { color: alpha(@theme_fg_color, 0.4); }"
  ".boskoop-hinweis .dialog-action-area button.destructive-action, .dialog .dialog-action-area button.destructive-action { color: mix(@theme_fg_color, #ff2d30, 0.78); }"
  ".boskoop-hinweis .dialog-action-area button.suggested-action, .dialog .dialog-action-area button.suggested-action {"
  "  background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }"
  ".boskoop-hinweis .dialog-action-area button.suggested-action:hover, .dialog .dialog-action-area button.suggested-action:hover {"
  "  background-color: shade(@theme_selected_bg_color, 1.08); }"
  ".boskoop-hinweis .dialog-action-area button.suggested-action:active, .dialog .dialog-action-area button.suggested-action:active {"
  "  background-color: shade(@theme_selected_bg_color, 0.9); }"
  ".boskoop-hinweis .dialog-action-area button.suggested-action:disabled, .dialog .dialog-action-area button.suggested-action:disabled {"
  "  background-color: alpha(@theme_selected_bg_color, 0.4); }"
  ".boskoop-hinweis .dialog-action-area button label, .dialog .dialog-action-area button label { padding: 0; }";

static void (*alt_hinweis_zeigen) (GtkWidget *);

static gboolean
hinweis_aus (void)
{
  gchar *pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "dialoge-wie-frueher", NULL);
  struct stat st;
  gboolean aus = stat (pfad, &st) == 0;

  g_free (pfad);
  return aus;
}

static void
hinweis_klasse (GtkWidget *w, const gchar *klasse)
{
  gtk_style_context_add_class (gtk_widget_get_style_context (w), klasse);
}

/* Symbol des Programms, das fragt; findet sich keins, das zur Art des Hinweises */
static GtkWidget *
hinweis_symbol (GtkWindow *d, GtkMessageType art)
{
  GtkIconTheme *thema = gtk_icon_theme_get_for_screen (gtk_widget_get_screen (GTK_WIDGET (d)));
  GtkWindow *eltern = gtk_window_get_transient_for (d);
  GApplication *app = g_application_get_default ();
  const gchar *namen[7] = { 0 };
  GtkWidget *bild = NULL;
  guint n = 0;

  namen[n++] = gtk_window_get_icon_name (d);
  namen[n++] = eltern ? gtk_window_get_icon_name (eltern) : NULL;
  namen[n++] = gtk_window_get_default_icon_name ();
  namen[n++] = app ? g_application_get_application_id (app) : NULL;
  namen[n++] = g_get_prgname ();
  namen[n++] = art == GTK_MESSAGE_ERROR ? "dialog-error" : art == GTK_MESSAGE_WARNING ? "dialog-warning"
               : art == GTK_MESSAGE_QUESTION ? "dialog-question" : "dialog-information";
  for (guint i = 0; i < n && !bild; i++)
    {
      if (i == 3 && eltern && gtk_window_get_icon (eltern))  /* Fenster mit fertigem Bild statt Namen */
        {
          GdkPixbuf *p = gtk_window_get_icon (eltern);
          if (gdk_pixbuf_get_width (p) >= 48)
            {
              GdkPixbuf *k = gdk_pixbuf_scale_simple (p, 64, 64, GDK_INTERP_BILINEAR);
              bild = gtk_image_new_from_pixbuf (k);
              g_object_unref (k);
              break;
            }
        }
      if (namen[i] && *namen[i] && gtk_icon_theme_has_icon (thema, namen[i]))
        {
          bild = gtk_image_new_from_icon_name (namen[i], GTK_ICON_SIZE_DIALOG);
          gtk_image_set_pixel_size (GTK_IMAGE (bild), 64);
        }
    }
  return bild;
}

/* GTK zeigt je nach Art selbst ein Bild (Fragezeichen, Ausrufezeichen); ein eigenes des Programms bleibt */
static gboolean
hinweis_bild_von_gtk (GtkWidget *bild)
{
  const gchar *name = NULL;

  if (!bild || !gtk_widget_get_visible (bild) || !GTK_IS_IMAGE (bild)
      || gtk_image_get_storage_type (GTK_IMAGE (bild)) == GTK_IMAGE_EMPTY)
    return TRUE;
  if (gtk_image_get_storage_type (GTK_IMAGE (bild)) != GTK_IMAGE_ICON_NAME)
    return FALSE;
  gtk_image_get_icon_name (GTK_IMAGE (bild), &name, NULL);
  return !name || g_str_has_prefix (name, "dialog-");
}

static gboolean
hinweis_ziehen (GtkWidget *w, GdkEventButton *e, gpointer daten)
{
  (void) daten;
  if (e->type != GDK_BUTTON_PRESS || e->button != GDK_BUTTON_PRIMARY)
    return FALSE;
  gtk_window_begin_move_drag (GTK_WINDOW (w), e->button, (gint) e->x_root, (gint) e->y_root, e->time);
  return TRUE;
}

static void
hinweis_textlaenge (GtkWidget *w, gpointer daten)
{
  if (GTK_IS_LABEL (w) && gtk_widget_get_visible (w))
    *(glong *) daten += g_utf8_strlen (gtk_label_get_text (GTK_LABEL (w)), -1);
}

static void
hinweis_beschriftung (GtkWidget *w, gpointer daten)
{
  gint *wievielte = daten;

  if (!GTK_IS_LABEL (w))
    return;
  gtk_label_set_xalign (GTK_LABEL (w), 0.5);
  gtk_label_set_justify (GTK_LABEL (w), GTK_JUSTIFY_CENTER);
  gtk_label_set_line_wrap (GTK_LABEL (w), TRUE);
  gtk_label_set_line_wrap_mode (GTK_LABEL (w), PANGO_WRAP_WORD_CHAR);
  gtk_label_set_width_chars (GTK_LABEL (w), -1);
  gtk_label_set_max_width_chars (GTK_LABEL (w), 1);  /* Breite geben die Knoepfe und size_request vor */
  gtk_widget_set_halign (w, GTK_ALIGN_FILL);
  gtk_widget_set_hexpand (w, TRUE);
  hinweis_klasse (w, (*wievielte)++ == 0 ? "boskoop-hinweis-kopf" : "boskoop-hinweis-text");
}

/* Eingabefelder fuellen die Breite, statt das Fenster breiter zu machen */
static void
hinweis_felder (GtkWidget *w, gpointer daten)
{
  if (GTK_IS_ENTRY (w))
    {
      if (gtk_entry_get_width_chars (GTK_ENTRY (w)) < 0)
        gtk_entry_set_width_chars (GTK_ENTRY (w), 1);
    }
  else if (GTK_IS_CONTAINER (w))
    gtk_container_foreach (GTK_CONTAINER (w), hinweis_felder, daten);
}

static void
hinweis_knoepfe (GtkDialog *d, gint ganz)
{
G_GNUC_BEGIN_IGNORE_DEPRECATIONS
  GtkWidget *leiste = gtk_dialog_get_action_area (d);
G_GNUC_END_IGNORE_DEPRECATIONS
  GList *alle, *l, *sichtbar = NULL;
  GtkWidget *standard = gtk_window_get_default_widget (GTK_WINDOW (d));
  gboolean betont = FALSE;
  gint breit = 0, n = 0;

  if (!GTK_IS_BUTTON_BOX (leiste))
    return;
  alle = gtk_container_get_children (GTK_CONTAINER (leiste));
  for (l = alle; l; l = l->next)
    {
      GtkStyleContext *s = gtk_widget_get_style_context (l->data);
      gint nat;

      if (!gtk_widget_get_visible (l->data))
        continue;
      gtk_widget_get_preferred_width (l->data, NULL, &nat);
      breit = MAX (breit, nat);
      betont = betont || gtk_style_context_has_class (s, "suggested-action");
      sichtbar = g_list_append (sichtbar, l->data);
      n++;
    }
  if (n == 0)
    {
      gtk_widget_hide (leiste);
      g_list_free (alle);
      return;
    }
  /* Der Knopf fuer die Eingabetaste ist farbig; ein einzelner Knopf immer */
  if (!betont && n == 1)
    hinweis_klasse (sichtbar->data, "suggested-action");
  else if (!betont && standard && g_list_find (sichtbar, standard)
           && !gtk_style_context_has_class (gtk_widget_get_style_context (standard), "destructive-action"))
    hinweis_klasse (standard, "suggested-action");

  gtk_button_box_set_layout (GTK_BUTTON_BOX (leiste), GTK_BUTTONBOX_CENTER);
  gtk_box_set_spacing (GTK_BOX (leiste), HINWEIS_LUECKE);
  if (n == 2 && breit <= (ganz - HINWEIS_LUECKE) / 2)
    breit = (ganz - HINWEIS_LUECKE) / 2;
  else
    {
      breit = MAX (breit, ganz);
      gtk_orientable_set_orientation (GTK_ORIENTABLE (leiste), GTK_ORIENTATION_VERTICAL);
      /* untereinander steht der letzte (die Bestaetigung) oben, "Abbrechen" unten */
      for (l = sichtbar; l; l = l->next)
        gtk_box_reorder_child (GTK_BOX (leiste), l->data, 0);
      for (l = sichtbar; l; l = l->next)
        if (gtk_dialog_get_response_for_widget (d, l->data) == GTK_RESPONSE_CANCEL)
          gtk_box_reorder_child (GTK_BOX (leiste), l->data, -1);
    }
  for (l = sichtbar; l; l = l->next)
    gtk_widget_set_size_request (l->data, breit - HINWEIS_POLSTER, -1);
  g_list_free (sichtbar);
  g_list_free (alle);
}

static void
hinweis_umbauen (GtkWidget *w)
{
  GtkWidget *bereich = gtk_message_dialog_get_message_area (GTK_MESSAGE_DIALOG (w));
  GtkWidget *reihe = gtk_widget_get_parent (bereich), *inhalt, *bild = NULL, *leer;
  GtkMessageType art = GTK_MESSAGE_INFO;
  gint wievielte = 0, breit;
  glong zeichen = 0;

  g_object_get (w, "message-type", &art, NULL);
G_GNUC_BEGIN_IGNORE_DEPRECATIONS
  bild = gtk_message_dialog_get_image (GTK_MESSAGE_DIALOG (w));
G_GNUC_END_IGNORE_DEPRECATIONS

  hinweis_klasse (w, "boskoop-hinweis");
  if (!gtk_window_get_titlebar (GTK_WINDOW (w)) || !gtk_widget_get_visible (gtk_window_get_titlebar (GTK_WINDOW (w))))
    {
      leer = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 0);  /* leere Titelleiste: runde Ecken und Schatten */
      hinweis_klasse (leer, "boskoop-leer");
      gtk_widget_set_no_show_all (leer, TRUE);
      gtk_window_set_titlebar (GTK_WINDOW (w), leer);
    }
  gtk_window_set_resizable (GTK_WINDOW (w), FALSE);
  gtk_widget_add_events (w, GDK_BUTTON_PRESS_MASK);
  g_signal_connect (w, "button-press-event", G_CALLBACK (hinweis_ziehen), NULL);

  inhalt = gtk_dialog_get_content_area (GTK_DIALOG (w));
  gtk_container_set_border_width (GTK_CONTAINER (w), 0);
  gtk_container_set_border_width (GTK_CONTAINER (inhalt), 0);
  g_object_set (inhalt, "margin", 20, NULL);
  gtk_box_set_spacing (GTK_BOX (inhalt), 16);
  if (GTK_IS_BOX (reihe) && reihe != inhalt)
    {
      gtk_orientable_set_orientation (GTK_ORIENTABLE (reihe), GTK_ORIENTATION_VERTICAL);
      gtk_box_set_spacing (GTK_BOX (reihe), 12);
      gtk_container_set_border_width (GTK_CONTAINER (reihe), 0);
      g_object_set (reihe, "margin", 0, NULL);
      if (hinweis_bild_von_gtk (bild))
        {
          if (bild)
            gtk_widget_hide (bild);
          bild = hinweis_symbol (GTK_WINDOW (w), art);
          if (bild)
            {
              gtk_box_pack_start (GTK_BOX (reihe), bild, FALSE, FALSE, 0);
              gtk_box_reorder_child (GTK_BOX (reihe), bild, 0);
              gtk_widget_show (bild);
            }
        }
      if (bild)
        {
          gtk_widget_set_halign (bild, GTK_ALIGN_CENTER);
          gtk_widget_set_valign (bild, GTK_ALIGN_START);
        }
    }
  gtk_box_set_spacing (GTK_BOX (bereich), 6);
  gtk_container_foreach (GTK_CONTAINER (bereich), hinweis_textlaenge, &zeichen);
  breit = zeichen > HINWEIS_VIEL_TEXT ? HINWEIS_BREIT_LANG : HINWEIS_BREIT;
  gtk_widget_set_size_request (bereich, breit, -1);
  gtk_container_foreach (GTK_CONTAINER (bereich), hinweis_beschriftung, &wievielte);
  gtk_container_foreach (GTK_CONTAINER (bereich), hinweis_felder, NULL);
  hinweis_knoepfe (GTK_DIALOG (w), breit);
}

static void
hinweis_zeigen (GtkWidget *w)
{
  /* nur einmal und nur, solange das Fenster noch nicht gebaut ist (sonst geht die Titelleiste nicht mehr) */
  if (!g_object_get_data (G_OBJECT (w), "boskoop-hinweis") && !gtk_widget_get_realized (w) && !hinweis_aus ())
    {
      g_object_set_data (G_OBJECT (w), "boskoop-hinweis", GINT_TO_POINTER (1));
      hinweis_umbauen (w);
    }
  alt_hinweis_zeigen (w);
}

static void
hinweise_wie_am_mac (void)
{
  GtkWidgetClass *k = g_type_class_ref (GTK_TYPE_MESSAGE_DIALOG);

  if (k->show == hinweis_zeigen) return;
  alt_hinweis_zeigen = k->show;
  k->show = hinweis_zeigen;
}

#endif
