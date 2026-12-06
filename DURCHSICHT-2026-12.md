# Durchsicht boskoop – Dezember 2026

Stand: Branch `main`, Durchsicht nur durch Lesen (kein Bauen, kein Ausführen).

## Zusammenfassung

boskoop ist gepflegt und sicherheitsbewusst geschrieben: Der Umzugsassistent liest als root, schreibt aber als Benutzer. Er öffnet Dateien mit `O_NOFOLLOW` und prüft Pfade gegen die eingebundenen Laufwerke. Der schwerste Fund steckt in den Extras: `extras/globales-menue/einrichten.sh --konto` und `zurueck.sh --konto` laufen als root und schreiben in die Dateien eines anderen Kontos und ändern deren Besitzer (`chown`), ohne auf symbolische Links zu achten. Dieses Konto kann so Systemdateien übernehmen und root werden (hoch). Ähnlich kann `extras/spiele-tuning/tuning.sh` einem genannten Konto eine lesbare Kopie beliebiger Root-Dateien (z. B. `/etc/shadow`) verschaffen. Im ISO selbst geben die Toshy-udev-Regeln jedem angemeldeten Benutzer Lese- und Schreibzugriff auf alle Eingabegeräte. Außerdem setzt der Umzugsassistent nach einem Abbruch Mails und Firefox-Profile nicht fort, obwohl er das verspricht: Sie fehlen dann still.

---

## Kritisch

Keine Funde.

## Hoch

### H1 – Rechteausweitung über Symlinks beim Einrichten des globalen Menüs für andere Konten
- **Fundort:** `extras/globales-menue/einrichten.sh:12-15`, `extras/globales-menue/zurueck.sh:6-9`, `extras/globales-menue/konto-xml.py:16,29,32,42`
- **Was passiert:** Mit `sudo sh einrichten.sh --konto NAME` liest und schreibt `konto-xml.py` als root `~NAME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml` und `xsettings.xml`. Danach macht `chown NAME:NAME` den Benutzer zum Besitzer dieser Pfade. Sowohl `ET.parse`/`t.write` als auch `chown` folgen symbolischen Links.
- **Wie es auftritt:** Das Konto NAME (z. B. ein Kinder- oder Gastkonto) ersetzt vorher `xsettings.xml` durch einen Link auf eine XML-Datei von root, etwa eine polkit-Richtlinie unter `/usr/share/polkit-1/actions/*.policy`. Läuft das Skript, schreibt root die Datei um und `chown` übergibt sie dem Konto. Das Konto kann die Richtlinie dann auf `allow_any=yes` ändern und z. B. `pkexec` ohne Passwort nutzen. Damit ist es root. `zurueck.sh --konto` hat denselben Ablauf und prüft nicht einmal, ob NAME existiert.
- **Behebung:** Die Arbeit für das fremde Konto mit dessen Rechten ausführen (`runuser -u "$U" -- python3 -I konto-xml.py "$UH" an`). Dann ist kein `chown` mehr nötig. Falls root nötig bleibt: vorher mit `[ -L … ]` Links ablehnen, `chown -h` verwenden und atomar über eine Temp-Datei im selben Ordner schreiben, die mit `O_NOFOLLOW` geöffnet wird.
- **Sicherheit:** sicher (`chown` aus coreutils folgt Links standardmäßig, ElementTree öffnet Pfade normal)

## Mittel

### M1 – Spiele-Tuning kopiert beliebige Root-Dateien lesbar ins Konto
- **Fundort:** `extras/spiele-tuning/tuning.sh:31-35`
- **Was passiert:** Für jedes genannte Konto bearbeitet root `prismlauncher.cfg` mit `sed -i` und führt danach `chown U:U` aus. Ohne `--follow-symlinks` liest GNU-`sed -i` das Ziel eines Links und ersetzt den Link durch eine normale Datei mit diesem Inhalt. `chown` übergibt diese Datei dann dem Konto.
- **Wie es auftritt:** Das Konto legt `~/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher/prismlauncher.cfg` als Link auf `/etc/shadow` an. Danach führt der Administrator `sudo sh tuning.sh KONTO` aus. Das Konto besitzt jetzt eine Kopie von `/etc/shadow` und kann die Passwort-Hashes offline knacken.
- **Behebung:** Diesen Teil mit `runuser -u "$U" -- sed -i …` als Benutzer ausführen oder Links vorher ablehnen (`[ -f "$C" ] && [ ! -L "$C" ]`). `chown` dann weglassen.
- **Sicherheit:** sicher

