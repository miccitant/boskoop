# Menü oben ohne Abstürze (appmenu-fest)

Das globale Menü oben (wie am Mac) kommt vom Xfce-Leistenmodul `xfce4-appmenu-plugin`
(vala-panel-appmenu 0.7.6). Es stürzte immer wieder ab: Kam die Antwort auf eine D-Bus-Abfrage
`GetLayout` erst, nachdem ein Programm sein Menü schon weggeworfen hatte, las das Modul ein
freigegebenes Menü-Modell (use-after-free in `get_layout_cb`, `libappmenu-xfce.so+0x14f96`).
Die Leiste startete das Modul zwar neu, aber das Menü verschwand kurz, und manchmal hing ein
Programm, das gerade auf die Leiste wartete.

`absturz-fix.patch` hält das Modell mit einer Referenz am Leben, solange die Abfrage läuft.

`schreibtisch-menue.patch`: Ist der Schreibtisch vorne oder kein Fenster offen, zeigt das Modul das Menü, das der
Schreibtisch selbst anbietet (Spürnase wie der Finder am Mac, siehe `schreibtisch-klick`), mit dem Namen aus
`thunar.desktop`. Bietet der Schreibtisch keines an, bleibt es bei der alten Ordnerliste.

`schreibtisch-spaeter.patch`: Nach dem Anmelden ist der Schreibtisch oft schon vorne, bevor xfdesktop sein Menü
anmeldet (erst wenn die Symbole geladen sind). Dann blieb die Ordnerliste stehen, bis man ein anderes Fenster
anklickte. Jetzt schaut das Modul bis zu 90 Sekunden lang jede Sekunde nach und zeigt die Spürnase, sobald
ihr Menü da ist.

- `deb-bauen.sh ZIEL [VERSION]`: baut nur das Xfce-Modul aus der geprüften Ubuntu-Quelle
  (Version `…+fest2`). Das ISO baut es beim Erstellen, die boskoop-Wache nach Updates.
- `einrichten.sh` / `zurueck.sh`: auf einem schon installierten System ein- und ausschalten.
