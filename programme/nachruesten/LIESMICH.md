# Nachrüsten: neue Funktionen auch in bestehenden Konten

Das Paket `boskoop` bringt neue Programme mit der Aktualisierungsverwaltung. Manche Funktionen brauchen aber eine Einstellung im eigenen Konto (z. B. Tastenkürzel). Neue Konten bekommen sie über die Willkommenstour; bestehende Konten über `boskoop-nachruesten`:

- startet bei jeder Anmeldung kurz (`/etc/xdg/autostart/boskoop-nachruesten.desktop`) und wartet, bis ein allererstes Anmelden fertig eingerichtet ist,
- führt jeden Schritt aus `/usr/share/boskoop/nachruesten/*.sh` genau einmal pro Konto aus (die Marke in `~/.config/boskoop/nachgeruestet/` enthält die Ausgabe; schlägt ein Schritt fehl, steht dort `NAME.log` und er kommt beim nächsten Anmelden wieder dran),
- jeder Schritt prüft selbst, ob er passt (z. B. nur, wenn die Mac-Lieblinge in der Willkommenstour an sind).
- Schritte mit der Zeile `# frueh` laufen schon vor dem Schreibtisch (`/etc/X11/Xsession.d/57boskoop-nachruesten-frueh`, nur in bestehenden Konten). Das brauchen Einträge im Rechtsklick (`uca.xml`): Der Schreibtisch liest sie nur beim Start. Solche Schritte dürfen kein Fenster und keine Sitzung brauchen.

Stand: `boskoop-nachruesten --liste`, sofort ausführen: `boskoop-nachruesten --gleich`. Neuer Schritt: Datei `schritte/NN-name.sh` anlegen (läuft als das Konto, mit `sh`).

**English:** `boskoop-nachruesten` runs briefly at every login and applies new per-account settings that came with a package update (each step in `/usr/share/boskoop/nachruesten/` once per account).
