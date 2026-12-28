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

`schreibtisch-spaeter.patch`: Nach dem Anmelden ist der Schreibtisch schon vorne, bevor xfdesktop sein Menü
anmeldet (erst wenn die Symbole geladen sind, am MacBook nach etwa 6 s). Bis dahin steht oben nur „Spürnase“,
alle 250 ms schaut das Modul nach und zeigt das Menü, sobald es da ist. Kommt 90 Sekunden lang keines
(Schreibtisch ohne boskoop-Menü), bleibt es bei der Ordnerliste.

`beenden-fest.patch`: Beim Beenden des Moduls (die Leiste lädt neu, etwa weil ein Bildschirm angesteckt wurde) gab
libbamf sein Hauptobjekt frei, ohne seine schwachen Zeiger auf Fenster zu lösen. Wurde danach ein Fenster freigegeben,
schrieb das in schon freien Speicher („free(): invalid pointer“, Absturz in etwa jedem sechsten Fall). Das Objekt bleibt
jetzt bis zum Prozessende bestehen. Nachweis mit valgrind: vorher 2 Schreibfehler, nachher 0.

- `deb-bauen.sh ZIEL [VERSION]`: baut nur das Xfce-Modul aus der geprüften Ubuntu-Quelle
  (Version `…+festN`). Das ISO baut es beim Erstellen, die boskoop-Wache nach Updates.
- `einrichten.sh` / `zurueck.sh`: auf einem schon installierten System ein- und ausschalten.
