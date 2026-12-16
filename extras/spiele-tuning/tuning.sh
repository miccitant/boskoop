#!/bin/sh
# Spiele-Tuning (z. B. Minecraft) fuer alte MacBooks mit wenig RAM.
# Start:  sudo sh tuning.sh [KONTO ...]     (ohne Angabe: das Konto, das sudo aufruft)
# Die genannten Konten sollten abgemeldet sein (ausser dem eigenen).
set -e
T=$(dirname "$(readlink -f "$0")")
KONTEN=${*:-$SUDO_USER}

echo ">>> Luefter frueher hochdrehen (mbpfan)"
sed -i -E 's/^low_temp *=.*/low_temp = 55/; s/^high_temp *=.*/high_temp = 60/; s/^max_temp *=.*/max_temp = 80/' /etc/mbpfan.conf
systemctl restart mbpfan

echo ">>> Komprimierten Arbeitsspeicher vergroessern (zram 75%)"
sed -i 's/^PERCENT=.*/PERCENT=75/' /etc/default/zramswap
echo "   (wird beim naechsten Neustart aktiv)"

echo ">>> GameMode darf die CPU waehrend eines Spiels auf volle Leistung stellen"
cat > /etc/polkit-1/rules.d/50-gamemode-governor.rules <<'EOT'
polkit.addRule(function(action, subject) {
    if (action.id == "com.feralinteractive.GameMode.governor-helper" && subject.local && subject.active) {
        return polkit.Result.YES;
    }
});
EOT

for U in $KONTEN; do
    H=$(getent passwd "$U" | cut -d: -f6)
    [ -n "$H" ] && [ "$U" != root ] || { echo "Konto $U gibt es nicht, uebersprungen."; continue; }
    echo ">>> $U: GameMode-Einstellungen und Prism Launcher"
    # Alles im Home-Ordner des Kontos mit dessen Rechten, nie als root: sonst koennte das
    # Konto ueber symbolische Links Systemdateien lesen oder ueberschreiben lassen.
    (cd / && runuser -u "$U" -- sh -c '
        set -e
        mkdir -p "$1/.config"
        cat > "$1/.config/gamemode.ini"
        C="$1/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher/prismlauncher.cfg"
        if [ -f "$C" ]; then
            grep -q "^EnableFeralGamemode=" "$C" && sed -i "s/^EnableFeralGamemode=.*/EnableFeralGamemode=true/" "$C" \
                || sed -i "/^\[General\]/a EnableFeralGamemode=true" "$C"
        fi' sh "$H" < "$T/../../programme/leise/gamemode.ini") || echo "   Fehler bei $U, uebersprungen."
done
echo "Fertig."
