#!/bin/sh
# Systemeinstellungen wie am Mac (boskoop-einstellungen) fuer alle Konten einrichten.
#   sudo sh einrichten.sh        Rueckgaengig: sudo sh zurueck.sh
# Setzt nichts um: das Programm schreibt nur die normalen Xfce/Linux-Einstellungen.
D=$(dirname "$(readlink -f "$0")")
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
B=$D/../..   # Repo-Ordner
install -Dm755 "$D/boskoop-einstellungen" /usr/local/bin/boskoop-einstellungen
install -Dm644 "$D/boskoop-einstellungen.desktop" /usr/share/applications/boskoop-einstellungen.desktop
# eigenes Symbol, in jeder Groesse dasselbe Bild (das von WhiteSur wechselt beim Vergroessern im Dock)
install -Dm644 "$D/boskoop-einstellungen.svg" /usr/share/icons/hicolor/scalable/apps/boskoop-einstellungen.svg
gtk-update-icon-cache -f -q /usr/share/icons/hicolor 2>/dev/null || true
# Apfel-Menue: "Systemeinstellungen ..." oeffnet jetzt dieses Programm (wirkt nach dem naechsten Anmelden)
[ -f /usr/local/bin/boskoop-apfelmenue ] && [ -f "$B/programme/apfelmenue/boskoop-apfelmenue" ] && \
    install -m755 "$B/programme/apfelmenue/boskoop-apfelmenue" /usr/local/bin/boskoop-apfelmenue
# Spotlight: die alten Xfce-Einstellungen heissen nun "Alle Xfce-Einstellungen"
if [ -f /usr/local/sbin/boskoop-mac-namen ] && [ -f "$B/programme/mac-programme/boskoop-mac-namen" ]; then
    install -m755 "$B/programme/mac-programme/boskoop-mac-namen" /usr/local/sbin/boskoop-mac-namen
    /usr/local/sbin/boskoop-mac-namen >/dev/null 2>&1 || true
fi
# Englische Texte
[ -f "$B/sprachen/mo-bauen.py" ] && python3 -I "$B/sprachen/mo-bauen.py" /usr/share/locale >/dev/null
# Probe-Kopien aus dem eigenen Konto entfernen (sonst wuerden sie Updates verdecken)
for h in /home/*; do
    if grep -qs -e "X-Boskoop-Test=1" -e "/.local/bin/boskoop-einstellungen" "$h/.local/share/applications/boskoop-einstellungen.desktop"; then
        rm -f "$h/.local/share/applications/boskoop-einstellungen.desktop" "$h/.local/bin/boskoop-einstellungen"
    fi
done
# Menueleisten-Symbole passend zu Hell und Dunkel (Toshy, Apfel in Akzentfarbe)
sh "$D/leiste-symbole/einbauen.sh" >/dev/null
update-desktop-database -q /usr/share/applications 2>/dev/null || true
echo "Fertig: Systemeinstellungen im Apfel-Menü, in Spotlight (⌘ Leertaste) und unter Programme."
