# Fremdsoftware im ISO

Das ISO enthält Software anderer Projekte, fast alle unverändert oder nur konfiguriert (zwei kleine Änderungen sind unten vermerkt). Deren Lizenzen gelten weiter.

| Projekt | Lizenz | Quelle |
|---|---|---|
| Linux Mint 22.3 Xfce (Basis) | verschiedene freie Lizenzen | https://linuxmint.com |
| Toshy (Mac-Tastenkürzel) | GPL-3.0 | https://github.com/RedBearAK/toshy |
| WhiteSur GTK Theme | MIT | https://github.com/vinceliuice/WhiteSur-gtk-theme |
| WhiteSur Icon Theme | GPL-3.0 | https://github.com/vinceliuice/WhiteSur-icon-theme |
| Touchégg / Touché | GPL-3.0 | https://github.com/JoseExposito/touchegg |
| mbpfan | GPL-3.0 | https://github.com/linux-on-mac/mbpfan |
| Plank | GPL-3.0 | https://launchpad.net/plank |
| KeePassXC | GPL-2.0/3.0 | https://keepassxc.org |
| KeePassXC-Symbole für die Menüleiste, geändert: grau statt schwarz, damit sie hell und dunkel passen | GPL-2.0/3.0 | KeePassXC 2.7.10 (monochrome-SVGs grau gefärbt, als PNG), `programme/systemeinstellungen/leiste-symbole/keepassxc` |
| KeePassXC-Symbole für die Menüleiste, je Hell/Dunkel umgefärbt | GPL-2.0/3.0 | KeePassXC 2.7.9 (monochrome-SVGs, #2b2b2b bzw. #f2f2f2), `programme/systemeinstellungen/leiste-symbole/hell` und `dunkel` |
| Prism Launcher (Flatpak) | GPL-3.0 | https://prismlauncher.org |
| BlueFerry (Dienst `blueferry-backend`, unverändert, eigenes Paket; die Flaschenpost spricht mit ihm über D-Bus) | GPL-2.0 | https://github.com/erikwb/blueferry |
| LocalSend (Flatpak) | Apache-2.0 | https://localsend.org |
| QR Code generator library (Python), unverändert | MIT | https://www.nayuki.io/page/qr-code-generator-library, in `programme/brieftaube/qrcodegen.py` |
| Ulauncher | GPL-3.0 | https://ulauncher.io |
| apfs-fuse/linux-apfs-rw (apfs-dkms) | GPL-2.0 | https://github.com/linux-apfs/linux-apfs-rw |
| xf86-input-libinput (Trackpad-Treiber), geändert: höhere Grenze für ScrollPixelDistance | MIT | Ubuntu-Quelle 1.4.0-1ubuntu24.04.1, Änderung in `programme/trackpad-treiber/deb-bauen.sh` |
| libinput, geändert: Tippen klickt überall, Wischen mit drei Fingern auf alten Trackpads (appletouch) | MIT | Ubuntu-Quelle 1.25.0-1ubuntu3.7, Änderungen in `programme/tippen-ueberall/` |
| Thunar (Dateimanager), geändert: versteckte Dateien blass, Leertaste für die Übersicht, Umbenennen im Fenster | GPL-2.0 | Linux-Mint-Quelle 4.18.8+mint1, Änderungen in `programme/thunar-blass/versteckt-blass.patch` `uebersicht.patch` und `umbenennen.patch` |
| xfwm4 (Fenstermanager), geändert: Genie-Effekt beim Minimieren, grüner Knopf = Vollbild | GPL-2.0 | Ubuntu-Quelle 4.18.0-1build3, Änderung in `programme/fenster-genie/genie.patch` |
| Vosk (Offline-Spracherkennung) mit kleinen Modellen de/en | Apache-2.0 | https://alphacephei.com/vosk |
| Emoji-Namen und -Liste (Unicode emoji-test.txt, CLDR annotations) | Unicode License v3 | https://www.unicode.org/license.txt |
| Wetterdaten Open-Meteo (zur Laufzeit abgerufen) | CC BY 4.0 | https://open-meteo.com |
| Luftqualität und Pollen: Open-Meteo mit Daten von CAMS/Copernicus (zur Laufzeit abgerufen) | CC BY 4.0 | https://open-meteo.com/en/docs/air-quality-api |
| Python „holidays“ 0.111 (Feiertage von 246 Ländern und Gebieten), Ergebnisse für 2024 bis 2040 ausgerechnet | MIT | https://github.com/vacanza/holidays, in `programme/kalender/daten/feiertage.zip`, erzeugt mit `quelle/feiertage-machen.py` |
| evolution-ews, nur die Abgleich-Module für Microsoft-Konten im Kalender, unverändert aus Ubuntus Paket | LGPL-2.1+ | Ubuntu-Paket 3.52.0-1build1, https://gitlab.gnome.org/GNOME/evolution-ews, zusammengestellt mit `paket/fremd/microsoft-konten-bauen.sh` |
| Schulferien von OpenHolidays (zur Laufzeit abgerufen, nur wenn eingeschaltet) | frei verwendbar mit Quellenangabe (ODbL) | https://www.openholidaysapi.org |
| Lucide (Liniensymbole der Widgets, Auswahl), Pfade umgerechnet | ISC | https://lucide.dev, in `programme/fensterbrett/fensterbrett/symbole.py`, erzeugt mit `quelle/symbole-bauen.py` |
| Natural Earth (Umrisse der Kontinente), zu einem Punktraster umgerechnet | gemeinfrei | https://www.naturalearthdata.com, in `programme/fensterbrett/fensterbrett/weltkarte.py` |
| Wechselkurse der Europäischen Zentralbank über Frankfurter (zur Laufzeit abgerufen) | frei verwendbar mit Quellenangabe | https://frankfurter.dev |
| Wikipedia „An diesem Tag“ und Bild des Tages aus Wikimedia Commons (zur Laufzeit abgerufen, mit Link zur Quelle) | CC BY-SA 4.0, Bilder je nach Urheber | https://www.wikimedia.org |
| facetimehd (Treiber für die FaceTime-HD-Kamera), Quelltext Version 0.7.2 liegt bei, geändert: nur `dkms.conf` (Version, Bauzeile) | GPL-2.0 | https://github.com/patjak/facetimehd, in `programme/kamera/facetimehd` |
| facetimehd-firmware-install.sh (holt die Kamera-Firmware beim Nutzer von Apple), unverändert, Stand 961774d | GPL-2.0 | https://github.com/patjak/facetimehd-firmware, in `programme/kamera/firmware` |
| sbshc (Linux-Kernel 7.0, `drivers/acpi/sbshc.c` und `sbshc.h`: Akku-Bus der MacBooks 2006 bis 2008), geändert: Alarme außerhalb der EC-Abfragen, höchstens alle 2 s neu lesen, baut auch für 6.14 | GPL-2.0 | https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git, in `programme/akku-sbs` |
| snd-usb-audio (Linux-Treiber für USB-Audio, `sound/usb` aus Ubuntus Kernel 7.0 für 24.04, Stand in `programme/studio1810/stand.txt`), geändert: PreSonus Studio 1810 (194f:0106) wie Studio 1810c behandelt (Altset, Raten, Mixer-Start), eigenes `Makefile`/`dkms.conf` | GPL-2.0 | https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git (v7.0.14), in `programme/studio1810/treiber-7.0` |
| X11-Bitmapschriften im Bildschirmschoner „Alte Sorten“: Adobe Helvetica, Times und New Century Schoolbook (75 dpi), misc-fixed 6x13, umgerechnet | Adobe/DEC-Lizenz (frei nutzbar mit Hinweis), gemeinfrei | https://xorg.freedesktop.org/releases/individual/font/, Hinweis in `programme/alte-sorten/SCHRIFT-LIZENZ.txt` |
| broadcom-sta (WLAN-Treiber) | proprietär, über Ubuntu „restricted“ weitergebbar | Ubuntu-Archiv |

## Grafik

Der Pixel-Apfel im boskoop-Logo, App-Symbol, Apfelmenü, Startbild und in den Hintergrundbildern stammt von **Heidi Trimmel**. Die Programm- und Ordnersymbole (`programme/pixel-symbole`) folgen seiner Formensprache; wo darin ein Apfel vorkommt, ist es ihr Apfel.

Der zweite Symbolsatz „Feinschliff“ (`programme/feinschliff-symbole`, gezeichnet mit `programme/knopfpresse/web/einlage.js`) ist eine eigene Zeichnung von boskoop. Die Ziffern seiner Kalenderblätter sind Umrisse aus der Schrift **Inter** (SIL Open Font License 1.1, rsms.me/inter).

Die Knopfpresse (`programme/knopfpresse`) enthält das entzerrte Foto von Heidi Trimmels Apfel-Button und seine gemessene Kontur; „Heidis Hand“ ist daran vermessen. Ihre Schrift ist **Figtree** (SIL Open Font License 1.1, Lizenz in `programme/knopfpresse/web/figtree-OFL.txt`, https://github.com/erikdkennedy/figtree).

Die Profilbilder (`programme/profilbilder`) sind eigene Zeichnungen von boskoop; der Pixel-Apfel darunter ist der von Heidi Trimmel.

Nicht enthalten: Google Chrome und andere Programme, die nicht weitergegeben werden dürfen. Auch die Firmware der FaceTime-HD-Kamera (Apple) ist nicht enthalten: „Kamera einrichten“ holt sie auf dem Mac des Nutzers direkt von Apple.
