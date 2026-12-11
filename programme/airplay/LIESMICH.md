# AirPlay-Lautsprecher

Wie am Mac: AirPlay-Lautsprecher im selben WLAN (Apple TV, HomePod, AirPort Express, Boxen mit AirPlay) tauchen von selbst als Tonausgabe auf. Auswählen in **Systemeinstellungen → Ton → Ausgabegerät** (mit AirPlay-Kennzeichen) oder im Kontrollzentrum unter „Ausgabe …“.

- Technik: PipeWire-Modul `libpipewire-module-raop-discover` (schon in Linux Mint 22 enthalten), findet die Geräte über Avahi/Bonjour. boskoop legt nur `boskoop-airplay.conf` nach `/usr/share/pipewire/pipewire.conf.d/`.
- Wirkt nach dem nächsten Anmelden (oder `systemctl --user restart pipewire pipewire-pulse`).
- Ton läuft mit etwa 1,5 s Verzögerung (wie bei AirPlay 1 üblich); für Musik gut, für Videos weniger.
- Nur AirPlay 1 (RAOP): Geräte, die ausschließlich AirPlay 2 mit Passwort/Kopplung verlangen, gehen nicht.
- Abschalten: leere Datei `~/.config/pipewire/pipewire.conf.d/boskoop-airplay.conf` anlegen.
