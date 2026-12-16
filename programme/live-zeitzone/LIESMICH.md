# Live-Stick: richtige Uhrzeit

Beim Ausprobieren vom Stick zeigte die Uhr oben rechts UTC (in Österreich und Deutschland eine Stunde zu wenig).

- `boskoop-live-zeitzone.service` setzt beim Hochfahren die Zeitzone passend zur Sprache aus dem Startmenü („Deutsch“: Europe/Berlin, gleiche Uhrzeit wie Wien und Zürich).
- `90-boskoop-live-zeitzone` (NetworkManager): sobald Internet da ist, wird die Zeitzone einmal so bestimmt wie im Installer (`geoip.ubuntu.com`), also auch für „English“ richtig.
- Beides tut nur etwas, wenn der Rechner vom Stick läuft (`boot=casper`). Im installierten System wählt man die Zeitzone im Installer.

Test ohne Stick: `BOSKOOP_CMDLINE=… BOSKOOP_ETC=… BOSKOOP_MARKE=… sh boskoop-live-zeitzone start|netz`.

**English:** In the live session the clock showed UTC. At boot the time zone now follows the language chosen in the boot menu; once online it is looked up the same way the installer does. Only active when running from the stick.
