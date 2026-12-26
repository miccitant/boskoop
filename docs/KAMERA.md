# Die eingebaute Kamera

Die meisten Macs haben eine Kamera, die unter boskoop von selbst funktioniert (iSight und FaceTime am internen
USB-Anschluss, bis etwa 2012). Zwei Ausnahmen richtet boskoop ein: die **erste eingebaute iSight der Macs von 2006
bis 2008** (siehe [unten](#isight-2006-bis-2008)) und die **FaceTime-HD-Kamera der MacBooks von 2013 bis 2017**. Die
hängt am PCIe-Bus, und Linux bringt dafür keinen Treiber mit.

Fotos und Videos machst du mit der **Knipskiste** (wie Photo Booth am Mac, in der Lupe auch unter „Photo Booth“).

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

## iSight 2006 bis 2008

Die erste eingebaute iSight (MacBook 2006 bis 2008, MacBook Pro 2006/2007, iMac mit Core Duo, Kennung `05ac:8300`)
startet ohne Firmware. Linux lädt sie selbst, sobald sie da ist; sie gehört aber Apple und darf nicht in boskoop
stecken. Sie liegt im Mac OS X, das noch auf dem Mac ist (Datei `AppleUSBVideoSupport`).

- **Am besten vor der Installation:** Starte boskoop vom Stick, solange Mac OS X noch auf dem Mac ist. boskoop
  findet die Firmware dort von selbst (nur lesend, an Mac OS X ändert sich nichts), und der Installer nimmt sie ins
  neue boskoop mit. Die Kamera geht dann sofort.
- **Mac OS X schon weg?** Die Knipskiste zeigt **iSight einschalten** und dann **Von Apple laden**: boskoop holt
  Apples altes Mac-OS-X-Update (10.5.8, rund 760 MB, von `updates.cdn-apple.com`, mit Fortschrittsbalken), prüft
  die geladene Datei gegen eine feste Prüfsumme, löst daraus nur diese eine Datei heraus und löscht den Download
  wieder. Alternativ **Datei auswählen …** mit
  `AppleUSBVideoSupport` aus einer Sicherung (Time Machine) oder von einem anderen alten Mac unter
  `/System/Library/Extensions/IOUSBFamily.kext/Contents/PlugIns/AppleUSBVideoSupport.kext/Contents/MacOS/`.
- Für Profis: `boskoop-isight status`, `sudo boskoop-isight einrichten [DATEI]`, `sudo boskoop-isight laden`.
  Protokoll: `/var/log/boskoop-isight.log`. Von selbst (beim Start) sieht boskoop nur auf der eingebauten Platte
  nach; angesteckte Datenträger kommen erst dran, wenn du **iSight einschalten** drückst, und auch dann erst nach
  der eingebauten Platte. Tests ohne Mac: `python3 programme/kamera/pruefen-isight.py`.

Das Auslesen folgt `ift-extract` aus isight-firmware-tools (GPL 2): gleiche Kennung, gleiches Format, gleiche
Korrekturen an den USB-Beschreibungen.

## English

Most Macs have a camera that works out of the box (iSight and FaceTime on internal USB, until about 2012). The
**FaceTime HD camera of 2013-2017 MacBooks** sits on PCIe and has no driver in Linux. boskoop sets it up on request.
Photos and videos: **Snap Box** (like Photo Booth; the Loupe also finds it as "Photo Booth").

**iSight 2006-2008** (`05ac:8300`): this first built-in iSight needs Apple's firmware, which boskoop may not ship.
Start boskoop from the stick while Mac OS X is still on the Mac: boskoop copies the firmware from there (read-only) and
the installer takes it into the new system. If Mac OS X is gone, Snap Box offers **Get from Apple**: it downloads Apple's old
Mac OS X 10.5.8 combo update (about 760 MB, with progress), verifies it against a pinned checksum, takes out just this
one file and deletes the download. Or
**Choose file …** with `AppleUSBVideoSupport` from a backup or another old Mac. Terminal: `sudo boskoop-isight einrichten [FILE]`,
`sudo boskoop-isight laden`.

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
