# Wie boskoop bei Updates seine Mac-Anpassungen behält

[English](UPDATES.en.md)

Kurz gesagt: **Du musst nichts tun.** Updates installierst du wie am Mac mit einem Klick: **Apfelmenü > Softwareupdate > Jetzt aktualisieren**. boskoop sagt dir auch von selbst Bescheid, wenn Updates bereitstehen. Dock, Fenster, Spürnase und Trackpad bleiben dabei so, wie du sie von boskoop kennst.

## Worum geht es?

Damit sich boskoop wie ein Mac anfühlt, haben wir ein paar Programme von Linux Mint ein Stück verändert:

- das **Dock** (Ordner als Stapel, ruhiges Hüpfen beim Öffnen)
- den **Fenstermanager** (Genie-Effekt, grüner Knopf, ⌘Tab mit Q und H, weiches Öffnen und Schließen)
- die **Spürnase**, unsere Dateiverwaltung (blasse versteckte Dateien, Übersicht mit der Leertaste, Umbenennen)
- das **Trackpad** (ruhiges Scrollen, Tippen klickt überall)
- den **Schreibtisch**, den **Obstkorb** und das **Menü oben**

Linux Mint bringt für genau diese Programme ab und zu selbst Updates. Ohne Vorkehrung würde so ein Update die boskoop-Fassung durch die normale Mint-Fassung ersetzen, und plötzlich fehlten der Genie-Effekt oder die Stapel im Dock.

## Wie boskoop das löst

**1. Fertig gebaut statt auf deinem Mac gebastelt.** Die veränderten Programme baut GitHub für uns, auf einem Rechner mit genau dem Linux Mint 22.3, das auch du hast. Dein Mac lädt nur das fertige Ergebnis herunter, genau wie jedes andere Update. Das spart deinem alten Mac Zeit, Strom und Speicherplatz.

**2. boskoop hat Vorrang.** Kommt ein Programm sowohl von Linux Mint als auch von boskoop, nimmt dein Mac die boskoop-Fassung. So macht es Linux Mint selbst mit Programmen, die es gegenüber Ubuntu verändert. Bringt Mint eine neue Version, bleibt deine boskoop-Fassung so lange installiert, bis die neue boskoop-Fassung fertig ist. Es gibt keinen Moment, in dem dir etwas fehlt.

**3. Alle 6 Stunden schaut GitHub nach.** Hat Mint eines dieser Programme erneuert, baut GitHub die boskoop-Fassung mit der neuen Version neu. Sicherheitskorrekturen von Mint sind darin also mit drin (nach dem Probelauf aus Punkt 6).

**4. Alarm, wenn etwas nicht passt.** Ändert Mint ein Programm so stark, dass unsere Anpassung nicht mehr darauf passt, meldet GitHub das sofort an uns. Du behältst bis dahin einfach die bisherige, funktionierende Fassung und merkst nichts. Wir reparieren die Anpassung, dann kommt das Update ganz normal.

**5. Die Wache als Notfallnetz.** Die boskoop-Wache prüft nach jedem Update, ob alles noch passt: Trackpad, Spürnase, Startbild, WLAN-Treiber, Speicher-Einstellung. Fehlt etwas, holt sie zuerst die fertige Fassung aus der boskoop-Paketquelle. Selbst bauen muss sie nur noch, wenn die Paketquelle einmal nicht erreichbar ist.

**6. Erst ein paar Tage zur Probe.** Jedes neue boskoop-Update geht zuerst nur an Test-Macs (den Vorab-Kanal) und erst nach 3 Tagen von selbst an alle. Fällt dabei ein Fehler auf, wird das Update angehalten, bevor es dich erreicht. Dringende Korrekturen können sofort an alle gehen. Wer mittesten mag: Apfelmenü > Softwareupdate > „Vorab-Updates“.

## Was heißt das für dich?

- Du installierst Updates mit einem Klick über Apfelmenü > Softwareupdate, ohne Passwort. Mehr nicht. Wer mag, schaltet dort „Automatisch aktualisieren“ ein.
- Was wann aktualisiert wurde und was dabei neu war, steht dort unter „Update-Verlauf“.
- Deine Mac-Anpassungen bleiben, auch nach großen Mint-Updates.
- Sicherheitsupdates bekommst du weiter, bis 2029.
- Du hast boskoop 22.3, 22.3.1 oder 22.3.2 installiert? Dann schalte die boskoop-Updates einmal ein, sonst bekommst du das alles nicht: [so geht's](../README.md#updates-einschalten). Ab 22.3.3 ist es eingebaut.

## Wenn ein Update einmal Probleme macht

**Vorher sichern.** boskoop kann vor jedem Update den Stand des Systems sichern: Apfelmenü > Softwareupdate > „Vor Updates sichern“. Hast du das Einmachglas schon eingerichtet, ist das von selbst an. Aufgehoben werden die letzten zwei Stände. Die erste Sicherung braucht so viel Platz wie das System (meist 10 bis 15 GB), jede weitere nur, was sich ändert.

**Zurückholen, auch wenn der Mac nicht mehr startet.** Halte beim Einschalten nach dem Startton die Taste **R** gedrückt. Es öffnet sich „Mac retten“, ganz ohne Stick. Dort holst du mit den Pfeiltasten und der Eingabetaste einen früheren Stand zurück, reparierst ein unterbrochenes Update oder prüfst die Festplatte. Deine eigenen Dateien bleiben dabei unverändert. Bleibt ein Start hängen, zeigt der Mac beim nächsten Einschalten von selbst ein Startmenü mit diesem Eintrag. Läuft der Mac noch, geht es auch über das Programm „Mac retten“.

Das Rettungssystem richtet boskoop wenige Minuten nach dem Start selbst ein. Es geht nicht bei verschlüsselter Festplatte und nicht, wenn die Festplatte selbst kaputt ist. Dann hilft der Rettungs-Stick. Eine Bluetooth-Tastatur funktioniert dort nicht: Steck am iMac oder Mac mini eine USB-Tastatur an.

## Häufige Fragen

**Ist das sicher?** Ja. Alles, was aus der boskoop-Paketquelle kommt, ist digital unterschrieben. Dein Mac prüft die Unterschrift bei jedem Update, genau wie bei Linux Mint selbst. Was gebaut wird, steht offen hier im Repo.

**Kann ich zur normalen Mint-Fassung zurück?** Ja. Jede dieser Anpassungen lässt sich rückgängig machen (für Fortgeschrittene: das Skript `zurueck.sh` im passenden Ordner unter [programme](../programme)). Dann bekommst du für dieses Programm wieder die Mint-Fassung, und sie bleibt auch nach Updates so.

**Was ist, wenn es boskoop eines Tages nicht mehr gibt?** Dann bleibt dein Mac ein ganz normales Linux Mint 22.3 und bekommt weiter dessen Updates.

---

Für Entwickler: Wie das technisch läuft (Bau im Mint-Container, Vorrang 990, Alarm-Issues mit dem Label `paketbau`), steht in [paket/angepasst/LIESMICH.md](../paket/angepasst/LIESMICH.md).
