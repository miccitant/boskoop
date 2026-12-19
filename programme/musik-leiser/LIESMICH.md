# Musik leiser beim Sprechen

Nimmst du in Signal eine Sprachnachricht auf oder telefonierst mit Zoom, Jitsi oder WhatsApp im Browser, wird
die Musik anderer Programme (Spotify, YouTube …) leiser und danach weich wieder lauter. Das Tonsystem von
Linux Mint 22 (PipeWire 1.0 mit WirePlumber 0.4) kann das nicht von selbst, deshalb das kleine
Hintergrundprogramm `boskoop-musik-leiser` (Python, nur `pactl`).

Ein- und ausschalten, und wie leise: **Systemeinstellungen › Ton › Beim Sprechen**. Vorgabe: an, Musik auf 25 %.

## Wie es arbeitet

- Startet bei jeder Anmeldung (`/etc/xdg/autostart/boskoop-musik-leiser.desktop`), einmal je Konto.
- Hört mit `pactl subscribe` mit, wann eine Aufnahme (source-output) beginnt oder endet. Ist das Mikrofon
  länger als 0,25 s offen, werden alle laufenden Wiedergaben in 0,3 s auf den eingestellten Anteil ihrer
  Lautstärke gesenkt, auch solche, die währenddessen dazukommen. 1,2 s nach dem Ende kommen sie in 0,8 s zurück.
- Zählt nicht als Aufnahme: Pegelanzeigen (pavucontrol), Mitschnitte der Ausgabe (`.monitor`, Live-Untertitel),
  pausierte Aufnahmen.
- Bleibt laut: der Ton des Programms, das aufnimmt (die Stimme der Gegenseite im Anruf), und Systemtöne.
  Grenze: Läuft Musik im selben Browser wie der Anruf, bleibt sie auch laut (gleiches Programm).
- Die Gesamtlautstärke wird nie verändert. Verstellst du eine Wiedergabe, während sie leise ist, bleibt deine
  Einstellung.
- Damit nichts leise hängen bleibt: beim Beenden (Abmelden) sofort zurück; nach einem Absturz beim nächsten Start
  (Zustand in `~/.cache/boskoop/musik-leiser.json`).
- Einstellungen: `~/.config/boskoop/musik-leiser.conf` (`an=1|0`, `staerke=25` = Prozent, die bleiben), wird im
  Betrieb neu gelesen.
- `boskoop-musik-leiser --status` zeigt, was gerade aufnimmt und wie laut jede Wiedergabe ist.

## Prüfen

`sh programme/musik-leiser/pruefen.sh` gegen ein laufendes Tonsystem (im Container: PulseAudio mit Null-Ausgang
und Null-Mikrofon, siehe Kopf der Datei). Prüft Leiser/Lauter, Verzögerungen, neue Wiedergaben, selbst verstellte
Lautstärke, Ein/Aus, Absturz und Beenden.

**English:** `boskoop-musik-leiser` lowers other apps' music while any app uses the microphone (voice messages,
calls) and fades it back afterwards. Switch and level in System Settings › Sound.
