# boskoop-sparsam

Stromsparen im Leerlauf: fünf einzelne Schalter (SSD-Verbindung, NMI-Wächter, Kartenleser, Geräte ohne Treiber,
ASPM), jeder messbar und zurücknehmbar. Von selbst ist nichts an. Beschreibung für Nutzer: [docs/ENERGIE.md](../../docs/ENERGIE.md).

- `boskoop-sparsam`: das Programm (`status`, `an`, `aus`, `start`, `messen`), landet in `/usr/local/sbin`.
- `boskoop-sparsam.service`: setzt beim Hochfahren und nach dem Aufwachen die gemerkten Schalter
  (`/etc/boskoop/sparsam.conf`); ohne diese Datei tut der Dienst nichts.
- `pruefen.sh`: Tests ohne Mac mit einem nachgebildeten `/sys` (`sh programme/sparsam/pruefen.sh`).

Der Stand vom Start liegt in `/run/boskoop-sparsam`, damit `aus` genau dorthin zurückstellt.

English: idle power saving with five separate switches (SSD link, NMI watchdog, card reader, driverless devices,
ASPM), each measurable and reversible. Nothing is on by default. User documentation: docs/ENERGIE.md.
