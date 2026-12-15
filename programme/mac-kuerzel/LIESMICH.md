# Mac-Kürzel in Menüs / Mac shortcuts in menus

**Deutsch:** Ein kleines GTK-3-Modul (`mac-kuerzel.c`) ändert, wie Programme ihre Tastenkürzel in Menüs anzeigen: `⇧⌘S` statt `Umschalt+Strg+S`, `⌥` statt `Alt`. Toshy gibt die Cmd-Taste als Strg weiter, darum stimmt das angezeigte ⌘-Kürzel. Gilt für alle GTK-3-Programme (Finder/Thunar, Textbearbeitung, Einstellungen …) und die Menüleiste oben. Firefox, Chrome und LibreOffice zeichnen ihre Menüs selbst und zeigen weiter „Strg“.

<<<<<<< HEAD
- Außerdem wie am Mac: Scrollen über Schiebereglern, Auswahllisten und Zahlenfeldern verstellt sie nicht, die Seite darunter scrollt weiter (Bildlaufleisten bleiben normal). Zurück zum alten Verhalten: Systemeinstellungen > Trackpad (oder Maus) > „Auf Reglern und Auswahllisten scrollen“; das legt `~/.config/boskoop/regler-scrollen` an und gilt sofort.
- Schalter (GtkSwitch) einfarbig wie am Mac statt mit dem Farbverlauf von WhiteSur: an = Akzentfarbe, aus = grau, weicher Farbwechsel (aus bei „Bewegung reduzieren“). Eigene CSS-Regeln mit Vorrang SETTINGS: über dem Thema, unter Programm-CSS und `~/.config/gtk-3.0/gtk.css`.
=======
- Außerdem wie am Mac: Scrollen über Schiebereglern, Auswahllisten und Zahlenfeldern verstellt sie nicht, die Seite darunter scrollt weiter (Bildlaufleisten bleiben normal). Zurück zum alten Verhalten: Systemeinstellungen > Trackpad (oder Maus) > „Auf Reglern und Auswahllisten scrollen“; das legt `~/.config/boskoop/regler-scrollen` an und gilt sofort. Beim Scrollen mit dem Trackpad bleibt außerdem der normale Zeiger (GTK zeigt sonst ein Kreuz, das über Reglern flackert).
>>>>>>> origin/main
- Geladen über die Einstellung `/Gtk/Modules` (xsettings) jedes Kontos.
- Bestehende Installation, alle Konten: `sudo sh programme/mac-kuerzel/einrichten.sh` (baut das Modul mit gcc und libgtk-3-dev); zurück: `zurueck.sh`.
- ISO: `iso/bundle-sammeln.sh` baut das Modul und trägt es in /etc/skel ein.
- Updatefest: Die Datei `…/gtk-3.0/modules/libmac-kuerzel.so` gehört keinem Paket; die Schnittstelle von GTK 3 ändert sich nicht mehr.

<<<<<<< HEAD
**English:** A tiny GTK 3 module shows menu shortcuts the Mac way (`⇧⌘S` instead of `Shift+Ctrl+S`). Toshy sends Cmd as Ctrl, so the shown ⌘ shortcut is right. It also stops scrolling from changing sliders, pop-up menus and number fields, like on a Mac (the page keeps scrolling); System Settings > Trackpad > "Scroll on sliders and pop-up menus" (file `~/.config/boskoop/regler-scrollen`) brings back the old behaviour. Switches are drawn in one flat colour (accent when on, grey when off) instead of WhiteSur's gradient. Install for all accounts: `sudo sh programme/mac-kuerzel/einrichten.sh`.
=======
**English:** A tiny GTK 3 module shows menu shortcuts the Mac way (`⇧⌘S` instead of `Shift+Ctrl+S`). Toshy sends Cmd as Ctrl, so the shown ⌘ shortcut is right. It also stops scrolling from changing sliders, pop-up menus and number fields, like on a Mac (the page keeps scrolling); System Settings > Trackpad > "Scroll on sliders and pop-up menus" (file `~/.config/boskoop/regler-scrollen`) brings back the old behaviour. Install for all accounts: `sudo sh programme/mac-kuerzel/einrichten.sh`.
>>>>>>> origin/main
