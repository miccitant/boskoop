# Mac-Lieblinge

Was Mac-Umsteiger am meisten vermissen, als kleine eigene Programme (wenig RAM, keine Apple-Grafiken).

| Funktion | Taste / Ort | Programm |
|---|---|---|
| Kontrollzentrum (WLAN, Bluetooth, Nicht stören, Nachtmodus, Helligkeit, Ton) | Symbol oben rechts | `boskoop-kontrollzentrum` |
| Mitteilungszentrale mit Kalender, Wetter, Erinnerungen | Klick auf die Uhr | `boskoop-mitteilungen` |
| Nachtmodus (Night Shift), Sonnenuntergang bis -aufgang | Kontrollzentrum | `boskoop-nachtschicht` |
| ⌘Tab mit großen App-Symbolen, nur Apps | ⌘Tab | xfwm4-Einstellungen |
| Fenster derselben App wechseln | ⌘` | `boskoop-fensterwechsel` |
| Dock-Vergrößerung | Maus übers Dock | Plank (Zoom 160 %) |
| Genie-Effekt beim Minimieren, grüner Knopf = Vollbild (⌥-Klick: maximieren) | | `programme/fenster-genie` (xfwm4-Patch) |
| Bildschirm zoomen wie in den Bedienungshilfen: ⌃ + Scrollen (auch ⌥ + Scrollen) | | `programme/fenster-genie/zoom.patch` (xfwm4) |
| Emoji-Auswahl | ⌃⌘Leertaste | `boskoop-emoji` |
| Farbige Tags im Dateimanager | Rechtsklick → Tags | `boskoop-tags` |
| Diktat, offline (Vosk) | Fn zweimal | `boskoop-diktat` |
| Lautstärke, Helligkeit, Tastaturlicht als großes Quadrat mit 16 Kästchen (⇧⌥ + Taste: Viertelschritte) | Tasten F1/F2, F5/F6, F10–F12 | `boskoop-hud` (C, läuft nur 1,5 s), Tasten über `hud/hud-konto` |

Einrichten (alle Konten): `sudo sh programme/mac-lieblinge/einrichten.sh`
Rückgängig: `sudo sh programme/mac-lieblinge/zurueck.sh`
Pro Konto ein/aus: Willkommen-App oder `sh lieblinge-konto an|aus`.

Abschalten einzelner Teile: `~/.config/boskoop/kein-genie` (Genie aus), `wetter=aus` in `~/.config/boskoop/mitteilungen.conf`, `plan=aus` in `~/.config/boskoop/nachtschicht.conf`.

---

## English

Small own tools for what Mac switchers miss most: Control Center, Notification Center (calendar, weather, reminders), Night Shift, ⌘Tab with big icons, ⌘` same-app windows, dock magnification, Genie minimize and green button = full screen (xfwm4 patch), emoji picker (⌃⌘Space), Finder colour tags, offline dictation (press Fn twice), and the big volume/brightness/keyboard-light square with 16 segments (⇧⌥ for quarter steps). Install for all accounts: `sudo sh programme/mac-lieblinge/einrichten.sh`.
