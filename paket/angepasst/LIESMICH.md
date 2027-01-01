# Angepasste Mint-Pakete aus der boskoop-Paketquelle

boskoop ändert ein paar Programme von Mint/Ubuntu mit eigenen Patches: Dock (Plank), Fenstermanager (xfwm4),
Spürnase (Thunar), Trackpad-Treiber, Schreibtisch (xfdesktop4), Obstkorb (xfce4-appfinder), Tippen am Trackpad (libinput) und das Menü oben.
Diese Pakete kommen **fertig gebaut aus der boskoop-Paketquelle**, genau wie das Paket `boskoop` selbst.

## Das Problem

Bringt Mint ein Update für eines dieser Programme, ersetzt es die boskoop-Fassung. Bisher hat die boskoop-Wache
danach auf jedem Mac die Quelle geholt, die Patches angewendet und neu gebaut. Das hatte vier Schwächen:

1. Zwischen Update und Neubau lief die unveränderte Fassung (kein Genie, keine Stapel …).
2. Passte ein Patch nicht mehr, blieb es dabei, und **niemand hat es gemerkt**.
3. Bauen braucht auf alten Macs viel Zeit, Platz und Bauwerkzeuge.
4. Jeder Mac baute anders (je nach installierten Bibliotheken), getestet war davon nichts.

## Wie andere Distributionen das lösen

| | Wie | Was boskoop davon übernimmt |
|---|---|---|
| **Linux Mint** selbst | Pakete, die Mint ändert (z. B. Thunar `+mint1`), liegen in Mints eigener Quelle mit **Vorrang 700** über Ubuntu (500). Bringt Ubuntu eine neue Version, bleibt Mints Fassung, bis Mint nachgebaut hat. | Genau dieses Muster |
| **Pop!_OS** | Eigene Quelle mit **Vorrang 1001** (`/etc/apt/preferences.d/pop-default-settings`), Pakete baut ihr Build-Server automatisch. | Automatischer Bau; aber 990 statt 1001 (siehe unten) |
| **elementary OS, Ubuntu-PPAs** | Launchpad baut Pakete aus Quelle + Änderungen auf Ubuntus eigener Infrastruktur. | Bau in einer sauberen Umgebung statt auf dem Gerät |
| **openSUSE Build Service** | „Verknüpfte“ Pakete: Patches liegen auf dem Original; ändert sich das Original, baut OBS automatisch neu und meldet, wenn ein Patch nicht mehr passt. | Neu bauen, sobald sich das Original ändert, und Alarm |
| **Debian-Konvention** | Abgeleitete Pakete bekommen eine Endung an die Version (`ubuntu1`, `+mint1`, `+deb12u1`). | Unsere Endung `+stapel25`, `+genie14` …: höher als das Original, niedriger als dessen nächste Version |

## Wie es jetzt läuft

1. **Bau auf GitHub** (`.github/workflows/paketquelle.yml`, Job `angepasst`): für jedes Paket ein eigener Lauf im
   Container `linuxmintd/mint22.3-amd64`, also mit genau den Bibliotheken, die Mint-22.3-Nutzer haben.
   Welche Fassung dieses Abbilds, steht mit Prüfsumme in `paket/angepasst/bild`. Gibt es eine neuere, öffnet
   der Workflow ein Issue (`paket/fremd/neuer.py`); nachgezogen wird per PR, der damit alle Pakete zur Probe baut.
   `paket/angepasst/bauen.sh` fragt apt im Container, welche Version Mint gerade ausliefert, und baut mit
   `programme/<ordner>/deb-bauen.sh` (dieselben Skripte wie ISO und Wache) die boskoop-Fassung
   `<Mint-Version>+<Kennung>`. Ist genau diese schon veröffentlicht, wird sie nur übernommen (gleiche Datei,
   gleiche Prüfsumme).
