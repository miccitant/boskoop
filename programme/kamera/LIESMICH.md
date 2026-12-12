# boskoop-kamera

Die FaceTime-HD-Kamera der MacBooks von 2013 bis 2017 (Broadcom 1570, PCI `14e4:1570`) hat unter Linux keinen
Treiber im Kernel. `boskoop-kamera` richtet sie ein. Beschreibung für Nutzer: [docs/KAMERA.md](../../docs/KAMERA.md).

- `boskoop-kamera` (sh, `/usr/local/sbin`): `status`, `sudo … einrichten [--alte-firmware]`, `sudo … entfernen`.
  Baut den Treiber mit DKMS (damit auch für jeden künftigen Kernel), holt die Firmware, sperrt den Kernel-Treiber
  `bdc_pci`, lädt den Treiber und prüft mit `ffmpeg`, ob wirklich ein Bild kommt. Kommt keines, versucht es einmal
  die ältere Firmware 1.43.0.
- `boskoop-kamera-fenster` (Python/GTK): Fenster „Kamera einrichten“ (pkexec, Regel
  `at.macfixer.boskoop-kamera.policy`), „Ausprobieren“ zeigt das Bild mit `ffplay`.
- `boskoop-kamera-schlaf` (nach `/usr/lib/systemd/system-sleep/`): ruft vor und nach dem Ruhezustand
  `boskoop-kamera schlaf pre|post`, das den Treiber entlädt und wieder lädt (wie NixOS es für diesen Treiber tut).
- `boskoop-kamera eintrag` (ruft das Paket bei jedem Update auf): legt „Kamera einrichten“ für alle Konten nach
  `/usr/local/share/applications`, wenn der Mac diese Kamera hat, sonst nimmt es den Eintrag weg.
- `boskoop-kamera-hinweis` (+ Autostart): legt nur auf Macs mit dieser Kamera den Menü-Eintrag ins Konto und weist
  einmal darauf hin, solange sie nicht läuft. Auf allen anderen Macs endet es sofort.
- `facetimehd/`: Quelltext des Treibers, Version 0.7.2 von https://github.com/patjak/facetimehd (GPL 2), unverändert
  bis auf `dkms.conf` (Version und Bauzeile, die veraltete Zeile `MODULES_CONF` entfällt).
- `firmware/facetimehd-firmware-install.sh`: unverändert aus https://github.com/patjak/facetimehd-firmware (GPL 2,
  Stand 961774d). Lädt per HTTP-Bereichsabfrage rund 18 MB aus Apples macOS-Update 10.12.6 (oder mit
  `--osx-10.11.5` rund 3 MB aus 10.11.5) und prüft alles gegen feste SHA-256-Summen. Die Firmware selbst gehört
  Apple und ist weder im Repo noch im Paket.
- `pruefen.sh`: Tests ohne Mac. `sudo sh programme/kamera/pruefen.sh --bauen` baut den Treiber wirklich für jeden
  Kernel, dessen Header installiert sind.

Treiber aktualisieren: neuen Stand nach `facetimehd/` legen, `dkms.conf` und `V=` in `boskoop-kamera` auf dieselbe
Version setzen, `pruefen.sh --bauen` gegen die Kernel-Header von Mint laufen lassen.

English: sets up the FaceTime HD camera of 2013-2017 MacBooks: builds the community driver facetimehd with DKMS and
fetches the firmware from Apple on the user's machine (verified by checksum; not redistributed).
