# flink: schneller anmelden, weniger Dauerlast

Kleine Teile, die boskoop auf alten Macs schneller und sparsamer machen. Gemessen am MacBook Pro 13" 2013
(4 GB). Beschreibung für Nutzer: [docs/ENERGIE.md](../../docs/ENERGIE.md).

- `boskoop-toshy-sitzung` → `/usr/local/bin`, eingebunden über `toshy-sitzung.conf` als
  `/etc/systemd/user/toshy-session-monitor.service.d/boskoop.conf`: Toshys Sitzungswächter fragte alle 2 s
  mit rund zehn kleinen Programmen nach (≈ 6 % eines Kerns). Jetzt wartet er auf logind-Meldungen
  (Sitzung aktiv/inaktiv beim Benutzerwechsel, Abmelden), zur Sicherheit alle 60 s ein Blick. Findet er die
  Sitzung nicht, läuft Toshys eigener Wächter.
- `toshy-wayland-nur-wayland.conf` → Drop-in für `toshy-{kwin,cosmic,polo,wlroots}-dbus.service`: unter X11
  übersprungen statt nach 3 s zu scheitern. Toshy (Mac-Kürzel) ist beim Anmelden 3 s früher bereit.
- Uhr oben rechts: `programme/mac-lieblinge/uhr/boskoop-uhr.c` (nur C-Bibliothek, < 1 ms) statt
  `boskoop-mitteilungen --uhr` (GTK laden, ≈ 60 ms alle 2 s, ≈ 3 % eines Kerns).
- Kontrollzentrum und Mitteilungen stehen ab 3 GB im Hintergrund bereit (`boskoop-zentrale-bereit`,
  zusammen ≈ 25 MB): 1,0 s → 0,2 s und 0,8 s → 0,1 s. Abschalten: `~/.config/boskoop/zentrale-nicht-bereithalten`.
- Abmelden, Neustart und Ausschalten im Apfelmenü speichern die Xfce-Sitzung nicht mehr (`--fast`);
  Nachrüst-Schritt `99-sitzung-aufraeumen` entfernt eine alte gespeicherte Sitzung (außer Speichern ist an).

Tests ohne Mac: `boskoop-toshy-sitzung` lässt sich mit nachgebauten `loginctl`/`busctl`/`gdbus`/`systemctl`
im PATH durchspielen (aktiv → inaktiv → aktiv → abgemeldet).

## Vorab übersetzter Code (`vorab-uebersetzen.sh`)

Python übersetzt ein gestartetes Programm bei jedem Start neu; nur eingebundene Module bekommen eine
`__pycache__`-Datei. Bei den Systemeinstellungen (5000 Zeilen) kostet das rund 0,5 s pro Start.
Beim Paketbau kommen die großen Python-Programme deshalb nach `/usr/lib/boskoop/py/NAME.py` samt fertig
übersetztem Code (Prüfsumme statt Zeitstempel), und `/usr/local/bin/NAME` ist ein Zweizeiler mit derselben
ersten Zeile, der diesen Code ausführt. Passt die Python-Fassung nicht oder ist die Quelle geändert,
übersetzt Python einfach wie bisher selbst.

## Ohne Flackern beim Einschalten

- `boskoop-startbild-grub` → `/usr/local/sbin`, `grub-boskoop-startbild` → `/etc/grub.d/00_boskoop_startbild`,
  `boskoop-startbild-grub.service`: der Pixel-Apfel kommt schon im Startprogramm (GRUB). Vorher blieb der Bildschirm
  nach dem Startton schwarz, bis Linux den Grafiktreiber geladen hatte (weißes MacBook 2008: Laden der Startdatei
  durch die Firmware plus 4,5 s nach dem Kernel-Start; diese Macs haben keinen frühen Firmware-Bildspeicher).
  Das Programm malt ein Bild in der Größe des eingebauten Bildschirms mit dem Apfel genau dort, wo ihn das
  Plymouth-Thema danach zeigt, und startet GRUB in dieser Größe (`/etc/default/grub.d/95-boskoop-startbild.cfg`,
  dazu `GRUB_GFXPAYLOAD_LINUX=keep`: sonst schaltet GRUB vor Linux in den Textmodus zurück, schwarz mit Cursor).
  `00_boskoop_startbild` steht vor `00_header`, also vor Schrift und allen Grafiktreibern.
  Getestet am weißen MacBook 2008 (Fotos von Michael, GRUB-Schritte je < 0,1 s). GRUB zeichnet es mit `background_image` + `clear` (ohne `clear` erschiene es bei verstecktem Menü nie), das Bild
  bleibt stehen, bis der Grafiktreiber übernimmt, Plymouth malt denselben Apfel darüber. `update-grub` läuft nur,
  wenn sich etwas geändert hat; der Dienst nur, solange das Bild fehlt (erster Start nach der Installation).
  Rückgängig: `sudo boskoop-startbild-grub entfernen` (legt `/etc/boskoop/startbild-grub-lassen` an).
