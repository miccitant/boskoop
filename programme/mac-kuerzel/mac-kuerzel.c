/* mac-kuerzel: GTK-3-Modul, das Tastenkuerzel in Menues wie am Mac anzeigt.
 * Statt "Strg+Umschalt+S" steht dort "⇧⌘S". Toshy gibt die Cmd-Taste als Strg weiter,
 * darum bedeutet das Strg-Kuerzel eines Programms am MacBook wirklich Cmd.
 * Geladen ueber die GTK-Einstellung gtk-modules (xsettings /Gtk/Modules).
 *
 * mac-kuerzel: GTK 3 module that shows menu shortcuts like on a Mac ("⇧⌘S" instead of
 * "Shift+Ctrl+S"). Toshy sends the Cmd key as Ctrl, so a program's Ctrl shortcut is Cmd.
 *
 * Bauen / build: gcc -shared -fPIC -O2 -o libmac-kuerzel.so mac-kuerzel.c $(pkg-config --cflags --libs gtk+-3.0)
 */
#include <gtk/gtk.h>

static void
setzen (gchar **feld, const gchar *wert)
{
  /* alter Wert wird absichtlich nicht freigegeben: andere Teile koennten ihn noch halten */
  *feld = g_strdup (wert);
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
}

G_MODULE_EXPORT const gchar *
g_module_check_init (GModule *module)
{
  g_module_make_resident (module);  /* nie entladen, die Texte gehoeren uns */
  return NULL;
}
