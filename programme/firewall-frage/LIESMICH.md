# Firewall fragt nach, wie am Mac

Am Mac fragt die Firewall: „Soll das Programm … eingehende Netzwerkverbindungen akzeptieren?“ Die Firewall von
Linux Mint (ufw, Oberfläche gufw) kennt keine Programme, nur Ports, und weist still ab. Auch OpenSnitch hilft
nicht: es fragt nur bei ausgehenden Verbindungen und braucht viel Speicher. Deshalb zwei kleine Programme:

- `boskoop-firewall-frage` (Autostart, nur für Administratoren) liest mit, was die Firewall abweist
  (`UFW BLOCK` im Kernel-Protokoll, `journalctl -k`). Es fragt **nur**, wenn die Verbindung aus dem lokalen Netz kommt,
  ein Programm dieses Kontos wirklich auf dem Port wartet (`ss -lnptu`) und für das Programm noch nichts
  entschieden ist. Fremde Zugriffsversuche, Systemdienste und Ports, auf denen nichts wartet, stören nie.
  Ist ein Programm erlaubt und wartet später auf einem neuen Port, kommt der still dazu. Erlaubt ist genau
  das Programm, nach dem gefragt wurde: die Liste merkt sich, wo es liegt (`pfad`, bei Flatpaks die App-ID,
  bei einer AppImage die Datei, bei Skripten das Skript). Ein anderes Programm mit gleichem Namen wird eigens
  gefragt und bekommt seine eigene Zeile. Das gilt auch für ein Programm, das so heißt wie eine feste Freigabe.
  UDP-Ports aus dem Zufallsbereich des Kerns (meist 32768–60999) gibt boskoop nur frei, wenn genau dort etwas ankam: Spotify & Co. öffnen viele davon nur für eigene ausgehende Anfragen (am MintBook 2026-12-24 bemerkt).
- `boskoop-firewall` (root, per pkexec; Administratoren in ihrer aktiven Sitzung ohne Passwort) hält die Liste in
  `/etc/boskoop/firewall-freigaben.json` und setzt die ufw-Regeln, **nur für das lokale Netz**
  (192.168.0.0/16, 172.16.0.0/12, 10.0.0.0/8), Kommentar `boskoop <Name>`. Angaben prüft er als Ganzes
  (`fullmatch`), und was in der Liste steht, geht beim Laden noch einmal durch dieselbe Prüfung.

Die festen Freigaben, die boskoop mitbringt (KDE Connect, Brieftaube, Brieftaube iPhone, AirPlay), stehen in
derselben Liste. `postinst` ruft `boskoop-firewall vorgaben`: neue Vorgaben kommen an, eine abgeschaltete bleibt
bei Updates aus.

Ein- und ausschalten pro Programm: **Systemeinstellungen › Datenschutz & Sicherheit › Was Programme dürfen ›
Eingehende Verbindungen**. Dort lässt sich auch das Nachfragen abschalten (`~/.config/boskoop/firewall-frage.conf`,
`fragen=0`). Abgelehnte Programme stehen dort als „Gesperrt“ und werden nicht wieder gefragt.

## Nur im Zuhause-Netz

Freigaben gelten nur in Netzen, die als **Zuhause** gemerkt sind. In einem fremden WLAN (Café, Hotel, Zug) bleiben
KDE Connect, Brieftaube, AirPlay und alle erlaubten Programme zu, bis jemand das Netz mit einem Klick als Zuhause merkt.

Zuerst geprüft, was es schon gibt: ufw kennt nur Adressen und Schnittstellen, keine Netze. Gufw-Profile schaltet man
von Hand, und sie ersetzen alle Regeln. Zonen je Verbindung (`connection.zone`) wirken nur mit firewalld, das ufw
ersetzen würde. Deshalb:

- `50-boskoop-firewall` (NetworkManager-Dispatcher, auch in `pre-up.d` und `pre-down.d`) ruft beim Verbinden und
  Trennen `boskoop-firewall netz`. Ein fremdes WLAN ist so schon zu, bevor es verbunden ist.
- Die ufw-Regeln gelten nur auf der Schnittstelle, die gerade mit einem Zuhause-Netz verbunden ist
  (`ufw allow in on wlp3s0 from 192.168.0.0/16 …`). Welche das gerade sind, steht in der Liste unter `geraete`.
- Ein Netz ist eine NetworkManager-Verbindung (UUID, Liste `zuhause`). Nur WLAN und Kabel (auch iPhone per USB)
  können Zuhause sein, VPN und Mobilfunk nie. `boskoop-firewall zuhause UUID` / `unterwegs UUID`.
- Kommt ein Gerät in einem fremden Netz zu einem erlaubten Programm nicht durch, zeigt `boskoop-firewall-frage`
  einen Hinweis statt einer Frage: „Als Zuhause merken“ oder „Nicht zu Hause“ (dann kein Hinweis mehr für dieses
  Netz, `fremd=` in `firewall-frage.conf`).
- Schalter je Netz: Systemeinstellungen › Datenschutz & Sicherheit › Eingehende Verbindungen › Zuhause-Netze
  (gerade verbundene Netze und gemerkte Zuhause).
- Nach dem Update von einer Version ohne Zuhause-Netze: die alten Regeln (galten in jedem Netz) gehen weg, das
  gerade verbundene Netz gilt als Zuhause (die Freigaben gingen dort ja schon), mit einem einmaligen Hinweis und
  „Ändern …“. War der Mac beim Update offline, gilt das erste Netz danach. Eine frische Installation hat noch kein
  Zuhause: das erste Mal, wenn das iPhone durchwill, kommt der Hinweis.

Aus dem Internet kommt bei boskoop nie etwas durch.

Grenzen: Das Kernel-Protokoll lesen dürfen Konten in der Gruppe `adm` (das erste Konto unter Mint). Nur IPv4.
ufw protokolliert Abgewiesenes nur mit `ufw logging low` oder höher (Vorgabe von Mint).

## Prüfen

`sh programme/firewall-frage/pruefen.sh` (ohne echte Firewall: ufw wird durch ein Mitschreib-Skript ersetzt).

**English:** boskoop asks, like macOS, whether an app may accept incoming connections from the local network, but
only when an app of yours really waits on the blocked port. Per-app switches in System Settings › Privacy &
Security › Incoming Connections; boskoop's built-in rules (KDE Connect, LocalSend, AirPlay) are in the same list
and stay off after updates once switched off. All of this only applies on networks marked as home: on a
new Wi-Fi everything stays closed until you mark it with one click (a notice offers it when a device can't get
through); switches per network under Home networks. Nothing ever gets through from the internet.
