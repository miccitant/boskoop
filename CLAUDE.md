# boskoop – Hinweise für Claude

## Was das ist
Ein angepasstes **Linux Mint 22.3 Xfce** für alte Intel-MacBooks (2009–2015), das sich wie ein Mac anfühlt.
Das Repo baut das ISO und enthält die eigenen Programme. Sprache überall Deutsch (auch Code-Bezeichner, Kommentare, UI).
Lizenz GPL-3; Fremdsoftware in `THIRD-PARTY.md`.

## Aufbau
- `iso/` – ISO-Bau: `iso-bauen.sh` (Hauptskript, root) → ruft `bundle-sammeln.sh` (als Benutzer) und im chroot `im-chroot.sh`
  (Pakete, PPAs, Flatpaks, DKMS, Dienste). `erster-start.sh` wird zu `/usr/local/bin/mac-erster-start` (erste Anmeldung).
- `programme/` – eigene Programme, Ziel im ISO steht jeweils in `iso/bundle-sammeln.sh` (`put …`):
  - `akku-limit/` – `smc-akku.c` (direkte SMC-Port-I/O, BCLM/BFCL), `akku-limit-apply` (root, via pkexec/Dienst), GTK-GUI
  - `daten-uebernehmen/` – Umzugsassistent (Python/GTK3, ~2000 Zeilen). GUI startet sich selbst als `--helfer`:
    für Mac-Laufwerke per `pkexec` als root (liest), für Ordner als Benutzer. JSON-Zeilen über stdin/stdout.
  - `willkommen/` – Willkommenstour + Mac-Extras (Python/GTK3, enthält lange eingebettete SVG/CSS-Zeilen → mit offset/limit lesen)
  - `mac-tastatur/` (systemd vor dem Login), `mac-skalierung/` (Autostart bei jeder Anmeldung)
- `config/root/` – Systemdateien; nur die in `bundle-sammeln.sh` per `put` genannten gehen ins ISO.
- `config/skel/` – **nur Momentaufnahme** zum Nachlesen. Das ISO-Skel kommt beim Bau aus dem Referenz-Konto (`$HOME` bzw. `QUELLE=`).
- `extras/` – einzeln nutzbare Skripte (globales Menü, Spiele-Tuning, ASCII-Logo); nicht Teil des ISOs außer `ascii/`.
- `docs/ANLEITUNG.md` – Anleitung für Anwender.

## Bauen / testen / veröffentlichen
- Bauen nur auf **Linux Mint 22.3 Xfce** mit fertig eingerichtetem Referenz-Konto (Toshy, WhiteSur):
  `mkdir build && cp linuxmint-22.3-xfce-64bit.iso build/ && sudo sh iso/iso-bauen.sh` (45–90 min, Internet).
  Ergebnis `build/boskoop-22.3.iso` + `.sha256`, Protokoll `build/bau-protokoll.txt` (`HINWEIS:`-Zeilen beachten).
  **Auf Michaels Macs (macOS) nicht baubar und nicht ausführbar** – dort nur lesen/bearbeiten.
- Keine automatischen Tests. Manuelle Prüfwege:
  - `daten-uebernehmen --test QUELLE --ziel ZIEL` (ohne Fenster, als Benutzer)
  - `daten-uebernehmen --bilder DIR`, `willkommen --bilder DIR` (Bildschirmfotos aller Seiten)
  - `sudo smc-akku info`
- Veröffentlichung: ISO unter GitHub-Releases bzw. macfixer.org mit SHA-256.

## Konventionen
- Shell: POSIX `#!/bin/sh` (dash), `set -e` in Bau-Skripten; Kommentare/Meldungen ohne Umlaute (ae/oe/ue).
- Python: nur Standardbibliothek + PyGObject (GTK 3); Aufruf mit `python3 -I`.
- Root-Teile laufen über `pkexec` mit eigener polkit-Policy (`at.macfixer.*`, `exec.path` fest auf `/usr/local/bin/...`).
  Root-Code schreibt nur mit `seteuid` als Benutzer und öffnet Mac-Dateien mit `O_NOFOLLOW` – so beibehalten.
- Bau-Hinweise als Zeilen mit `HINWEIS:` ausgeben (werden am Ende gesammelt angezeigt).
- Name immer klein: **boskoop**.

## Stolperfallen
- `bundle-sammeln.sh` patcht Dateien per `sed`: `akku-limit-apply` braucht die Zeile `exit $RC` genau so; der KeePassXC-
  Starter wird über `^Exec=env QT_SCALE_FACTOR=…` umgebogen. Die Kontrollausgaben („soll 1“) danach prüfen.
- Pfade des Referenz-Kontos werden zu `@@HOME@@`; `mac-erster-start` ersetzt sie beim ersten Anmelden.
- Die Version `22.3` steht hart in `iso-bauen.sh` (Dateiname, `sed`-Muster fürs Startmenü) und in den Docs.
- `akku-limit.service` bekommt erst im ISO-Bau `ConditionPathExists=/sys/devices/platform/applesmc.768`.
- Panel-Plugin-ID 15 ist fürs globale Menü reserviert (`extras/globales-menue`).
- Skripte, die als root in fremde Home-Ordner schreiben (`extras/…/--konto`, `tuning.sh`), sind anfällig für Symlinks –
  siehe `DURCHSICHT-2026-12.md`.
