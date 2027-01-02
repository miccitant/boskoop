# Obstkorb (wie Launchpad am Mac)

Alle Programme auf einen Blick: Dock-Symbol „Programme“, vier Finger zusammenziehen oder Vogelperspektive → Programme.
Früher war das Xfces Fenster `xfce4-appfinder` (eine Liste mit Kategorien). Jetzt ist es ein eigenes, kleines
Programm, das aussieht und sich anfühlt wie Launchpad:

- **Vollbild** über dem weichgezeichneten, abgedunkelten Schreibtischbild (mit „Transparenz reduzieren“ einfarbig).
- **Große Symbole** in Seiten zu 7 × 5, Punkte für die Seiten unten. Zwei Finger seitwärts blättern, die Seite folgt
  den Fingern; Mausrad, ⌘← ⌘→, Bild↑ Bild↓ und ein Klick auf einen Punkt gehen auch.
- **Suchfeld oben**, gleich bereit: einfach tippen. Findet auch Mac-Namen aus der Lupe („Safari“, „Vorschau“ …) und die
  Einstellungsfenster von Xfce, die nicht im Raster stehen. Pfeiltasten wählen, ⏎ startet, esc leert bzw. schließt.
- **Ordner „Andere“** mit den Systemwerkzeugen (wie am Mac). Klick öffnet ihn, Klick daneben oder esc schließt ihn.
- **Nur echte Programme:** Motive des Bildschirmschoners (Kategorie `Screensaver`) erscheinen gar nicht, auch nicht in
  der Lupe. Reine Einstellungsfenster (`Settings` ohne eine Programm-Kategorie), Terminal-Befehle (`Terminal=true`), Abmelden und Xfces Stellvertreter
  wie „Webbrowser“ (`X-Xfce-Toplevel`)
  stehen nicht im Raster, die Suche findet sie. Ausnahmen: `OBEN` in `boskoop-obstkorb`. Prüfen: `pruefen-liste.py`.
- **Ansicht** (Knopf oben rechts, ⌘J, oder ⌘1 bis ⌘5). Beim Umschalten fliegen die Symbole an ihren neuen Platz:
  - **Eigene Ordnung:** wie bisher, Ordner „Andere“ auf Wunsch aufgelöst. Nur hier lässt sich umordnen.
  - **Kategorien:** eine Karte je Kategorie, Meistbenutzte zuerst oder nach Namen. Jedes Symbol startet direkt, der Name
    steht oben auf der Karte, sobald der Zeiger darauf steht. Klick auf die Karte zeigt alles daraus.
  - **Name:** A bis Z oder Z bis A, rechts die Buchstabenleiste: antippen oder daran entlangfahren.
  - **Datum:** Heute, Gestern, Letzte 7 Tage … nach dem Tag, an dem das Programm dazukam. Aktualisierungen zählen nicht.
  - **Benutzt:** zuletzt oder am häufigsten geöffnet.
  - Dazu drei Symbolgrößen. Gemerkt in `~/.config/boskoop/obstkorb-ansicht.json` (löschen = wie von Haus aus).
- **Woher Datum und Nutzung kommen** (`obstkorb_ansicht.py`): Den Installationstag schlägt der Obstkorb einmal je Konto
  nach (Protokolle von dpkg, Ordner der Flatpaks, sonst das Anlegen der Datei), danach merkt er sich jedes neue Programm.
  Was älter ist als die Protokolle, steht unter „Von Anfang an dabei“. Die Nutzung zählt der bereitstehende Obstkorb
  mit: GIO meldet jeden Start auf dem Sitzungsbus (`org.gtk.gio.DesktopAppInfo`), egal ob aus Dock, Lupe oder Obstkorb.
  Ohne Bereitschaft (unter 1,5 GB Arbeitsspeicher oder abgeschaltet) zählen nur Starts aus dem Obstkorb. Beides steht in
  `~/.local/share/boskoop/obstkorb-zeiten.json` (Programm, Zeit, Anzahl) und verlässt den Mac nicht.
- **Umordnen:** Symbol ziehen, die anderen rücken weich zur Seite; am Rand kurz warten blättert weiter. Die Reihenfolge
  steht in `~/.config/boskoop/obstkorb.json` (löschen = wieder alphabetisch). Neue Programme kommen ans Ende.
- **Ins Dock legen** wie am Mac: ein Symbol ganz nach unten ziehen, dann kommt das Dock über den Obstkorb und nimmt
  es an der Stelle auf, wo man loslässt. Daraus wird dabei ein echtes Ziehen mit der `.desktop`-Datei (`text/uri-list`,
  das Plank annimmt); das Dock steht solange auf „immer oben“ (`wmctrl … -b add,above`). Der Obstkorb bleibt offen,
  das Symbol bleibt auch im Raster. Ordner lassen sich nicht ins Dock legen.
- **Löschen** wie am Mac: ein Symbol gut eine halbe Sekunde gedrückt halten (oder die Wahltaste ⌥ halten), dann
  wackeln die Symbole und jedes Programm, das weg darf, hat oben links ein **×**. Klick aufs × fragt wie am Mac
  „„Spotify“ löschen?“ (Löschen / Abbrechen), das Symbol zeigt einen Fortschrittsring und verschwindet dann, die
  anderen rücken nach. Klick auf ein Symbol, daneben oder esc beendet das Wackeln. Dasselbe geht per Rechtsklick
  („Löschen …“) und indem man ein Programm aus dem Obstkorb ins Dock auf den **Papierkorb** zieht. Eigene Daten
  bleiben immer erhalten. Mit „Bewegung reduzieren“ wackelt nichts, das × steht still da.
