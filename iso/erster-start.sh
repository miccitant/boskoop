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
# Rechtsklick "Teilen" (Mail, Brieftaube, iPhone) in der Sprache dieses Kontos. Die Vorlage kann das nicht mitbringen:
# Der Name eines Untermenues kennt in Thunar keine Uebersetzung. Frueh, bevor die Spuernase ihre Aktionen liest.
UCA=$H/.config/Thunar/uca.xml
if [ -f "$UCA" ] && command -v boskoop-teilen >/dev/null && ! grep -q 'boskoop-teilen-mail-1' "$UCA" \
   && flatpak info org.localsend.localsend_app >/dev/null 2>&1; then
    python3 -I /usr/share/boskoop/mac-gewohnheiten/localsend-aktion.py "$UCA" && TEILEN_NEU=1
fi
xdg-user-dirs-update 2>/dev/null
/usr/local/bin/mac-skalierung
rm -f "$H/.config/autostart/mac-erster-start.desktop"
systemctl --user daemon-reload 2>/dev/null
systemctl --user restart toshy-session-monitor.service toshy-config.service tastatur-auto.service 2>/dev/null
# uebersprungene Autostarts nachholen (nur wenn das Programm noch nicht laeuft)
for l in $NACHSTART; do
    e=$(sed -n "s/^Exec=//p" "$l" | head -1 | sed "s/ %[a-zA-Z]//g"); p=${e%% *}
    [ -n "$p" ] || continue
    pgrep -u "$(id -u)" -f "$p" >/dev/null && continue
    (cd "$H" && setsid -f sh -c "$e") >/dev/null 2>&1
done
# Mac-Extras mit Standardwerten einschalten (abwaehlbar in der Willkommenstour)
BOSKOOP_ERSTER_START=1 /usr/local/bin/willkommen --standard 2>/dev/null
# Intel-Grafik: Fensterbild mit GLX abgleichen (ruhiger als "auto" auf MacBooks mit Intel Iris/HD)
[ -d /sys/module/i915 ] && xfconf-query -c xfwm4 -p /general/vblank_mode -s glx 2>/dev/null
# Zum Schluss, nach allen Einstellungen (willkommen --standard ersetzt auch den Fenstermanager):
# Leiste und Schreibtisch neu laden, damit Pfade und neue Bildschirmgroesse greifen (sonst bleibt
# der Schreibtisch nach der Skalierung manchmal schwarz, ohne Hintergrund und Symbole).
# Dock und Willkommenstour warten auf das Ende dieses Skripts, damit kein Fenster im Wechsel verloren geht.
U=$(id -u)
leiste_da() {
    gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus \
        --method org.freedesktop.DBus.NameHasOwner org.xfce.Panel 2>/dev/null | grep -q true
}
# Leiste nur neu laden, wenn sie wirklich laeuft (willkommen --standard hat sie evtl. gerade
# selbst neu gestartet: dann warten, sonst kommt "Failed to restart the panel" und sie bleibt weg)
i=0; while [ $i -lt 15 ] && ! leiste_da; do sleep 1; i=$((i + 1)); done
leiste_da && timeout 15 xfce4-panel -r >/dev/null 2>&1
i=0; while [ $i -lt 10 ] && ! leiste_da; do sleep 1; i=$((i + 1)); done
pgrep -u "$U" -x xfce4-panel >/dev/null || setsid -f xfce4-panel >/dev/null 2>&1
# Die Spuernase im Hintergrund kann ihre Aktionen schon gelesen haben, bevor "Teilen" dazukam (Fenster gibt es noch keine)
if [ -n "$TEILEN_NEU" ] && pgrep -u "$U" -ix thunar >/dev/null; then
    timeout 10 thunar -q >/dev/null 2>&1; sleep 1
    pgrep -u "$U" -ix thunar >/dev/null || setsid -f thunar --daemon >/dev/null 2>&1
fi
xfdesktop --quit >/dev/null 2>&1; sleep 2
pgrep -u "$U" -x xfdesktop >/dev/null || setsid -f xfdesktop >/dev/null 2>&1
# warten, bis der Fenstermanager wieder steht (hoechstens 15 Sekunden), dann kurz Ruhe
i=0
while [ $i -lt 15 ] && ! { pgrep -u "$U" -x xfwm4 >/dev/null && xprop -root _NET_SUPPORTING_WM_CHECK 2>/dev/null | grep -q 'window id'; }; do
    sleep 1; i=$((i + 1))
done
sleep 2
# Kontrolle: Ist die Leiste wirklich sichtbar (vom Fenstermanager uebernommen)? Sonst neu laden.
for _n in 1 2; do
    wmctrl -lx 2>/dev/null | grep -q 'xfce4-panel' && break
    if leiste_da; then timeout 15 xfce4-panel -r >/dev/null 2>&1
    else setsid -f xfce4-panel >/dev/null 2>&1      # ganz weg (Live-Sitzung): neu starten
    fi
    sleep 3
done
# Spaete Kontrolle: In der Live-Sitzung verschwand die Leiste nach dem Start manchmal still.
# Nach 20 und 45 Sekunden nachsehen und sie notfalls wieder starten.
( for w in 20 25; do sleep $w
      pgrep -u "$U" -x xfce4-panel >/dev/null || setsid -f xfce4-panel >/dev/null 2>&1
  done ) >/dev/null 2>&1 &
