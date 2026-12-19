# Browser mit boskoop-Titelleiste

Chrome, Chromium und Brave zeichnen unter Linux eigene Fensterknöpfe. Der Fenstermanager sieht dann den Klick auf
den roten Knopf nicht, und der Browser beendet sich, statt wie am Mac weiterzulaufen
(`programme/fenster-genie/nur-zu.patch`). Darum bekommen sie die boskoop-Titelleiste mit der Ampel
(Michaels Entscheidung, 2026-12-18).

`boskoop-browser-titelleiste` läuft bei jeder Anmeldung kurz (Autostart) und setzt in jedem Profil
(`Default`, `Profile N`) genau einmal `browser.custom_chrome_frame` auf `false`. Wer im Browser unter
Darstellung „Titelleiste und Rahmen des Systems verwenden“ wieder ausschaltet, behält das: erledigte Profile stehen
in `~/.config/boskoop/browser-titelleiste`. Läuft der Browser gerade, wird er erst beim nächsten Anmelden
angepasst. Ist der Browser installiert, aber noch nie gestartet, wird das erste Profil gleich mit der
Titelleiste angelegt. Ganz aus: `~/.config/boskoop/browser-titelleiste-aus`.

**English:** Chrome, Chromium and Brave draw their own window buttons on Linux, so the window manager can't make
the red button keep them running like on the Mac. This login helper switches each profile once to the system
title bar (`browser.custom_chrome_frame=false`); users can switch back in the browser and that sticks.

## Thunderbird

Thunderbird zeichnet seine Titelleiste ebenfalls selbst (graue Knöpfe). `/usr/lib/thunderbird/defaults/pref/boskoop.js`
(`programme/mac-programme/thunderbird-boskoop.js`) setzt `mail.tabs.drawInTitlebar` auf `false`, damit bekommt Mail die
Ampel und der rote Knopf lässt es weiterlaufen. Ein globales Menü oben meldet Thunderbird unter boskoop nicht an
(geprüft mit Thunderbird 153 ESR von Mint: weder mit Standard- noch mit Testprofil beim AppMenu-Registrar, das
Menü von appmenu-gtk-module bleibt leer). Darum schaltet `boskoop-browser-titelleiste` einmal pro Profil die
Menüleiste im Fenster ein (`xulstore.json`, `toolbar-menubar` `autohide=false`), außer man hat sie schon selbst
ein- oder ausgeblendet. Läuft Thunderbird gerade (Link `lock` mit lebender PID), beim nächsten Anmelden.

Programme mit Electron, die ihre Knöpfe selbst malen (z. B. die Claude-App), haben keine solche Einstellung: dort
kann boskoop die Ampel nicht nachrüsten, ohne doppelte Knöpfe zu erzeugen.
