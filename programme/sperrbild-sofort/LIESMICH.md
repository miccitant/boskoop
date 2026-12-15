# Sperrbild sofort beim Aufklappen

Am Mac ist nach dem Aufklappen sofort das Anmeldebild da. Unter Xfce bittet die Energieverwaltung den Bildschirmschoner ums Sperren und schickt den Rechner gleich danach schlafen, oft bevor das Sperrbild gemalt ist. Beim Aufwachen zeigt der Bildschirm dann zuerst das letzte Bild vor dem Schlafen (den offenen Schreibtisch) und erst danach die Sperre.

`boskoop-sperren` ist als Sperr-Befehl eingetragen (`xfce4-session` › `/general/LockCommand`, neue Konten über die Vorlage, bestehende über `boskoop-nachruesten` Schritt 86, nur wenn noch kein eigener Befehl eingetragen war). Er sperrt über den Bildschirmschoner und kehrt erst zurück, wenn die Sperre aktiv ist, plus 0,25 s für den Compositor (höchstens 1,5 s). Xfce wartet auf den Befehl, bevor der Rechner schläft. Gilt auch für ⌃⌘Q und „Bildschirm sperren“ (xflock4 ruft den Befehl auf).

Zweiter Teil: Nach dem Aufwachen erkennt der Rechner den Bildschirm neu, und der Bildschirmschoner baut dabei seine Sperrfenster ab und wieder auf. Dazwischen blitzte (meist zweimal) der offene Schreibtisch auf. Darum setzt `boskoop-sperrwache` (Autostart, wartet auf die Meldungen des Bildschirmschoners) die Wurzel-Eigenschaft `_BOSKOOP_GESPERRT`, solange gesperrt ist, und der boskoop-Fenstermanager (`fenster-genie/sperre-dunkel.patch`) malt dann nur die Sperre und darunter schwarz. Programmfenster, Schreibtisch, Dock und Leiste sind während der Sperre nie zu sehen, auch nicht für einen Augenblick. Sicherheitsnetz: steht die Eigenschaft ohne aktive Sperre, nimmt die Wache sie nach spätestens 30 s weg.

Zurück: `sh zurueck.sh` (Sperr-Befehl leeren).

**English:** `boskoop-sperren` is set as Xfce's lock command. It locks via xfce4-screensaver and returns only once the lock is active and painted, so the last frame before sleep is already the lock screen and opening the lid shows it at once. While locked, `boskoop-sperrwache` sets `_BOSKOOP_GESPERRT` on the root window and boskoop's xfwm4 paints only the lock over black, so the desktop never flashes while xfce4-screensaver rebuilds its windows after resume.