2. **Bei jedem Push auf `main` und alle 6 Stunden.** Zeitgesteuert wird nur veröffentlicht, wenn Mint/Ubuntu
   eine neue Version gebracht hat und ihre boskoop-Fassung gebaut wurde.
3. **Vorrang 990** (`paket/boskoop.pref` → `/etc/apt/preferences.d/boskoop.pref`, kommt mit dem Paket `boskoop`):
   Pakete aus der boskoop-Quelle schlagen Mint (700) und Ubuntu (500). Bringt Mint eine neue Version, bleibt die
   boskoop-Fassung installiert, bis ihre neue Fassung da ist. **Keine Lücke mehr.**
   Warum 990 und nicht 1001 wie Pop!_OS: ab 1000 stuft apt auch zurück. Mit 990 nie; wer die Mint-Version schon
   hat, bekommt die boskoop-Fassung erst, wenn sie mindestens gleich neu ist.
4. **Alarm** (Job `alarm`, `paket/angepasst/alarm.sh`): passt ein Patch nicht mehr, öffnet der Workflow ein Issue
   mit dem Label `paketbau` und dem Ende des Bauprotokolls (GitHub schickt dazu eine Mail). Die vorige
   boskoop-Fassung bleibt in der Quelle, Nutzer behalten sie und merken nichts. Klappt der Bau wieder, schließt
   sich das Issue von selbst.
5. **Die Wache ist nur noch Notfallnetz**: Fehlt nach einem Update die boskoop-Fassung, holt sie zuerst die
   fertige aus der Paketquelle. Selbst gebaut wird nur, wenn die Quelle nicht erreichbar ist oder noch keine
   passende Fassung hat.
6. **Abschalten** für ein Paket: in `/etc/boskoop/wache.conf` auf `aus` (das machen die `zurueck.sh`-Skripte).
   Die Wache schreibt es dann in `/etc/apt/preferences.d/boskoop-aus.pref` (Vorrang −1 für diese Quelle), sonst
   käme die boskoop-Fassung mit dem nächsten Update zurück.

Die vorige Fassung jedes Pakets bleibt zusätzlich im Pool, damit niemand während eines Wechsels einen 404 bekommt.

## Was man als Entwickler tun muss

- **Patch ändern:** Kennung in `programme/<ordner>/deb-bauen.sh` (`NEU=$V+stapel26`) **und** in
  `programme/updatefest/boskoop-wache` erhöhen (`sh programme/updatefest/pruefen-wache.sh` vergleicht beide, auch im PR). Nach dem Merge baut der Workflow das Paket, Nutzer bekommen es
  mit dem nächsten Update.
- **Neues angepasstes Paket:** eine Zeile `bewachen <schlüssel> "Name" <paket> <kennung> <ordner>/deb-bauen.sh
  <bauwerkzeuge…>` in `boskoop-wache` (und `<schlüssel>=an` in `wache.conf`). Das ist die einzige Liste:
  `paket/angepasst/liste.sh` liest sie, der Workflow baut alles, was dort steht. `deb-bauen.sh` muss
  `ZIELORDNER [VERSION]` verstehen und eine Zeile `NEU=$V+<kennung>` haben.
- **Issue „Paketbau: … passt nicht“:** Patch an die neue Quelle anpassen, Kennung erhöhen, PR. Ist die neue
  Mint-Version eine Sicherheitskorrektur und der Patch nicht schnell zu reparieren: die `bewachen`-Zeile
  vorübergehend auskommentieren. Dann veröffentlicht der Workflow das Paket nicht mehr, und alle bekommen die
  Mint-Fassung (ohne boskoop-Änderung, aber mit der Korrektur).

Selbst testen (braucht Docker):

```
docker run --rm -v "$PWD":/r -v /tmp/aus:/aus "$(grep -v '^#' paket/angepasst/bild)" sh -c \
  'apt-get update -q && apt-get install -y -q curl ca-certificates gpgv && sh /r/paket/angepasst/bauen.sh plank-stapel /aus'
```
