# AirPlay-Lautsprecher

Wie am Mac: AirPlay-Lautsprecher im selben WLAN (Apple TV, HomePod, AirPort Express, Boxen mit AirPlay) tauchen von selbst als Tonausgabe auf. Auswählen in **Systemeinstellungen → Ton → Ausgabegerät** (mit AirPlay-Kennzeichen) oder im Kontrollzentrum unter „Ausgabe …“.

- Technik: PipeWire-Modul `libpipewire-module-raop-discover` (schon in Linux Mint 22 enthalten), findet die Geräte über Avahi/Bonjour. boskoop legt nur `boskoop-airplay.conf` nach `/usr/share/pipewire/pipewire.conf.d/`.
- Wirkt nach dem nächsten Anmelden (oder `systemctl --user restart pipewire pipewire-pulse`).
- Ton läuft mit etwa 2 s Verzögerung (größerer Puffer gegen Knacken); für Musik gut, für Videos weniger.
- Gegen Knacken: nur solange ein AirPlay-Lautsprecher spielt, rechnet PipeWire mit 44,1 kHz und 2048er-Blöcken (`node.force-rate`/`node.force-quantum` in den `stream.rules` von raop-discover). Kein Umrechnen, keine verpassten Weckzeiten; der übrige Ton bleibt schnell. Am HomePod mini: Aussetzer 35 → 0, kein Haker mehr. Die Gegenstelle lehnt TCP ab (RTSP 456), also bleibt es bei UDP.
- HomePod / HomePod mini: in der Home-App am iPhone unter **Einstellungen für Zuhause → Lautsprecher und TV → Zugriff erlauben** „Alle im selben Netzwerk“ wählen, ohne Passwort. Sonst lehnt der HomePod jeden Computer außerhalb des Apple-Zuhauses ab.
- HomePods lehnen außerdem die PipeWire-Kennung ab („403 Forbidden“ schon bei OPTIONS). `boskoop-airplay-kennung` (nach `/usr/local/sbin`) stellt die Kennung im RAOP-Modul auf „iTunes/11.0.4“ um; der apt-Hook `99boskoop-airplay` macht das nach jedem PipeWire-Update wieder. `boskoop-airplay-kennung --status` zeigt den Stand.
- Firewall: der Lautsprecher schickt Zeit-Pakete an UDP 6001/6002 zurück. Das Paket erlaubt das in ufw nur aus Heimnetzen (192.168.0.0/16, 172.16.0.0/12, 10.0.0.0/8), Kommentar „boskoop AirPlay Zeitabgleich“.
- Nur AirPlay 1 (RAOP): Geräte, die Passwort/Kopplung verlangen, gehen nicht.
- Abschalten: leere Datei `~/.config/pipewire/pipewire.conf.d/boskoop-airplay.conf` anlegen.
