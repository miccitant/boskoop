# Sperrbild nach dem Aufklappen sichtbar: Der Fenstermanager reicht Vollbild-Fenster sonst am Compositor vorbei direkt
# an den Bildschirm ("unredirect"). Nach Deckel auf oder Ruhezustand geht dabei ein alter Xfce-Fehler schief (Launchpad
# 1881387, xfwm4 #715): Das Sperrbild ist da und faengt Maus und Tasten, wird aber nicht gemalt. Man sieht den
# Schreibtisch und nichts reagiert. Abschalten kostet nichts Spuerbares. Aendern: Fensterverwaltung - Feineinstellungen
# -> Compositor -> "Ueberlagerte Vollbild-Fenster direkt anzeigen".
command -v xfconf-query >/dev/null 2>&1 || exit 1
xfconf-query -c xfwm4 -p /general/unredirect_overlays -n -t bool -s false || exit 1
echo "unredirect_overlays: aus"
exit 0
