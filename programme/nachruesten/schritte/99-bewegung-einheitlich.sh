# Animationen an einer Stelle: "Bewegung reduzieren" (Bedienungshilfen) ist der eine Schalter dafuer.
# 1. Der Sparmodus der Willkommenstour schaltete bisher nur die GTK-Animationen ab, ohne den Wert der
#    Bedienungshilfen. Dann zeigten Bedienungshilfen und Leistung "Animationen an", das Dock "Oeffnen animieren"
#    an, gehuepft hat aber nichts. Solche Konten bekommen jetzt "Bewegung reduzieren" (wie der Sparmodus heute).
# 2. "Effekt beim Ablegen: Linear" (Dock) legte kein-genie an und schaltete damit auch das weiche Oeffnen und
#    Schliessen der Fenster und das Gleiten der Schreibtische ab. Jetzt eigene Marke ablegen-ohne-genie.
K=$HOME/.config/boskoop
C=$K/bedienungshilfen.conf
if command -v boskoop-hilfen >/dev/null && ! grep -qs '^bewegung=1' "$C" \
   && [ "$(xfconf-query -c xsettings -p /Gtk/EnableAnimations 2>/dev/null)" = false ]; then
    boskoop-hilfen setzen bewegung 1 || exit 1
fi
if [ -e "$K/kein-genie" ] && ! grep -qs '^bewegung=1' "$C"; then
    X=$(command -v xfwm4 || echo /usr/bin/xfwm4)
    # erst, wenn die boskoop-Wache den Fenstermanager neu gebaut hat (sonst ginge Linear verloren): naechstes Mal
    grep -qs ablegen-ohne-genie "$X" || exit 1
    mv -f "$K/kein-genie" "$K/ablegen-ohne-genie"
fi
exit 0
