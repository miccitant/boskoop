/* ausschalten.h: das Fenster hinter dem Ausschaltknopf (Abmelden, Neustart, Ausschalten ...) im boskoop-Stil.
 * Das Fenster selbst bleibt das von Xfce (xfce4-session, "xfce4-session-logout"): Was die Knoepfe tun, welche es gibt
 * und wer was darf, entscheidet weiter Xfce. Hier wird es nur umgeraeumt, bevor es erscheint: eine Reihe grosser
 * Symbole ohne graue Kaesten, runde Ecken, dieselben Worte wie im Apfelmenue, kein Symbol im Dock und oben in der
 * Leiste "Abmelden" statt "xfce4-session". Die Symbole kommen aus dem gewaehlten Symbolsatz (xfsm-logout usw. in
 * pixel-symbole/namen.txt).
 * Sieht das Fenster einmal anders aus als erwartet (neue Xfce-Fassung), bleibt es, wie es ist.
 * Aus: wie bei allen Hinweisfenstern die Datei ~/.config/boskoop/dialoge-wie-frueher anlegen.
 * The Xfce log out window in boskoop style. Xfce still decides what the buttons do; only the look changes. */
#ifndef BOSKOOP_AUSSCHALTEN_H
#define BOSKOOP_AUSSCHALTEN_H
#include <gtk/gtk.h>
#include "dialog.h"

#define AUS_STARTER "/usr/share/applications/xfce4-session-logout.desktop"
#define AUS_KNOPF 108   /* Breite einer Kachel */
#define AUS_SYMBOL 64

static const gchar AUS_CSS[] =
  /* Fenster durchsichtig, die Karte darin traegt Farbe, Ecken und Schatten */
  ".boskoop-ausschalten, .boskoop-ausschalten decoration {"
  "  background: none; background-color: transparent; border: none; box-shadow: none; }"
  ".boskoop-ausschalten > box { background-image: none; background-color: @theme_bg_color; border-radius: 16px;"
  "  margin: 36px; padding: 22px 20px 20px; border: none;"
  "  box-shadow: 0 0 0 1px alpha(@theme_fg_color, 0.14), 0 6px 20px rgba(0, 0, 0, 0.36); }"
  ".boskoop-ausschalten.boskoop-ohne-compositor > box { border-radius: 0; margin: 0;"
  "  box-shadow: inset 0 0 0 1px alpha(@theme_fg_color, 0.25); }"
  ".boskoop-ausschalten > box box { background: none; }"
  ".boskoop-ausschalten label { color: @theme_fg_color; }"
  ".boskoop-ausschalten .boskoop-hinweis-kopf { font-weight: 700; font-size: 1.15em; }"
  ".boskoop-ausschalten .boskoop-hinweis-text { font-size: 0.92em; opacity: 0.7; }"
  ".boskoop-ausschalten .xfsm-logout-buttons button { background: none; background-color: transparent; border: none;"
  "  box-shadow: none; border-radius: 12px; padding: 8px 2px; color: @theme_fg_color; transition: background-color 120ms ease-out; }"
  ".boskoop-ausschalten .xfsm-logout-buttons button label { padding: 0; font-weight: 400; }"
  ".boskoop-ausschalten .xfsm-logout-buttons button:hover { background-color: alpha(@theme_fg_color, 0.09); }"
  ".boskoop-ausschalten .xfsm-logout-buttons button:active { background-color: alpha(@theme_fg_color, 0.18); }"
  ".boskoop-ausschalten .xfsm-logout-buttons button:focus { background-color: alpha(@theme_fg_color, 0.07);"
  "  outline: 2px solid alpha(@theme_selected_bg_color, 0.75); outline-offset: -2px; -gtk-outline-radius: 12px; }"
  ".boskoop-ausschalten .xfsm-logout-buttons button:disabled { opacity: 0.4; }"
  ".boskoop-ausschalten checkbutton { font-size: 0.92em; }";

