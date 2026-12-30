# Häufige Fragen zu boskoop

**Deutsch** · [English](FAQ.en.md)

Deine Frage fehlt? Stell sie in den [Diskussionen](https://github.com/miccitant/boskoop/discussions). In boskoop findest du alles auch im **Apfelmenü › Hilfe & Feedback**.

## Vor dem Umstieg

### Was ist boskoop?
Ein kostenloses Betriebssystem für alte Intel-Macs, die kein neues macOS mehr bekommen. Unter der Haube steckt Linux Mint, obendrauf alles, was du vom Mac kennst: Dock, Menüleiste, ⌘-Tasten, Trackpad-Gesten, die Lupe (wie Spotlight) und ein Umzugsassistent für deine Daten.

### Kostet das etwas?
Nein. boskoop ist kostenlos und quelloffen (GPL 3.0), ohne Werbung und ohne Konto.

### Läuft boskoop auf meinem Mac?
Ideal sind MacBook, MacBook Air und MacBook Pro von 2009 bis 2015. iMac (2009–2017), Mac mini (2009–2014) und Mac Pro (2009–2013) sollten gehen, sind aber noch ungetestet. Macs von 2006 bis 2008 laufen experimentell (getestet auf einem weißen MacBook von Anfang 2008). Macs mit T2-Chip (ab 2018) und mit Apple-Chip (M1 und neuer) gehen nicht. Details stehen in der [Modell-Liste](MODELLE.md).

### Kann ich boskoop ausprobieren, ohne etwas zu verändern?
Ja. Vom USB-Stick gestartet läuft alles im Arbeitsspeicher. Auf deinem Mac ändert sich dabei nichts. Erst das Installieren löscht die Festplatte.

### Kann ich boskoop auf einer externen Platte installieren und macOS behalten?
Ja, ab boskoop 22.3.4. Starte den Mac vom Stick und doppelklicke auf **„Auf externe Platte installieren“**. boskoop kommt dann komplett auf die externe Platte, auch der Startteil, und die eingebaute Festplatte bleibt unberührt. Zum Starten hältst du beim Einschalten ⌥ gedrückt und wählst „EFI Boot“. Ohne ⌥ startet wie gewohnt macOS. Die Platte startet auch an anderen Intel-Macs. Schritt für Schritt: [Anleitung](ANLEITUNG.md#auf-eine-externe-platte-installieren-macos-bleibt).

### Wie behalte ich meine Daten?
Ganz einfach, in drei Schritten:
1. **Vorher sichern:** Externe Festplatte an den Mac, in den Systemeinstellungen **Time Machine** einschalten und warten, bis „Letztes Backup“ mit dem heutigen Datum dasteht.
2. **Festplatte abstecken, dann installieren.** So kann deiner Sicherung nichts passieren.
3. **Daten zurückholen:** In boskoop die Festplatte wieder anstecken und **„Daten vom Mac übernehmen“** öffnen. Dokumente, Fotos, Musik, Mail, Kontakte, Kalender und Lesezeichen kommen zurück.

Deine Sicherung wird dabei nur gelesen. Zwei Grenzen: Time-Machine-Sicherungen gehen bis macOS 10.15 Catalina, und mit FileVault verschlüsselte Festplatten musst du vorher am Mac entschlüsseln.

### Ich habe den Umzug in der Willkommenstour übersprungen. Geht das später noch?
Ja, jederzeit und so oft du willst. ⌘ + Leertaste drücken und „Umzug“ tippen, im Obstkorb, oder in den Systemeinstellungen unter Allgemein, dann „Daten vom Mac übernehmen“ öffnen. Schon übernommene Dateien werden nicht doppelt kopiert.

### Und meine Passwörter?
Exportiere sie am Mac (Safari › Einstellungen › Passwörter › Exportieren) und importiere die Datei in KeePassXC, das schon installiert ist. Danach die exportierte Datei löschen.

### Kann ich wieder zurück zu macOS?
Ja. Halte beim Einschalten ⌥⌘R gedrückt, dann installiert die Internet-Wiederherstellung macOS neu. Deine Daten holst du danach aus der Time-Machine-Sicherung zurück. Sehr alte Macs brauchen dafür einen macOS-Installations-Stick.

### Wie lange dauert das?
Etwa eine Stunde, plus Zeit fürs Herunterladen (rund 4 GB). Die [Anleitung Schritt für Schritt](SO-GEHTS.md) begleitet dich.

## Im Alltag

### Welche Programme sind dabei?
Firefox, Thunderbird für Mail und Kontakte, ein eigener Kalender für iCloud, Google, Microsoft und Nextcloud, LibreOffice für Texte, Tabellen und Präsentationen (öffnet auch Pages-, Numbers- und Keynote-Dateien), der Schaukasten für PDFs und Bilder, der Zettelkasten für Notizen, die Knipskiste für Fotos mit der Kamera, das Sofakino für Filme, Fotos und Musik im Vollbild, KeePassXC für Passwörter und die Brieftaube (LocalSend) statt AirDrop. Tausende weitere gibt es kostenlos im App Store von boskoop.

### Wie bekomme ich meine iCloud- oder Google-Termine in den Kalender?
Kalender öffnen und das Konto hinzufügen. Für **iCloud** brauchst du ein App-Passwort von Apple, der Assistent führt dich hin. **Google** meldest du im Browser an. Microsoft, Nextcloud, Abos und .ics-Dateien gehen auch. Zwei Dinge vorweg: Große iCloud-Kalender brauchen beim ersten Mal bis zu einer Viertelstunde oder etwas länger, danach geht es schnell. Und Apples Erinnerungen gibt iCloud nicht an andere Programme heraus. Hast du deine Termine in Thunderbird, kann der Kalender sie übernehmen.

### Wie lege ich Widgets auf den Schreibtisch?
Rechtsklick auf den Schreibtisch, „Widgets bearbeiten …“, Widget anklicken oder hinziehen. Dieselben Widgets passen auch aufs Fensterbrett, das wie früher Dashboard über allem erscheint (⌥ F3).

### Ich habe auf GitHub ein Programm entdeckt. Wie installiere ich es?
Mit dem **Pflücker** (Apfel-Symbol, im Obstkorb oder im App Store unter „Von GitHub laden …“): Adresse im Browser kopieren, Pflücker öffnen, auf „Laden“ klicken. Er sucht selbst die passende Version, legt das Programm in den Obstkorb und ins Dock und hält es aktuell. Gibt es das Programm nur für Mac, Windows oder nur als Quelltext, sagt er das ehrlich. Ein Terminal brauchst du dafür nie.

### Gibt es Microsoft Office, Photoshop oder iMovie?
Nicht als Mac-Programm. Microsoft 365 und Google Docs gehen im Browser. Statt Photoshop gibt es GIMP oder Krita, statt iMovie Kdenlive oder Shotcut, alles kostenlos im App Store.

### Geht das mit meinem iPhone?
Ja. iPhone anstecken, am iPhone „Vertrauen“ tippen, und die Fotos werden übernommen. Dateien und Fotos tauschst du drahtlos über „Mit dem iPhone teilen“: QR-Code mit der iPhone-Kamera scannen, ganz ohne App. Noch bequemer geht es mit LocalSend (gratis im App Store des iPhones). iCloud Fotos, Drive und Notizen öffnest du im Browser.

### Bekommt boskoop Updates?
Ja. boskoop beruht auf Linux Mint 22.3, das bis 2029 Sicherheitsupdates bekommt. Sie kommen kostenlos und mit einem Klick: Apfelmenü › Softwareupdate › „Jetzt aktualisieren“. Die Mac-Anpassungen bleiben dabei erhalten.

Auch boskoop selbst wird besser: Neue Versionen von Apfelmenü, Systemeinstellungen, Willkommenstour und allen anderen boskoop-Programmen kommen auf demselben Weg, zusammen mit den Mint-Updates. Ab boskoop 22.3.3 ist das eingebaut. Hast du boskoop 22.3, 22.3.1 oder 22.3.2 installiert, schaltest du es einmal so ein, ganz ohne Terminal: [diese Datei herunterladen](https://miccitant.github.io/boskoop/boskoop-updates-einschalten.deb), im Ordner Downloads doppelklicken, auf „Installieren“ klicken und dein Passwort eingeben.

Neu installieren musst du dafür nicht, und deine eigenen Einstellungen bleiben, wie sie sind.

### Gehen Genie-Effekt, Dock-Stapel oder ruhiges Scrollen bei einem Update verloren?
Nein. boskoop verändert ein paar Mint-Programme (Dock, Fenster, Spürnase, Trackpad und ein paar mehr). Diese Fassungen baut GitHub fertig für uns und liefert sie mit Vorrang vor Mint aus. Alle 6 Stunden wird nachgeschaut, ob Mint etwas Neues hat, und dann neu gebaut, Mints Sicherheitskorrekturen inklusive. Passt eine Anpassung einmal nicht mehr, bekommen wir einen Alarm, und du behältst so lange einfach die bisherige Fassung. Du musst nichts tun. Mehr dazu: [Updates einfach erklärt](UPDATES.md).

### Brauche ich einen Virenschutz?
Nein. Halte boskoop aktuell, dann bist du gut geschützt. Die Firewall ist schon eingeschaltet.

### Der Lüfter ist laut, der Akku hält nicht lange.
Klick oben rechts auf den Tacho und wähle „Leise“. Der Akku lädt absichtlich nur bis 80 %, das schont ihn. Für eine lange Reise stellst du in den Systemeinstellungen unter Batterie auf 100 %.

## Hilfe und Mitmachen

### Wo bekomme ich Hilfe?
Im **Apfelmenü › Hilfe & Feedback**, in diesen Fragen, in der [Anleitung](SO-GEHTS.md) und in den [Diskussionen auf GitHub](https://github.com/miccitant/boskoop/discussions). Dort antworten wir und andere boskoop-Nutzer.

### Wie melde ich einen Fehler oder Wunsch?
Über die [Formulare](https://github.com/miccitant/boskoop/issues/new/choose): 🍏 Wie am Mac?, 💡 Wunsch, 🐞 Fehler. Du brauchst ein kostenloses GitHub-Konto. Deutsch oder Englisch, in deinen eigenen Worten.

### Ich kann nicht programmieren. Kann ich trotzdem helfen?
Unbedingt. Am meisten hilft: deinen Mac testen ([Tester-Checkliste](TESTEN.md)), deinen wiederbelebten Mac in der [Galerie](GALERIE.md) zeigen, boskoop übersetzen oder die Anleitungen verbessern. Mehr in [Mitmachen](../CONTRIBUTING.md) und bei den [Einsteiger-Aufgaben](https://github.com/miccitant/boskoop/labels/good%20first%20issue).

### Was kommt als Nächstes?
Das steht in der [Roadmap](../ROADMAP.md).

### Warum heißt es „boskoop“?
Der Macintosh ist nach einer Apfelsorte benannt. Der Boskoop ist auch eine: alt, robust und immer noch gut. Genau das soll aus einem alten Mac werden.

### Ist boskoop ein Apple-Produkt?
Nein. boskoop ist ein unabhängiges Projekt aus Wien und nicht mit Apple Inc. oder dem Linux-Mint-Team verbunden.