### M2 – Alle Eingabegeräte und uinput für den angemeldeten Benutzer offen
- **Fundort:** `config/root/etc/udev/rules.d/70-toshy-keymapper-input.rules:1-2` (wird über `iso/bundle-sammeln.sh:86` ins ISO übernommen)
- **Was passiert:** `SUBSYSTEM=="input" … TAG+="uaccess"` gibt der aktiven Sitzung Lese- und Schreibrechte auf alle `/dev/input/event*`. Dasselbe gilt für `/dev/uinput`.
- **Wie es auftritt:** Jedes Programm des Benutzers, etwa eine bösartige Browser-Erweiterung mit nativer Komponente oder ein Flatpak mit `--device=all`, kann alle Tastatureingaben mitlesen. Dazu gehören Passwörter für `sudo`, KeePassXC und die Bildschirmsperre. Über uinput kann es auch Tastendrücke einspeisen, z. B. in ein offenes Root-Terminal. Toshy braucht diesen Zugriff, deshalb ist das eine bewusste Abwägung. Sie steht aber nirgends dokumentiert.
- **Behebung:** Die Regel nur auf Tastaturen beschränken (`ENV{ID_INPUT_KEYBOARD}=="1"`). Besser: Toshy als Systemdienst laufen lassen, der als einziger Zugriff hat. Mindestens das Risiko in der ANLEITUNG nennen.
- **Sicherheit:** sicher (zur Wirkung); dass Toshy die volle Breite braucht: wahrscheinlich nicht

### M3 – Umzugsassistent: Nach Abbruch fehlen Mails und Firefox-Profil still
- **Fundort:** `programme/daten-uebernehmen/daten-uebernehmen:469-473` (Mails), `:893-899` (Firefox), Versprechen in `:1812-1813` und `:1831`
- **Was passiert:** Ein Postfach gilt als „schon übernommen“, sobald die mbox-Datei größer als 0 ist. Ein Firefox-Profil gilt als übernommen, sobald sein Zielordner existiert. Wird die Übernahme mitten in einem Postfach oder Profil abgebrochen (Knopf, Fenster schließen, Platte voll / `ENOSPC`), bleibt eine halbe mbox oder ein halber Profilordner liegen. Beim nächsten Lauf werden beide übersprungen. Das Profil wird außerdem nie in `profiles.ini` eingetragen.
- **Wie es auftritt:** Der Benutzer bricht während „Mails“ ab, weil das Fenster ihm sagt: „Beim nächsten Mal geht es dort weiter“. Er startet neu, der Bericht meldet Erfolg, aber im Postfach fehlt der Rest der Mails. Das Firefox-Profil taucht in Firefox gar nicht auf.
- **Behebung:** Erst in eine Temp-Datei bzw. einen Temp-Ordner schreiben (`Name.teil`) und am Ende umbenennen. Halbe Ergebnisse beim Start löschen oder neu schreiben. Alternativ eine Merkdatei „fertig“ pro Postfach/Profil anlegen.
- **Sicherheit:** sicher

## Gering

### G1 – SMC-Zugriff ohne Sperre, Wettlauf mit Kernel-Treiber und zweitem Aufruf
- **Fundort:** `programme/akku-limit/smc-akku.c:65-88,122`, `programme/akku-limit/akku-limit-apply:11-15`
- **Was passiert:** `smc-akku` spricht die SMC-Ports direkt an (`ioperm`/`outb`) und geht dabei am Mutex des Kernel-Treibers `applesmc` vorbei. Nur mbpfan wird vorher angehalten. Andere Leser von `applesmc` (Sensor-Programme, Lichtsensor, Tastaturbeleuchtung) und ein zweites `akku-limit-apply` (Dienst nach dem Aufwachen und GUI gleichzeitig) laufen ungeschützt.
- **Wie es auftritt:** Selten. Dann vermischen sich zwei SMC-Übertragungen, das Setzen schlägt fehl oder es wird im ungünstigsten Fall ein falscher Wert geschrieben.
- **Behebung:** In `akku-limit-apply` mit `flock /run/akku-limit.lock` serialisieren. Prüfen, ob sich der Wert über den Kernel-Treiber setzen lässt (neuere Kernel/Module) statt über rohe Ports.
- **Sicherheit:** wahrscheinlich

