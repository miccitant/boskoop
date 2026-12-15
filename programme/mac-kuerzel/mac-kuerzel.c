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
#include <sys/stat.h>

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

  *alt = k->scroll_event;
  k->scroll_event = neu;
}

G_MODULE_EXPORT void
gtk_module_init (gint *argc, gchar ***argv)
{
  GtkAccelLabelClass *klasse = g_type_class_ref (GTK_TYPE_ACCEL_LABEL);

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
}

G_MODULE_EXPORT const gchar *
g_module_check_init (GModule *module)
{
  g_module_make_resident (module);  /* nie entladen, die Texte gehoeren uns */
  return NULL;
}
