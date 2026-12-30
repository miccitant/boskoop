/* libboskoop-sondertasten: GTK-3-Modul nur fuer das Anmeldefenster (slick-greeter). Helligkeits- und
 * Tastaturlicht-Tasten, wie in der Sitzung. Geladen von boskoop-anmeldefenster ueber GTK3_MODULES.
 * Bauen: gcc -shared -fPIC -O2 -o libboskoop-sondertasten.so sondertasten.c $(pkg-config --cflags --libs gtk+-3.0) */
#include "../mac-kuerzel/sperre-tasten.h"

G_MODULE_EXPORT void
gtk_module_init (gint *argc, gchar ***argv)
{
  static gboolean schon;

  (void) argc; (void) argv;
  if (!schon)
    sondertasten_an (TRUE);
  schon = TRUE;
}

G_MODULE_EXPORT const gchar *
g_module_check_init (GModule *module)
{
  g_module_make_resident (module);
  return NULL;
}
