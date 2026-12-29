# Firefox: Menue oben in der Leiste

**Problem:** Bei Firefox blieb das globale Menue in der oberen Leiste leer. Firefox haengt zwar die GTK-Huelle
ans Fenster (`_GTK_MENUBAR_OBJECT_PATH`), meldet aber kein Menue an, weil die Firefox-eigene Einstellung
`widget.gtk.global-menu.enabled` ab Werk aus ist (Firefox 162 von Linux Mint). Brave/Chrome und GTK-Programme waren
nicht betroffen.

**Loesung:** `boskoop-globales-menue.js` → `/usr/lib/firefox/defaults/pref/` schaltet die Einstellung ein. Das ist
eine Voreinstellung: wer sie in about:config aendert, behaelt seinen Wert. Wirkt nach einem Neustart von Firefox.

**Leere Zeile ueber den Tabs:** War in einem Profil frueher Firefox' eigene Menueleiste im Fenster eingeschaltet
(Rechtsklick auf die Tableiste > "Menueleiste"), blieb ihre Zeile stehen, obwohl das Menue jetzt oben steht. Die
Firefox-Richtlinie `"DisplayMenuBar": "default-off"` (`config/root/etc/firefox/policies/policies.json`) schaltet sie
einmal pro Profil aus. Wer sie danach wieder einschaltet, behaelt sie.

**Pruefen:** `gdbus call --session --dest com.canonical.AppMenu.Registrar --object-path /com/canonical/AppMenu/Registrar
--method com.canonical.AppMenu.Registrar.GetMenus` listet das Firefox-Fenster.

**English:** Firefox's menu (File, Edit ...) now shows in the top bar's global menu. Firefox ships with
`widget.gtk.global-menu.enabled` off, so the bar stayed empty; boskoop turns it on as a default pref. Profiles that once had
Firefox's in-window menu bar switched on kept an empty row above the tabs; the `DisplayMenuBar: default-off` policy
turns it off once per profile (switching it back on sticks).
