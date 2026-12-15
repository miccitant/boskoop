# Klick auf den Schreibtisch (schreibtisch-klick)

Wie am Mac (macOS Sonoma, „Klicken auf das Hintergrundbild, um den Schreibtisch anzuzeigen“):

- Ein Klick auf eine **freie Stelle** des Schreibtischs schiebt alle Fenster an den Bildschirmrand.
- Der nächste Klick auf den Schreibtisch (auch auf einen der Fensterstreifen am Rand) holt sie zurück.
- Klicks auf Symbole, Doppelklicks, Ziehen (Auswahlrahmen), Rechtsklick und Klicks mit ⇧/⌘/⌥/⌃ bleiben wie bisher.

Die Bewegung der Fenster macht der Fenstermanager (`fenster-genie/schreibtisch.patch`); dieses Programm
ändert nur das Schreibtisch-Programm `xfdesktop4` (`klick.patch`): Es meldet einen Klick ins Leere per
`_NET_SHOWING_DESKTOP` an den Fenstermanager, genau wie die Geste (vier Finger spreizen), die aktive Ecke
unten rechts und ⌘F3.

- Für ein Konto abschalten: `touch ~/.config/boskoop/kein-schreibtisch-klick` (wirkt sofort).
- Für alle: `sudo sh zurueck.sh` (Ubuntus Fassung, die Wache baut sie nicht mehr neu).

Gebaut wird `xfdesktop4` von der boskoop-Wache auf jedem Rechner (Kennung `+klick1`), nach jedem Update neu.