### G2 – `akku-limit-apply` speichert überlange Zahlen ungeprüft
- **Fundort:** `programme/akku-limit/akku-limit-apply:5-7`
- **Was passiert:** Bei einer Zahl mit 20 oder mehr Stellen bricht `[ "$1" -lt 50 ]` in dash mit „out of range“ ab und liefert „falsch“. Die Bereichsprüfung greift dann nicht, und der Wert landet in `/etc/akku-limit.conf`. Das polkit-Recht `allow_active=yes` erlaubt jedem aktiven Benutzer den Aufruf ohne Passwort.
- **Wie es auftritt:** `pkexec akku-limit-apply 99999999999999999999`. `smc-akku` lehnt den Wert zwar ab, aber beim Start und nach jedem Aufwachen wird dann kein Limit mehr gesetzt. Die GUI zeigt „Limit: 80 %“ an, weil `saved_limit` auf 80 zurückfällt.
- **Behebung:** Länge begrenzen (`case "$1" in ?|??|100) ;; *) exit 1;; esac`) bzw. erst prüfen, dann schreiben. Für Konten ohne Admin-Rechte ggf. `auth_admin_keep` statt `yes`.
- **Sicherheit:** sicher

### G3 – Root-Helfer: Symlink-Schutz bei Kalender/Kontakten unvollständig
- **Fundort:** `programme/daten-uebernehmen/daten-uebernehmen:541-548` (Kontakte), `:678-693` und `:706-718` (Kalender), `:425-443` (`konto_name`), `:1146-1147` (bereits eingebundene Laufwerke)
- **Was passiert:** `ist_ordner`/`O_NOFOLLOW` prüfen nur die letzte Pfadkomponente. Kalender und Kontakte werden ohne `kop.sicher()` gelesen. Ist auf dem Mac-Laufwerk ein Zwischenordner (z. B. `Library`) ein Link mit absolutem Ziel, liest der als root laufende Helfer an dieser Stelle im Linux-System. Laufwerke, die schon (womöglich beschreibbar) eingebunden sind, übernimmt er ebenfalls als Quelle. Dort sind Wettläufe (Ordner gegen Link tauschen) möglich. Der Docstring verspricht: „Symbolische Links … werden nie verfolgt“.
- **Wie es auftritt:** Ein präpariertes Laufwerk oder ein HFS+-Stick des Benutzers selbst. Der Nutzen für einen Angreifer ist klein, weil nur Kalender- bzw. Adressbuch-Formate verwertet werden und ein Admin-Passwort nötig ist (`auth_admin_keep`: danach 5 Minuten ohne erneute Abfrage).
- **Behebung:** Auch in `kontakte_lesen`, `kalender_liste`/`kalender_kopieren` und `konto_name` `kop.sicher()` auf den Ordner anwenden. Bereits eingebundene Laufwerke nur annehmen, wenn sie `ro` sind, sonst selbst noch einmal `ro` einbinden.
- **Sicherheit:** sicher (zum Code); Ausnutzbarkeit gering

### G4 – Willkommenstour: Wettlauf beim Speichern von `extras.json` und Dock-Einträgen
- **Fundort:** `programme/willkommen/willkommen:42-45,88-98,298-310,856-880`
- **Was passiert:** Jeder Schalter startet einen eigenen Thread. Der Thread liest `extras.json`, ändert es und schreibt es ohne Sperre und nicht atomar zurück (`open("w")` leert die Datei zuerst). Dasselbe gilt für die Dock-Liste über `gsettings`. Ein gleichzeitig laufender `load_state` kann eine leere Datei lesen, `{}` annehmen und so alle anderen Einträge samt `_profil` überschreiben.
- **Wie es auftritt:** Mehrere Schalter schnell hintereinander umlegen, besonders während OnlyOffice minutenlang installiert. Danach zeigen Schalter falsche Zustände oder Dock-Symbole fehlen.
- **Behebung:** Eine `threading.Lock` um `set_extra`/`set_profil`. Atomar schreiben (Temp-Datei + `os.replace`). Für die Dock-Liste `ast.literal_eval` statt `eval` verwenden.
- **Sicherheit:** wahrscheinlich

