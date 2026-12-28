# Mehrere Bildschirme wie am Mac

`boskoop-bildschirme` (Python, nach `/usr/local/bin`) sorgt dafür, dass ein zweiter Bildschirm sich verhält wie am Mac:

- **Anstecken:** der Schreibtisch erweitert sich sofort nach rechts, ohne Nachfrage. 4K-Schirme sehen aus wie 1920 × 1080;
  schafft der Anschluss 4K nur mit 30 Hz, nimmt es lieber flüssige 2560 × 1440.
- **Merken:** jede Kombination von Bildschirmen behält ihre Anordnung, Größe und ihr Hauptdisplay. Das sind normale Profile von
  Xfce (Kanal `displays`, `AutoEnableProfiles`), Xfce wendet sie beim Anstecken selbst an.
- **Menüleiste auf jedem Bildschirm:** zusätzliche Leisten ab `panel-101`. Die Statussymbole fremder Programme gibt es
  nur auf dem Hauptdisplay (Xfce kann den Systembereich nur einmal zeigen). Aus: `~/.config/boskoop/leiste-nur-hauptdisplay`.
  Fehlt der Bildschirm, behält seine Leiste den Namen des Ausgangs: Xfce zeigt sie von selbst, sobald er kommt. Schaltet
  Xfce ihn erst später ein, ruft `boskoop-dock-folgt` noch einmal `stand umgestellt` auf.
- **Zugeklappt weiterlaufen:** mit Netzteil und externem Bildschirm schläft der Mac beim Zuklappen nicht. Die eigene Wahl für
  den Deckel kommt zurück, wenn der Bildschirm ab ist. Aus: `~/.config/boskoop/deckel-immer-schlafen`.
- **Anmeldeschirm:** `boskoop-anmelde-bildschirme` (lightdm `display-setup-script`) stellt die Anordnung schon vor der
  Anmeldung her. Sonst wählt der X-Server oft für alle eine kleine gemeinsame Auflösung (1024 × 768, verzerrt) und Xfce
  stellt nach dem Passwort noch einmal um. Gemerkt wird beim Abmelden in `/var/lib/boskoop/anmelde-bildschirme.json`.
  Was zuletzt entschieden wurde, steht daneben in `anmelde-bildschirme.log`.
- **Hintergrundbild:** ein neuer Bildschirm bekommt das Bild des Hauptdisplays.

Einstellen: Systemeinstellungen › Displays (nutzt dieselbe Datei als Modul). `boskoop-dock-folgt` (`../plank-stapel`) merkt das
Umstecken und ruft `boskoop-bildschirme stand` auf. Dass Fenster auf ihrem Bildschirm bleiben, macht der Fenstermanager
(`../fenster-genie/bildschirme.patch`).

Befehle: `stand`, `erweitern`, `synchron`, `leisten`, `lage`. Wer in Xfce für neue Bildschirme „nichts tun“ wählt
(`/Notify` = 0), behält das. Prüfen: `python3 -I programme/bildschirme/pruefen-logik.py`.

**English:** `boskoop-bildschirme` makes several displays behave like on the Mac: plug in and the desktop extends, every
arrangement is remembered (as regular Xfce display profiles), a menu bar on every display, keeps running with the lid closed when
a power adapter and an external display are connected. Settings: System Settings › Displays.
