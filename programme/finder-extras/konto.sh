#!/bin/sh
# Laeuft als das jeweilige Konto (von einrichten.sh / zurueck.sh): an|aus
S=/usr/share/boskoop/finder-extras
X=$HOME/.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml
python3 -I $S/konto.py "$HOME/.config/Thunar/uca.xml" /dev/null $([ "$1" = aus ] && echo --weg)
if [ "$1" = aus ]; then
    xfconf-query -c thunar -p /misc-folder-item-count -r 2>/dev/null || python3 -I $S/konto.py /dev/null "$X" --weg
else
    xfconf-query -c thunar -p /misc-folder-item-count -n -t string -s THUNAR_FOLDER_ITEM_COUNT_ONLY_LOCAL 2>/dev/null \
        || python3 -I $S/konto.py /dev/null "$X"
fi
