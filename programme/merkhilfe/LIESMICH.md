# Merkhilfe zum Passwort

Wie am Mac: ein kurzer Satz, den man selbst festlegt (Systemeinstellungen › Benutzer & Gruppen oder Benutzerkarte),
und der am Anmeldebild und am Sperrbildschirm nach drei falschen Passwörtern erscheint.

## Was es schon gab

Der Benutzerdienst von Mint (AccountsService) kennt eine Merkhilfe (`PasswordHint`), und jedes Konto darf seine eigene
ohne Passwort setzen. Angezeigt wird sie aber nirgends: weder LightDM/slick-greeter noch xfce4-screensaver noch Mints
„Benutzer und Gruppen“ haben dafür etwas. boskoop speichert sie darum dort und ergänzt nur Zählen und Anzeigen.

## Wie es funktioniert

- `boskoop-merkhilfe-pam` wird von PAM aufgerufen (`pam_exec`): `fehler` zählt falsche Passwörter, `zeigen` gibt ab
  dem dritten die Merkhilfe aus, `geschafft` löscht den Zähler. Es wirkt nur für `lightdm` und `xfce4-screensaver`.
- Eingetragen über drei Profile in `/usr/share/pam-configs` und `pam-auth-update` (Debians eigener Weg). Von Hand
  geänderte PAM-Dateien bleiben, wie sie sind; dann gibt es keine Merkhilfe.
- **Niemand wird ausgesperrt:** Alle drei Zeilen sind `[default=ignore]`, ihr Ergebnis zählt nie. Fehlt das Skript oder
  stürzt es ab, bleibt die Anmeldung wie ohne. Keine Sprungregeln (`success=1` …) in diese Profile schreiben: ein
  Sprung zählt für PAM als Ergebnis.
- Zähler: `/run/boskoop-merkhilfe` (Anmeldebild, root) und `/run/user/UID/boskoop-merkhilfe` (Sperrbildschirm);
  weg nach der Anmeldung und nach einem Neustart.
- Der Sperrbildschirm räumt Meldungen nach 3 s weg; `mac-kuerzel/sperre-merkhilfe.h` lässt die Merkhilfe stehen.
- Höchstens 28 Zeichen, mehr passt am Anmeldebild nicht in die Zeile.

## Sicherheit

Die Merkhilfe ist für jeden lesbar, der vor dem Mac sitzt, und für andere Konten auf demselben Mac. Das steht beim
Festlegen dabei. Steht das Passwort selbst darin (ganz oder als Wort), lehnen die Systemeinstellungen sie ab. Geprüft
wird mit `unix_chkpwd`, PAMs eigenem Helfer, ohne nach dem Passwort zu fragen.

Prüfen (nur in einem Wegwerf-System als root): `sh programme/merkhilfe/pruefen.sh --wegwerf`

---

**English:** A password hint like on a Mac. AccountsService (part of Mint) can already store one, but nothing shows it.
boskoop lets you set it in System Settings › Users & Groups and shows it at the login window and lock screen after three
wrong passwords, through `pam_exec` lines added with `pam-auth-update`. All lines are `[default=ignore]`, so a missing or
broken script can never lock anyone out. The hint is readable by anyone at the Mac; a hint containing the password is refused.
