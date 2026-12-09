# boskoop-Zeichen oben links

Ersetzt das Linux-Mint-Logo auf dem Knopf oben links in der Leiste (Whisker-Menü) durch das boskoop-Zeichen (`iso/boskoop-zeichen.svg`, Pixel-Apfel von **Heidi Trimmel**).

- Neue Installationen aus der ISO haben es schon (`iso/panel-saeubern.py` setzt es in /etc/skel).
- Bestehende Installationen, für alle Konten: `sudo sh extras/menue-symbol/einrichten.sh`
- Rückgängig: `sudo sh extras/menue-symbol/zurueck.sh`

Update-fest: Das Symbol liegt in `/usr/share/icons/hicolor/scalable/apps/boskoop-zeichen.svg` (gehört keinem Paket) und die Einstellung im Konto selbst (xfconf, `button-icon`). Mint-Updates ändern beides nicht.
