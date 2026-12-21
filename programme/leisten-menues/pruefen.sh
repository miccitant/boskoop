#!/bin/sh
# Prüft: Nach dem Entfernen eines boskoop-Symbols aus der Leiste darf eine spätere Meldung (WLAN, Ton, Akku)
# nicht mehr auf das freigegebene Symbol zugreifen (sonst stürzt die ganze Leiste ab).
#   sh programme/leisten-menues/pruefen.sh [ORDNER mit leiste.c]
# Baut in einen Wegwerfordner mit Speicherprüfung (AddressSanitizer); braucht weder Bildschirm noch laufende Leiste.
set -e
D=$(realpath "${1:-$(dirname "$0")}")
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cat > "$T/p.c" <<C
#include "$D/leiste.c"
static const char *symbol (Teil *t) { (void) t; return "x"; }
int main (void)
{
  static Teil t;
  t.symbol = symbol;
  Leiste *l = g_new0 (Leiste, 1), *l2 = g_new0 (Leiste, 1);
  l->teil = l2->teil = &t;
  /* zweimal in der Leiste, das zweite bekommt die Meldungen: das Entfernen des ersten stört es nicht */
  t.symbol_neu = symbol_neu; t.symbol_daten = l2;
  frei (NULL, l);
  if (t.symbol_daten != l2 || !t.symbol_neu) { puts ("FEHLER: zweites Symbol bekommt keine Meldungen mehr"); return 1; }
  puts ("gut:    zweites Symbol bekommt weiter Meldungen");
  fflush (stdout);
  frei (NULL, l2);
  teil_neu (&t);              /* z. B. WLAN wechselt, nachdem das Symbol weg ist */
  puts ("gut:    Meldung nach dem Entfernen ist harmlos");
  return 0;
}
C
cc -g -w -fsanitize=address -o "$T/p" "$T/p.c" \
  $(pkg-config --cflags --libs gtk+-3.0 x11 libpulse libpulse-mainloop-glib libnm libxfce4panel-2.0) -lm
if ! env -u DISPLAY HOME="$T" ASAN_OPTIONS=detect_leaks=0 "$T/p" 2> "$T/f"; then
  echo "FEHLER: $(grep -m1 "ERROR" "$T/f" || echo Abbruch)"; exit 1
fi
