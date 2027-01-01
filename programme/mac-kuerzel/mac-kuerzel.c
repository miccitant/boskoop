/* mac-kuerzel: GTK-3-Modul, das Tastenkuerzel in Menues wie am Mac anzeigt.
 * Statt "Strg+Umschalt+S" steht dort "⇧⌘S". Toshy gibt die Cmd-Taste als Strg weiter,
 * darum bedeutet das Strg-Kuerzel eines Programms am MacBook wirklich Cmd.
 * Geladen ueber die GTK-Einstellung gtk-modules (xsettings /Gtk/Modules).
 *
 * mac-kuerzel: GTK 3 module that shows menu shortcuts like on a Mac ("⇧⌘S" instead of
 * "Shift+Ctrl+S"). Toshy sends the Cmd key as Ctrl, so a program's Ctrl shortcut is Cmd.
 *
 * Ausserdem: Scrollen mit zwei Fingern (oder dem Mausrad) ueber Schiebereglern, Auswahllisten
 * und Zahlenfeldern aendert deren Wert NICHT, wie am Mac; die Seite darunter scrollt weiter.
 * Wer das alte Verhalten will: Datei ~/.config/boskoop/regler-scrollen anlegen
 * (Systemeinstellungen > Trackpad > "Auf Reglern und Auswahllisten scrollen"). Gilt sofort.
 *
 * Also: scrolling over sliders, drop-down lists and number fields does NOT change their value,
 * like on a Mac; the page underneath keeps scrolling. The file ~/.config/boskoop/regler-scrollen
 * brings back the old behaviour (takes effect at once).
 *
 * Bauen / build: gcc -shared -fPIC -O2 -o libmac-kuerzel.so mac-kuerzel.c $(pkg-config --cflags --libs gtk+-3.0)
 */
#include <gtk/gtk.h>
#include <math.h>
#include <sys/stat.h>
#include "dock-frei.h"
#include "tab-frei.h"
#include "alt.h"
#include "dialog.h"
#include "ausschalten.h"
#include "rollbalken.h"
#include "sperre-merkhilfe.h"
#include "sperre-tasten.h"

static void
setzen (gchar **feld, const gchar *wert)
{
  /* alter Wert wird absichtlich nicht freigegeben: andere Teile koennten ihn noch halten */
  *feld = g_strdup (wert);
}

/* ---- Scrollen auf Reglern ---- */

typedef gboolean (*ScrollFn) (GtkWidget *, GdkEventScroll *);
static ScrollFn alt_regler, alt_auswahl, alt_zahl, alt_seite;

static gboolean
scrollen_erlaubt (void)
{
  static gchar *pfad;
  struct stat st;

  if (!pfad)
    pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "regler-scrollen", NULL);
  return stat (pfad, &st) == 0;  /* billig, darum bei jedem Ereignis: Schalter gilt sofort */
}

/* FALSE heisst: nicht behandelt, das Ereignis geht an das Elternelement (z. B. die scrollende Seite) */
static gboolean
regler_scroll (GtkWidget *w, GdkEventScroll *e)
{
  return scrollen_erlaubt () && alt_regler ? alt_regler (w, e) : FALSE;
}

static gboolean
auswahl_scroll (GtkWidget *w, GdkEventScroll *e)
{
  return scrollen_erlaubt () && alt_auswahl ? alt_auswahl (w, e) : FALSE;
}

static gboolean
zahl_scroll (GtkWidget *w, GdkEventScroll *e)
{
  return scrollen_erlaubt () && alt_zahl ? alt_zahl (w, e) : FALSE;
}

/* GTK zeigt beim Scrollen mit dem Trackpad ein Kreuz ("all-scroll") als Zeiger und setzt ihn
 * bei jedem Ereignis neu, ueber Reglern im Wechsel mit dem normalen Zeiger: das flackert und hakt.
 * Der Mac zeigt beim Scrollen keinen anderen Zeiger, darum behalten wir den bisherigen. */
static gboolean
seite_scroll (GtkWidget *w, GdkEventScroll *e)
{
  GdkWindow *fenster = e->window;
  GdkCursor *vorher = fenster ? gdk_window_get_cursor (fenster) : NULL;
  gboolean erg;

  if (vorher)
    g_object_ref (vorher);
  erg = alt_seite ? alt_seite (w, e) : FALSE;
  if (fenster && !gdk_window_is_destroyed (fenster) && gdk_window_get_cursor (fenster) != vorher)
    gdk_window_set_cursor (fenster, vorher);
  if (vorher)
    g_object_unref (vorher);
  return erg;
}

