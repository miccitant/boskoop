# Papierkorb im Dock

Wie am Mac sitzt der Papierkorb ganz rechts im Dock:

- Symbol zeigt, ob der Papierkorb leer oder voll ist
- Dateien darauf ziehen legt sie in den Papierkorb
- Klick öffnet den Papierkorb im Finder
- Rechtsklick: Papierkorb leeren

Das ist Plank's eingebautes Papierkorb-Docklet (`docklet://trash`), kein eigenes Programm.
Die Texte kommen von Plank selbst und sind auf Deutsch und Englisch übersetzt.
Das Symbol kommt aus dem Symbol-Thema (WhiteSur), keine Apple-Grafik.

Neue Konten bekommen ihn über das ISO (`iso/bundle-sammeln.sh`).
Vorhandene Konten: `sudo sh einrichten.sh` (alle Konten, auch angemeldete).
Rückgängig: `sudo sh zurueck.sh`.

---

**Trash in the dock (EN):** like on a Mac, the trash sits at the right end of the dock: shows
empty/full, drop files on it, click opens it, right-click empties it. Uses Plank's built-in trash
docklet; Plank's own texts are translated. `sudo sh einrichten.sh` adds it for all existing accounts.
