// boskoop: Firefox zeigt sein Menue (Datei, Bearbeiten ...) oben in der Leiste wie am Mac.
// Ab Werk ist das globale Menue in Firefox aus, dann bleibt die Leiste leer.
// Voreinstellung: in about:config aenderbar.
pref("widget.gtk.global-menu.enabled", true);
// Firefox darf chrome/userChrome.css im Profil lesen: boskoop-browser-titelleiste legt dort eine Regel ab, die die leere
// Menuezeile ueber den Tabs zuhaelt (LIESMICH.md)
pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
