# Rechtsklickmenue wie im Finder: nur "In den Papierkorb legen", kein zusaetzliches "Loeschen" (endgueltig, ohne
# Papierkorb). Gilt fuer Spuernase und Schreibtisch. Zurueck: Spuernase › Einstellungen › Verhalten bzw.
# Schreibtisch-Einstellungen › Symbole. ⇧⌦ loescht weiter endgueltig.
xfconf-query -c thunar -p /misc-show-delete-action -n -t bool -s false
xfconf-query -c xfce4-desktop -p /desktop-menu/show-delete -n -t bool -s false
exit 0
