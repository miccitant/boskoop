/* boskoop-uhr: Datum und Uhrzeit fuer das Feld oben rechts in der Menueleiste (Xfce-Genmon).
 * Die Leiste ruft das alle zwei Sekunden auf. Frueher machte das boskoop-mitteilungen --uhr, das jedes Mal
 * GTK laden musste (rund 60 ms Rechenzeit, also gut 3 % eines Prozessorkerns, nur fuer die Uhr). Dieses
 * kleine Programm braucht nur die C-Bibliothek: unter 1 ms.
 *   boskoop-uhr [FORMAT]   FORMAT wie strftime, Standard "%a %e. %b  %H:%M" (Di 15. Dez  06:27)
 * Ein Klick auf das Feld oeffnet die Mitteilungszentrale (boskoop-mitteilungen). */
#include <locale.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

int
main (int argc, char **argv)
{
  setlocale (LC_ALL, "");
  time_t t = time (NULL);
  struct tm tm;
  localtime_r (&t, &tm);
  char b[256];
  if (!strftime (b, sizeof b, argc > 1 ? argv[1] : "%a %e. %b  %H:%M", &tm))
    b[0] = 0;
  fputs ("<txt> ", stdout);
  for (const char *p = b; *p; p++)
    switch (*p)
      {
      case '&': fputs ("&amp;", stdout); break;
      case '<': fputs ("&lt;", stdout); break;
      case '>': fputs ("&gt;", stdout); break;
      default: putchar (*p);
      }
  fputs (" </txt><txtclick>boskoop-mitteilungen</txtclick><tool></tool>\n", stdout);
  return 0;
}