- **Was gelöscht wird** (`boskoop-programm-entfernen`, Modul `programme_entfernen.py`): Flatpak (systemweit oder fürs
  eigene Konto, nicht mehr gebrauchte Laufzeiten gleich mit), AppImage aus `~/Programme` (kommt in den Papierkorb,
  lässt sich zurücklegen), was der Pflücker oder das Installierfenster installiert hat, Debian-Pakete (über
  `boskoop-programm-entfernen-helfer` mit Polkit `at.macfixer.boskoop-programm-entfernen`, also boskoops
  Passwortfenster) und eigene Einträge wie Web-Apps (kommen in den Papierkorb).
- **Geschützt** (kein ×, im Rechtsklick ausgegraut mit Begründung): was Linux Mint oder boskoop braucht. Ein Paket ist
  geschützt, wenn beim Löschen ein Grundpaket mit wegfiele (`mint-meta-*`, `boskoop`, Xfce, Dock, Terminal,
  Aktualisierungen, Timeshift …) oder ein Paket mit Essential/Priorität required/important; dazu Systemwerkzeuge aus
  der Erstinstallation (Kategorie System/Einstellungen), der Standard-Browser und Einträge ohne bekannte Herkunft.
  Der Helfer prüft als root noch einmal mit `apt-get -s` und löscht sonst nichts. Ergebnis zwischengespeichert in
  `~/.cache/boskoop/programme-entfernen.json`, bis sich an den Paketen etwas ändert.
  Ein Paket ganz ohne Priorität (bei fremden `.deb`-Dateien üblich) ist deshalb nicht geschützt.
- **Schließen** wie am Mac: Klick ins Leere, esc, ein Programm starten, ⌘Tab oder nochmal das Dock-Symbol.
  In der ersten halben Sekunde nach dem Öffnen nicht: ein Doppelklick aufs Dock-Symbol ließ ihn sonst gleich wieder
  zugehen (der zweite Klick landete im Leeren).
- **Bewegung:** geht in 240 ms weich auf (Symbole kommen leicht vergrößert herein) und in 170 ms zu. Mit
  „Bewegung reduzieren“ (Bedienungshilfen) gibt es gar keine Animation.
- **Schnell:** ab dem Anmelden steht er im Hintergrund bereit (Autostart `boskoop-obstkorb --dienst`, rund 60 MB, auf
  Macs ab 1,5 GB; ab 3 GB läuft er mit `systemd-run --user --scope -p MemorySwapMax=0`, damit er nicht ausgelagert wird) und geht sofort auf. Beim Auf- und Zugehen wird die Seite als ein fertiges Bild vergrößert und
  eingeblendet, nicht jedes Symbol einzeln.
- **Wartet nie:** fertig gerechnete Symbole, das verschwommene Schreibtischbild und die Suchwörter liegen in
  `~/.cache/boskoop/obstkorb/` (ein SVG-Symbol zu rechnen kostet auf alten Macs bis zu 50 ms, es von dort zu lesen fast
  nichts). Fehlt noch ein Symbol, steht ein zarter Platzhalter da und das Symbol blendet in 150 ms ein, sobald es fertig
  ist. Ob das Schreibtischbild noch dasselbe ist, wird nebenher nachgesehen; ein neues wird in einem eigenen Faden
  gerechnet.
- **Flüssig blättern:** Symbole und Namen stehen immer auf ganzen Bildpunkten (an krummen Stellen müsste cairo jedes
  Bild umrechnen, rund fünfmal langsamer), und beim Blättern wird nur der Symbolbereich neu gemalt.
- **Taste F4 öffnet und schließt:** Solange eine Kurzbefehl-Taste gedrückt ist, nimmt sie dem Fenster den Fokus weg.
  Der Obstkorb geht nur zu, wenn wirklich ein anderes Fenster vorne ist (`_NET_ACTIVE_WINDOW`), sonst machte ihn der
  Befehl der Taste gleich wieder auf. Eine gehaltene Taste zählt als ein Druck. Die Lupe macht es genauso.

Abschalten für ein Konto: `touch ~/.config/boskoop/obstkorb-nicht-bereithalten` (dann startet er bei jedem Öffnen neu,
knapp eine Sekunde). Das alte Xfce-Fenster statt des Obstkorbs: `touch ~/.config/boskoop/obstkorb-klassisch`.
Alt+F3 öffnet weiterhin das Xfce-Fenster, Alt+F2 den Befehl-ausführen-Dialog.

Test ohne Bildschirmwerkzeug: `boskoop-obstkorb-fenster --bild /tmp/obstkorb.png [--seite 1] [--suche text] [--ordner] [--wackeln] [--frage Name] [--ansicht kategorien] [--groesse klein] [--tafel]`
(mit `BOSKOOP_OBSTKORB_BILD=bild.jpg` ein anderes Schreibtischbild).

| Datei | wohin |
|---|---|
| `boskoop-obstkorb` | `/usr/local/bin/boskoop-obstkorb-fenster` (Python, GTK 3, cairo) |
| `obstkorb_ansicht.py` | `/usr/share/boskoop/lib/` (Kategorien, Datum, Nutzung; prüfen: `pruefen-ansicht.py`) |
| `boskoop-obstkorb.sh` | `/usr/local/bin/boskoop-obstkorb` (zeigen per Signal, sonst starten, sonst Xfce-Fenster) |
| `boskoop-programm-entfernen` | `/usr/local/bin/` (Rückfrage-Fenster, `--pruefen`, `--entfernen`, `--test`) |
| `programme_entfernen.py` | `/usr/share/boskoop/lib/` (Herkunft, Schutz, Löschen) |
| `boskoop-programm-entfernen-helfer` | `/usr/local/sbin/` (root, nur `apt-get remove` nach eigener Prüfung) |
| `at.macfixer.boskoop-programm-entfernen.policy` | `/usr/share/polkit-1/actions/` |
