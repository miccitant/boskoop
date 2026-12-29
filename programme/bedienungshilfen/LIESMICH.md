# Bedienungshilfen wie am Mac

Systemeinstellungen → **Bedienungshilfen** ist aufgebaut wie unter macOS Tahoe (Sehen, Hören, Motorik,
Allgemein) und schaltet echte Funktionen, alles ohne Administrator-Rechte und ohne Internet.

| Mac | boskoop | Taste |
|---|---|---|
| VoiceOver | Bildschirmleser Orca, eingestellt wie VoiceOver: Feststelltaste ⇪ ist die VO-Taste, Laptop-Belegung, Stimme Pico (klar) oder eSpeak, Tempo | ⌘F5 |
| Bedienungshilfen-Kurzbefehle | kleines Fenster zum schnellen Ein-/Ausschalten, auch im Kontrollzentrum | ⌥⌘F5 |
| Zoom | Vollbild-Zoom des Fenstermanagers, folgt dem Zeiger; zusätzlich ⌃ + Scrollen | ⌥⌘8, ⌥⌘=, ⌥⌘- |
| Farben umkehren, Farbfilter (Graustufen, Rot/Grün, Grün/Rot, Blau/Gelb, Farbton, Intensität) | Farbmatrix im Fenstermanager (Grafikkarte, kostet fast nichts) | ⌃⌥⌘8 |
| Kontrast erhöhen, Transparenz reduzieren, Bewegung reduzieren | Zusatz-Thema `<Thema>-kontrast` (wirkt sofort in offenen Fenstern; mac-kuerzel gibt ihm Vorrang vor den Farben der Programme) und Portal-Schlüssel `high-contrast`, deckende Fenster/Leiste, keine Animationen und kein Genie | |
| Zeiger zum Finden schütteln | `boskoop-hilfen-dienst` (C, ~2 MB) | |
| Gesprochene Inhalte (Auswahl sprechen) | markierten Text vorlesen; Stimmen: Pico, eSpeak oder natürliche Piper-Stimmen (einmal ca. 60 MB laden) | ⌥Esc |
| Audio: Bildschirm blinken, Mono, Balance | Blinken bei X-Glocke (Dienst), Mono über PipeWire (Remap-Sink) | |
| Live-Untertitel | `boskoop-untertitel`: Vosk-Modell vom Diktieren, Ton vom Mac oder Mikrofon, ~120 MB solange an | |
| Einfingerbedienung, Tastenverzögerung, Doppelte Anschläge | XKB über xfsettingsd (Kanal `accessibility`) | |
| Bedienungshilfen-Tastatur | Onboard | |

## Teile

- `boskoop-hilfen` (Python): Befehle für Tasten, Einstellungen und Anmeldung (`boskoop-hilfen --help`).
  Einstellungen in `~/.config/boskoop/bedienungshilfen.conf`.
- `boskoop-hilfen-dienst.c`: Zeiger schütteln + Bildschirm blinken. Läuft nur, wenn eins davon an ist.
- `boskoop-untertitel`: Live-Untertitel.
- `../fenster-genie/bedienungshilfen.patch`: xfwm4 liest die Wurzel-Eigenschaften `_BOSKOOP_FARBFILTER`
  (3×3-Matrix + Verschiebung, ×10000) und `_BOSKOOP_ZOOM` (1 näher, 2 weiter, 3 an/aus, 4 aus).
  Farbfilter brauchen den GLX-Bildabgleich (boskoop stellt Intel-Grafik auf „glx“). Ausprobieren:
  `xprop -root -f _BOSKOOP_FARBFILTER 32i -set _BOSKOOP_FARBFILTER "-10000,0,0,0,-10000,0,0,0,-10000,10000,10000,10000"`
- `hilfen-konto` + `toshy-hilfen.py`: Tastenkürzel im Konto (Nachrüsten-Schritt `70-bedienungshilfen.sh`).
  Toshy macht aus den Mac-Tasten Super+Alt+F5…F8 / Esc (nie Strg+Alt+F-Taste: das wechselt auf die Konsole).
- Anmeldung: `/etc/xdg/autostart/boskoop-hilfen.desktop` → `boskoop-hilfen anwenden` (Filter, Mono, Dienst, VoiceOver).
- Willkommenstour: Seite „Bedienungshilfen“ direkt nach „Hallo“.
- Paket: empfiehlt `orca onboard speech-dispatcher-pico speech-dispatcher-espeak-ng`.

**English:** macOS-style Accessibility in boskoop's System Settings: VoiceOver (Orca, ⌘F5), Zoom (⌥⌘8),
colour filters and invert (⌃⌥⌘8, done in the window manager on the GPU), contrast/transparency/motion,
shake to locate, speak selection (⌥Esc) with natural Piper voices, screen flash, mono audio, offline Live
Captions, Sticky/Slow Keys, on-screen keyboard and the Accessibility Shortcuts panel (⌥⌘F5).
