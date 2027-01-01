# Ordner im Dock als Stapel (wie am Mac)

Ordner, die man ins Dock zieht, verhalten sich wie Stapel am Mac:

- **Klick** zeigt den Inhalt als **Fächer** (bis 12 Objekte, mit „Im Finder öffnen“ oben),
  als **Raster** (Feld mit Pfeil zum Dock, Unterordner öffnen sich darin, „‹ Zurück“) oder als **Liste**
  (Menü, Unterordner als Untermenüs). Klick auf ein Objekt öffnet es, Objekte lassen sich herausziehen.
- **Rechtsklick**: *Sortieren nach* (Name, Hinzugefügt am, Änderungsdatum, Erstellungsdatum, Art),
  *Anzeigen als* (Ordner, Stapel), *Inhalt anzeigen als* (Automatisch, Fächer, Raster, Liste),
  *Im Dock behalten*, *„Ordner“ öffnen*.
- Als **Stapel** zeigt das Dock-Symbol die obersten Objekte leicht verdreht übereinander, als **Ordner** das Ordnersymbol.
- Dateien auf den Stapel ziehen legt sie in den Ordner.
- Downloads ist wie am Mac nach „Hinzugefügt am“ sortiert, alles andere nach Name.
  Linux merkt sich kein Hinzufüge-Datum; genommen wird die Zeit der letzten Statusänderung (setzt sich beim Hineinlegen).

Einstellungen je Ordner: `~/.config/boskoop/stapel.ini`. Keine Apple-Grafiken: Symbole kommen aus dem Symbol-Thema,
gezeichnet wird alles selbst. Läuft im Dock selbst mit, kein eigenes Programm (kein zusätzlicher Speicher).

Technik: `stapel.patch` ändert Plank (`lib/Items/FileDockItem.vala`, zwei Zeilen in `HideManager.vala` und
`DockWindow.vala`). `deb-bauen.sh` baut Plank aus der geprüften Ubuntu-Quelle mit dem Patch (Version `+stapel10`; `zoom-fluessig.patch` macht die Vergrößerung flüssig, siehe unten).
Das ISO baut es mit (`iso/iso-bauen.sh`), die boskoop-Wache baut es nach Plank-Updates neu (`plank=an` in
`/etc/boskoop/wache.conf`). Deutsche Texte: `programme/papierkorb/plank-deutsch.py`.

Vorhandene Systeme: `sudo sh einrichten.sh` (baut, richtet Wache, Texte und Papierkorb ein). Rückgängig: `sudo sh zurueck.sh`.

---

**Stacks in the dock (EN):** folders in the dock work like macOS stacks: click shows fan, grid or list,
right-click offers Sort by, Display as (Folder/Stack), View content as (Automatic/Fan/Grid/List). Implemented as a
small patch to Plank, built from the verified Ubuntu source and rebuilt by boskoop-Wache after updates.
`sudo sh einrichten.sh` installs it on an existing system.

Flüssige Vergrößerung (`zoom-fluessig.patch`): Plank zeichnet beim Vergrößern jedes Symbol in jeder Zwischengröße neu aus dem Symbolthema, das ruckelt auf alten Macs. Mit dem Patch wird jedes Symbol nur einmal in der größten Zoomstufe gezeichnet und für die Zwischengrößen skaliert, wie am Mac.