### G5 – Toshy-Umgebungsvariablen werden nie importiert
- **Fundort:** `config/skel/.config/autostart/Toshy_Import_Vars.desktop:7` (Momentaufnahme; ins ISO kommt die Datei aus dem Referenz-Konto)
- **Was passiert:** `sh -c 'exec env sleep 3 && systemctl --user import-environment …'` ersetzt die Shell durch `sleep`, deshalb läuft `systemctl` nie.
- **Wie es auftritt:** Bei jeder Anmeldung. Die Toshy-Dienste bekommen `DISPLAY`/`XDG_SESSION_TYPE` nur, wenn andere Wege das abdecken (z. B. der Neustart der Dienste in `iso/erster-start.sh:15`).
- **Behebung:** `exec` entfernen: `sh -c 'sleep 3 && systemctl --user import-environment …'`. Die Datei im Referenz-Konto korrigieren und Toshy-Upstream prüfen.
- **Sicherheit:** sicher (Shell-Verhalten); Auswirkung: wahrscheinlich gering

### G6 – Kontrolle „Hinweise auf Referenz-Konto“ ist wirkungslos
- **Fundort:** `iso/bundle-sammeln.sh:61` und `:103`
- **Was passiert:** Zeile 61 ersetzt alle Vorkommen von `$S` im Skel vorher durch `@@HOME@@`. Die Prüfung in Zeile 103 kann persönliche Pfade (z. B. zuletzt geöffnete Dateien in einer xfce-Einstellung) deshalb nicht mehr finden und meldet immer etwa 0.
- **Wie es auftritt:** Landet künftig eine Einstellung mit persönlichem Pfad in der Positivliste, geht sie unbemerkt ins ISO.
- **Behebung:** Die Prüfung vor Zeile 57 laufen lassen bzw. zusätzlich nach `@@HOME@@/` + Dateinamen außerhalb von `.config`/`.local` suchen.
- **Sicherheit:** sicher

### G7 – Fehler beim Aktivieren der Dienste im ISO werden verschluckt
- **Fundort:** `iso/im-chroot.sh:54`
- **Was passiert:** `systemctl enable mac-tastatur.service akku-limit.service mbpfan.service touchegg.service ufw.service 2>/dev/null || true`. Fehlt eine Einheit (z. B. touchegg, wenn PPA und Paket fehlen), bricht `systemctl` mit Fehler ab. Ob die übrigen dann aktiviert sind, wird nicht geprüft, und es erscheint kein HINWEIS im Bauprotokoll.
- **Behebung:** Jeden Dienst einzeln aktivieren und bei Fehlschlag `HINWEIS:` ausgeben (passt zur bestehenden `grep HINWEIS`-Auswertung).
- **Sicherheit:** wahrscheinlich

### G8 – ISO-Bau scheitert spät, wenn eine Startmenü-Datei fehlt
- **Fundort:** `iso/iso-bauen.sh:66-70` und `:82-90`
- **Was passiert:** Fehlt `grub.cfg`, `loopback.cfg` oder `isolinux/live.cfg`, gibt das Skript nur einen HINWEIS aus. Die `-map`-Anweisungen in Schritt 6 verweisen aber trotzdem auf die fehlende Datei. Nach 45–90 Minuten scheitert dann `xorriso`.
- **Behebung:** `-map` nur für vorhandene Dateien hinzufügen oder schon in Schritt 2 abbrechen.
- **Sicherheit:** wahrscheinlich

### G9 – Abbruch mit Strg+C lässt Bind-Mounts im Bauordner zurück
- **Fundort:** `iso/iso-bauen.sh:25,48`
- **Was passiert:** `trap … EXIT` läuft in dash nicht, wenn ein Signal das Skript beendet. Nach Strg+C in Schritt 4 bleiben `/dev`, `/proc`, `/sys` und `/run` in `/var/tmp/boskoop-bau/root` eingebunden. Der nächste Lauf räumt zwar zuerst auf. Ein händisches `sudo rm -rf /var/tmp/boskoop-bau` würde dagegen Dateien in `/dev` und `/run` des Bau-Rechners löschen.
- **Behebung:** `trap 'aufraeumen; exit 1' INT TERM HUP` ergänzen. In den Zeilen 31 und 93 `rm -rf --one-file-system` verwenden.
- **Sicherheit:** wahrscheinlich

