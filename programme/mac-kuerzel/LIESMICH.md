# Mac-Kürzel in Menüs / Mac shortcuts in menus

**Deutsch:** Ein kleines GTK-3-Modul (`mac-kuerzel.c`) ändert, wie Programme ihre Tastenkürzel in Menüs anzeigen: `⇧⌘S` statt `Umschalt+Strg+S`, `⌥` statt `Alt`. Toshy gibt die Cmd-Taste als Strg weiter, darum stimmt das angezeigte ⌘-Kürzel. Gilt für alle GTK-3-Programme (Finder/Thunar, Textbearbeitung, Einstellungen …) und die Menüleiste oben. Firefox, Chrome und LibreOffice zeichnen ihre Menüs selbst und zeigen weiter „Strg“.

- Geladen über die Einstellung `/Gtk/Modules` (xsettings) jedes Kontos.
- Bestehende Installation, alle Konten: `sudo sh programme/mac-kuerzel/einrichten.sh` (baut das Modul mit gcc und libgtk-3-dev); zurück: `zurueck.sh`.
- ISO: `iso/bundle-sammeln.sh` baut das Modul und trägt es in /etc/skel ein.
- Updatefest: Die Datei `…/gtk-3.0/modules/libmac-kuerzel.so` gehört keinem Paket; die Schnittstelle von GTK 3 ändert sich nicht mehr.

**English:** A tiny GTK 3 module shows menu shortcuts the Mac way (`⇧⌘S` instead of `Shift+Ctrl+S`). Toshy sends Cmd as Ctrl, so the shown ⌘ shortcut is right. Install for all accounts: `sudo sh programme/mac-kuerzel/einrichten.sh`.
