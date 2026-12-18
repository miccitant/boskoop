# Firefox: weiches Trackpad-Scrollen

**Problem (MacBook Pro Mitte 2012, Zeitlupenvideo):** Scrollen in Firefox wirkte ruckelig, Text erschien
beim Scrollen doppelt. Firefox bekam unter X11 das Zwei-Finger-Scrollen nur als alte Mausrad-Klicks
(Knopf 4/5, je ca. drei Zeilen), weil Firefox XInput2 unter X11 bis heute nicht von selbst einschaltet
([Mozilla-Fehler 1207700](https://bugzilla.mozilla.org/show_bug.cgi?id=1207700)). Chrome/Brave nutzen XInput2 immer.
Dazu war `general.smoothScroll` aus, so dass auch das Nachscrollen von Schwung (virtuelles Mausrad, 100 Schritte/s
auf 60 Bilder/s) ungleichmaessig ankam.

**Loesung:**
- `xsession-firefox-xinput2` → `/etc/X11/Xsession.d/55boskoop-firefox-xinput2`: `MOZ_USE_XINPUT2=1` fuer die ganze Sitzung.
- `boskoop-scrollen.js` → `/usr/lib/firefox/defaults/pref/`: Firefox' eigenes Nachscrollen aus (das macht Schwung fuer
  alle Programme gleich), kurze lineare Uebergaenge fuer Mausrad-Schritte (30-80 ms, ohne Federphysik).
- `config/root/etc/firefox/policies/policies.json` setzt `general.smoothScroll` nicht mehr auf aus und kommt jetzt
  auch mit dem Paket (vorher nur mit dem ISO).

Alles sind Voreinstellungen: Werte, die jemand in about:config aendert, bleiben. Wirkt nach Ab- und wieder Anmelden.

**Pruefen:** `tr '\0' '\n' < /proc/$(pgrep -o firefox)/environ | grep MOZ_USE_XINPUT2` zeigt `=1`;
in about:config ist `apz.gtk.kinetic_scroll.enabled` = false.

**English:** Smooth trackpad scrolling in Firefox: enables XInput2 (`MOZ_USE_XINPUT2=1`) so Firefox gets pixel-precise
touchpad deltas instead of legacy 3-line wheel clicks, turns off Firefox's own kinetic scrolling (boskoop's Schwung
coasts for all apps), and smooths Schwung's wheel steps with short linear animations.