static void
umleiten (GType typ, ScrollFn neu, ScrollFn *alt)
{
  GtkWidgetClass *k = g_type_class_ref (typ);  /* bleibt referenziert */

  /* Schon umgeleitet? Dann nicht noch einmal: sonst merkt sich *alt die eigene Funktion,
   * die ruft sich beim Scrollen endlos selbst auf und das Programm stuerzt ab. */
  if (k->scroll_event == neu)
    return;
  *alt = k->scroll_event;
  k->scroll_event = neu;
}

/* ---- Offenes Menue gibt das Dock frei ----
 * Erreicht der Zeiger bei offenem Menue das Dock, schliesst sich das Menue (siehe dock-frei.h),
 * statt Plank festzuhalten, bis man klickt. Gilt fuer alle GTK-3-Menues: Menueleiste oben,
 * Apfelmenue, Rechtsklick-Menues. / An open menu closes when the pointer reaches the dock. */
typedef gboolean (*ZugFn) (GtkWidget *, GdkEventMotion *);
static ZugFn alt_menue_zug;

static gboolean
menue_zu_spaeter (gpointer daten)
{
  GtkWidget *w = daten;
  /* bis ganz nach oben: Untermenue -> Menue -> Menueleiste, damit nichts aktiv haengen bleibt */
  for (;;)
    {
      GtkWidget *anker = GTK_IS_MENU (w) ? gtk_menu_get_attach_widget (GTK_MENU (w)) : NULL;
      GtkWidget *eltern = anker ? gtk_widget_get_parent (anker) : NULL;
      if (!eltern || !GTK_IS_MENU_SHELL (eltern)) break;
      w = eltern;
    }
  if (GTK_IS_MENU_SHELL (w)) gtk_menu_shell_cancel (GTK_MENU_SHELL (w));
  g_object_set_data (G_OBJECT (daten), "boskoop-dock-zu", NULL);  /* das Menue wird wiederverwendet */
  g_object_unref (daten);
  return G_SOURCE_REMOVE;
}

static gboolean
menue_zug (GtkWidget *w, GdkEventMotion *e)
{
  gboolean erg = alt_menue_zug ? alt_menue_zug (w, e) : FALSE;
  if (gtk_widget_get_mapped (w) && !g_object_get_data (G_OBJECT (w), "boskoop-dock-zu")
      && zeiger_ueber_dock (gtk_widget_get_display (w)))
    {
      g_object_set_data (G_OBJECT (w), "boskoop-dock-zu", GINT_TO_POINTER (1));
      g_idle_add (menue_zu_spaeter, g_object_ref (w));
    }
  return erg;
}

static void
menue_dock_frei (void)
{
  GtkWidgetClass *k = g_type_class_ref (GTK_TYPE_MENU);
  if (k->motion_notify_event == menue_zug) return;
  alt_menue_zug = k->motion_notify_event;
  k->motion_notify_event = menue_zug;
}

/* Drehrad (GtkSpinner) dreht sich immer, auch bei "Bewegung reduzieren" und im Sparmodus
 * (gtk-enable-animations aus). GTK haelt dann jede CSS-Animation an, das Rad steht still und
 * man sieht nicht mehr, dass noch gearbeitet wird. Am Mac dreht es sich in beiden Faellen weiter.
 * Nur wenn die Animationen aus sind, dreht das Modul die Zeichnung selbst (eine Umdrehung pro
 * Sekunde wie das Thema); sonst macht es das Thema wie gewohnt. Tickt nur, solange das Rad
 * laeuft und zu sehen ist.
 * Spinners keep turning when animations are off (Reduce Motion, power saving), like on a Mac. */
static gboolean (*alt_drehrad) (GtkWidget *, cairo_t *);

static gboolean
drehrad_tick (GtkWidget *w, GdkFrameClock *uhr, gpointer daten)
{
  gtk_widget_queue_draw (w);
  return G_SOURCE_CONTINUE;
}

