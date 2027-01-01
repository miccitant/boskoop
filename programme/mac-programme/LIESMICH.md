# Mac-Programme / Mac apps

Ersatz für die Apple-Programme, die Mac-Umsteiger jeden Tag benutzen. Sparsam (läuft mit 4 GB RAM), nur freie Programme, keine Apple-Grafiken. Allgemeine Wörter (Vorschau, Fotos, Mail, Kalender) werden als Namen verwendet; Apple-Produktnamen (Pages, Keynote, Aktivitätsanzeige …) stehen nur als Suchwörter drin, damit Spotlight (⌘ Leertaste) sie findet.

| Am Mac | in boskoop |
|---|---|
| Vorschau | **Vorschau** (Xreader): PDFs ansehen, markieren, Formulare ausfüllen. Bilder öffnet der Bildbetrachter (Xviewer). Dazu **PDF-Seiten** (PDF Arranger): Seiten ziehen, drehen, löschen, PDFs zusammenfügen. **Unterschreiben**: Xournal++ (Rechtsklick auf ein PDF im Finder) |
| Fotos | **Fotos** (Shotwell): Mediathek nach Datum, Alben, Import vom iPhone |
| Kalender | **Kalender**, eigenes Programm (`programme/kalender`) |
| Mail, Kontakte | **Mail**, **Kontakte**: beide in Thunderbird, auch mit dem iCloud-Konto. Anleitung: Programm **Mit iPhone abgleichen (iCloud)** |
| Notizen, Erinnerungen, Fotos, iCloud Drive | **iCloud Notizen**, **iCloud Erinnerungen**, **iCloud Fotos**, **iCloud Drive**: iCloud im eigenen Fenster (bei Chrome ohne Adressleiste). Für Notizen nur auf diesem Rechner: **Zettelkasten** (`../notizen`), kurze Klebezettel: **Notizen** (Sticky) |
| Nachrichten | **Flaschenpost** (`../nachrichten`): SMS und iMessage vom iPhone über Bluetooth |
| Pages, Numbers, Keynote | LibreOffice Writer, Calc, Impress mit Mac-Symbolen (Sukapura). Öffnet auch .pages-, .numbers- und .key-Dateien |
| Aktivitätsanzeige | Taskmanager (auch unter „Aktivitätsanzeige“ und „Sofort beenden“ zu finden) |
| Festplattendienstprogramm | Laufwerke (GNOME Disks) |
| Systemeinstellungen | **Systemeinstellungen** (Xfce-Einstellungen) |
| App Store | Anwendungsverwaltung (auch unter „App Store“ zu finden) |

Nicht ersetzbar: Nachrichten (iMessage) und FaceTime, weil Apple sie nur auf eigenen Geräten erlaubt.

## Einrichten

```
sudo sh programme/mac-programme/einrichten.sh
sudo OHNE_ICLOUD="kind1 kind2" sh programme/mac-programme/einrichten.sh   # in diesen Konten keine iCloud-Einträge
sudo sh programme/mac-programme/zurueck.sh                               # rückgängig
```

- `boskoop-mac-namen` legt angepasste Kopien der Programm-Einträge in `/usr/local/share/applications` an und frischt sie nach jedem Paket-Update auf (`/etc/apt/apt.conf.d/99boskoop-mac-namen`).
- Thunderbird: Nachricht rechts neben der Liste wie in Apple Mail (`/usr/lib/thunderbird/defaults/pref/boskoop.js`). Kalender-Einladungen (.ics) öffnen im Kalender (`programme/kalender/mimeapps.list`).
- LibreOffice: Symbolstil Sukapura (`/usr/lib/libreoffice/share/registry/boskoop.xcd`, pro Konto hell/dunkel passend zum Thema, nur wenn das Konto noch keinen Stil gewählt hat).

---

**English:** Replacements for the Apple apps Mac switchers use every day: Preview (Xreader, plus PDF Pages and Xournal++ for signing), Photos (Shotwell), Calendar (own app, `programme/kalender`), Mail/Contacts (Thunderbird, works with iCloud; see “Sync with iPhone (iCloud)”), iCloud Notes/Reminders/Photos/Drive in their own window, LibreOffice with Mac-style icons for Pages/Numbers/Keynote, and Spotlight keywords for Activity Monitor, Disk Utility, System Settings and App Store. Generic words are used as names; Apple product names only as search keywords. Install with `sudo sh programme/mac-programme/einrichten.sh`, undo with `zurueck.sh`.
