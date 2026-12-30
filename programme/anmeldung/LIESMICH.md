# Anmeldebildschirm wie am Mac

Linux Mint meldet mit **slick-greeter** an. boskoop stellt ihn über Vorgaben (`90_boskoop-anmeldung.gschema.override` in `/usr/share/glib-2.0/schemas/`) aufgeräumt ein, so ähnlich wie am Mac:

- Benutzer und Passwortfeld in der Mitte, kein Punkteraster, kein Rechnername, kein Mint-Logo
- dunkles WhiteSur-Thema, Schrift Inter, Uhr oben, Ruhezustand/Neustart/Ausschalten oben rechts
- Hintergrund: boskoop-Hintergrund (setzt `programme/hintergruende` in `/etc/lightdm/slick-greeter.conf`)

Es sind nur Vorgaben: Was jemand im Programm „Anmeldefenster“ einstellt (landet in `/etc/lightdm/slick-greeter.conf`), gewinnt. Ausprobieren ohne Abmelden: `slick-greeter --test-mode`.

Tasten: Am Anmeldefenster läuft kein Xfce, darum taten Helligkeit und Tastaturlicht dort nichts. `boskoop-anmeldefenster` (lightdm `greeter-wrapper`) lädt dafür ein kleines GTK-Modul (`sondertasten.c`, gemeinsam mit der Sperre: `../mac-kuerzel/sperre-tasten.h`), das `boskoop-hud` aufruft. Der Ausschaltknopf schickt am Anmeldefenster schlafen (`logind-ausschaltknopf.conf`), statt sofort auszuschalten: sonst verlören offene Konten ungesicherte Arbeit. Gilt ab dem nächsten Neustart. In der Sitzung und in der Sperre übernimmt `../ausschaltknopf`.

**English:** The login window gets the brightness and keyboard-light keys through a small GTK module, and the power button there sleeps the Mac instead of shutting it down at once.
