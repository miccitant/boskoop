// boskoop: Mail wie am Mac – Nachrichtenliste links, Nachricht rechts daneben
pref("mail.pane_config.dynamic", 2);
pref("mail.shell.checkDefaultClient", false);
pref("mailnews.start_page.enabled", false);
// "Kalender" und "Kontakte" (thunderbird -calendar / -addressbook) sollen gleich Kalender bzw. Adressbuch zeigen,
// nicht den Assistenten "E-Mail-Konto einrichten". Ohne Konto zeigt "Mail" stattdessen die Startseite mit
// "Einrichten: E-Mail, Kalender, Adressbuch ..."
pref("mail.provider.suppress_dialog_on_startup", true);