Minimierte Fenster (`minimiert.patch`): Wie am Mac bekommt jedes minimierte Fenster ein eigenes Symbol rechts im Dock, mit einem Bild des Fensters und dem Programmsymbol in der Ecke. Ein Klick holt es zurück, Rechtsklick bietet Öffnen und Schließen. Das Bild speichert der boskoop-Fenstermanager (`programme/fenster-genie`) beim Minimieren in `$XDG_RUNTIME_DIR/boskoop-mini/`. Das Dock schreibt die Plätze in die Fenster-Eigenschaften `_BOSKOOP_DOCK_PLATZ` und `_BOSKOOP_DOCK_ENDE`, damit der Genie-Effekt genau dorthin läuft. Seit `genie-exakt.patch` meldet es sie bei jedem gezeichneten Bild (mit Vergrößerung, nachrückenden Nachbarn und Ausblenden), dazu eine Kennung des Symbols, damit der Fenstermanager einen neuen Platz von einem alten unterscheidet. Solange das Fenster fliegt, ist im Dock nur die Lücke; das Symbol erscheint, wenn das Fenster genau dort angekommen ist. Die Zeiten dafür (`GENIE_ANKUNFT` hier, `GENIE_MS` und `GENIE_HALTEN_MS` in `fenster-genie/genie-exakt.patch`) gehören zusammen. Mit gedrückter ⇧ (Zeitlupe, `zeitlupe.patch`) hinterlässt xfwm4 am Fenster `_BOSKOOP_ZEITLUPE` (Faktor), und das Dock zeigt das Fensterbild entsprechend später.

Ordnung wie am Mac (`mac-ordnung.patch`): Der Finder steht immer ganz links, der Papierkorb immer ganz rechts (eigener Platz hinter den minimierten Fenstern). Beide lassen sich weder verschieben noch aus dem Dock ziehen, und „Im Dock behalten“ fehlt beim Finder.

Trennstrich wie am Mac (`ordnung-strich.patch`): Links stehen die Programme (auch geöffnete, die nicht im Dock behalten werden), dann kommt ein dünner Strich, rechts davon die Ordner, Dateien, minimierten Fenster und der Papierkorb. Neu angeheftete Programme landen immer links vom Strich, Ordner immer rechts davon, auch wenn sie beim Ziehen woanders abgelegt werden. Ein Programm lässt sich nicht zwischen die Ordner ziehen und umgekehrt. Einstellbar in Systemeinstellungen > Dock (sofort wirksam): `~/.config/boskoop/dock-frei` hebt die feste Ordnung auf, `~/.config/boskoop/dock-ohne-strich` blendet den Strich aus.

Lange drücken wie am Mac (`lange-druecken.patch`): Wer die Maustaste auf einem Dock-Symbol gut eine halbe Sekunde gedrückt hält, bekommt dessen Kontextmenü, ohne Rechtsklick. Am Papierkorb steht dort gleich „Papierkorb entleeren“. Lässt man neben dem Menü los, bleibt es offen; zieht man mit gedrückter Taste auf einen Eintrag und lässt dort los, wird er gewählt. Plank hatte schon einen Zeitgeber für langes Drücken, der den Klick aber nur verschluckt hat.

Programm in den Papierkorb (`programm-loeschen.patch`): Wird ein Programm (ein Eintrag aus einem
`…/applications/`-Ordner, z. B. aus dem Obstkorb gezogen) auf den Papierkorb gelegt, löscht das Dock wie am Mac das
Programm: `boskoop-programm-entfernen` fragt erst („„Spotify“ löschen?“), ist der Obstkorb offen, fragt er dort.
Vorher warf Plank nur die Verknüpfung weg (oder gar nichts, wenn sie dem System gehört). Andere `.desktop`-Dateien, etwa
Starter auf dem Schreibtisch, kommen weiter einfach in den Papierkorb.

## Absturzschutz

- `log-sicher.patch`: Plank schickte jede Meldung durch einen regulären Ausdruck. Eine lange oder
  kaputt kodierte Meldung beim ersten Einlesen der Programmliste ließ pcre2 abstürzen
  (gesehen beim ersten Anmelden im Live-System von 22.3.2). Jetzt nur noch kurze, gültige Meldungen.
- `boskoop-dock` (nach `/usr/local/bin`): startet Plank und nach einem Absturz neu, höchstens
  5 Mal in 2 Minuten. Der Autostart des ISOs nutzt ihn; `pkill plank` beendet beides.
