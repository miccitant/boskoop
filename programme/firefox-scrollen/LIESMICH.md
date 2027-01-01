# Firefox: weiches Trackpad-Scrollen

**Problem (MacBook Pro Mitte 2012, Zeitlupenvideo):** Scrollen in Firefox wirkte ruckelig, Text erschien
beim Scrollen doppelt. Firefox bekam unter X11 das Zwei-Finger-Scrollen nur als alte Mausrad-Klicks
(Knopf 4/5, je ca. drei Zeilen), weil Firefox XInput2 unter X11 bis heute nicht von selbst einschaltet
([Mozilla-Fehler 1207700](https://bugzilla.mozilla.org/show_bug.cgi?id=1207700)). Chrome/Brave nutzen XInput2 immer.
Dazu war `general.smoothScroll` ganz aus (auch fuer Tastatur und Bildlaufleiste).

**Loesung:**
- `xsession-firefox-xinput2` → `/etc/X11/Xsession.d/55boskoop-firefox-xinput2`: `MOZ_USE_XINPUT2=1` fuer die ganze Sitzung.
- `boskoop-scrollen.js` → `/usr/lib/firefox/defaults/pref/`: Firefox' eigenes Nachscrollen aus (das macht Schwung fuer
  alle Programme gleich) und keine Animation fuer Mausrad-Schritte (`general.smoothScroll.mouseWheel` aus). Mit
  Animation startete jeder Schwung-Schritt bei Tempo null: kurze Pause beim Abheben der Finger.
- Ebenfalls dort: `ui.scrollbarDisplayOnMouseMove` = 0. Der Rollbalken erscheint erst beim Scrollen, nicht schon bei jeder
  Mausbewegung (Firefox' eigener Wert am Mac). Solange er unsichtbar ist, holt ihn auch der Zeiger am Rand nicht hervor.
- `config/root/etc/firefox/policies/policies.json` setzt `general.smoothScroll` nicht mehr auf aus und kommt jetzt
  auch mit dem Paket (vorher nur mit dem ISO).

Alles sind Voreinstellungen: Werte, die jemand in about:config aendert, bleiben. Wirkt nach Ab- und wieder Anmelden.

**Pruefen:** `tr '\0' '\n' < /proc/$(pgrep -o firefox)/environ | grep MOZ_USE_XINPUT2` zeigt `=1`;
in about:config ist `apz.gtk.kinetic_scroll.enabled` = false.

**English:** Smooth trackpad scrolling in Firefox: enables XInput2 (`MOZ_USE_XINPUT2=1`) so Firefox gets pixel-precise
touchpad deltas instead of legacy 3-line wheel clicks, turns off Firefox's own kinetic scrolling (boskoop's Schwung
coasts for all apps), and shows Schwung's wheel steps without animation (animations caused a pause on finger lift).

Getestet am MacBook Pro Mitte 2012 (HD 4000, Hardware-WebRender 60 Hz): weich, keine Pause.
