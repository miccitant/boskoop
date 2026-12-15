# Tippen klickt überall

Am Mac klickt ein kurzer Tipp aufs Trackpad überall. Unter Linux sperrt libinput den unteren Streifen des
Trackpads (die unteren 15 %, auf dem MacBook Pro 13" gut 11 mm) für den Daumen: ein Tipp, der dort aufsetzt,
geht still verloren, nur ein echter Druck klickt. Gemessen am MacBook Pro 13" Ende 2013: 17 von 17 Tipps im
Streifen ohne Klick, 12 von 12 darüber mit Klick.

`tippen.patch` ändert in libinput nur das Tippen: Solange ein einzelner Finger kurz aufliegt (höchstens 180 ms,
die Tipp-Grenze von libinput), macht der Daumenstreifen den Tipp nicht mehr ungültig. Ein dort aufliegender
Daumen ist nach 180 ms kein Tipp mehr und wird wie bisher ignoriert; Zeiger, Scrollen, Gesten und das Klicken
mit Druck bleiben unverändert.

Gebaut wird das Paket (`libinput10`, `libinput-bin` usw. als `VERSION+tippen1`) von der boskoop-Paketquelle
und der boskoop-Wache (Punkt `tippen` in `/etc/boskoop/wache.conf`), auch nach jedem Ubuntu-Update wieder.
Von Hand: `sh deb-bauen.sh ZIELORDNER`. Wirkt nach dem nächsten Anmelden. Ganz zurück: `sudo sh zurueck.sh`.

**English:** libinput ignores taps that land in the bottom 15 % of the touchpad (thumb area); only a physical
click works there. This patch keeps a short single-finger tap valid in that area, like on a Mac. A resting thumb
is still ignored after 180 ms.
