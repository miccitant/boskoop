# Tester-Checkliste · Tester checklist

**Deutsch** · [English](#english)

Du hast einen Mac, der in der [Modell-Liste](MODELLE.md) noch fehlt? Dann hilfst du allen, die das gleiche Modell haben. Der Test dauert etwa 15 Minuten, und **an deinem Mac ändert sich dabei nichts**: boskoop läuft nur vom USB-Stick.

Besonders gesucht: **iMac, Mac mini, Mac Pro** und **Macs von 2006 bis 2008**.

## So startest du den Test

1. boskoop herunterladen und auf einen USB-Stick schreiben, wie in [Schritt für Schritt](SO-GEHTS.md) beschrieben (Schritte 2 und 3). Den Schritt „Installieren“ lässt du weg.
2. Mac ausschalten, Stick anstecken, einschalten und sofort die **Option-Taste (⌥)** gedrückt halten. Bei iMac, Mac mini und Mac Pro brauchst du dafür eine Apple-Tastatur oder eine mit Kabel.
3. Das gelbe Symbol **„EFI Boot“** wählen, dann im Startmenü den ersten Eintrag.
4. Nach ein bis zwei Minuten siehst du den Schreibtisch. Jetzt kann es losgehen.

Dein Mac startet nicht vom Stick, oder der Bildschirm bleibt schwarz? Auch das ist ein wertvolles Ergebnis. Schreib es uns.

## Was du ausprobierst

Hak ab, was klappt. Was nicht klappt, ist genauso wichtig.

| | Test | So geht's |
|---|---|---|
| ☐ | **Start** | Der Schreibtisch erscheint. Wie lange hat es ungefähr gedauert? |
| ☐ | **WLAN** | Oben rechts auf das WLAN-Symbol klicken, dein Netz wählen, eine Webseite öffnen. |
| ☐ | **Ton** | Ein Video im Browser abspielen. Gehen die Lautstärke-Tasten? |
| ☐ | **Helligkeit** | Die Helligkeits-Tasten drücken (beim iMac: in den Systemeinstellungen unter Displays). |
| ☐ | **Tastatur** | ⌘C und ⌘V, Umlaute wie ä und ö, das @-Zeichen. Leuchtet die Tastatur-Beleuchtung? |
| ☐ | **Trackpad oder Maus** | Tippen zum Klicken, Scrollen mit zwei Fingern, drei Finger nach oben für die Vogelperspektive (wie Mission Control). |
| ☐ | **Bluetooth** | Eine Maus, Kopfhörer oder ein Handy koppeln. |
| ☐ | **Kamera** | In Firefox [meet.jit.si](https://meet.jit.si) öffnen, „Meeting starten“ und die Kamera erlauben. Siehst du dich? MacBooks von 2013 bis 2017 brauchen vorher einmal **Kamera einrichten** (boskoop bietet es nach dem Anmelden an, [mehr dazu](KAMERA.md)). |
| ☐ | **Ruhezustand** | Deckel zu, kurz warten, wieder auf (beim iMac: Apfelmenü › Ruhezustand). Kommt alles zurück, auch das WLAN? |
| ☐ | **Lüfter** | Bleibt er beim Surfen ruhig? Wird er sehr laut? Tacho-Symbol oben rechts: Leise, Ausgewogen, Power ausprobieren. Hilfreich: Apfelmenü › Hilfe & Feedback › „Diesen Mac in die Modell-Liste eintragen“, dann ist der Energie-Bericht schon im Formular. |
| ☐ | **Akku** (nur MacBooks) | Oben rechts den Akku anklicken. Wird der Stand angezeigt? |
| ☐ | **Externer Bildschirm** (wenn du einen hast) | Anstecken. Erscheint das Bild? |

Mehr Zeit? Probier noch die Lupe (⌘ Leertaste), ein Bildschirmfoto (⌘⇧4) und „Daten vom Mac übernehmen“ mit einer Time-Machine-Festplatte. Keine Sorge: Der Umzugsassistent liest deine Sicherung nur und verändert darauf nichts.

## Neu in 22.3.5: Hier fehlen noch echte Macs

Diese Teile haben wir geprüft, aber noch kaum oder gar nicht auf echten Macs. Wenn du eines davon ausprobierst, hilft uns ein kurzer Bericht besonders:

- **Sofakino mit der alten Apple-Fernbedienung.** Einen Empfänger haben MacBook Pro bis Mitte 2012 (ohne Retina), MacBook und MacBook Air bis Mitte 2009, iMac bis Mitte 2011 und Mac mini bis Ende 2014.
- **Widgets** auf Macs von 2006 bis 2011: Bleibt der Mac flott?
- **Kalender** mit Google, Microsoft oder Nextcloud: Kommen alle Termine an?
- **Zeitplan** (nur installiert, Einstellungen › Batterie): Wacht der Mac zur eingestellten Zeit auf?
- **Teilen im Heimnetz** (nur installiert, Einstellungen › Allgemein › Teilen): Siehst du die Ordner am iPhone oder an einem anderen Mac? Druckt das iPhone?

## So schickst du dein Ergebnis

Am einfachsten im Formular **[💻 Mein Mac: läuft es?](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml)**. Läuft boskoop schon, geht es noch schneller: **Apfelmenü › Hilfe & Feedback › Diesen Mac in die Modell-Liste eintragen**, dann sind Modell und Kennung schon ausgefüllt.

Du brauchst dafür ein kostenloses GitHub-Konto. Deutsch oder Englisch, in deinen eigenen Worten.

**Dankeschön:** Wir tragen dein Ergebnis in die [Modell-Liste](MODELLE.md) ein, mit deinem Namen unter „Getestet von“ (wenn du willst, auch anonym).

## Und wenn ich boskoop danach installieren will?

Dann behalte deine Daten so, ganz einfach:

1. **Vorher sichern:** Externe Festplatte an den Mac, unter macOS in den Systemeinstellungen **Time Machine** einschalten und warten, bis „Letztes Backup“ mit dem heutigen Datum dasteht.
2. **Festplatte abstecken, dann installieren.** So kann deiner Sicherung nichts passieren.
3. **Daten zurückholen:** In boskoop die Festplatte wieder anstecken und **„Daten vom Mac übernehmen“** öffnen. Dokumente, Fotos, Musik, Mail, Kontakte, Kalender und Lesezeichen kommen zurück.

---

<a id="english"></a>

## English

Do you have a Mac that's missing from the [model list](MODELLE.en.md)? Then you help everyone with the same model. The test takes about 15 minutes, and **nothing changes on your Mac**: boskoop runs only from the USB stick.

Especially wanted: **iMac, Mac mini, Mac Pro** and **Macs from 2006 to 2008**.

### Starting the test

1. Download boskoop and write it to a USB stick as described in the [step-by-step guide](HOW-TO.md) (steps 2 and 3). Skip the "install" step.
2. Turn the Mac off, plug in the stick, turn it on and immediately hold the **Option key (⌥)**. On an iMac, Mac mini or Mac Pro you need an Apple keyboard or a wired one.
3. Choose the yellow **"EFI Boot"** icon, then the first entry in the boot menu.
4. After a minute or two you see the desktop. Off you go.

Your Mac doesn't start from the stick, or the screen stays black? That's a valuable result too. Tell us.

### What to try

Tick what works. What doesn't work matters just as much.

| | Test | How |
|---|---|---|
| ☐ | **Boot** | The desktop appears. Roughly how long did it take? |
| ☐ | **Wi-Fi** | Click the Wi-Fi icon top right, pick your network, open a web page. |
| ☐ | **Sound** | Play a video in the browser. Do the volume keys work? |
| ☐ | **Brightness** | Press the brightness keys (iMac: System Settings › Displays). |
| ☐ | **Keyboard** | ⌘C and ⌘V, the @ sign, special characters with ⌥. Does the keyboard backlight work? |
| ☐ | **Trackpad or mouse** | Tap to click, two-finger scrolling, three fingers up for Bird's Eye (like Mission Control). |
| ☐ | **Bluetooth** | Pair a mouse, headphones or a phone. |
| ☐ | **Camera** | In Firefox open [meet.jit.si](https://meet.jit.si), start a meeting and allow the camera. Can you see yourself? MacBooks from 2013 to 2017 first need **Set up camera** once (boskoop offers it after login, [details](KAMERA.md#english)). |
| ☐ | **Sleep** | Close the lid, wait, open it (iMac: apple menu › Sleep). Does everything come back, including Wi-Fi? |
| ☐ | **Fan** | Does it stay quiet while browsing? Does it get very loud? Speedometer icon at the top right: try Quiet, Balanced, Power. Helpful: Apple menu › Help & Feedback › "Add this Mac to the model list", the energy report is then already in the form. |
| ☐ | **Battery** (MacBooks only) | Click the battery top right. Is the charge shown? |
| ☐ | **External display** (if you have one) | Plug it in. Does a picture appear? |

More time? Try Loupe (⌘ Space), a screenshot (⌘⇧4) and "Import Data from Mac" with a Time Machine drive. Don't worry: the migration assistant only reads your backup and changes nothing on it.

### New in 22.3.5: real Macs wanted

We have checked these parts, but hardly or not at all on real Macs yet. If you try one of them, a short report helps us a lot:

- **Couch Cinema with the old Apple Remote.** These have a receiver: MacBook Pro up to mid 2012 (non-Retina), MacBook and MacBook Air up to mid 2009, iMac up to mid 2011 and Mac mini up to late 2014.
- **Widgets** on Macs from 2006 to 2011: does the Mac stay quick?
- **Calendar** with Google, Microsoft or Nextcloud: do all events arrive?
- **Schedule** (installed only, Settings › Battery): does the Mac wake up at the time you set?
- **Sharing on the home network** (installed only, Settings › General › Sharing): can you see the folders on an iPhone or another Mac? Does the iPhone print?

### Sending your result

Easiest with the form **[💻 My Mac: does it work?](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml)**. If boskoop is already running, it's even quicker: **apple menu › Help & Feedback › Add this Mac to the model list**, which fills in the model for you.

You need a free GitHub account. English or German, in your own words.

**Thank you:** we add your result to the [model list](MODELLE.en.md), with your name under "Tested by" (or anonymously, if you prefer).

### And if I want to install boskoop afterwards?

Keep your data like this:

1. **Back up first:** plug an external drive into the Mac, turn on **Time Machine** in macOS System Settings and wait until "Latest backup" shows today's date.
2. **Unplug the drive, then install.** That way nothing can happen to your backup.
3. **Bring your data back:** in boskoop, plug the drive back in and open **"Import Data from Mac"**. Documents, photos, music, mail, contacts, calendars and bookmarks come back.
