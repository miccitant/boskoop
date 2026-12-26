/* boskoop: ⌘Tab geht auch bei offenem Menue (wie am Mac).
 *
 * Ein offenes Menue (Menueleiste oben, Apfelmenue, Rechtsklick-Menue) oder ein Overlay
 * (Kontrollzentrum, Ton-/WLAN-/Bluetooth-/Akku-Menue, Mitteilungen) haelt die Tastatur fest
 * (X11-Grab). Dann bekommt xfwm4 ⌘Tab (Toshy schickt dafuer Alt+Tab) nicht und der Programm-
 * Umschalter erscheint nicht. Am Mac schliesst ⌘Tab das Menue und wechselt das Programm.
 * Darum: kommt bei so einem Grab Alt+Tab im Programm an, schliesst das Modul das Menue (bzw.
 * schickt dem Overlay Escape), gibt die Tastatur frei und reicht den Tab-Druck per XTest an den
 * Fenstermanager weiter. Normale Fenster (auch Programme mit eigenem Tastatur-Grab wie eine
 * virtuelle Maschine) bleiben unberuehrt: nur Menues und Popup-Fenster.
 *
 * ⌘Tab works while a menu is open: an open menu or overlay grabs the keyboard, so xfwm4 never saw
 * Alt+Tab. The module closes the menu, releases the grab and replays the Tab press via XTest.
 * Abschalten / off: Datei ~/.config/boskoop/menue-haelt-cmd-tab anlegen. */
#pragma once
#include <gtk/gtk.h>
#include <sys/stat.h>
#ifdef GDK_WINDOWING_X11
#include <gdk/gdkx.h>

typedef int (*TabFakeFn) (Display *, unsigned int, int, unsigned long);

static gboolean
tab_frei_aus (void)
{
  static gchar *pfad;
  struct stat st;
  if (!pfad) pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "menue-haelt-cmd-tab", NULL);
  return stat (pfad, &st) == 0;
}

/* XTest erst bei Bedarf laden: kein neuer Bau-/Paket-Bedarf, libxtst6 ist ohnehin da */
static TabFakeFn
tab_xtest (void)
{
  static gboolean versucht;
  static TabFakeFn fn;
  if (!versucht)
    {
      versucht = TRUE;
      GModule *m = g_module_open ("libXtst.so.6", G_MODULE_BIND_LAZY);
      if (m && g_module_symbol (m, "XTestFakeKeyEvent", (gpointer *) &fn)) g_module_make_resident (m);
      else fn = NULL;
    }
  return fn;
}

typedef struct { GdkDisplay *anzeige; guint16 taste; int runden; } TabWeiter;

static gboolean
tab_taste_unten (Display *d, guint16 taste)
{
  char tasten[32];
  XQueryKeymap (d, tasten);
  return taste < 256 && (tasten[taste / 8] & (1 << (taste % 8)));
}

/* Nach dem Schliessen: Grab sicher loslassen und den Tab-Druck an den Fenstermanager geben.
 * Erst wenn Tab wieder oben ist (sonst zaehlt der X-Server den nachgemachten Druck als
 * Tastenwiederholung und xfwm4s Kuerzel greift nicht); ⌘ haelt der Benutzer noch, also kommt
 * bei xfwm4 Alt+Tab an und der Umschalter erscheint. Laenger als 0,6 s wird nicht gewartet. */
static gboolean
tab_weiter_spaeter (gpointer daten)
{
  TabWeiter *t = daten;
  GdkSeat *sitz = gdk_display_get_default_seat (t->anzeige);
  if (gdk_display_device_is_grabbed (t->anzeige, gdk_seat_get_keyboard (sitz)))
    gdk_seat_ungrab (sitz);
  Display *d = GDK_DISPLAY_XDISPLAY (t->anzeige);
  XSync (d, False);
  if (tab_taste_unten (d, t->taste) && t->runden++ < 40)
    return G_SOURCE_CONTINUE;
  TabFakeFn fake = tab_xtest ();
  if (fake)
    {
      fake (d, t->taste, True, 0);
      fake (d, t->taste, False, 0);
      XFlush (d);
    }
  g_object_unref (t->anzeige);
  g_free (t);
  return G_SOURCE_REMOVE;
}

