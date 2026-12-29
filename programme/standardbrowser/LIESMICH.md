# Links im eingestellten Browser öffnen

Der Standardbrowser steht unter Linux an zwei Stellen: Xfce merkt ihn sich in `~/.config/xfce4/helpers.rc` (dorthin
schreiben die Systemeinstellungen und Chrome/Brave über `xdg-settings`), GTK-Programme fragen dagegen
`mimeapps.list`. Stand dort nichts, öffneten Kalender, Lupe, Widgets, Thunderbird und andere immer Firefox, auch wenn
Brave eingestellt war.

**Lösung:** `mimeapps.list` verweist für `http` und `https` auf `xfce4-web-browser.desktop`. Das ist Xfces eigener Eintrag,
der den Browser aus `helpers.rc` startet; genauso macht es Xfces Fenster „Standardanwendungen“. Damit gibt es nur noch
eine Stelle. `paket/postinst` trägt das in `/etc/xdg/mimeapps.list` ein. Wählt man in den Systemeinstellungen einen Browser,
fallen ältere eigene Einträge für `http`/`https` in `~/.config/mimeapps.list` weg.

`boskoop-standardbrowser.js` → `/usr/lib/firefox/defaults/pref/`: Firefox fragt nicht bei jedem Start, ob es Standard werden soll.

Test: `python3 programme/standardbrowser/pruefen.py` (braucht `exo-utils` und `xfce4-settings`).

**English:** GTK apps ignored the browser chosen in Xfce and always opened Firefox. http/https now go through Xfce's own
"Web Browser" launcher, so there is a single setting.
