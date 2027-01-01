# Abstimmung: Arbeitsspeicher, Lüfter, Firefox je nach Mac

Kleine Systemdateien, die boskoop an den jeweiligen Mac anpassen. Alles kommt mit dem Paket `boskoop`
(`paket/inhalt.sh`), nichts davon ersetzt Dateien anderer Pakete.

| Datei | Wohin | Wozu |
|---|---|---|
| `boskoop-speicher` | `/usr/local/sbin/` | Ruckelschutz (`min_ttl_ms` 1000) und Kernel auf zram einstellen (swappiness 150, page-cluster 0, Wasserstände). Läuft nach `zramswap`. Aus: `sudo touch /etc/boskoop/speicher-aus` |
| `zramswap-boskoop.conf` | `zramswap.service.d/` | ruft `boskoop-speicher` nach dem Einrichten von zram |
| `earlyoom-boskoop.conf` | `earlyoom.service.d/` | Schutz vor Einfrieren bei vollem Speicher: beendet das größte Programm (Tabs zuerst), nie Schreibtisch, Leiste, Dock, Ton; meldet es auf dem System-Bus (`-n`) |
| `boskoop-speicherhinweis` (+ `.desktop`) | `/usr/local/bin/`, Autostart | hört im Konto auf diese Meldung und zeigt eine Mitteilung („Der Arbeitsspeicher war voll“). Probe: `boskoop-speicherhinweis --probe "Low memory! Killing process 1 firefox"` |
| `stoppzeit-boskoop.conf` | `systemd/system.conf.d/`, `user.conf.d/` | beim Ausschalten und Abmelden höchstens 10 s auf einen hängenden Dienst warten (Vorgabe 90 s) |
| `journal-boskoop.conf` | `systemd/journald.conf.d/` | Systemprotokoll höchstens 100 MB (Vorgabe bis 4 GB) |
| `61-boskoop-mobilfunk.rules` | `/etc/udev/rules.d/` | startet `ModemManager` erst, wenn ein Mobilfunk-Stick angesteckt wird |
| `mbpfan-nur-macbook.conf` | `mbpfan.service.d/` | mbpfan nur auf MacBooks (Akku). iMac, Mac mini, Mac Pro regeln ihre Lüfter selbst (SMC), weil dort auch Grafik, Platte und Netzteil gekühlt werden |
| `boskoop-anpassen.service` | `systemd/system/` | einmal je Installation und nach jedem Update: `boskoop-pflege anpassen` (Firefox: H.264 statt VP9/AV1, wenn die Grafik die nicht selbst abspielt; weniger Prozesse bei wenig RAM. Chrome, Chromium, Brave: Speicher-Sparmodus und kein Hintergrundbetrieb als Vorgabe (`policies/recommended`), auf MacBooks und Macs vor 2011 „enhanced-h264ify“ nur für YouTube (`policies/managed/boskoop-erweiterungen.json`, zusammen mit dem Werbeblocker, weil Chrome `ExtensionSettings` nur aus einer Datei nimmt). Beim ersten Mal auch `boskoop-pflege entruempeln`: schaltet ModemManager, irqbalance, kerneloops, rsyslog und das Warten aufs Netzwerk ab, merkt es sich in `/var/lib/boskoop/entruempelt.json`; `entruempeln zurueck` schaltet genau diese wieder ein) |

zram-Größe: `config/root/etc/default/zramswap` rechnet sie aus dem Arbeitsspeicher (bis 3 GB 150 %, bis 6 GB 100 %,
bis 12 GB 60 %, darüber 30 %). Gemessen am MacBook Pro 13" 2013 (4 GB): 1,6 GB ausgelagert belegen komprimiert
nur 350 MB (4,6 : 1). Verfahren: `zstd`; Macs mit Core 2 Duo (kein SSE4.2) nehmen ab 3 GB das schnellere `lz4`.
Gemessen am MacBook 2008 (`boskoop-pruefung --nur=zram`): auslagern 168 statt 51 MB/s, zurückholen 555 statt 164 MB/s, dafür
belegen dieselben 48 MB komprimiert 32 statt 24 MB.

**English:** Small system files that adapt boskoop to the Mac it runs on: kernel settings for compressed memory
(zram), protection against freezing when memory is full (earlyoom), fan daemon only on MacBooks (desktop Macs keep
Apple's own SMC fan control), and Firefox video/memory defaults chosen by hardware. Background and model overview:
[docs/ENERGIE.md](../../docs/ENERGIE.md#english).
