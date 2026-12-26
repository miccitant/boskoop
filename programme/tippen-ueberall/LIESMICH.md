# Tippen klickt überall

Am Mac klickt ein kurzer Tipp aufs Trackpad überall. Unter Linux sperrt libinput den unteren Streifen des
Trackpads (die unteren 15 %, auf dem MacBook Pro 13" gut 11 mm) für den Daumen: ein Tipp, der dort aufsetzt,
geht still verloren, nur ein echter Druck klickt. Gemessen am MacBook Pro 13" Ende 2013: 17 von 17 Tipps im
Streifen ohne Klick, 12 von 12 darüber mit Klick.

`tippen.patch` ändert in libinput nur das Tippen: Solange ein einzelner Finger kurz aufliegt (höchstens 180 ms,
die Tipp-Grenze von libinput), macht der Daumenstreifen den Tipp nicht mehr ungültig. Ein dort aufliegender
Daumen ist nach 180 ms kein Tipp mehr und wird wie bisher ignoriert; Zeiger, Scrollen, Gesten und das Klicken
mit Druck bleiben unverändert.

## Wischen mit drei Fingern auf alten Trackpads

Die weißen und schwarzen MacBooks bis Anfang 2008 (und die MacBook Pro bis dahin) haben ein Trackpad, das der
Kernel-Treiber `appletouch` bedient. Es ortet nur einen Finger, meldet aber, ob einer, zwei oder drei aufliegen.
libinput schaltet auf solchen Trackpads alle Gesten ab, Touchégg bekam nie ein Wischen. Gemessen am MacBook4,1
(05ac:022a): Fähigkeiten nur „pointer“, keine Gesten.

`wischen-ein-finger.patch` erlaubt dort Wischen mit drei Fingern: die Zusatzfinger sind Kopien des einen
georteten, beim Wischen bewegen sich alle gemeinsam, das reicht. Zoomen (zwei Finger auseinander) und alles mit
vier Fingern gehen auf diesen Trackpads weiterhin nicht, die Hardware weiß dafür zu wenig. Trackpads mit echter
Mehrfinger-Ortung (bcm5974, ab Ende 2008) sind nicht betroffen.

Gebaut wird das Paket (`libinput10`, `libinput-bin` usw. als `VERSION+tippen2`) von der boskoop-Paketquelle
und der boskoop-Wache (Punkt `tippen` in `/etc/boskoop/wache.conf`), auch nach jedem Ubuntu-Update wieder.
Von Hand: `sh deb-bauen.sh ZIELORDNER`. Wirkt nach dem nächsten Anmelden. Ganz zurück: `sudo sh zurueck.sh`.

**English:** libinput ignores taps that land in the bottom 15 % of the touchpad (thumb area); only a physical
click works there. This patch keeps a short single-finger tap valid in that area, like on a Mac. A resting thumb
is still ignored after 180 ms. `wischen-ein-finger.patch` enables three-finger swipes on single-touch
touchpads that report the finger count (appletouch, MacBooks up to early 2008), where libinput disabled all
gestures.
