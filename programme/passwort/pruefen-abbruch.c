/* Prueft boskoop-passwort ohne polkit, ohne Bildschirm und ohne root: Zieht polkit eine Anfrage zurueck, kommt der
 * Abbruch erst spaeter (Leerlauf). Wird die Anfrage vorher fertig und freigegeben, darf dieser spaete Abbruch nicht
 * mehr laufen: er hielte einen Zeiger auf freigegebenen Speicher und koennte eine neue Anfrage an derselben Stelle
 * abbrechen.   Start ueber pruefen-abbruch.sh */
#define main boskoop_passwort_main
#include "boskoop-passwort.c"
#undef main

int
main (void)
{
  Anfrage *a = g_new0 (Anfrage, 1);
  abbruch_von_polkit (NULL, a);       /* polkit zieht zurueck: Abbruch kommt im Leerlauf */
  anfrage_frei (a);                   /* ... die Anfrage ist aber vorher fertig geworden */
  if (g_idle_remove_by_data (a))
    {
      g_print ("  FEHLER  spaeter Abbruch einer schon freigegebenen Anfrage steht noch an\nEs gab Fehler.\n");
      return 1;
    }
  g_print ("  ok      spaeter Abbruch verschwindet mit der Anfrage\nAlles in Ordnung.\n");
  return 0;
}
