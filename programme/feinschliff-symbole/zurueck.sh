#!/bin/sh
# Nimmt den Symbolsatz "Feinschliff" wieder heraus.   sudo sh zurueck.sh (alle)   sh zurueck.sh (eigenes Konto)
# Das eigene Konto zeigt danach wieder die Pixel-Symbole. Mit sudo: vorher in jedem Konto "Pixel" waehlen.
if [ "$(id -u)" = 0 ]; then
    rm -rf /usr/share/icons/boskoop-feinschliff /usr/share/icons/boskoop-feinschliff-dark /usr/share/boskoop/feinschliff-symbole
    touch /usr/share/icons
else
    case "$(xfconf-query -c xsettings -p /Net/IconThemeName 2>/dev/null)" in
        boskoop-feinschliff-dark) xfconf-query -c xsettings -p /Net/IconThemeName -s WhiteSur-dark;;
        boskoop-feinschliff) xfconf-query -c xsettings -p /Net/IconThemeName -s WhiteSur;;
    esac
    rm -rf "$HOME/.local/share/icons/boskoop-feinschliff" "$HOME/.local/share/icons/boskoop-feinschliff-dark"
fi
echo "Feinschliff entfernt."
