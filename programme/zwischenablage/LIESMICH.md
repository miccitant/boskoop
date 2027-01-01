# Gemeinsame Zwischenablage (wie „Allgemeine Zwischenablage“ am Mac)

Auf einem Gerät kopieren, auf dem anderen einsetzen, nur zwischen gekoppelten Geräten im selben Netz.
**Systemeinstellungen › Allgemein › Teilen › Gemeinsame Zwischenablage**

Zuerst geprüft, was es schon gibt: Die Arbeit macht **KDE Connect** (Mint-Paketquelle, verschlüsselt, nur nach dem
Koppeln). Es gleicht Text zwischen zwei Linux-Rechnern von selbst ab. Xfce und LocalSend können das nicht.
boskoop ergänzt nur:

- Laden, Koppeln und Ein/Aus pro Gerät in den Systemeinstellungen, ohne KDE Connect selbst zu öffnen.
- **Kopierte Passwörter bleiben auf dem Gerät.** KeePassXC kennzeichnet sie; KDE Connect hat dafür eine Einstellung
  je Gerät (`sendPassword`), die ab Werk auf „mitschicken“ steht. `boskoop-zwischenablage.path` (systemd, kein
  laufendes Programm) setzt sie nach jedem Koppeln auf „nicht mitschicken“. Wer es in KDE Connect selbst anders
  wählt, behält seine Wahl. Programme, die Passwörter nicht kennzeichnen (Browser), kann niemand erkennen.

| Gerät | Empfangen | Senden |
|---|---|---|
| boskoop | von selbst | von selbst |
| iPhone, iPad | wenn die App „KDE Connect“ offen ist | Doppeltippen auf die Rückseite (siehe unten), sonst in der App „Push Local Clipboard“ |
| macOS | von selbst, mit KDE Connect für macOS | von selbst (Programm schaut jede Sekunde nach) |

Apple lässt am iPhone keine App im Hintergrund an die Zwischenablage. Nur Text; Bilder kann die Fassung in Mint noch nicht.

## Vom iPhone mit Doppeltippen, ohne App

iOS hält die App von KDE Connect im Hintergrund an. Apples Kurzbefehle dürfen die Zwischenablage aber lesen und lassen
sich auf „Auf Rückseite tippen“ legen. Einrichten: **Systemeinstellungen › Allgemein › Teilen › Vom iPhone mit
Doppeltippen**, QR-Code scannen, vier Schritte.

- `boskoop-iphone-kopieren` nimmt den Text an. Es läuft nichts mit: systemd wartet am Port 53319 (erst nach dem
  Einrichten) und startet das Programm bei Bedarf, zehn Sekunden später endet es. Nur im Zuhause-Netz, nur mit dem Schlüssel
  in der Adresse, nur hineinlegen, nie auslesen. Übertragen wird unverschlüsselt (HTTP), darum nicht für Passwörter.
- `kurzbefehl-de.shortcut`, `kurzbefehl-en.shortcut`: der Kurzbefehl, signiert mit `shortcuts sign --mode anyone`
  (nur an einem Mac möglich). Quelle: `kurzbefehl-bauen.py`. Adresse und Schlüssel stehen nicht darin.
- Fertige Programme wie Velocity Bridge machen es ähnlich, laufen aber dauernd mit.

Prüfen: `python3 programme/zwischenablage/pruefen-iphone.py`, und `sudo sh programme/zwischenablage/pruefen.sh` (zwei getrennte Netze auf einem Rechner, beide mit echtem KDE Connect)

**English:** Shared clipboard between paired devices, done by KDE Connect. boskoop adds installing, pairing and a
switch per device in System Settings › General › Sharing, and keeps passwords copied from KeePassXC on the device
unless you chose otherwise in KDE Connect. iPhone: the app has to be open to receive; to send,
double-tap the back of the iPhone (a shortcut posts the text to a socket-activated receiver, home network only, key required).
