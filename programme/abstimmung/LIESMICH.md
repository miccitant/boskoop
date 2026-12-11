# Abstimmung: Arbeitsspeicher, Lüfter, Firefox je nach Mac

Kleine Systemdateien, die boskoop an den jeweiligen Mac anpassen. Alles kommt mit dem Paket `boskoop`
(`paket/inhalt.sh`), nichts davon ersetzt Dateien anderer Pakete.

| Datei | Wohin | Wozu |
|---|---|---|
| `boskoop-speicher` | `/usr/local/sbin/` | Kernel auf zram einstellen (swappiness 150, page-cluster 0, Wasserstände). Läuft nach `zramswap`. Aus: `sudo touch /etc/boskoop/speicher-aus` |
| `zramswap-boskoop.conf` | `zramswap.service.d/` | ruft `boskoop-speicher` nach dem Einrichten von zram |
| `earlyoom-boskoop.conf` | `earlyoom.service.d/` | Schutz vor Einfrieren bei vollem Speicher: beendet das größte Programm (Tabs zuerst), nie Schreibtisch, Leiste, Dock, Ton |
| `mbpfan-nur-macbook.conf` | `mbpfan.service.d/` | mbpfan nur auf MacBooks (Akku). iMac, Mac mini, Mac Pro regeln ihre Lüfter selbst (SMC), weil dort auch Grafik, Platte und Netzteil gekühlt werden |
| `boskoop-anpassen.service` | `systemd/system/` | einmal je Installation und nach jedem Update: `boskoop-pflege anpassen` (Firefox: H.264 statt VP9/AV1, wenn die Grafik die nicht selbst abspielt; weniger Prozesse bei wenig RAM) |

zram-Größe: `config/root/etc/default/zramswap` rechnet sie aus dem Arbeitsspeicher (bis 3 GB 150 %, bis 6 GB 100 %,
bis 12 GB 60 %, darüber 30 %). Gemessen am MacBook Pro 13" 2013 (4 GB): 1,6 GB ausgelagert belegen komprimiert
nur 350 MB (4,6 : 1).

**English:** Small system files that adapt boskoop to the Mac it runs on: kernel settings for compressed memory
(zram), protection against freezing when memory is full (earlyoom), fan daemon only on MacBooks (desktop Macs keep
Apple's own SMC fan control), and Firefox video/memory defaults chosen by hardware. Background and model overview:
[docs/ENERGIE.md](../../docs/ENERGIE.md#english).
