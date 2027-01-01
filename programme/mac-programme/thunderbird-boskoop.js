// boskoop: Mail wie am Mac – Nachrichtenliste links, Nachricht rechts daneben
pref("mail.pane_config.dynamic", 2);
pref("mail.shell.checkDefaultClient", false);
pref("mailnews.start_page.enabled", false);
// "Kalender" und "Kontakte" (thunderbird -calendar / -addressbook) sollen gleich Kalender bzw. Adressbuch zeigen,
// nicht den Assistenten "E-Mail-Konto einrichten". Ohne Konto zeigt "Mail" stattdessen die Startseite mit
// "Einrichten: E-Mail, Kalender, Adressbuch ..."
pref("mail.provider.suppress_dialog_on_startup", true);
// Titelleiste von boskoop mit roter, gelber, gruener Ampel statt eigener grauer Knoepfe. Nur so sieht boskoop den
// Klick auf den roten Knopf und laesst Mail wie am Mac weiterlaufen (programme/fenster-genie/nur-zu.patch).
// (Die Menueleiste im Fenster schaltet boskoop-browser-titelleiste einmal pro Profil ein: Thunderbird hat kein
// globales Menue oben, und ihre Sichtbarkeit steht nicht in einer Einstellung, sondern in xulstore.json.)
pref("mail.tabs.drawInTitlebar", false);
// Rollbalken erst beim Scrollen zeigen wie am Mac, nicht schon bei jeder Mausbewegung (wie in Firefox)
pref("ui.scrollbarDisplayOnMouseMove", 0);
