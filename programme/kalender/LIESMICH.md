# Kalender

boskoops eigener Kalender. Er löst den Kalender in Thunderbird ab; Mail und Kontakte bleiben dort.
Befehl und Symbolname: `boskoop-kalender`.

**Warum ein eigener?** Vorher geprüft: Der Kalender in Thunderbird ist nur ein Reiter im Mailprogramm und braucht den
ganzen Thunderbird im Speicher. GNOME Kalender (GTK 4, libadwaita) sieht hier fremd aus und kennt weder Aufgaben noch
Abos mit eigener Einstellung noch Erinnerungen, die man umstellen kann. Der Kalender in der Xfce-Uhr zeigt nur Tage an.

**Was nicht neu gebaut wurde:** das Speichern, Abgleichen und Anmelden. Das macht der **Evolution-Data-Server** (EDS), der
bei Mint schon dabei ist und seit Jahren CalDAV, Google und Offline-Betrieb beherrscht. Neu ist nur die Oberfläche.
Alles, was hier eingetragen wird, sehen auch andere Programme, die EDS benutzen.

## Was er kann

- **Ansichten:** Tag, mehrere Tage, Woche, Monat (endlos rollbar), Jahr, Liste, Aufgaben. Jede lässt sich ausblenden.
- **Schnell eintragen (⌘N):** „Mittagessen mit Anna Freitag 12–13 Uhr im Café“ oder „Yoga jeden Montag 18 Uhr“, deutsch und
  englisch, mit Vorschau im Kalender. Ziehen im Raster legt an, verschiebt, verlängert; mit ⌥ entsteht eine Kopie.
- **Serien** nach allen gängigen Regeln, Ändern und Löschen für einen, alle künftigen oder die ganze Serie.
- **Aufgaben** mit Datum, Priorität und Serien, auch im Kalender abhakbar.
- Erinnerungen, Einladungen (zusagen, ablehnen), Videolinks („Beitreten“), Anfahrt, Zeitzonen, Kategorien, Privat.
- **Feiertage** für 246 Länder und Gebiete ohne Internet, **Schulferien** über openholidaysapi.org, **Geburtstage** aus den Kontakten.
- Kalendersätze (Auswahl merken), Suchen, Widerrufen, Drucken und PDF, `.ics` öffnen und sichern, `webcal:`-Links.
- **Termine aus Thunderbird übernehmen**, samt CalDAV-Konten (das Passwort wird einmal neu eingegeben).

## Woher die Termine kommen

| Anbieter | Weg |
|---|---|
| iCloud | CalDAV mit App-Passwort, Anleitung im Assistenten, Passwort wird aus der Zwischenablage eingesetzt. Erinnerungen gibt Apple nicht heraus; die leeren Listen mit ⚠️ blendet die App aus |
| Google | Online-Konten des Systems (`gnome-online-accounts-gtk`), Anmeldung im Browser |
| Microsoft 365, Outlook.com | EWS über das kleine Paket `boskoop-microsoft-konten` (Abgleichteile aus Ubuntus `evolution-ews`, ohne Evolution selbst); sonst „Nur ansehen“ mit dem veröffentlichten ICS-Link |
| Nextcloud | Anmeldung im Browser (Login Flow v2) oder Benutzername und Passwort |
| GMX, WEB.DE, Posteo, mailbox.org, Fastmail … | CalDAV, Server wird aus der Mailadresse gefunden |
| Abos | `.ics`- und `webcal:`-Links |

**Ehrlich:** CalDAV und Abos sind gegen einen echten Testserver (Radicale) geprüft. Mit echten Konten bei Apple, Google und
Microsoft ist es noch **nicht** geprüft, ebenso nicht das Laden der Schulferien aus dem Netz und der Lauf auf einem echten Mac.

## Hintergrunddienst

`boskoop-kalender-dienst` (rund 28 MB) meldet Erinnerungen und schreibt `~/.cache/boskoop/kalender/termine.json` für die
Widgets im Fensterbrett. Beim Anmelden startet er nur, wenn der Kalender benutzt wird. Die Meldungen von EDS selbst sind
dafür abgeschaltet (`autostart-evolution-alarm-aus.desktop`), sonst käme jede doppelt.

Befehle: `boskoop-kalender [--tag JJJJ-MM-TT|heute] [--termin ID] [--neu] [--erledigt ID] [--schnell "Text"] [--konto]
[--einstellungen] [Datei.ics|webcal:…]`

Einstellungen: `~/.config/boskoop/kalender.json`. Passwörter liegen im Schlüsselbund, nie in dieser Datei.

## Aufbau

| Datei | Zweck |
|---|---|
| `kalender/app.py`, `fenster.py`, `seite.py` | Programm, Menüs, Tasten, Fenster, Seitenleiste |
| `kalender/flaeche.py`, `tage.py`, `monat.py`, `jahr.py`, `liste.py` | die Ansichten; `malen.py` und `anordnen.py` helfen |
| `kalender/editor.py`, `karte.py`, `felder.py`, `schnellfeld.py` | Termin bearbeiten, ansehen, schnell eintragen |
| `kalender/daten.py` | Verbindung zu EDS: lesen, schreiben, Serien, Widerrufen |
| `kalender/ical.py`, `regel.py`, `schnell.py`, `text.py` | Datenformat, Wiederholungen, Texterkennung; ohne GTK |
| `kalender/zugang.py`, `konten.py`, `umzug.py`, `hinein.py` | Anbieter finden, Assistent, Thunderbird, Import |
| `kalender/dienst.py` | Hintergrunddienst |
| `kalender/einst.py`, `einstellfenster.py` | Einstellungen |
| `daten/feiertage.zip`, `quelle/feiertage-machen.py` | Feiertage bis 2040 aus python-holidays (MIT) und wie man sie neu erzeugt |
| `pruefen.py` | Tests ohne Mac: `python3 pruefen.py [kern] [daten] [server] [umzug] [dienst] [fenster]` |

**English:** boskoop's own calendar, replacing the one inside Thunderbird. Storage, sync and sign-in come from Evolution Data
Server, which Mint already ships; only the interface is new. Supports iCloud, Google, Microsoft, Nextcloud, any CalDAV
server, subscribed links and .ics files. Not yet tested with real Apple, Google and Microsoft accounts, with live school
holiday data or on a real Mac.
