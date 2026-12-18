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
