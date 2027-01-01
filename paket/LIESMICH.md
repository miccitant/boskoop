# boskoop-Paketquelle

boskoops eigene Programme (Apfelmenü, Systemeinstellungen, Willkommenstour, Spotlight, Mission Control,
Kontrollzentrum, Leise/Power, Akku-Limit, Hintergrundbilder, Pixel-Symbole, boskoop-Wache …) sind ein
Debian-Paket namens **boskoop**. Es liegt in einer eigenen, signierten Paketquelle auf GitHub Pages:

    https://miccitant.github.io/boskoop/

So kommen Verbesserungen an boskoop über die **Softwareaktualisierung** von Linux Mint, wie jedes andere Update.
Neu installieren muss niemand.

## Für Nutzer

- **boskoop 22.3.3 und neuer:** Paket und Paketquelle sind schon eingebaut. Nichts zu tun.
- **boskoop 22.3, 22.3.1, 22.3.2:** einmal im Terminal (schwarzes Symbol im Dock):

  ```
  curl -fsSL https://miccitant.github.io/boskoop/einrichten.sh | sudo sh
  ```

  Das trägt Schlüssel und Paketquelle ein und installiert das Paket. Es ersetzt boskoops Programme durch die
  neueste Fassung (gleiche Orte wie bisher, z. B. `/usr/local/bin/willkommen`). Einstellungen in den
  Benutzerkonten bleiben, wie sie sind.

## Was im Paket ist und was nicht

| im Paket (wird mit jedem Update erneuert) | nicht im Paket |
|---|---|
| Programme in `/usr/local/bin`, `/usr/local/sbin`, `/usr/share/boskoop` | Einstellungen in den Benutzerkonten (`~/.config` …) |
| boskoops Dienste, Autostarts, Regeln in `/etc` (ohne Rückfrage, keine conffiles) | `/etc/skel` (Vorlage für neue Konten, kommt mit dem ISO) |
| Symbole, Hintergrundbilder, Startbild, Übersetzungen, GTK-Modul Mac-Kürzel | WhiteSur-Theme, Toshy, Programme aus Mint/Ubuntu/PPAs |
| Bauskripte und Patches der boskoop-Wache | Dateien anderer Pakete (`/etc/default/zramswap`, `/etc/mbpfan.conf`, Firefox-Regel) |

- `paket/inhalt.sh` ist die **einzige Liste**, was ins Paket kommt. Das ISO baut dasselbe Paket
  (`iso/iso-bauen.sh`) und installiert es (`iso/im-chroot.sh`); `iso/bundle-sammeln.sh` sammelt nur noch, was
  allein ins ISO gehört.
- Einstellungen, die man selbst ändern darf (`/etc/leise.conf`, `/etc/boskoop/wache.conf`), liegen als Vorgabe
  in `/usr/share/boskoop/vorgaben`. `paket/postinst` legt fehlende Dateien an und ergänzt neue Schlüssel,
  vorhandene Werte bleiben.
- Angepasste Mint-Pakete (Dock, Fenstermanager, Spürnase, Trackpad-Treiber, Schreibtisch, Obstkorb, Menü) liegen
  fertig gebaut in derselben Quelle und haben Vorrang vor Mint (`/etc/apt/preferences.d/boskoop.pref`). GitHub
  baut sie neu, sobald Mint eine neue Version bringt, und öffnet ein Issue, wenn ein Patch nicht mehr passt.
  Die boskoop-Wache ist nur noch Notfallnetz. Alles dazu: [angepasst/LIESMICH.md](angepasst/LIESMICH.md).
- Neue Datei für alle? In `paket/inhalt.sh` eintragen. Nie eine Datei aufnehmen, die einem anderen Paket gehört:
  dann bricht die Installation ab (der Bau prüft das gegen Ubuntu).

## Versionen

