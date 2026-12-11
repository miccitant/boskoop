# Töne wie am Mac

Eigene, selbst gerechnete Töne (`machen.py`: nur Sinus, Rauschen und Hüllkurven, keine Aufnahmen und keine Apple-Töne) als Klangthema `boskoop` in `/usr/share/sounds/boskoop`:

| Wann | Ton |
|---|---|
| Lautstärke ändern (F11/F12) | kurzer „Plopp“ (`audio-volume-change`) |
| Bildschirmfoto (⇧⌘3/4) | Verschluss-Klick (`screen-capture`) |
| Papierkorb entleeren | Rascheln (`trash-empty`) |
| Anmelden | Startton: weicher, voller Akkord (`desktop-login`) |
| Warnungen | Hinweiston zum Auswählen: Tropfen (Standard), Pling, Holz, Kling, Blubb, Glocke, Ton |

Einstellen in **Systemeinstellungen › Ton › Toneffekte** oder mit `boskoop-ton`:

```sh
boskoop-ton --hinweis glocke            # Hinweiston wählen und vorspielen
boskoop-ton --einstellen startton aus   # startton | lautstaerke | effekte
boskoop-ton --zeigen
```

Der gewählte Hinweiston liegt als kleines eigenes Klangthema `boskoop-eigen` im Konto (`~/.local/share/sounds`), es erbt alles andere von `boskoop`. Bestehende Konten bekommen Klangthema und Warntöne über `boskoop-nachruesten` (nur, wenn noch das Mint-Standardthema eingestellt war).

**English:** Own synthesized sounds (no recordings, no Apple sounds): volume “pop”, screenshot shutter, trash, a soft startup chord at login and seven selectable alert sounds. Configure in System Settings › Sound or with `boskoop-ton`.
