#!/bin/sh
# Laeuft einmal beim ersten Anmelden eines neuen Benutzers (aus /etc/skel).
# Ersetzt den Platzhalter @@HOME@@ durch das echte Home und startet Toshy.
H="$HOME"
# Solange diese Marke steht, wartet das Dock (boskoop-dock) mit dem Start: so liest es die
# Einstellungen erst, wenn alles fertig geschrieben ist, und startet genau einmal
M="${XDG_RUNTIME_DIR:-/tmp}/boskoop-erster-start"
: > "$M"; trap 'rm -f "$M"' EXIT
grep -rIl "@@HOME@@" "$H/.config" "$H/.local" 2>/dev/null | while read -r f; do
    sed -i "s#@@HOME@@#$H#g" "$f"
done
# Autostarts, die auf @@HOME@@ zeigten, hat die Sitzung schon uebersprungen (z. B. Toshy-Symbol):
# merken und unten einmal von Hand starten
NACHSTART=""
find "$H/.config" "$H/.local" -type l 2>/dev/null | while read -r l; do
    t=$(readlink "$l"); case "$t" in @@HOME@@*) ln -sfn "$H${t#@@HOME@@}" "$l";; esac
done
for l in "$H"/.config/autostart/*.desktop; do
    [ -L "$l" ] && [ -e "$l" ] && case "$(readlink "$l")" in "$H"/*) NACHSTART="$NACHSTART $l";; esac
done
xdg-user-dirs-update 2>/dev/null
/usr/local/bin/mac-skalierung
rm -f "$H/.config/autostart/mac-erster-start.desktop"
systemctl --user daemon-reload 2>/dev/null
systemctl --user restart toshy-session-monitor.service toshy-config.service tastatur-auto.service 2>/dev/null
# Leiste und Schreibtisch neu laden, damit Pfade und neue Bildschirmgroesse greifen (sonst bleibt
# der Schreibtisch nach der Skalierung manchmal schwarz, ohne Hintergrund und Symbole).
# Das Dock startet erst nach diesem Skript (boskoop-dock wartet darauf).
(sleep 3; xfce4-panel -r
 xfdesktop --quit; sleep 2
 pgrep -u "$(id -u)" -x xfdesktop >/dev/null || setsid -f xfdesktop) >/dev/null 2>&1 &
# uebersprungene Autostarts nachholen (nur wenn das Programm noch nicht laeuft)
for l in $NACHSTART; do
    e=$(sed -n "s/^Exec=//p" "$l" | head -1 | sed "s/ %[a-zA-Z]//g"); p=${e%% *}
    [ -n "$p" ] || continue
    pgrep -u "$(id -u)" -f "$p" >/dev/null && continue
    (cd "$H" && setsid -f sh -c "$e") >/dev/null 2>&1
done
# Mac-Extras mit Standardwerten einschalten (abwaehlbar in der Willkommenstour)
/usr/local/bin/willkommen --standard 2>/dev/null
# Intel-Grafik: Fensterbild mit GLX abgleichen (ruhiger als "auto" auf MacBooks mit Intel Iris/HD)
[ -d /sys/module/i915 ] && xfconf-query -c xfwm4 -p /general/vblank_mode -s glx 2>/dev/null
