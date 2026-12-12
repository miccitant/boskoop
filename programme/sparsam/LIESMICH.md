# boskoop-sparsam

Stromsparen im Leerlauf: fünf einzelne Schalter (SSD-Verbindung, NMI-Wächter, Kartenleser, Geräte ohne Treiber,
ASPM), jeder messbar und zurücknehmbar. Von selbst ist nur an, was in `sparsam-modelle.conf` für das Modell steht
(nur nach einer Messung am Gerät). Beschreibung für Nutzer: [docs/ENERGIE.md](../../docs/ENERGIE.md).

- `boskoop-sparsam`: das Programm (`status`, `an`, `aus`, `start`, `messen`), landet in `/usr/local/sbin`.
- `boskoop-sparsam.service`: setzt beim Hochfahren und nach dem Aufwachen die gemerkten Schalter
  (`/etc/boskoop/sparsam.conf`); ohne diese Datei tut der Dienst nichts.
- `pruefen.sh`: Tests ohne Mac mit einem nachgebildeten `/sys` (`sh programme/sparsam/pruefen.sh`).

Der Stand vom Start liegt in `/run/boskoop-sparsam`, damit `aus` genau dorthin zurückstellt.

English: idle power saving with five separate switches (SSD link, NMI watchdog, card reader, driverless devices,
ASPM), each measurable and reversible. On by default is only what `sparsam-modelle.conf` lists for the model. User documentation: docs/ENERGIE.md.
