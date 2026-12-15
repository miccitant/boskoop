# Sperrbild sofort beim Aufklappen

Am Mac ist nach dem Aufklappen sofort das Anmeldebild da. Unter Xfce bittet die Energieverwaltung den Bildschirmschoner ums Sperren und schickt den Rechner gleich danach schlafen, oft bevor das Sperrbild gemalt ist. Beim Aufwachen zeigt der Bildschirm dann zuerst das letzte Bild vor dem Schlafen (den offenen Schreibtisch) und erst danach die Sperre.

`boskoop-sperren` ist als Sperr-Befehl eingetragen (`xfce4-session` › `/general/LockCommand`, neue Konten über die Vorlage, bestehende über `boskoop-nachruesten` Schritt 86, nur wenn noch kein eigener Befehl eingetragen war). Er sperrt über den Bildschirmschoner und kehrt erst zurück, wenn die Sperre aktiv ist, plus 0,25 s für den Compositor (höchstens 1,5 s). Xfce wartet auf den Befehl, bevor der Rechner schläft. Gilt auch für ⌃⌘Q und „Bildschirm sperren“ (xflock4 ruft den Befehl auf).

Zurück: `sh zurueck.sh` (Sperr-Befehl leeren).

**English:** `boskoop-sperren` is set as Xfce's lock command. It locks via xfce4-screensaver and returns only once the lock is active and painted, so the last frame before sleep is already the lock screen and opening the lid shows it at once.
