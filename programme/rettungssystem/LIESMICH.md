# Rettungssystem: Mac retten ohne Stick

Wie die macOS-Wiederherstellung (⌘R): beim Einschalten **R** gedrückt halten. Öffnet „Mac retten“ mit „Früheren Stand
zurückholen“, „Update reparieren“ und „Festplatte prüfen“. Läuft auch, wenn das installierte System nicht mehr startet.
Mint hat dafür nur GRUBs „recovery mode“ (Textmenü, startet das kaputte System selbst); „Mac retten“ vom Stick bleibt.

| Datei | Wozu |
|---|---|
| `boskoop-rettungssystem` → `/usr/local/sbin` | baut `/boot/boskoop-rettung/` (Kern + Startdatei), `status`, `neustart`, `entfernen` |
| `rettung.py` | Oberfläche und Arbeiten; malt mit Pillow direkt nach `/dev/fb0`, liest `/dev/input` |
| `init` | erster Prozess: Treiber laden, `rettung.py` starten |
| `grub-boskoop-rettung` → `/etc/grub.d/42_boskoop_rettung` | Eintrag im Startmenü mit Taste R |
| `boskoop-rettungssystem.timer` | baut 6 Minuten nach dem Start im Hintergrund, wenn es fehlt oder älter ist als das Paket |

- **Eigener Kern:** der, mit dem der Mac beim Bauen lief. Kernel-Updates ändern ihn nicht, also kann ein schlechtes
  Update ihn nicht mitreißen. Keine Grafiktreiber: den Bildspeicher richtet die Firmware ein.
- **Zurückholen** macht dasselbe wie Timeshift (`rsync --delete-before` mit der Ausnahmeliste der Sicherung). `/home`,
  `/root`, GRUBs Module, die EFI-Partition und das Rettungssystem selbst sind immer ausgenommen. Nur vollständige
  Stände dieses Systems (`info.json`, `sys-uuid`), auch von externen Platten.
- **Grenzen:** nur ext4 und unverschlüsselt (sonst wird es nicht gebaut), Bedienung nur mit Tastatur, keine
  Bluetooth-Tastaturen. Ist GRUB selbst weg, hilft nur der Stick.
- **Kein Passwort:** Wer den Mac in der Hand hat, kann ihn auch vom Stick starten. Es gibt keine Befehlszeile und keinen
  Blick auf Dateien.
- Abschalten: `sudo boskoop-rettungssystem entfernen`. Protokolle: `/var/log/boskoop-rettungssystem.log` (was im
  Rettungssystem geschah) und `-bau.log`.

Prüfen: `python3 -I programme/rettungssystem/pruefen.py`, Bilder: `rettung.py --bild ORDNER` (mit `BOSKOOP_RETTUNG_ORT`).

English: a recovery system without a stick. Hold R at power-on to restore a Timeshift snapshot, finish an interrupted
update or check the disk. Own small kernel + initramfs in /boot/boskoop-rettung, independent of the installed system.

## Fallen (in der virtuellen Maschine gefunden)

- Mit `quiet` übernimmt die Konsole den Bildspeicher erst beim ersten Text. Ohne `einschalten()` bleibt das Bild der
  Firmware stehen, obwohl die Oberfläche längst malt.
- Kein udev im Rettungssystem: ohne `/dev/disk/by-uuid` schreibt `update-grub` `root=/dev/sdb2` ins Startmenü.
- `update-initramfs -u` legt ein fehlendes Startabbild nicht an, dafür braucht es `-c`.
- `busybox-initramfs` kennt weder `xargs` noch `poweroff`. Der Bau prüft jedes Werkzeug, das `init` benutzt.
- QEMU mit `-vga std` zeigt Streifen (GRUB hat dafür einen eigenen Grafiktreiber): mit `-vga none -device virtio-vga` testen.
