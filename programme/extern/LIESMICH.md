# boskoop-extern: auf eine externe Platte installieren

Im Live-System (vom Stick) liegt „Auf externe Platte installieren“ auf dem Schreibtisch. Damit kommt boskoop auf
eine USB-, Thunderbolt- oder FireWire-Platte, die für sich allein startet (⌥ beim Einschalten, „EFI Boot“), an
diesem und an jedem anderen Intel-Mac. Die eingebaute Platte wird nicht angefasst. Beschreibung für Nutzer:
[docs/ANLEITUNG.md](../../docs/ANLEITUNG.md).

**Das Problem:** Der Installer (ubiquity) legt den Startteil auf die erste EFI-Partition, die er findet, meist die
der eingebauten Platte, und trägt sich in den Startspeicher (NVRAM) des Macs ein. Dann startet die externe Platte
nicht allein, und am Mac wurde etwas verändert.

**Die Lösung:**

- `boskoop-extern-fenster` (Python/GTK): Platte wählen, bestätigen, Installer starten, danach Ergebnis zeigen.
  `--live-symbol` (Autostart `boskoop-extern-live.desktop`) legt den Starter nur im Live-System auf den Schreibtisch
  und ins Menü.
- `boskoop-extern` (sh, `/usr/local/sbin`):
  - `liste`: externe Platten (USB, Thunderbolt, FireWire) ohne den Stick, mit Größe und Anschluss (USB 2 oder 3).
  - `vorbereiten sdX`: blendet **alle anderen Platten aus**, bis die Installation fertig ist (SATA/USB über
    `/sys/block/…/device/delete`, NVMe über `remove` am PCI-Bus). Geht das bei einer Platte nicht, bricht es ab.
    Merkt sich den Startspeicher (`efibootmgr -v`) und hängt `fertig` vor `ubiquity/success_command`.
  - `fertig /target` (läuft im Installer ganz am Schluss): prüft, dass System und EFI-Partition auf der gewählten
    Platte liegen; `boskoop-efi32` mit `BOSKOOP_EFI32=1` (BOOTIA32.EFI für Macs von 2006 bis 2008);
    EFI/BOOT richten: BOOTX64.EFI = shim, daneben `grubx64.efi` aus EFI/ubuntu (das liest weiter
    EFI/ubuntu/grub.cfg), ohne `fbx64.efi`, das sich sonst bei jedem Start in den Startspeicher schreibt;
    `.VolumeIcon.icns` für die Startauswahl; Einträge, die der Installer in den Startspeicher geschrieben hat,
    wieder weg und Reihenfolge wie vorher.
  - `aufraeumen`: Platten wieder einblenden (SCSI- und PCI-Rescan), Installer wie vorher.
  - `auffrischen` (apt-Haken `90boskoop-extern`, nur mit der Marke `/etc/boskoop-extern`): hält EFI/BOOT nach
    GRUB-Updates aktuell. Dazu `grub2/no_efi_extra_removable=true` und `grub2/update_nvram=false` im installierten
    System, damit Updates nichts in den Startspeicher des Macs schreiben, an dem die Platte gerade hängt.
- `boskoop-platte.icns`: boskoop-Zeichen im alten icns-Format (it32, auch für alte Firmware) und als ic08.

**Getestet** mit `test/vm-test.sh` (QEMU mit OVMF, „interne“ SATA-Platte mit EFI-Partition + „externe“ USB-Platte,
Installer nachgestellt): interne Platte bitgleich, Startspeicher wie vorher, externe Platte startet allein mit
64-Bit- und mit 32-Bit-EFI, ohne beim Start etwas in den Startspeicher zu schreiben.
**Noch nicht getestet:** der echte Installer im Live-System, ein echter Mac, NVMe und Thunderbolt, ob die
Startauswahl des Macs das Symbol zeigt.

Sackgasse: `grub-install --removable` legt bei Ubuntus signiertem GRUB die CD-Variante (gcdx64) nach EFI/BOOT. Die
sucht `/boot/grub` auf der EFI-Partition und landet an der `grub>`-Eingabe.