- `boskoop-startplatte` + `.service` (jeder Start, nur echte Macs mit 64-Bit-EFI, nicht live): Macs merken sich die
  Startplatte in der Firmware (`efi-boot-device`, wie `bless`). Nach der Installation zeigt sie auf die gelöschte
  macOS-Partition. Zeigt sie auf eine Partition, die es nicht mehr gibt, trägt das Programm den Eintrag ein, mit dem
  der Mac gerade gestartet ist (BootCurrent, meist `\EFI\ubuntu\shimx64.efi`). Eine gültige Wahl (macOS noch da)
  bleibt unberührt, auch macOS im APFS-Format: dort nennt die Einstellung das Volume, die Partition steht nur im
  Gerätepfad (`efi-boot-device-data`), und der zählt mit. Umgeschrieben wird nur, wenn die gemerkte Platte sicher
  nicht wiederkommt: Sie lag am selben Anschluss wie die Platte, von der boskoop gestartet ist (gleicher Weg über
  die PCI-Knoten im Gerätepfad). Lag sie an USB, FireWire, im Kartenleser, an Thunderbolt oder an einem anderen
  Anschluss, ist sie vielleicht nur nicht angesteckt, und die Wahl bleibt. Eigene Prüfung ohne Mac:
  `python3 programme/flink/pruefen-startplatte.py`.
  Alte Werte in `/var/lib/boskoop/startplatte-vorher/`; Abschalten: `/etc/boskoop/startplatte-lassen`.
  Gemessen am weißen MacBook 2008 brachte das keine Zeit (die Firmware braucht dort vom Startton bis GRUB 15-20 s,
  auch ohne shim); es räumt aber den toten Verweis auf, den die Firmware sonst bei jedem Start sucht.
- `grafik-frueh.conf` → `/usr/share/initramfs-tools/modules.d/boskoop-grafik`: der Intel-Grafiktreiber (i915) kommt
  schon in die Startdatei. Vorher lud er erst nach ~5 s von der Festplatte; bis dahin blieb der Bildschirm schwarz,
  dann erschien das Startbild kurz und wechselte gleich zum Anmeldefenster. postinst baut die Startdatei nur neu,
  wenn sich diese Liste geändert hat (~6 MB größer).
- `lightdm-ohne-flackern.conf`: X startet mit `-background none` und lässt das Startbild stehen, bis das
  Anmeldefenster gezeichnet ist, statt kurz schwarz zu werden.
- `casper-md5check-nur-stick.conf` → Drop-in für `casper-md5check.service`: läuft nur, wenn `/cdrom/md5sum.txt`
  da ist (Live-Stick). Bleibt casper nach der Installation installiert, scheiterte der Dienst sonst bei jedem Start,
  und die rote „FAILED“-Zeile stand auf der Konsole, die man wegen `-background none` beim Abmelden kurz sieht.
- Ein Versuch, zusätzlich das Startmenü mit `vt.handoff=7` neu zu erzeugen, wurde wieder entfernt: Mints
  `update-grub` schreibt es auf dem MintBook nicht hinein, und ohne flackert es nach den zwei Punkten oben auch nicht mehr
  (von Michael nach dem Neustart bestätigt). So läuft `update-grub` nicht bei jedem Update umsonst.

## Aktualisierungen schneller

- `apt-schlank.conf` → `/etc/apt/apt.conf.d/60boskoop-schlank`: keine Listen für die Befehlssuche mehr
  (16 Dateien pro Auffrischen, danach ~5 s Rechenzeit für ihre Datenbank).
- postinst schaltet die 32-Bit-Architektur ab, solange kein 32-Bit-Paket installiert ist (Mint schaltet sie immer
  ein, das lädt beim Auffrischen alle Listen doppelt). Voll neu geladen: 24 s → 15 s auf dem MacBook Pro 2013.
- `pk-debconf-sparsam.conf`: PackageKits debconf-Helfer drehte nach jeder Installation 60 s lang einen Kern voll
  (gemessen 10,9 s Rechenzeit in 11 s); mit `CPUQuota=20%` bleibt davon fast nichts.
- Die Aktualisierungsverwaltung heißt in ⌘Tab und Dock jetzt „Softwareupdate“ mit ihrem Symbol (vorher
  „MintUpdate.py“ mit unscharfem Fenstersymbol): `boskoop-mac-namen` setzt `StartupWMClass=MintUpdate.py`.

## Nach dem Anmelden nicht schwarz (`boskoop-hintergrund-frueh`)

