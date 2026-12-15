# Obstkorb sofort

> Seit boskoop 22.3.4 ist der Obstkorb ein eigenes Programm wie Launchpad (`programme/obstkorb`). Das schnelle
> Xfce-Fenster hier bleibt für Alt+F3 und für alle, die `~/.config/boskoop/obstkorb-klassisch` anlegen.

Der Obstkorb (alle Programme auf einen Blick, Vier-Finger-Zusammenziehen, Mission Control → Programme) ist
Xfces `xfce4-appfinder`. Auf einem MacBook von 2013 ging er erst nach 0,6 bis 1 Sekunde auf: jedes Mal wurde
GTK neu geladen und das Fenster neu gebaut. Mit dieser Änderung geht er in gut 0,1 Sekunden auf.

- **Schließen versteckt nur.** Escape, der Schließknopf oder ein gestartetes Programm verstecken das Fenster.
  Beim nächsten Mal kommt es mit leerer Suche zurück.
- **Schneller Aufruf.** `xfce4-appfinder` ruft einen bereitstehenden Obstkorb direkt über D-Bus, ohne erst
  GTK zu laden.
- **Bereit ab dem Anmelden.** `xfce4-appfinder --im-hintergrund` (Autostart `boskoop-obstkorb.desktop`) baut
  ihn versteckt auf, damit schon das erste Öffnen schnell ist. Das kostet rund 50 MB Arbeitsspeicher und
  passiert deshalb nur auf Macs mit mindestens 3 GB.

Abschalten für ein Konto: `touch ~/.config/boskoop/obstkorb-nicht-bereithalten` (dann wird er wie früher
jedes Mal neu gebaut). Ganz zurück: `sudo sh zurueck.sh`.

Gebaut wird das Paket von der boskoop-Wache (Punkt `appfinder` in `/etc/boskoop/wache.conf`), auch nach
jedem Ubuntu-Update wieder. Von Hand: `sh deb-bauen.sh ZIELORDNER`.
