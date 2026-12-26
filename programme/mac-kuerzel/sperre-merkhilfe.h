/* sperre-merkhilfe.h: Merkhilfe am Sperrbildschirm stehen lassen.
 * Nach drei falschen Passwoertern gibt PAM die Merkhilfe aus (programme/merkhilfe), der Bildschirmschoner
 * (xfce4-screensaver-dialog) zeigt sie an, raeumt sein Meldungsfeld aber 3 s nach jedem Fehlversuch leer.
 * Hier kommt sie dann wieder hin. Wirkt nur in diesem einen Programm.
 * Keeps the password hint visible on the lock screen (xfce4-screensaver clears messages after 3 s). */
#ifndef BOSKOOP_SPERRE_MERKHILFE_H
#define BOSKOOP_SPERRE_MERKHILFE_H
#include <gtk/gtk.h>
#include <gtk/gtkx.h>
#include <string.h>
#include "dialog.h"

static gchar *merkhilfe_text;

static gboolean
merkhilfe_wieder (gpointer daten)
{
  GtkWidget *feld = daten, *w;

  if (merkhilfe_text && !gtk_widget_in_destruction (feld) && !*gtk_label_get_text (GTK_LABEL (feld)))
    {
      gtk_label_set_text (GTK_LABEL (feld), merkhilfe_text);
      for (w = feld; w && !gtk_widget_get_mapped (w); w = gtk_widget_get_parent (w))
        gtk_widget_show (w);  /* auch der Kasten darum wurde versteckt */
    }
  g_object_unref (feld);
  return G_SOURCE_REMOVE;
}

static void
merkhilfe_beobachten (GObject *feld, GParamSpec *was, gpointer daten)
{
  const gchar *text = gtk_label_get_text (GTK_LABEL (feld));

  (void) was; (void) daten;
  if (g_str_has_prefix (text, "Merkhilfe: ") || g_str_has_prefix (text, "Hint: "))
    {
      if (g_strcmp0 (text, merkhilfe_text) != 0)
        {
          g_free (merkhilfe_text);
          merkhilfe_text = g_strdup (text);
        }
    }
  else if (!*text && merkhilfe_text)
    g_idle_add (merkhilfe_wieder, g_object_ref (feld));
}

static void
merkhilfe_suchen (GtkWidget *w, gpointer daten)
{
  if (GTK_IS_LABEL (w) && g_strcmp0 (gtk_buildable_get_name (GTK_BUILDABLE (w)), "auth-status-label") == 0)
    {
      gtk_label_set_line_wrap (GTK_LABEL (w), TRUE);  /* lange Merkhilfe: umbrechen statt das Fenster breiter machen */
      gtk_label_set_max_width_chars (GTK_LABEL (w), 40);
      gtk_label_set_justify (GTK_LABEL (w), GTK_JUSTIFY_CENTER);
      g_signal_connect (w, "notify::label", G_CALLBACK (merkhilfe_beobachten), NULL);
    }
  else if (GTK_IS_CONTAINER (w))
    gtk_container_forall (GTK_CONTAINER (w), merkhilfe_suchen, daten);
}

/* Abfrage im Stil der Hinweisfenster (dialog.h): runde Ecken, Meldung ohne farbigen Balken */
static const gchar SPERRE_CSS[] =
  "#login_window, #login_box { border-radius: 12px; border: none; background-color: @theme_bg_color; background-image: none; }"
  "#login_window frame, #login_window frame > border { border: none; background: none; box-shadow: none; }"
  "#greeter_infobar, #greeter_infobar > revealer > box {"
  "  background: none; border: none; box-shadow: none; padding-top: 0; padding-bottom: 0; }"
  "#greeter_infobar label { color: @theme_fg_color; font-weight: 400; text-shadow: none; }"
  "#login_window #buttonbox_frame button {"
  "  min-height: 20px; padding: 4px 10px; border: none; border-radius: 7px; box-shadow: none;"
  "  background-image: none; background-color: alpha(@theme_fg_color, 0.12); color: @theme_fg_color; }"
  "#login_window #buttonbox_frame button:hover { background-color: alpha(@theme_fg_color, 0.18); }"
  "#login_window #buttonbox_frame button#login_button {"
  "  background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; }"
  "#login_window #buttonbox_frame button#login_button:disabled { background-color: alpha(@theme_selected_bg_color, 0.4); }";

static void (*alt_plug_zeigen) (GtkWidget *);

static void
merkhilfe_plug_zeigen (GtkWidget *w)
{
  if (!g_object_get_data (G_OBJECT (w), "boskoop-merkhilfe"))
    {
      g_object_set_data (G_OBJECT (w), "boskoop-merkhilfe", GINT_TO_POINTER (1));
      merkhilfe_suchen (w, NULL);
      if (!hinweis_aus ())
        {
          GtkCssProvider *p = gtk_css_provider_new ();

          gtk_css_provider_load_from_data (p, SPERRE_CSS, -1, NULL);
          gtk_style_context_add_provider_for_screen (gtk_widget_get_screen (w), GTK_STYLE_PROVIDER (p),
                                                     GTK_STYLE_PROVIDER_PRIORITY_APPLICATION + 1);
          g_object_unref (p);
        }
    }
  alt_plug_zeigen (w);
}

static void
merkhilfe_bleibt (void)
{
  GtkWidgetClass *k;

  if (g_strcmp0 (g_get_prgname (), "xfce4-screensaver-dialog") != 0)
    return;
  /* Die Abfrage steckt in einem GtkPlug, eingebettet ins Sperrfenster */
  k = g_type_class_ref (GTK_TYPE_PLUG);
  if (k->show == merkhilfe_plug_zeigen) return;
  alt_plug_zeigen = k->show;
  k->show = merkhilfe_plug_zeigen;
}

#endif
