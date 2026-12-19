# Fensterwache

`boskoop-fensterwache` startet beim Anmelden mit (`/etc/xdg/autostart`) und schaut alle 5 Sekunden, ob ein
Fenstermanager läuft. Fehlt er zweimal hintereinander, startet sie `xfwm4` neu (höchstens 5-mal pro Sitzung).

Warum: Am 19.12.2026 ist auf dem MintBook `xfce4-session` abgestürzt, kurz nachdem `xfwm4` ersetzt wurde. Die
neu gestartete Sitzung kam ohne Fenstermanager zurück: keine Titelleisten, der rote Knopf ging nicht, das Dock
konnte keine Fenster nach vorne holen.

Läuft ein anderer Fenstermanager, tut die Wache nichts. Beim Abmelden (keine `xfce4-session` mehr) hört sie auf.
