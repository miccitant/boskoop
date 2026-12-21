#!/bin/sh
# Prüft, dass "Kerzenlicht aus/an" bis zum nächsten planmäßigen Wechsel hält, auch mitten im Sonnenuntergang.
#   sh programme/mac-lieblinge/nachtschicht/pruefen.sh [QUELLE.c]
# Rechnet nur mit einer vorgetäuschten Uhr in einem Wegwerfordner: kein Bildschirm, keine Farbtabelle.
set -e
Q=$(realpath "${1:-$(dirname "$0")/boskoop-nachtschicht.c}")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/boskoop"
cat > "$T/p.c" <<C
#include <time.h>
#include <stdlib.h>
static time_t uhr;
static time_t falsche_uhr (time_t *p) { if (p) *p = uhr; return uhr; }
#define time(x) falsche_uhr (x)
#define main nacht_main
#include "$Q"
#undef main
static int fehler;
static time_t um (int tag, int h, int m)
{ struct tm l = { .tm_year = 126, .tm_mon = 11, .tm_mday = tag, .tm_hour = h, .tm_min = m, .tm_isdst = -1 }; return mktime (&l); }
/* schaltet um "von" und schaut jede Minute bis "bis", ob es so bleibt */
static void pruefe (const char *was, const char *plan, const char *befehl, time_t von, time_t bis)
{
  FILE *f = fopen (pfad, "w");
  fprintf (f, "plan=%s\nvon=22:00\nbis=07:00\nwaerme=3400\nort=48.2,16.37\n", plan);
  fclose (f);
  char *av[] = { "x", (char *) befehl, NULL };
  uhr = von;
  nacht_main (2, av);
  Einst e;
  lesen (&e);
  int soll = !strcmp (befehl, "an");
  for (time_t t = von; t < bis; t += 60)
    if ((anteil (&e, t) > 0.5) != soll)
      {
        struct tm l; localtime_r (&t, &l);
        printf ("FEHLER: %s: um %02d:%02d wieder %s\n", was, l.tm_hour, l.tm_min, soll ? "aus" : "an");
        fehler++;
        return;
      }
  printf ("gut:    %s\n", was);
}
int main (void)
{
  setenv ("TZ", "Europe/Vienna", 1); tzset ();
  pfad_setzen ();
  time_t auf, unter;
  sonne (um (22, 12, 0), 48.2, 16.37, &auf, &unter);
  pruefe ("Aus kurz nach Sonnenuntergang", "sonne", "aus", unter + 300, um (23, 12, 0));
  pruefe ("Aus am spaeten Abend", "sonne", "aus", um (22, 21, 0), um (23, 12, 0));
  pruefe ("Aus nach Mitternacht", "sonne", "aus", um (23, 0, 30), um (23, 12, 0));
  pruefe ("An am Nachmittag", "sonne", "an", um (22, 14, 0), um (23, 6, 0));
  pruefe ("An kurz vor Sonnenuntergang", "sonne", "an", unter - 300, um (23, 6, 0));
  pruefe ("Aus mit eigenen Zeiten", "zeiten", "aus", um (22, 23, 0), um (23, 21, 0));
  pruefe ("An mit eigenen Zeiten", "zeiten", "an", um (22, 20, 0), um (23, 6, 0));
  pruefe ("An ohne Plan", "aus", "an", um (22, 20, 0), um (23, 6, 59));
  /* und es darf nicht fuer immer gelten: am naechsten Abend wieder nach Plan */
  FILE *f = fopen (pfad, "w"); fprintf (f, "plan=sonne\nort=48.2,16.37\n"); fclose (f);
  char *av[] = { "x", "aus", NULL };
  uhr = unter + 300; nacht_main (2, av);
  Einst e; lesen (&e);
  int an = anteil (&e, um (23, 20, 0)) > 0.5;
  printf ("%s am naechsten Abend wieder nach Plan\n", an ? "gut:   " : "FEHLER:");
  fehler += !an;
  printf ("%d Fehler\n", fehler);
  return fehler != 0;
}
C
cc -w -o "$T/p" "$T/p.c" -lX11 -lXrandr -lm
env -u DISPLAY HOME="$T" XDG_CONFIG_HOME="$T" "$T/p"