static gboolean
drehrad_malen (GtkWidget *w, cairo_t *cr)
{
  gboolean aktiv = FALSE, animiert = TRUE, erg;
  guint tick = GPOINTER_TO_UINT (g_object_get_data (G_OBJECT (w), "boskoop-drehrad"));
  GdkFrameClock *uhr = gtk_widget_get_frame_clock (w);
  gdouble b, h, winkel;

  g_object_get (w, "active", &aktiv, NULL);
  g_object_get (gtk_widget_get_settings (w), "gtk-enable-animations", &animiert, NULL);
  if (!aktiv || animiert || !uhr)
    {
      if (tick)
        {
          gtk_widget_remove_tick_callback (w, tick);
          g_object_set_data (G_OBJECT (w), "boskoop-drehrad", NULL);
        }
      return alt_drehrad (w, cr);
    }
  if (!tick)
    g_object_set_data (G_OBJECT (w), "boskoop-drehrad",
                       GUINT_TO_POINTER (gtk_widget_add_tick_callback (w, drehrad_tick, NULL, NULL)));

  winkel = fmod (gdk_frame_clock_get_frame_time (uhr) / 1e6, 1.0) * 2 * G_PI;
  b = gtk_widget_get_allocated_width (w) / 2.0;
  h = gtk_widget_get_allocated_height (w) / 2.0;
  cairo_save (cr);
  cairo_translate (cr, b, h);
  cairo_rotate (cr, winkel);
  cairo_translate (cr, -b, -h);
  erg = alt_drehrad (w, cr);
  cairo_restore (cr);
  return erg;
}

static void
drehrad_dreht_immer (void)
{
  GtkWidgetClass *k = g_type_class_ref (GTK_TYPE_SPINNER);
  if (k->draw == drehrad_malen) return;
  alt_drehrad = k->draw;
  k->draw = drehrad_malen;
}

/* Schalter (GtkSwitch) einfarbig wie am Mac: WhiteSur malt sie mit Farbverlauf und
 * Wellen-Animation. Eigene Regeln mit Vorrang ueber dem Thema (SETTINGS; THEME+1 reicht nicht): Akzentfarbe und
 * Hell/Dunkel kommen weiter aus dem Thema, Programme und ~/.config/gtk-3.0/gtk.css
 * koennen es weiter ueberstimmen. "Bewegung reduzieren" schaltet den Uebergang mit ab
 * (gtk-enable-animations).
 * Switches in one flat colour like on a Mac (WhiteSur draws a gradient). */
static const gchar SCHALTER_CSS[] =
  "switch, switch:disabled, switch:checked, switch:checked:disabled, switch:checked:backdrop {"
  "  background-image: none; animation: none; }"
  "switch { background-color: alpha(@theme_fg_color, 0.22);"
  "  transition: background-color 200ms ease-out, box-shadow 200ms ease-out; }"
  "switch:disabled { background-color: alpha(@theme_fg_color, 0.1); }"
  "switch:checked { background-color: @theme_selected_bg_color; }"
  "switch:checked:disabled { background-color: alpha(@theme_selected_bg_color, 0.4); }"
  "switch:checked:backdrop { background-color: alpha(@theme_fg_color, 0.45); }";

static void
schalter_flach (GdkScreen *bildschirm)
{
  GtkCssProvider *p = gtk_css_provider_new ();

  gchar *css = g_strconcat (SCHALTER_CSS, hinweis_aus () ? "" : HINWEIS_CSS,
                            hinweis_aus () ? "" : AUS_CSS, NULL);

  gtk_css_provider_load_from_data (p, css, -1, NULL);
  g_free (css);
  gtk_style_context_add_provider_for_screen (bildschirm, GTK_STYLE_PROVIDER (p),
                                             GTK_STYLE_PROVIDER_PRIORITY_SETTINGS);
  g_object_unref (p);
}

/* Bedienungshilfen > Kontrast erhoehen: das Thema heisst dann "<Thema>-kontrast" und bringt die Datei
 * boskoop-kontrast.css mit (schreibt boskoop-hilfen). Als Teil des Themas verlieren ihre Regeln gegen die eigenen
 * Farben eines Programms, darum hier noch einmal mit Vorrang (USER). Folgt dem Thema, also sofort an und aus.
 * Increase contrast: load the theme's extra rules above each program's own CSS, following the theme name. */
