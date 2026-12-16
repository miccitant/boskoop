# iPhone anstecken: nur das Fotos-Fenster, nicht 4-5 Mal "Kamera erkannt" (nur wo der iPhone-Import an ist)
[ -x /usr/share/boskoop/iphone-fotos/mitteilung-stumm.sh ] || exit 1
[ "$(xfconf-query -c thunar-volman -p /autophoto/command 2>/dev/null)" = boskoop-iphone-fotos ] || exit 0
sh /usr/share/boskoop/iphone-fotos/mitteilung-stumm.sh
