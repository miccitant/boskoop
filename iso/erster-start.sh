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
find "$H/.config" "$H/.local" -type l 2>/dev/null | while read -r l; do
    t=$(readlink "$l"); case "$t" in @@HOME@@*) ln -sfn "$H${t#@@HOME@@}" "$l";; esac
done
xdg-user-dirs-update 2>/dev/null
/usr/local/bin/mac-skalierung
rm -f "$H/.config/autostart/mac-erster-start.desktop"
systemctl --user daemon-reload 2>/dev/null
systemctl --user restart toshy-session-monitor.service toshy-config.service tastatur-auto.service 2>/dev/null
# Leiste neu laden, damit die Pfade greifen (das Dock startet erst nach diesem Skript)
(sleep 3; xfce4-panel -r) >/dev/null 2>&1 &
# Mac-Extras mit Standardwerten einschalten (abwaehlbar in der Willkommenstour)
/usr/local/bin/willkommen --standard 2>/dev/null
# Intel-Grafik: Fensterbild mit GLX abgleichen (ruhiger als "auto" auf MacBooks mit Intel Iris/HD)
[ -d /sys/module/i915 ] && xfconf-query -c xfwm4 -p /general/vblank_mode -s glx 2>/dev/null
