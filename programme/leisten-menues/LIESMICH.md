# Leisten-Menüs

boskoops eigene Menüs oben rechts in der Menüleiste: schön wie am Mac, aber im boskoop-Stil
(Pixel-Symbole in Kacheln, Pixel-Zickzack unter dem Titel, Regler aus 16 Stufen, Akzentfarbe des Systems).
Ein kleines Xfce-Leisten-Plugin in C (`libboskoop-leiste.so`), keine Abfrage im Takt: es hört direkt auf
PipeWire/PulseAudio und zeigt Änderungen sofort, auch die von den Lautstärketasten.

| Menü | Stand |
|---|---|
| Ton: Lautstärke, Ausgabe und Eingabe mit einem Klick wechseln (laufende Töne ziehen mit), Ton-Einstellungen | fertig |
| WLAN, Bluetooth, Akku mit Energiemodus | geplant, Entwurf: gleicher Stil |

- Ein Klick aufs Symbol öffnet, ein zweiter Klick, Escape oder ein Klick daneben schließt.
- Mausrad auf dem Symbol: lauter/leiser in 16 Stufen. Pfeiltasten im Menü ebenso.
- Geräte bekommen verständliche Namen: „Eingebaute Lautsprecher“, „Kopfhörer“ (Buchse), „Bildschirm“ (HDMI),
  USB-Interfaces mit Produktname und Kanalzahl, Bluetooth-Geräte mit ihrem Namen.

Dateien: `leiste.c` (Plugin), `ton.h` (Ton), `menue.h` (gemeinsames Aussehen), `pixel.h` (Pixel-Symbole),
`leiste-konto` (`boskoop-leiste-konto an|aus`: tauscht im eigenen Konto das Xfce-Lautstärke-Symbol gegen das neue
Menü, an derselben Stelle; „aus“ stellt das alte wieder her). Bestehende Konten bekommen es über
`programme/nachruesten/schritte/95-ton-menue.sh`.

Ausprobieren ohne Leiste: `cc -DPROBE -o probe leiste.c $(pkg-config --cflags --libs gtk+-3.0 libpulse libpulse-mainloop-glib) -lm && ./probe`

---

**English:** boskoop's own menus at the top right of the menu bar, Mac-nice but in boskoop style. First: the sound
menu (volume in 16 steps, one-click switching of outputs and inputs, moving running audio along). A small C Xfce
panel plugin listening to PipeWire/PulseAudio events, no polling. `boskoop-leiste-konto an|aus` swaps the Xfce
volume icon for it in your account (and back). Wi-Fi, Bluetooth and battery menus follow in the same style.
