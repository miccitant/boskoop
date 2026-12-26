# Passwortabfrage (boskoop-passwort)

Bevor etwas am System geändert wird (Updates, Programme installieren, manche Einstellungen), fragt Linux
nach dem Passwort. Mints Fenster dafür heißt „Legitimieren“, spricht von „Privilegien“ und zeigt Kennungen wie
`org.aptkit.install-or-remove-packages`. Für Umsteiger vom Mac sieht das aus wie eine Fehlermeldung.

boskoop zeigt stattdessen ein ruhiges Fenster wie am Mac:

- Aufbau wie alle Hinweisfenster in boskoop (Symbol oben, Text mittig, `mac-kuerzel/dialog.h`)
- ein Satz, was passieren soll, zum Beispiel **„Die Aktualisierungsverwaltung möchte Updates installieren.“**
- darunter „Gib dein Passwort ein, um das zu erlauben.“, ein Passwortfeld, **Abbrechen** und **OK**
- bei falschem Passwort schüttelt sich das Fenster und fragt noch einmal
- Konten ohne Administratorrechte (Kinder) sehen, wessen Passwort gebraucht wird, und können bei mehreren
  Administratoren wählen
- die technische Kennung steht nur noch im Tooltip der Überschrift (für Fehlerberichte)

## Wie es funktioniert

`boskoop-passwort` ist ein polkit-Agent, technisch dasselbe wie Mints `polkit-gnome-authentication-agent-1`:
Es meldet sich für die Sitzung bei polkit an; das Passwort prüft weiterhin polkits eigener Helfer über PAM.
An den Regeln, wer was darf, ändert sich nichts.

- Start: `/etc/xdg/autostart/boskoop-passwort.desktop`. Läuft Mints Agent schon, übernimmt boskoops (es kann
  nur einer angemeldet sein). Geht boskoops Agent nicht (Ende ungleich 0), startet der Autostart Mints Agenten:
  ohne Agenten ließe sich nichts mehr installieren.
- Arbeitsspeicher: GTK wird erst beim ersten Fenster geladen. Bis dahin braucht der Agent rund 12 MB
  (Mints Agent: 27 MB am MacBook Pro 2013 gemessen).
- Texte: Für Updates und Software (aptkit) und für `pkexec` hat boskoop eigene Sätze. Alle anderen Abfragen
  zeigen die Meldung des jeweiligen Programms; „Legitimierung ist erforderlich, um …“ wird zu
  „Dein Passwort ist nötig, um …“.
- Wer fragt, liest der Agent aus `polkit.subject-pid` (nur für die Aktualisierungs- und Anwendungsverwaltung).

Zurück zu Mints Fenster: `/etc/xdg/autostart/boskoop-passwort.desktop` in `~/.config/autostart` kopieren und
dort `Hidden=true` eintragen; ab der nächsten Anmeldung fragt wieder Mints Agent.

Prüfen (nur in einem Wegwerf-System als root, legt ein Testkonto an): `sh programme/passwort/pruefen.sh --wegwerf`

---

# Password prompt (boskoop-passwort)

Before anything on the system is changed, Linux asks for the password. Mint’s window for that is titled
“Authenticate”, talks about “privileges” and shows identifiers like `org.aptkit.install-or-remove-packages`.
To people coming from a Mac this looks like an error.

boskoop shows a calm, Mac-like window instead: one sentence saying what is about to happen (“Update Manager
wants to install updates.”), a password field, Cancel and OK. A wrong password makes the window shake and ask
again. Accounts without administrator rights see whose password is needed.

`boskoop-passwort` is a polkit agent, technically the same as Mint’s `polkit-gnome-authentication-agent-1`;
the password is still checked by polkit’s own helper via PAM, and the rules about who may do what are unchanged.
It starts from `/etc/xdg/autostart/boskoop-passwort.desktop`, takes over from Mint’s agent, and falls back to
Mint’s agent if it cannot run. GTK is only loaded for the first prompt (about 12 MB before that).