### G10 – HDD-Erkennung versagt bei LUKS/LVM/btrfs
- **Fundort:** `iso/bundle-sammeln.sh:238-243` (`/usr/local/sbin/ist-hdd`), ähnlich `programme/willkommen/willkommen:380-387`
- **Was passiert:** `findmnt -o SOURCE /` liefert bei Verschlüsselung `/dev/mapper/…` und bei btrfs `…[/@]`. `lsblk -o PKNAME` liefert dann die Partition bzw. nichts, und `/sys/block/<partition>` gibt es nicht.
- **Wie es auftritt:** Installation mit „Festplatte verschlüsseln“ auf einem alten MacBook mit HDD. preload startet nicht, und die Willkommenstour hält die HDD für eine SSD (Empfehlung „voll“).
- **Behebung:** Mit `lsblk -s -no NAME,TYPE,ROTA` bis zum Datenträger (`TYPE=disk`) hochgehen.
- **Sicherheit:** wahrscheinlich

### G11 – Abhängigkeiten: eingefrorene Toshy-Umgebung, Fremd-PPAs
- **Fundort:** `iso/im-chroot.sh:12-14,32`, `iso/bundle-sammeln.sh:21` (Toshy samt Python-`.venv` aus dem Referenz-Konto nach `/etc/skel`)
- **Was passiert:** Jedes neue Konto bekommt eine Kopie der Toshy-Python-Umgebung vom Bautag. Diese Pakete bekommen nie Sicherheitsupdates über apt. Drei Fremd-PPAs (touchegg, keepassxc, ulauncher) bleiben dauerhaft als root-vertrauenswürdige Paketquellen eingetragen.
- **Behebung:** Toshy-Version und venv-Inhalt im Bauprotokoll festhalten. Einen Update-Weg dokumentieren (Toshy-Updater) oder die venv systemweit ablegen. Prüfen, ob die Mint-/Ubuntu-Pakete für touchegg und keepassxc reichen, und die PPAs dann weglassen.
- **Sicherheit:** sicher (Befund), Risiko abhängig von Toshy-Abhängigkeiten

### G12 – Doku-Widersprüche
- **Fundort:** `docs/ANLEITUNG.md:3` („ca. 2011–2015“) gegenüber `README.md:5` („ca. 2009–2015“). `docs/ANLEITUNG.md:29` nennt „Start Linux Mint“, `iso/iso-bauen.sh:68` benennt den Eintrag aber in „Start boskoop“ um. `README.md` beschrieb `config/` als Quelle des ISOs, tatsächlich kommt `skel` aus dem Referenz-Konto (in README korrigiert).
- **Behebung:** ANLEITUNG angleichen (nicht Teil dieser Durchsicht, nur README/CLAUDE.md wurden geändert).
- **Sicherheit:** sicher

---

## Nicht geprüft / Grenzen

- Nichts gebaut oder ausgeführt. Ob das ISO tatsächlich bootet und alle Pakete/PPAs/Flatpaks in Mint 22.3 verfügbar sind, ist ungeprüft.
- `smc-akku.c` nur gegen das bekannte Protokoll aus `drivers/hwmon/applesmc.c` gelesen, nicht auf echter Hardware geprüft.
- Die Willkommenstour enthält sehr lange eingebettete Zeilen (Grafiken/SVG/CSS, ca. Zeilen 467–820 und 943–1077). Diese wurden nur stichprobenartig gelesen, die Seitenaufbau-Funktionen nicht vollständig.
- GUI-Teile des Umzugsassistenten (Zeilen 1668–1760, Vorschaumodus 1891–1957) nur überflogen.
- Toshy selbst, die WhiteSur-Themes und alles, was erst beim Bau aus dem Referenz-Konto kommt (`~/.config/xfce4`, `.config/toshy`, `.local/bin/toshy-*`), liegt nicht im Repo und ist daher nicht geprüft. `config/skel` ist nur eine Momentaufnahme.
- Bilder (`docs/bilder`, `iso/*.png`, `*.svg`) und `extras/ascii/*.ans` nicht inhaltlich geprüft.
- Versionsstände der Abhängigkeiten (CVE-Abgleich) waren ohne Paketlisten bzw. Internet nicht möglich.
- Das Nutzungslimit (`get_usage`) ließ sich in dieser Sitzung nicht abfragen (Werkzeug nicht verfügbar).
