# Firefox: Menue oben in der Leiste

**Problem:** Bei Firefox blieb das globale Menue in der oberen Leiste leer. Firefox haengt zwar die GTK-Huelle
ans Fenster (`_GTK_MENUBAR_OBJECT_PATH`), meldet aber kein Menue an, weil die Firefox-eigene Einstellung
`widget.gtk.global-menu.enabled` ab Werk aus ist (Firefox 162 von Linux Mint). Brave/Chrome und GTK-Programme waren
nicht betroffen.

**Loesung:** `boskoop-globales-menue.js` → `/usr/lib/firefox/defaults/pref/` schaltet die Einstellung ein. Das ist
eine Voreinstellung: wer sie in about:config aendert, behaelt seinen Wert. Wirkt nach einem Neustart von Firefox.

**Leere Zeile ueber den Tabs:** Oeffnet man oben in der Leiste ein Firefox-Menue und schliesst es wieder, blendet
Firefox (162) seine eigene Menuezeile im Fenster ein und nicht mehr aus (`popupshowing` zeigt `#toolbar-menubar`, das
`DOMMenuBarInactive` zum Ausblenden kommt beim globalen Menue nicht). Eine Einstellung oder Richtlinie dagegen gibt es
nicht (geprueft: `DisplayMenuBar`, gespeichertes `collapsed`). Darum legt `boskoop-browser-titelleiste` bei der Anmeldung
einmal pro Profil eine Regel in `chrome/userChrome.css` ab. Sie gilt nur, solange das Menue wirklich oben steht
(`#main-menubar[native]`). Wirkt nach einem Neustart von Firefox, in einem ganz neuen Profil ab der naechsten Anmeldung.

**Pruefen:** `gdbus call --session --dest com.canonical.AppMenu.Registrar --object-path /com/canonical/AppMenu/Registrar
--method com.canonical.AppMenu.Registrar.GetMenus` listet das Firefox-Fenster.

**English:** Firefox's menu (File, Edit ...) now shows in the top bar's global menu. Firefox ships with
`widget.gtk.global-menu.enabled` off, so the bar stayed empty; boskoop turns it on as a default pref. Opening a
menu there also made Firefox reveal its own, empty menu row above the tabs and never hide it; no pref or policy
prevents that, so a login helper adds one rule to each profile's `chrome/userChrome.css`, active only while the
menu is in the top bar.
