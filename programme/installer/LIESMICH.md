# Installer (nur Live-Stick)

- `boskoop-installer-aushaengen`: `iso/iso-bauen.sh` legt es als `/usr/local/sbin/boskoop-installer-aushaengen`
  ins ISO und hängt es als erste partman-Schritte ein (`/lib/partman/init.d/00boskoop-aushaengen` beim Start der
  Partitionierung, `/lib/partman/commit.d/00boskoop-aushaengen` vor dem Schreiben, vor Ubiquitys `unmount_busy`).
  Es hängt alles unter `/media`, `/run/media`, `/mnt` und `/run/mac-daten` aus, was nicht auf dem Startmedium
  liegt; hält ein Programm die Platte offen, wird es beendet, zuletzt wird „lazy“ ausgehängt. Protokoll:
  `/var/log/boskoop-installer-aushaengen.log` im Live-System. Grund: Am weißen MacBook 2008 (Dezember 2026) hatte
  die Live-Sitzung „Macintosh SSD“ eingebunden, der Installer blieb bei „Aushängen der Partitionen gescheitert“
  hängen. Nach der Installation entfernt `ubiquity/success_command` die Teile wieder aus dem neuen System.
- `iso/installer-texte.templates`: Übersetzungen für Ubiquity-Knöpfe, die Ubiquity selbst nicht übersetzt
  (Dialog „Erweiterte Funktionen“ zeigte „Cancel“). Wird beim ISO-Bau in die debconf-Datenbank geladen.

Getestet im Container: Aushängen eines belegten Dateisystems mit Leerzeichen im Namen („Macintosh SSD“), auch mit
zusätzlicher Bind-Einbindung; Laden und Lesen der Übersetzung wie Ubiquity (`debconf-copydb`). Noch nicht mit
echtem Ubiquity: braucht ein neues ISO.
