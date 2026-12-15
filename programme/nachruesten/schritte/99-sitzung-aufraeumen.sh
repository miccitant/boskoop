# Gespeicherte Xfce-Sitzung entfernen. boskoops Abmelden/Neustart/Ausschalten im Apfelmenue hat sie bisher
# jedes Mal gespeichert (xfce4-session-logout ohne --fast), auch wenn "Sitzung speichern" aus ist. Beim
# naechsten Anmelden startete Xfce dann alte Programmfassungen und Leistenhelfer doppelt, in falscher
# Reihenfolge. Nur wenn das Speichern ausdruecklich an ist, bleibt sie.
[ "$(xfconf-query -c xfce4-session -p /general/SaveOnExit 2>/dev/null)" = true ] && exit 0
B="$HOME/.cache/sessions/boskoop-alt"
for f in "$HOME"/.cache/sessions/xfce4-session-*; do
    [ -f "$f" ] || continue
    mkdir -p "$B" && mv -f "$f" "$B/"
done
exit 0