`paket/version` (z. B. `22.3.2`) plus Anzahl der Commits: `22.3.2+57`. Jeder Commit auf `main` ergibt eine höhere
Version, jede neue ISO-Nummer in `paket/version` sowieso. Die Commit-Geschichte von `main` darf deshalb nicht
umgeschrieben werden (sonst sinkt die Zahl und Updates kommen erst wieder, wenn sie höher ist).

## Was ist neu? (paket/neu)

Die Aktualisierungsverwaltung zeigt von einem Paket aus fremder Quelle nur seine Beschreibung: die erste Zeile
in der Liste, den Rest im Reiter „Informationen“ (ein Änderungsprotokoll holt sie nur für Mint, Ubuntu, Debian
und PPAs). Deshalb baut `paket/neuigkeiten.py` die Beschreibung bei jedem Bau neu: oben, was diese Version
bringt, darunter die Versionen davor.

**Jede Änderung, die Nutzer bemerken, legt eine Datei `paket/neu/<thema>.txt` an:**

```
de: Freundlichere Passwortabfrage: ein klarer Satz statt Fachbegriffen
en: Friendlier password prompt: one clear sentence instead of jargon
```

- kurz und bündig: ein Satz je Zeile, **höchstens 80 Zeichen** (besser um 60), ohne Punkt am Ende, was man
  davon hat, nicht wie es gebaut ist. `python3 paket/neuigkeiten.py --pruefen` meldet zu lange Einträge und
  läuft bei jedem Pull Request (`.github/workflows/neuigkeiten.yml`)
- mehrere Paare je Datei sind erlaubt
- die Zeile in der Liste der Aktualisierungsverwaltung ist immer dieselbe kurze („Neues für deinen Mac · zum
  Lesen anklicken“), weil ein langer Text dort rechts abgeschnitten wird; die Punkte stehen im Reiter darunter
- eine Datei je Änderung, damit sich gleichzeitige PRs nicht in die Quere kommen; die Versionsnummer findet
  das Skript selbst (der Commit, mit dem die Datei auf `main` kam)
- ohne Datei erscheint die Betreffzeile des Commits
- deutsche Systeme sehen `de:`, alle anderen `en:` (Felder `Description-de` und `Description-en` im Paket)

Ansehen, was die Aktualisierungsverwaltung zeigen wird: `python3 paket/neuigkeiten.py --text 22.3.2+80 [en]`

## Wie die Quelle entsteht

`.github/workflows/paketquelle.yml` läuft bei jedem Push auf `main` (und alle 6 Stunden für neue Mint-Versionen
der angepassten Pakete):

0. `paket/angepasst/bauen.sh` baut die angepassten Mint-Pakete in einem Mint-22.3-Container (siehe
   [angepasst/LIESMICH.md](angepasst/LIESMICH.md)).
1. `paket/deb-bauen.sh` baut `boskoop_<version>_amd64.deb` auf Ubuntu 24.04 (Grundlage von Mint 22.3).
2. `paket/quelle-bauen.sh` baut daraus die Paketquelle (`apt/dists/boskoop`, `apt/dists/boskoop-vorab`,
   `apt/pool/main`, Auswahl durch `paket/freigabe.py`, siehe unten) und signiert
   sie mit dem Schlüssel aus dem GitHub-Geheimnis `BOSKOOP_SIGNIERSCHLUESSEL`. Das geschieht nur von `main`
   aus, im Job `bauen` mit der Umgebung `paketquelle`.
3. GitHub Pages veröffentlicht sie samt `einrichten.sh`, Schlüssel und Startseite.

Fehlt das Geheimnis, wird nur das Paket gebaut (als Download am Workflow-Lauf), nichts veröffentlicht.

Selbst bauen und testen:

```
sh paket/deb-bauen.sh /tmp/aus
sudo apt install /tmp/aus/boskoop_*.deb
```

## Vorab-Kanal (erst testen, dann an alle)