/* Reihenfolge der Kacheln: links, was das Konto betrifft, rechts, was den ganzen Computer betrifft */
static const struct { const gchar *symbol, *ersatz, *de, *en; } AUS_KACHELN[] = {
  { "xfsm-logout",      "system-log-out",   "Abmelden",             "Log Out" },
  { "xfsm-switch-user", "system-users",     "Benutzer wechseln",    "Switch User" },
  { "xfsm-suspend",     "system-suspend",   "Ruhezustand",          "Sleep" },
  { "xfsm-hibernate",   "system-hibernate", NULL,                   NULL },   /* zwei Arten, Xfces Worte bleiben */
  { "xfsm-reboot",      "system-reboot",    "Neustart",             "Restart" },
  { "xfsm-shutdown",    "system-shutdown",  "Ausschalten",          "Shut Down" },
};

static void (*alt_dialog_bauen) (GtkWidget *);

/* 0 = Deutsch, 1 = Englisch, -1 = andere Sprache (dann bleiben Xfces Worte) */
static gint
aus_sprache (void)
{
  const gchar *s = g_get_language_names ()[0];

  return g_str_has_prefix (s, "de") ? 0 : g_str_has_prefix (s, "en") || !g_strcmp0 (s, "C") ? 1 : -1;
}

static void
aus_suchen (GtkWidget *w, gpointer daten)
{
  struct { const gchar *klasse; GtkWidget *fund; } *s = daten;

  if (s->fund)
    return;
  if (gtk_style_context_has_class (gtk_widget_get_style_context (w), s->klasse))
    s->fund = w;
  else if (GTK_IS_CONTAINER (w))
    gtk_container_forall (GTK_CONTAINER (w), aus_suchen, daten);
}

static GtkWidget *
aus_finden (GtkWidget *w, const gchar *klasse)
{
  struct { const gchar *klasse; GtkWidget *fund; } s = { klasse, NULL };

  gtk_container_forall (GTK_CONTAINER (w), aus_suchen, &s);
  return s.fund;
}

/* welche Kachel ist dieser Knopf? Erkannt am Symbolnamen, den Xfce gesetzt hat */
static gint
aus_kachel (GtkWidget *knopf, GtkWidget **bild, GtkWidget **text)
{
  GtkWidget *kasten = GTK_IS_BUTTON (knopf) ? gtk_bin_get_child (GTK_BIN (knopf)) : NULL;
  GList *k, *l;
  gint art = -1;

  *bild = *text = NULL;
  if (!GTK_IS_BOX (kasten))
    return -1;
  k = gtk_container_get_children (GTK_CONTAINER (kasten));
  for (l = k; l; l = l->next)
    if (GTK_IS_IMAGE (l->data)) *bild = l->data;
    else if (GTK_IS_LABEL (l->data)) *text = l->data;
  g_list_free (k);
  if (*bild && *text && gtk_image_get_storage_type (GTK_IMAGE (*bild)) == GTK_IMAGE_ICON_NAME)
    {
      const gchar *name = NULL;
      gtk_image_get_icon_name (GTK_IMAGE (*bild), &name, NULL);
      for (guint i = 0; name && i < G_N_ELEMENTS (AUS_KACHELN) && art < 0; i++)
        if (!strcmp (name, AUS_KACHELN[i].symbol) || g_str_has_prefix (name, AUS_KACHELN[i].ersatz))
          art = i;
    }
  return art;
}

static void
aus_knopf (GtkWidget *knopf, GtkWidget *bild, GtkWidget *text, const gchar *wort)
{
  if (wort)
    {
      gtk_label_set_text (GTK_LABEL (text), wort);
      atk_object_set_name (gtk_widget_get_accessible (knopf), wort);
    }
  gtk_label_set_line_wrap (GTK_LABEL (text), TRUE);
  gtk_label_set_justify (GTK_LABEL (text), GTK_JUSTIFY_CENTER);
  gtk_label_set_max_width_chars (GTK_LABEL (text), 1);   /* die Breite gibt die Kachel vor */
  gtk_widget_set_hexpand (text, TRUE);
  gtk_image_set_pixel_size (GTK_IMAGE (bild), AUS_SYMBOL);
  gtk_container_set_border_width (GTK_CONTAINER (gtk_bin_get_child (GTK_BIN (knopf))), 4);
  gtk_box_set_spacing (GTK_BOX (gtk_bin_get_child (GTK_BIN (knopf))), 8);
  gtk_widget_set_size_request (knopf, AUS_KNOPF, -1);
}