- `boskoop-dock-folgt` (C, Autostart): wie am Mac mit mehreren Bildschirmen gibt es ein Dock, und es kommt
  zu dir. Zeiger unten an den Rand eines anderen Bildschirms schieben (0,25 s), dann wandert es dorthin.
  Das geht auch, wenn darunter ein weiterer Bildschirm liegt (siehe Bremse). Abgesteckt: Dock sofort am Hauptbildschirm.
  Ändert nur Planks Einstellung `monitor` (leer = Hauptbildschirm). Nicht beim Ziehen eines Fensters; beim Ziehen
  von Dateien und Ordnern schon (dann kann man auch auf dem oberen Bildschirm etwas ins Dock ziehen).
  Aus: `~/.config/boskoop/dock-folgt-aus` anlegen. Plank kann nicht gleiten, das Dock springt.
  Bremse: liegt unter einem Bildschirm noch einer, hält eine unsichtbare Kante (XFixes-Barriere) den Zeiger am
  unteren Rand fest, aber nur, wenn man dort wirklich anhalten will: wer zügig durchfährt (ab 0,8 px/ms) oder in den
  letzten 1,5 s von unten kam, spürt nichts; wer langsam ankommt, bleibt stehen (und holt so das Dock), 100 px
  weiterschieben lässt durch. Wird ein Fenster gezogen, bremst sie nicht (es soll nach unten wandern),
  beim Ziehen von Dateien hält sie fester (in 0,7 s 220 px am Dock, 400 px ohne Dock). Unterschied: wer Dateien zieht, übernimmt die X-Ablage `XdndSelection`.
  Abstecken: Xfce lässt einen abgesteckten Ausgang manchmal eingeschaltet (Geister-Bildschirm, mit Skalierung
  1,5 wurde der X-Bildschirm 4320x4030 groß). 1,5 s nach jedem Umstecken schaltet der Helfer solche Ausgänge ab.
  Danach ruft er `boskoop-bildschirme stand` auf (`../bildschirme`): Anordnung, Menüleisten und Deckel wie am Mac.
- `zeiger-folgen.patch`: Beim Verschieben eines Fensters (Zeiger mit vier Pfeilen) hält der Fenstermanager die Maus fest,
  das Dock bekommt keine Bewegungen. Es kam zwar hoch, blieb aber an einer Stelle vergrößert. Jetzt sieht es nach, wo der
  Zeiger ist, solange er über dem Dock steht (ruht er, nur etwa 3-mal pro Sekunde), und Lupe und Name folgen ihm.
- `faecher-mit.patch`: Solange ein Stapel als Fächer oder Raster offen ist, zeigt sein Dock-Symbol wie am Mac einen Pfeil
  nach unten (Klick schließt). Fächer und Raster bleiben über dem Symbol, auch wenn die Lupe es verschiebt. Der offene
  Stapel hält die Maus fest und bekommt deshalb auch die Bewegungen über dem Dock; er reicht sie weiter, damit die Lupe
  flüssig läuft, und rechnet Klicks immer in seine eigenen Koordinaten um.
- `gerade-hoch.patch`: Das ausgeblendete Dock kommt gerade hoch, die Lupe beginnt erst, wenn es oben ist. Vorher schob
  sie die Symbole schon beim Hochfahren zur Seite, das Dock schien schräg hereinzurutschen.
- `bildschirme.patch`: rückt ein Bildschirm nur an eine andere Stelle, geht das Dock mit. Vorher blieb es mit
  gleicher Größe an der alten Stelle stehen, mitten im Bild oder halb außerhalb.

## Hüpfen, bis das Programm da ist (`startet.patch`)

Wie am Mac hüpft das Symbol nach dem Klick weiter, bis das Programm sein erstes Fenster zeigt (höchstens 20 s).
Kommt das Fenster, springt der laufende Hüpfer noch zu Ende, damit nichts abrupt stehen bleibt. Mit
„Bewegung reduzieren“ (Bedienungshilfen, `gtk-enable-animations` aus) hüpft nichts mehr, auch nicht bei
Meldungen. Das Symbol ist dann ruhig abgedunkelt, bis das Fenster da ist: sichtbar, ohne Bewegung und ohne
Blinken. In diesem Modus wird auch nicht ständig neu gezeichnet. Gemessen mit Brave am MacBook Pro 2013: das Fenster
kommt nach 5,5 s, das Hüpfen endet 0,8 s später.

