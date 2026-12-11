# Anmeldebildschirm wie am Mac

Linux Mint meldet mit **slick-greeter** an. boskoop stellt ihn über Vorgaben (`90_boskoop-anmeldung.gschema.override` in `/usr/share/glib-2.0/schemas/`) aufgeräumt ein, so ähnlich wie am Mac:

- Benutzer und Passwortfeld in der Mitte, kein Punkteraster, kein Rechnername, kein Mint-Logo
- dunkles WhiteSur-Thema, Schrift Inter, Uhr oben, Ruhezustand/Neustart/Ausschalten oben rechts
- Hintergrund: boskoop-Hintergrund (setzt `programme/hintergruende` in `/etc/lightdm/slick-greeter.conf`)

Es sind nur Vorgaben: Was jemand im Programm „Anmeldefenster“ einstellt (landet in `/etc/lightdm/slick-greeter.conf`), gewinnt. Ausprobieren ohne Abmelden: `slick-greeter --test-mode`.
