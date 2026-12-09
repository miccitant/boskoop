# Pixel-Apfel oben links

Ersetzt das Linux-Mint-Logo auf dem Knopf oben links in der Leiste (Whisker-Menü) durch den Pixel-Apfel aus dem boskoop-Logo (`iso/boskoop-apfel.svg`, von **Heidi Trimmel**).

- Neue Installationen aus der ISO haben es schon (`iso/panel-saeubern.py` setzt es in /etc/skel).
- Bestehende Installationen, für alle Konten: `sudo sh extras/menue-symbol/einrichten.sh`
- Rückgängig: `sudo sh extras/menue-symbol/zurueck.sh`

Update-fest: Das Symbol liegt in `/usr/share/icons/hicolor/scalable/apps/boskoop-apfel.svg` (gehört keinem Paket) und die Einstellung im Konto selbst (xfconf, `button-icon`). Mint-Updates ändern beides nicht.