## Ordner und Dateien ins Dock ziehen (`ablegen.patch`)

Wie am Mac: zieht man Ordner oder Dateien rechts vom Strich übers Dock, geht zwischen den Ordnern eine Lücke auf,
auch zwischen dem letzten Ordner und dem Papierkorb (vorher ging das nicht: der Papierkorb steht in einer eigenen
Gruppe, die nichts annimmt). Dort landet der neue Stapel. Liegt der Zeiger mitten auf einem Symbol, das die Dateien
nimmt (Stapel, Papierkorb, Programm), kommen sie dorthin, mit Hinweis („Loslassen, um es in „Downloads“
abzulegen“, vorher ein leeres Feld); die Lücke bleibt dabei stehen, damit nichts unter dem Zeiger wegspringt. Am
Rand eines Symbols geht die Lücke auf. Links vom Strich (Programme) gibt es keine Lücke für Ordner, wie am Mac.
Der Papierkorb sagt beim Darüberziehen gleich „„Schreibtisch“ kann nicht gelöscht werden“ (statt „Loslassen, um es
im Dock abzulegen“), Loslassen tut dann nichts. Bei „Bewegung reduzieren“ springt die Lücke ohne Gleiten.

## Lücke beim Hineinziehen (`luecke.patch`)

Zieht man ein Programm ins Dock (aus dem Obstkorb, der Spürnase oder einem anderen Programm), gehen wie am Mac die
beiden Symbole links und rechts vom Zeiger auseinander und machen genau einem Symbol Platz. Die Lücke wandert weich
mit dem Zeiger (rund 0,2 s), die Symbole dazwischen gleiten hinüber, und das Programm landet genau dort, ohne
Herunterfallen. Ohne Hinweisschild „Zum Dock hinzufügen“. Bei „Bewegung reduzieren“ springt die Lücke. Dateien und
Ordner, die auf ein Symbol gezogen werden (z. B. in den Papierkorb), verhalten sich wie bisher.

## Punkt unter laufenden Programmen (`punkt.patch`)

Plank zeigte laufende Programme mit einem weichen Leuchten in der Farbe des Symbols, halb unter dem Dockrand
abgeschnitten. Auf dunklem Dock und bei dunklen Symbolen war es kaum zu sehen. Jetzt gibt es wie am Mac einen
festen runden Punkt mittig im Abstand unter dem Symbol: hell auf dunklem (oder durchsichtigem) Dock, dunkel auf
hellem, mit einem dünnen Rand im Gegenton, damit er über jedem Hintergrundbild sichtbar bleibt. Ein Punkt pro
Programm, egal wie viele Fenster. Programme, die Aufmerksamkeit wollen, bekommen einen orangen Punkt. Der Schalter
„Anzeige für geöffnete Programme einblenden“ in den Systemeinstellungen gilt weiter.

## Nur geschlossene Fenster (`nur-zu.patch`)

Schließt der rote Knopf nur das Fenster und das Programm läuft weiter (Fenstermanager, `fenster-genie/nur-zu.patch`),
markiert der Fenstermanager das Fenster mit `_BOSKOOP_NUR_ZU`. Solche Fenster bekommen kein Minimiert-Symbol rechts
im Dock. Ein Klick auf das Programmsymbol holt das Fenster zurück (Plank stellt minimierte Fenster eines Programms
wieder her).

## Papierkorb rückgängig machen (`papierkorb-rueckgaengig.patch`)

Was auf den Papierkorb im Dock gezogen wird, legt die Spürnase hinein (`org.xfce.Trash.MoveToTrash`), alles in einem
Schritt. Damit steht es in ihrem Verlauf, und **Bearbeiten › Rückgängig** (⌘Z) holt es zurück wie am Mac, in jedem
Spürnase-Fenster und am Schreibtisch. Vorher räumte das Dock die Dateien selbst weg, davon wusste die Spürnase nichts.
Antwortet sie nicht, macht es weiterhin das Dock selbst. Dazu gehören `../thunar-blass/rueckgaengig.patch` und
`../schreibtisch-klick/rueckgaengig.patch`.
