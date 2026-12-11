# App Store

Ein kleiner App Store wie am Mac, mit ausgesuchten Programmen für Mac-Umsteiger: Entdecken, Arbeiten, Kreativ, Spielen, Unterhaltung, iPhone & Mac (KDE Connect, LocalSend) und Updates. Jede App mit einem Satz, was sie ersetzt („statt Pages“), und einem Knopf **Laden → Öffnen**.

- Installiert aus Flathub (`flatpak install --system`) oder aus den Mint-Paketquellen (`pkexec apt-get install`).
- Nicht im Katalog: „Im großen Katalog suchen …“ öffnet die Anwendungsverwaltung (mintinstall), der Suchbegriff liegt in der Zwischenablage (⌘V).
- Symbole kommen aus dem Flathub-Katalog auf der Platte, es wird nichts nebenbei aus dem Netz geladen.
- Dock, Apfelmenü („App Store …“) und Spotlight öffnen ihn. Bestehende Installationen: `boskoop-nachruesten` Schritt `40-appstore-dock.sh` stellt das Dock-Symbol um.
- Katalog erweitern: Liste `KATALOG` in `boskoop-appstore`. Test: `boskoop-appstore --liste`.