static void
kontrast_folgen (GtkSettings *einst, GParamSpec *ps, gpointer bildschirm)
{
  static GtkCssProvider *p;
  gchar *thema = NULL;

  if (p)
    {
      gtk_style_context_remove_provider_for_screen (GDK_SCREEN (bildschirm), GTK_STYLE_PROVIDER (p));
      g_clear_object (&p);
    }
  g_object_get (einst, "gtk-theme-name", &thema, NULL);
  if (thema && g_str_has_suffix (thema, "-kontrast"))
    {
      gchar *pfad = g_build_filename (g_get_home_dir (), ".local", "share", "themes", thema, "gtk-3.0",
                                      "boskoop-kontrast.css", NULL);

      if (g_file_test (pfad, G_FILE_TEST_IS_REGULAR))
        {
          p = gtk_css_provider_new ();
          gtk_css_provider_load_from_path (p, pfad, NULL);
          gtk_style_context_add_provider_for_screen (GDK_SCREEN (bildschirm), GTK_STYLE_PROVIDER (p),
                                                     GTK_STYLE_PROVIDER_PRIORITY_USER);
        }
      g_free (pfad);
    }
  g_free (thema);
}

static void
kontrast_einrichten (GdkScreen *bildschirm)
{
  GtkSettings *einst = gtk_settings_get_for_screen (bildschirm);

  g_signal_connect (einst, "notify::gtk-theme-name", G_CALLBACK (kontrast_folgen), bildschirm);
  kontrast_folgen (einst, NULL, bildschirm);
}

static void
anzeige_offen (GdkDisplayManager *m, GdkDisplay *anzeige, gpointer daten)
{
  schalter_flach (gdk_display_get_default_screen (anzeige));
  menue_alt_anzeige (anzeige);
  kontrast_einrichten (gdk_display_get_default_screen (anzeige));
}

G_MODULE_EXPORT void
gtk_module_init (gint *argc, gchar ***argv)
{
  static gboolean schon;
  GtkAccelLabelClass *klasse;

  /* GTK ruft das oft zweimal auf (appmenu-gtk-module laedt die Module-Liste schon frueher,
   * danach kommt die normale Einstellung); das Modul ist resident, also derselbe Speicher.
   * GTK often calls this twice (appmenu-gtk-module loads gtk-modules early): only once. */
  if (schon)
    return;
  schon = TRUE;
  klasse = g_type_class_ref (GTK_TYPE_ACCEL_LABEL);

  setzen (&klasse->mod_name_shift,   "\xe2\x87\xa7");  /* ⇧ */
  setzen (&klasse->mod_name_control, "\xe2\x8c\x98");  /* ⌘ */
  setzen (&klasse->mod_name_alt,     "\xe2\x8c\xa5");  /* ⌥ */
  setzen (&klasse->mod_separator,    "");
  /* Klasse bleibt referenziert, solange das Programm laeuft */

  /* Nur Schieberegler (GtkScale), nicht Bildlaufleisten: die sind auch GtkRange */
  umleiten (GTK_TYPE_SCALE,       regler_scroll,  &alt_regler);
  umleiten (GTK_TYPE_COMBO_BOX,   auswahl_scroll, &alt_auswahl);
  umleiten (GTK_TYPE_SPIN_BUTTON, zahl_scroll,    &alt_zahl);
  umleiten (GTK_TYPE_SCROLLED_WINDOW, seite_scroll, &alt_seite);
  rollbalken_wie_am_mac ();
  menue_dock_frei ();
  menue_tab_frei ();
  menue_alt ();
  drehrad_dreht_immer ();
  hinweise_wie_am_mac ();
  ausschalten_schoen ();
  merkhilfe_bleibt ();
  /* Nur im Bildschirmschoner selbst: er hat die Tastatur und reicht Tasten an die Abfrage (eigenes Programm)
   * weiter, dort kaemen sie sonst ein zweites Mal an */
  if (g_strcmp0 (g_get_prgname (), "xfce4-screensaver") == 0)
    sondertasten_an (FALSE);

  if (gdk_screen_get_default ())
    {
      schalter_flach (gdk_screen_get_default ());
      menue_alt_anzeige (gdk_display_get_default ());
      kontrast_einrichten (gdk_screen_get_default ());
    }
  else
    g_signal_connect (gdk_display_manager_get (), "display-opened", G_CALLBACK (anzeige_offen), NULL);
}

G_MODULE_EXPORT const gchar *
g_module_check_init (GModule *module)
{
  g_module_make_resident (module);  /* nie entladen, die Texte gehoeren uns */
  return NULL;
}
