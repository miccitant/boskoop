# Die eingebaute Kamera

Die meisten Macs haben eine Kamera, die unter boskoop von selbst funktioniert (iSight und FaceTime am internen
USB-Anschluss, bis etwa 2012). Die **FaceTime-HD-Kamera der MacBooks von 2013 bis 2017** ist anders gebaut: Sie
hängt am PCIe-Bus, und Linux bringt dafür keinen Treiber mit. boskoop richtet sie auf Wunsch ein.

> **Stand:** bestätigt auf dem MacBook Pro 13" Ende 2013 (MacBookPro11,1, Kernel 7.0, Treiber 0.7.2, Firmware
> 5.60.0): Die Einrichtung lief beim ersten Versuch durch, und die Kamera liefert Bilder. Von den anderen Modellen
> fehlen noch Rückmeldungen, sie sind [willkommen](TESTEN.md).

## Einrichten

Auf einem Mac mit dieser Kamera bietet boskoop das nach dem Anmelden einmal von selbst an. Jederzeit findest du es
unter **Kamera einrichten**: mit der Lupe (⌘ Leertaste) oder im Programm-Menü. Dort gibt es auch „Ausprobieren“.
Auf allen anderen Macs taucht beides nicht auf. Ein Klick auf **Kamera einrichten**, dann dein Passwort, fertig.

Das dauert rund zwei Minuten und braucht Internet. Was dabei passiert:

1. Der Treiber wird für deinen Mac gebaut. Er stammt vom Community-Projekt
   [facetimehd](https://github.com/patjak/facetimehd) und wird bei jedem künftigen Kernel-Update von selbst neu
   gebaut.
2. Die Firmware der Kamera kommt direkt von Apple (rund 18 MB aus einem macOS-Update). Sie gehört Apple und darf
   nicht weitergegeben werden, deshalb ist sie nicht in boskoop enthalten. Jede Datei wird gegen eine feste
   Prüfsumme geprüft.
3. boskoop startet die Kamera und prüft, ob wirklich ein Bild kommt (die grüne Lampe blinkt kurz). Erst danach
   lädt der Mac den Treiber bei jedem Start von selbst.

Kommt kein Bild, bietet das Fenster **Mit älterer Firmware versuchen** an (Firmware 1.43.0). Mit **Wieder
entfernen** nimmst du alles wieder weg: Treiber, Firmware, Einstellungen.

Für Profis, dasselbe im Terminal (brauchst du nicht):

| Befehl | Was er tut |
|---|---|
| `boskoop-kamera status` | zeigt, ob dein Mac diese Kamera hat und ob sie eingerichtet ist |
| `sudo boskoop-kamera einrichten` | richtet sie ein |
| `sudo boskoop-kamera einrichten --alte-firmware` | nimmt die ältere Firmware 1.43.0 (falls das Bild fehlt oder falsch aussieht) |
| `sudo boskoop-kamera entfernen` | nimmt alles wieder weg: Treiber, Firmware, Einstellungen |

## Gut zu wissen

- Welche Macs: MacBook Air 2013 bis 2017, MacBook Pro 2013 bis 2015, MacBook 12" 2015 bis 2017 (Kennung `14e4:1570`).
  Die MacBook Pro ab 2016 haben wieder eine Kamera am USB-Anschluss, die von selbst läuft.
- Der Treiber ist nach eigener Angabe experimentell. Kommt kein Bild, bleibt er abgeschaltet und boskoop sagt es.
- Programme, die schon offen sind (Browser), sehen die Kamera erst nach einem Neustart des Programms.
- Ruhezustand: boskoop entlädt den Treiber vor dem Einschlafen und lädt ihn nach dem Aufwachen wieder, weil er den
  Ruhezustand nicht auf jedem Mac übersteht. Ein Videoanruf, der beim Zuklappen läuft, muss danach neu gestartet
  werden.
- Tests ohne Mac: `sh programme/kamera/pruefen.sh`.

## English

Most Macs have a camera that works out of the box (iSight and FaceTime on internal USB, until about 2012). The
**FaceTime HD camera of 2013-2017 MacBooks** sits on PCIe and has no driver in Linux. boskoop sets it up on request.

**Status:** confirmed on the MacBook Pro 13" Late 2013 (MacBookPro11,1, kernel 7.0, driver 0.7.2, firmware 5.60.0):
the setup went through at the first attempt and the camera delivers pictures. Reports from the other models are still
missing and [welcome](TESTEN.md#english).

On a Mac with this camera boskoop offers the setup once after login; at any time it is available as
**Set up camera** via the Loupe (⌘ Space) or the application menu. On all other Macs neither appears. One click on
**Set up camera**, then your password, done.

It takes about two minutes and needs internet: it builds the community driver
[facetimehd](https://github.com/patjak/facetimehd) for your Mac (rebuilt automatically on kernel updates), fetches the
camera firmware straight from Apple (about 18 MB from a macOS update; it belongs to Apple, must not be redistributed
and is therefore not part of boskoop; every file is verified by checksum), starts the camera and checks that a picture
really arrives. Only then does the Mac load the driver at every start. If no picture comes, the window offers **Try the older
firmware** (1.43.0); **Remove again** takes everything away. "Try it" shows the camera picture. For power users the
same is available in a terminal: `sudo boskoop-kamera einrichten [--alte-firmware]`, `sudo boskoop-kamera entfernen`. Before the Mac goes to sleep boskoop unloads the driver and loads it again after wake-up, because the driver
does not survive sleep on every Mac.