static gboolean
aus_umbauen (GtkWidget *w)
{
  GtkWidget *kopf = aus_finden (w, "xfsm-logout-label"), *knoepfe = aus_finden (w, "xfsm-logout-buttons");
  GtkWidget *gefunden[G_N_ELEMENTS (AUS_KACHELN)][3] = { { NULL } }, *zweiter[3] = { NULL };
  GtkWidget *reihe, *haupt, *unter, *fokus, *abbrechen, *mitte;
  GList *reihen, *r, *k, *l;
  gint sprache = aus_sprache (), zahl = 0;
  GdkScreen *schirm = gtk_widget_get_screen (w);
  GdkVisual *klar = gdk_screen_get_rgba_visual (schirm);
  gchar *text;

  if (!GTK_IS_LABEL (kopf) || !GTK_IS_BOX (knoepfe))
    return FALSE;
  haupt = gtk_widget_get_parent (kopf);
  reihen = gtk_container_get_children (GTK_CONTAINER (knoepfe));
  if (!reihen || !GTK_IS_BOX (haupt) || !GTK_IS_BOX (reihen->data))
    {
      g_list_free (reihen);
      return FALSE;
    }

  /* erst nur schauen: kennen wir jeden Knopf? Sonst nichts anfassen */
  for (r = reihen; r; r = r->next)
    {
      k = GTK_IS_BOX (r->data) ? gtk_container_get_children (GTK_CONTAINER (r->data)) : NULL;
      for (l = k; l; l = l->next)
        {
          GtkWidget *bild, *wort, **ziel;
          gint art = aus_kachel (l->data, &bild, &wort);

          ziel = art < 0 ? NULL : !gefunden[art][0] ? gefunden[art] : !zweiter[0] ? zweiter : NULL;
          if (!ziel)
            {
              g_list_free (k);
              g_list_free (reihen);
              return FALSE;
            }
          ziel[0] = l->data, ziel[1] = bild, ziel[2] = wort;
          zahl++;
        }
      g_list_free (k);
    }

  fokus = gtk_window_get_focus (GTK_WINDOW (w));
  reihe = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 4);
  gtk_box_set_homogeneous (GTK_BOX (reihe), TRUE);
  gtk_widget_set_halign (reihe, GTK_ALIGN_CENTER);
  for (guint i = 0; i <= G_N_ELEMENTS (AUS_KACHELN); i++)
    {
      GtkWidget **g = i < G_N_ELEMENTS (AUS_KACHELN) ? gefunden[i] : zweiter;

      if (!g[0])
        continue;
      aus_knopf (g[0], g[1], g[2], g == zweiter || sprache < 0 ? NULL : sprache ? AUS_KACHELN[i].en : AUS_KACHELN[i].de);
      g_object_ref (g[0]);
      gtk_container_remove (GTK_CONTAINER (gtk_widget_get_parent (g[0])), g[0]);
      gtk_box_pack_start (GTK_BOX (reihe), g[0], TRUE, TRUE, 0);
      g_object_unref (g[0]);
    }
  for (r = reihen; r; r = r->next)
    gtk_widget_hide (r->data);
  g_list_free (reihen);
  gtk_box_pack_start (GTK_BOX (knoepfe), reihe, FALSE, FALSE, 0);
  gtk_widget_show (reihe);
  if (fokus)
    gtk_widget_grab_focus (fokus);

  /* Kopf: was das Fenster will, darunter leise, wer angemeldet ist */
  gtk_label_set_attributes (GTK_LABEL (kopf), NULL);
  hinweis_klasse (kopf, "boskoop-hinweis-kopf");
  if (sprache >= 0)
    {
      const gchar *name = g_get_real_name ();

      if (!name || !*name || !strcmp (name, "Unknown"))
        name = g_get_user_name ();
      gtk_label_set_text (GTK_LABEL (kopf), sprache ? "Shut down or log out?" : "Ausschalten oder abmelden?");
      text = g_strdup_printf (sprache ? "Logged in as %s" : "Angemeldet als %s", name);
      unter = gtk_label_new (text);
      g_free (text);
      gtk_label_set_ellipsize (GTK_LABEL (unter), PANGO_ELLIPSIZE_END);
      hinweis_klasse (unter, "boskoop-hinweis-text");
      gtk_box_pack_start (GTK_BOX (haupt), unter, FALSE, FALSE, 0);
      gtk_box_reorder_child (GTK_BOX (haupt), unter, 1);
      gtk_widget_set_margin_bottom (unter, 10);
      gtk_widget_show (unter);
    }
  k = gtk_container_get_children (GTK_CONTAINER (haupt));
  for (l = k; l; l = l->next)
    if (GTK_IS_SEPARATOR (l->data))
      gtk_widget_hide (l->data);
  g_list_free (k);
  gtk_container_set_border_width (GTK_CONTAINER (haupt), 0);

  /* "Sitzung speichern" bleibt, nur mittig, leiser und verstaendlich */
  mitte = gtk_widget_get_parent (knoepfe);
  k = gtk_container_get_children (GTK_CONTAINER (mitte));
  for (l = k; l; l = l->next)
    if (GTK_IS_CHECK_BUTTON (l->data))
      {
        gtk_widget_set_halign (l->data, GTK_ALIGN_CENTER);
        gtk_widget_set_margin_top (l->data, 6);
        if (sprache >= 0)
          gtk_button_set_label (GTK_BUTTON (l->data), sprache ? "Reopen programs when logging back in"
                                                              : "Programme beim nächsten Anmelden wieder öffnen");
      }
  g_list_free (k);

  /* Abbrechen wie in allen boskoop-Fenstern: mittig und breit */
  abbrechen = gtk_dialog_get_widget_for_response (GTK_DIALOG (w), GTK_RESPONSE_CANCEL);
