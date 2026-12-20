# Leisten-Menüs

boskoops eigene Menüs oben rechts in der Menüleiste: schön wie am Mac, aber im boskoop-Stil
(Pixel-Symbole in Kacheln, Pixel-Zickzack unter dem Titel, Regler aus 16 Stufen, Akzentfarbe des Systems,
immer dunkel wie das Kontrollzentrum). Ein kleines Xfce-Leisten-Plugin in C (`libboskoop-leiste.so`), ohne
Abfrage im Takt: es hört direkt auf PipeWire/PulseAudio, NetworkManager, BlueZ und UPower und zeigt
Änderungen sofort (auch die von den Lautstärketasten).

| Menü | Inhalt |
|---|---|
| WLAN | Ein/Aus, verbundenes Netz, andere Netze (bekannte zuerst, Schloss und Empfang), mit einem Klick verbinden; Passwort für neue Netze fragt das Netzwerk-Programm ab |
| Bluetooth | Ein/Aus, gekoppelte Geräte mit einem Klick verbinden/trennen, Akkustand der Geräte, „Neues Gerät koppeln …“ |
| Akku | Ladestand groß, wie lange er reicht, Akku schonen (Ladelimit), Energiemodus Leise/Ausgewogen/Power, Temperatur und Lüfter. Ohne Akku (iMac, Mac mini): nur Energiemodus |
| Ton | Lautstärke, Ausgabe und Eingabe mit einem Klick wechseln (laufende Töne ziehen mit) |

- Ein Klick aufs Symbol öffnet, ein zweiter Klick, Escape oder ein Klick daneben schließt.
- Mausrad auf dem Ton-Symbol: lauter/leiser in 16 Stufen. Pfeiltasten im Menü ebenso.
- Geräte bekommen verständliche Namen: „Eingebaute Lautsprecher“, „Kopfhörer“ (Buchse), „Bildschirm“ (HDMI),
  USB-Interfaces mit Produktname und Kanalzahl, Bluetooth-Geräte mit ihrem Namen.

Plugins (gleiche Bibliothek): `boskoop-leiste` (Ton), `boskoop-leiste-wlan`, `boskoop-leiste-bluetooth`, `boskoop-leiste-akku`.

`boskoop-leiste-konto an|aus` (pro Konto): ersetzt das Xfce-Lautstärke-Symbol an derselben Stelle durch WLAN,
Bluetooth, Akku und Ton; nimmt das Batterie-Symbol der Energieverwaltung und das Leise/Power-Symbol weg (steckt im
Akku-Menü); nimmt die Statusbereich-Symbole von nm-applet und blueman weg (nm-applet mit show-applet aus, blueman mit abgeschaltetem
Plugins StatusIcon und ShowConnected, sonst bliebe ein Aufklapp-Pfeil stehen; die Programme laufen weiter für Passwörter und Kopplungs-PINs). `aus` stellt alles wieder her (gemerkt in `~/.config/boskoop/leiste-vorher-menues`).
Bestehende Konten bekommen es über `programme/nachruesten/schritte/95-leisten-menues.sh`.

Symbole einzeln ausblenden (Systemeinstellungen > Menüleiste): `~/.config/boskoop/leiste.conf` mit Zeilen
`wlan=`, `bluetooth=`, `akku=`, `ton=` und den Werten `immer`, `aus` oder (Bluetooth) `aktiv` = nur wenn ein Gerät
verbunden ist. Das Plugin beobachtet die Datei und zeigt Änderungen sofort.

Dateien: `leiste.c` (Plugin), `menue.h` (gemeinsames Aussehen), `pixel.h` (Pixel-Symbole), `ton.h`, `wlan.h`, `bt.h`, `akku.h`.

Ausprobieren ohne Leiste:
`cc -DPROBE -o probe leiste.c $(pkg-config --cflags --libs gtk+-3.0 libpulse libpulse-mainloop-glib libnm) -lm && ./probe wlan`

Das Akku-Menü lässt sich in der Probe mit einem vorgegebenen Zustand zeigen (Prozent, UPower-Zustand, am Netzteil):
`BOSKOOP_AKKU_PROBE="42 4 1" ./probe akku` zeigt „Lädt nicht“, weil 42 % am Netzteil ohne Ladestrom nicht „voll“ sind.

---

**English:** boskoop's own menus at the top right of the menu bar, Mac-nice but in boskoop style: Wi-Fi, Bluetooth,
battery (with energy mode Quiet/Balanced/Power and battery care) and sound (16-step volume, one-click switching of
outputs and inputs). A small C Xfce panel plugin that listens to PipeWire/PulseAudio, NetworkManager, BlueZ and UPower
events, no polling. `boskoop-leiste-konto an|aus` swaps the Xfce icons for them in your account (and back).

**Im Leistenprozess:** Die vier Menüs laufen seit dem Sparpaket (Dezember 2026) im Prozess der Leiste selbst
(`X-XFCE-Internal=TRUE`) statt in je einem eigenen `wrapper-2.0`-Prozess. Gemessen in der VM: rund 50 MB
weniger Speicher. Das Plugin hat keinen globalen Zustand je Menü (alles hängt am `Leiste`-Objekt), daher
geht das ohne Umbau.
