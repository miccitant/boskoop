# Softwareupdate mit einem Klick

Wie am Mac: **Apfelmenü > Softwareupdate** (oder Systemeinstellungen > Allgemein > Softwareupdate) sucht von
selbst nach Updates, zeigt in Worten, was kommt (Neues von boskoop, Systemupdates, Programme aus Flathub,
Firmware), und **Jetzt aktualisieren** installiert alles in einem Rutsch, mit Fortschrittsbalken. Administratoren
brauchen dafür in ihrer eigenen Sitzung kein Passwort. Ist ein Neustart nötig, zeigt die Seite „Jetzt neu starten“
(bei Updates der Oberfläche reicht „Abmelden“).

Teile:

- `boskoop-aktualisieren` (`/usr/local/sbin`, per pkexec): `suchen` (apt auffrischen, Updates nach Quellpaket wie
  in Mints Aktualisierungsverwaltung, Neues von boskoop aus der Paketbeschreibung (nur Versionen neuer als die installierte), Flatpak, Firmware über fwupd)
  und `installieren` (apt-get mit Fortschritt, eigene Einstellungsdateien bleiben, `flatpak update --system`,
  Firmware außer Startsystem/UEFI). Nimmt **keine Paketnamen** von außen an, nur was ausgelassen werden soll
  (Mints Sperrliste und „ignorieren“ gelten weiter). Läuft unter `systemd-inhibit`: kein Ausschalten, Ruhezustand
  oder Deckel-Schlaf mitten im Update. **Der Mac bleibt dabei bedienbar:** Es läuft in `boskoopupdate.slice`
  (`CPUWeight=10`), und dpkg schreibt nicht jede Datei einzeln fest (`--force-unsafe-io`), sondern einmal nach
  jedem Durchgang, vor dem Einrichten. Vorher stand die SSD eines MacBook Pro 2013 beim Auspacken von boskoop
  100-mal rund 0,6 s still. Geht der Mac mitten im Auspacken aus, kennt dpkg die halb ausgepackten Pakete;
  das nächste Update installiert sie noch einmal ganz. Protokoll: `/var/log/boskoop-softwareupdate.log`.
  `automatisch an|aus` schaltet Mints automatische Updates (einmal am Tag, nur am Strom oder mit vollem Akku).
  `vorab an|aus|status` schaltet die Vorab-Updates (Suite `boskoop-vorab`, siehe `paket/LIESMICH.md`): legt
  `/etc/apt/sources.list.d/boskoop-vorab.list` an oder löscht sie samt geladener Vorab-Paketliste.
- **Sicherung vor dem Update** (`sicherung an|aus|status`, `sichern`): legt mit Timeshift einen Stand an, bevor apt etwas
  installiert. Timeshift selbst sichert nur nach Zeitplan oder beim Start, Mints Aktualisierungsverwaltung gar nicht. An,
  sobald Timeshift eingerichtet ist, sonst per Schalter auf der Seite (dann auf die Systemplatte). Höchstens einmal in
  12 Stunden; boskoop behält die letzten zwei eigenen und löscht nie fremde Stände; bei zu wenig Platz, fehlender
  Backup-Platte oder einem Fehler läuft das Update trotzdem und die Seite sagt es. `sicherung-automatisch.conf` macht
  dasselbe vor Mints automatischen Updates. Prüfen: `pruefen-sicherung.py`.
- `at.macfixer.boskoop-softwareupdate.policy` + `49-boskoop-softwareupdate.rules`: ohne Passwort nur für Mitglieder
  der Gruppe `sudo` in ihrer aktiven, lokalen Sitzung. Alle anderen (z. B. Kinder-Konten) werden nach einem
  Administrator-Passwort gefragt.
- Seite in `programme/systemeinstellungen/boskoop-einstellungen` (`bereich_softwareupdate`, Zustand bleibt beim
  Seitenwechsel erhalten; Flatpaks im eigenen Konto aktualisiert sie selbst).
- `updateverlauf.py` (`/usr/share/boskoop/lib`) + Unterseite **Update-Verlauf** (`bereich_updateverlauf`): was wann
  aktualisiert wurde, je Tag, bei boskoop mit den Neuigkeiten. Schreibt nichts mit, sondern liest `/var/log/dpkg.log*`
  (alle Pakete, auch automatische Updates und Mints Aktualisierungsverwaltung; logrotate hebt 12 Monate auf), die
  Meldungen von Flatpak im Journal und `/usr/share/boskoop/neuigkeiten.json` (beim Paketbau aus `paket/neu`). Mints
  eigener Verlauf (Aktualisierungsverwaltung > Ansicht) ist eine Paketliste und kennt nur Flatpaks, die Mint selbst
  aktualisiert hat. Firmware steht nicht im Verlauf. Prüfen: `pruefen-verlauf.py`.
- `boskoop-softwareupdate`: öffnet die Seite (`--jetzt` installiert gleich). Mit `--melder` (Autostart, nur für
  Administratoren, nicht auf dem Live-Stick) sieht es 15 Minuten nach der Anmeldung und dann alle 6 Stunden nach
  und meldet neue Updates mit „Jetzt aktualisieren“; nach einem Update, das einen Neustart braucht, erinnert es
  einmal daran (auch nach automatischen Updates). Diese Suche läuft mit `--nebenbei`: nur mit Rechenzeit, die sonst
  niemand braucht (auf einem MacBook von 2008 ließ sie sonst ein Video ruckeln).

  Einmal am Tag räumt es am Strom unbenutzte Flatpak-Teile weg und aktualisiert Flatpaks, wenn „Automatisch
  aktualisieren“ an ist (das tat vorher Mints Aktualisierungsverwaltung im Hintergrund).

Mints Aktualisierungsverwaltung bleibt für Fortgeschrittene da („Erweitert …“ auf der Seite, Lupe, Obstkorb), startet
aber nicht mehr mit: Ihr Symbol oben rechts kam bei jedem Update und öffnete das alte Fenster; Mints Einstellung
`hide-systray` blendet es nur aus, wenn alles aktuell ist. Bestehende Konten stellt `99-update-symbol-weg.sh`
(nachruesten) um, neue das ISO. `boskoop-aktualisierungsverwaltung` startet das unveränderte Programm ohne Symbol und
beendet es, sobald das Fenster zu ist und nichts mehr installiert wird.

Prüfbilder ohne echte Updates: `BOSKOOP_SU_PROBE=datei.json boskoop-einstellungen --bild bild.png allgemein/softwareupdate`
(Format wie die letzte Zeile von `boskoop-aktualisieren suchen`, optional `"_zustand": {...}`). Für den Verlauf: `BOSKOOP_SU_VERLAUF=ordner` und Seite
`allgemein/softwareupdate/verlauf` (Ordner mit `dpkg.log`, `flatpak.json`, `quellen.json`, `namen.json`, `neuigkeiten.json`).

English: one-click Software Update like on a Mac (Apple menu > Software Update). Searches by itself, explains what
comes, installs apt + Flatpak + firmware with one button and a progress bar, no password for admins in their own
session (polkit rule), offers restart or log out when needed, optional automatic updates, notifications.
