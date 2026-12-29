# „Teilen“ im Rechtsklick (wie am Mac)

Rechtsklick auf Dateien oder Ordner in der Spürnase oder auf dem Schreibtisch, dann **Teilen**:

| Eintrag | Was geschieht |
|---|---|
| **Mail** | Neue E-Mail in Thunderbird, die Dateien hängen schon dran. Ordner werden vorher zu einer .zip. |
| **Brieftaube** | LocalSend öffnet sich mit den Dateien, Gerät antippen. |
| **iPhone (QR-Code)** | Fenster „Mit dem iPhone teilen“ (`programme/brieftaube`), ohne App am iPhone. Ordner als .zip. |

Kein Umbau an Thunar: Es sind „Benutzerdefinierte Aktionen“ mit Untermenü (Bearbeiten › Benutzerdefinierte Aktionen), eingetragen von `mac-gewohnheiten/localsend-aktion.py`. Bestehende Konten: Nachrüst-Schritt `99-teilen-menue.sh`; Konten ohne Brieftaube im Rechtsklick (Kinder) bleiben unverändert.

Thunars eigenes „Senden an“ bleibt für USB-Sticks, Schreibtisch und Bluetooth. Sein „E-Mail-Empfänger“ fragt bei Dateien über 200 KB jedes Mal, ob er komprimieren soll, und scheitert an Dateinamen mit Komma („existiert nicht“, mit Thunderbird 140 geprüft); `thunar-sendto-email.desktop` ersetzt ihn durch denselben Weg wie oben (auch im Knopf „Teilen“ der Symbolleiste).

Prüfen: `python3 programme/teilen/pruefen.py`

**English:** “Share” in the right-click menu: Mail (attachments in Thunderbird), Carrier Pigeon (LocalSend) and iPhone (QR code). Built with Thunar's own custom actions, no patch.