Gemessen nach dem Neustart: zwischen Anmeldefenster und Schreibtisch war der Bildschirm 4,5 s komplett schwarz.
Der Fenstermanager startet seinen Compositor nach ~2,5 s und malt den Hintergrund aus `_XROOTPMAP_ID`, den
xfdesktop aber erst nach ~7 s setzt. `boskoop-hintergrund-frueh` (aus `/etc/X11/Xsession.d`, im Hintergrund)
legt das Bild aus `xfce4-desktop.xml` nach ~0,9 s als Hintergrund an (gefüllt, mittig beschnitten) und räumt sich
weg, sobald xfdesktop seinen eigenen setzt (spätestens nach 60 s). Getestet mit Xvfb: Bild richtig, beendet sich
bei Übernahme.

Bei mehreren Bildschirmen wird jeder einzeln bemalt, und nach einer Umstellung (Xfce wendet sein Profil erst einige
Sekunden nach der Anmeldung an) noch einmal: sofort durch Umlegen der fertigen Bilder im X-Server, dann bei neuer
Größe noch einmal scharf aus der Datei. Vorher stand das Bild gekachelt da.

Welches Bild: das des Hauptbildschirms (Name über XRandR, z. B. `LVDS-1` oder `eDP-1`), Schreibtisch 1. Bis
22.3.4 nahm das Programm einfach das erste Bild in der Datei; stand dort noch ein Eintrag für einen anderen
Bildschirmnamen, kam nach dem Anmelden kurz ein altes Bild (gemeldet am MacBook Pro 2012). Ist „Bild zufällig
wechseln“ an, zeigt es nichts (xfdesktop wählt dann ohnehin ein neues Bild); ist statt eines Bildes eine Farbe
gewählt, zeigt es diese Farbe. Gibt es keinen Eintrag für den Bildschirm und mehrere verschiedene Bilder, zeigt
es lieber nichts als ein falsches.

## Dock nach Ab- und Anmelden sofort da (`xsession-dienste-frisch`)

Beim Abmelden sterben bamfdaemon, xfce4-notifyd und die Portale mit dem Bildschirm, systemd startet sie bis zum
Startlimit neu und gibt auf. Beim nächsten Anmelden wartete Plank dann 25 s auf bamf (Dock nach 32,7 s statt 6 s,
gemessen). `/etc/X11/Xsession.d/55boskoop-dienste-frisch` setzt den Fehlerzähler beim Anmelden zurück.

Am MacBook Pro 2012 startete bamfdaemon beim Anmelden noch mit dem Bildschirm-Schlüssel der vorigen Sitzung
(„Invalid MIT-MAGIC-COOKIE-1 key“), systemd gab nach fünf Versuchen in einer Sekunde auf, und die Menüleiste zeigte
die ganze Sitzung nur die Ordnerliste (Schreibtisch, Downloads, …) statt des Programm-Menüs. Deshalb gibt das
Skript jetzt auch `DISPLAY` und `XAUTHORITY` an systemd weiter, und `bamfdaemon-bleibt.conf`
(`/etc/systemd/user/bamfdaemon.service.d/boskoop.conf`) lässt ihn alle 3 Sekunden neu versuchen, höchstens
3 Minuten lang.

## Nach Ab- und Anmelden nichts doppelt (`boskoop-altlasten`)

Beim Abmelden enden nur Programme, die am Bildschirm hängen. Schwung, Touchegg, Ausschaltknopf, Diktiertaste, Ladeton
oder Update-Melder warten auf Geräte, Ton oder D-Bus und liefen weiter; nach dem nächsten Anmelden gab es sie doppelt
(gemessen: zwei virtuelle Mausräder, also doppelter Schwung). `/etc/X11/Xsession.d/56boskoop-altlasten` beendet sie vor
dem Autostart, aber nur in Sitzungen, die schon abgemeldet sind. Andere Programme bleiben unberührt.

## Startbildschirm der Firmware schwarz (`boskoop-startfarbe`)

Ältere Macs (z. B. MacBook Pro 2012) zeigen beim Einschalten den hellgrauen Apple-Hintergrund mit Apfel, und der
bleibt stehen, bis das boskoop-Startbild kommt. In Mint, Xfce und GRUB gibt es dafür keine Einstellung; Apple hat
aber eine Firmware-Variable `DefaultBackgroundColor` (GUID `4d1ede05-38c7-4a6a-9cc6-4bcca8b38c14`), die neuere
macOS-Versionen auf Schwarz setzen. Fehlt sie, setzt `boskoop-startfarbe` (Dienst beim Start und einmal beim
Paket-Update) sie auf Schwarz: dann schwarzer Bildschirm mit weißem Apfel, danach direkt das boskoop-Startbild.
Nur auf echten Macs mit 64-Bit-EFI (2006-2008er Macs nicht), nie im Live-Stick, nie wenn die Variable schon da ist.
Am MacBook Pro 2012 von Michael bestätigt. Zurück: PRAM-Reset (⌥⌘PR beim Einschalten) und
`/etc/boskoop/startfarbe-lassen` anlegen.