G_GNUC_BEGIN_IGNORE_DEPRECATIONS
  gtk_button_box_set_layout (GTK_BUTTON_BOX (gtk_dialog_get_action_area (GTK_DIALOG (w))), GTK_BUTTONBOX_CENTER);
G_GNUC_END_IGNORE_DEPRECATIONS
  if (abbrechen)
    gtk_widget_set_size_request (abbrechen, 200, -1);
  gtk_container_set_border_width (GTK_CONTAINER (w), 0);
  gtk_container_set_border_width (GTK_CONTAINER (gtk_dialog_get_content_area (GTK_DIALOG (w))), 0);
  gtk_box_set_spacing (GTK_BOX (gtk_dialog_get_content_area (GTK_DIALOG (w))), 12);

  hinweis_klasse (w, "boskoop-hinweis");
  hinweis_klasse (w, "boskoop-ausschalten");
  if (klar && gdk_screen_is_composited (schirm))
    gtk_widget_set_visual (w, klar);
  else
    hinweis_klasse (w, "boskoop-ohne-compositor");
  gtk_window_set_skip_taskbar_hint (GTK_WINDOW (w), TRUE);
  gtk_window_set_skip_pager_hint (GTK_WINDOW (w), TRUE);
  return zahl > 0;
}

/* Vor dem Bauen des Fensters: danach gingen Durchsichtigkeit und Fensterhinweise nicht mehr */
static void
aus_bauen (GtkWidget *w)
{
  gboolean unser = !gtk_widget_get_realized (w) && !strcmp (G_OBJECT_TYPE_NAME (w), "XfsmLogoutDialog")
                   && !hinweis_aus () && aus_umbauen (w);

  alt_dialog_bauen (w);
  if (unser && g_file_test (AUS_STARTER, G_FILE_TEST_EXISTS))
    /* daran erkennt bamf (Leiste, Dock), wie das Fenster heisst */
    gdk_property_change (gtk_widget_get_window (w), gdk_atom_intern_static_string ("_BAMF_DESKTOP_FILE"),
                         gdk_atom_intern_static_string ("STRING"), 8, GDK_PROP_MODE_REPLACE,
                         (const guchar *) AUS_STARTER, strlen (AUS_STARTER));
}

/* nur in xfce4-session. Muss vor dem ersten Abmelde-Fenster laufen: dessen Klasse erbt die Funktion von GtkDialog */
static void
ausschalten_schoen (void)
{
  GtkWidgetClass *k;

  if (g_strcmp0 (g_get_prgname (), "xfce4-session") != 0)
    return;
  k = g_type_class_ref (GTK_TYPE_DIALOG);
  if (k->realize == aus_bauen)
    return;
  alt_dialog_bauen = k->realize;
  k->realize = aus_bauen;
}

#endif