/* Menue samt Untermenues und Menueleiste schliessen */
static void
tab_menue_zu (GtkWidget *w)
{
  for (;;)
    {
      GtkWidget *anker = GTK_IS_MENU (w) ? gtk_menu_get_attach_widget (GTK_MENU (w)) : NULL;
      GtkWidget *eltern = anker ? gtk_widget_get_parent (anker) : NULL;
      if (!eltern || !GTK_IS_MENU_SHELL (eltern)) break;
      w = eltern;
    }
  gtk_menu_shell_cancel (GTK_MENU_SHELL (w));
}

static gint
tab_schnueffler (GtkWidget *grab, GdkEventKey *e, gpointer u)
{
  (void) u;
  if (e->type != GDK_KEY_PRESS || !grab) return FALSE;
  if (e->keyval != GDK_KEY_Tab && e->keyval != GDK_KEY_ISO_Left_Tab && e->keyval != GDK_KEY_KP_Tab) return FALSE;
  if (!(e->state & GDK_MOD1_MASK)) return FALSE;
  GdkDisplay *anzeige = gtk_widget_get_display (grab);
  if (!GDK_IS_X11_DISPLAY (anzeige) || tab_frei_aus () || !tab_xtest ()) return FALSE;
  /* nur wenn wir die Tastatur wirklich festhalten: sonst haette xfwm4 die Taste bekommen */
  GdkSeat *sitz = gdk_display_get_default_seat (anzeige);
  if (!gdk_display_device_is_grabbed (anzeige, gdk_seat_get_keyboard (sitz))) return FALSE;

  GtkWidget *menue = GTK_IS_MENU_SHELL (grab) ? grab : gtk_widget_get_ancestor (grab, GTK_TYPE_MENU_SHELL);
  GtkWidget *oben = gtk_widget_get_toplevel (grab);
  if (menue && (GTK_IS_MENU (menue) || gtk_menu_shell_get_selected_item (GTK_MENU_SHELL (menue))))
    tab_menue_zu (menue);
  else if (GTK_IS_WINDOW (oben) && gtk_window_get_window_type (GTK_WINDOW (oben)) == GTK_WINDOW_POPUP)
    {
      /* Overlay oder Auswahlliste: so schliessen, wie es der Benutzer mit Escape taete */
      GdkEvent *esc = gdk_event_copy ((GdkEvent *) e);
      GdkKeymapKey *k = NULL;
      gint n = 0;
      esc->key.keyval = GDK_KEY_Escape;
      esc->key.state = 0;
      if (gdk_keymap_get_entries_for_keyval (gdk_keymap_get_for_display (anzeige), GDK_KEY_Escape, &k, &n) && n)
        esc->key.hardware_keycode = k[0].keycode;
      g_free (k);
      g_free (esc->key.string);
      esc->key.string = g_strdup ("\033");
      esc->key.length = 1;
      gtk_main_do_event (esc);
      gdk_event_free (esc);
    }
  else return FALSE;  /* normales Fenster mit eigenem Grab (z. B. VM): nichts anfassen */

  TabWeiter *t = g_new0 (TabWeiter, 1);
  t->anzeige = g_object_ref (anzeige);
  t->taste = e->hardware_keycode;
  g_timeout_add_full (G_PRIORITY_HIGH, 15, tab_weiter_spaeter, t, NULL);
  return TRUE;
}
#endif

static void
menue_tab_frei (void)
{
#ifdef GDK_WINDOWING_X11
  G_GNUC_BEGIN_IGNORE_DEPRECATIONS
  gtk_key_snooper_install (tab_schnueffler, NULL);
  G_GNUC_END_IGNORE_DEPRECATIONS
#endif
}