Jedes Update geht zuerst nur in die Suite `boskoop-vorab` und erst nach ein paar Tagen von selbst in `boskoop`
(alle). Das gilt für alles in der Quelle: das Paket boskoop, die angepassten Mint-Pakete und `paket/fremd`.

- **Wer bekommt Vorab-Updates?** Macs mit `/etc/apt/sources.list.d/boskoop-vorab.list` (Suite `boskoop-vorab`
  neben der normalen `boskoop.list`). Ein- und ausschalten ohne Terminal: Systemeinstellungen › Allgemein ›
  Softwareupdate › „Vorab-Updates“ (Helfer `boskoop-aktualisieren vorab an|aus|status`). Gleicher Ursprung
  `boskoop`, also gilt auch der Vorrang 990. Ausschalten stuft nichts zurück; die normalen Updates holen auf.
- **Regeln:** [`freigabe`](freigabe), per Pull Request ändern: `tage 3`, `anhalten boskoop [ab-Version]`,
  `anhalten alles`, `auslassen boskoop 22.3.5+454` (nur diese Fassung nie an alle), `sofort boskoop` (die neueste Fassung gleich an alle, einmal; am besten im selben PR wie die
  Korrektur), `sofort boskoop 22.3.4+395`.
- **Wie es läuft:** `paket/freigabe.py` liest bei jedem Bau die veröffentlichte Quelle (geprüft wie apt:
  InRelease → Packages → Prüfsumme je Datei), merkt sich in `apt/freigabe.json`, seit wann jede Fassung im
  Vorab-Kanal ist, und behält je Paket die erste Fassung jedes Tages (so bleibt der Pool klein: das boskoop-Paket
  hat rund 20 MB). An alle geht die neueste behaltene Fassung, die alt genug ist. Der zeitgesteuerte Lauf
  (alle 6 Stunden) veröffentlicht, sobald etwas fällig ist (`freigabe.py faellig`). Signiert wird wie immer nur
  im Job `bauen` auf `main` mit der Umgebung `paketquelle`.
- **Was gerade wartet:** https://miccitant.github.io/boskoop/apt/freigabe.txt (auch in der Zusammenfassung jedes
  Laufs) oder `python3 paket/freigabe.py zeigen`.
- **Probelauf ohne Netz:** `python3 paket/pruefen-freigabe.py` (eigene Quelle in einem Ordner, Wegwerfschlüssel,
  vorgestellte Uhr).
- Fehlt die veröffentlichte Suite `boskoop` oder ist eine Unterschrift falsch, bricht der Bau ab und
  veröffentlicht nichts (lieber kein Update als eine leere oder fremde Quelle).

## Signierschlüssel

- Öffentlicher Teil: `paket/boskoop-archiv.gpg` (Fingerabdruck `32B4 3EAF 5B5F ECE4 1757 3B4F 4583 D920 DEFC 4B26`),
  im System unter `/usr/share/keyrings/boskoop-archiv.gpg`.
- Privater Teil: nur im GitHub-Geheimnis `BOSKOOP_SIGNIERSCHLUESSEL` und als Sicherung beim Projektbetreuer.
  **Nie ins Repo.** Das Geheimnis gehört in die Umgebung `paketquelle` (Settings › Environments), nicht zu den
  Geheimnissen des ganzen Repos: Die Umgebung lässt nur den Zweig `main` zu, ein Workflow auf einem anderen
  Zweig kommt dann nicht an den Schlüssel. Zusammen mit der Regel, dass nach `main` nur über einen Pull
  Request geschrieben wird (Settings › Rules), signiert der Paketbau nur, was durch einen PR gegangen ist.
- Neuer Schlüssel (falls der alte verloren geht): neuen öffentlichen Schlüssel nach `paket/boskoop-archiv.gpg`,
  mit dem **alten** noch ein Update ausliefern, dann das Geheimnis tauschen. Ohne den alten Schlüssel müssen
  alle einmal `einrichten.sh` neu ausführen.
