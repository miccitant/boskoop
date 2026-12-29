# Spürnase: neue Standard-Symbolleiste. Nur wer die alte Vorgabe unverändert gespeichert hat (z. B. weil der frühere
# Anpassen-Dialog einmal offen war), bekommt die neue; eine selbst eingerichtete Leiste bleibt, wie sie ist.
command -v xfconf-query >/dev/null 2>&1 || exit 0
o=$(xfconf-query -c thunar -p /last-toolbar-item-order 2>/dev/null)
v=$(xfconf-query -c thunar -p /last-toolbar-visible-buttons 2>/dev/null)
[ -n "$o" ] || exit 0
case $o in 0,1,2,14,17,18,19,20,21,16,3,4,5,6,7,8,9,10,11,12,13,15,22,23,24,25,26,27,28,29,30,31*) ;; *) exit 0 ;; esac
case $v in 0,1,1,1,1,1,1,1,1,1*) ;; "") ;; *) exit 0 ;; esac
case ${v#0,1,1,1,1,1,1,1,1,1} in *1*) exit 0 ;; esac
xfconf-query -c thunar -p /last-toolbar-item-order -r 2>/dev/null
xfconf-query -c thunar -p /last-toolbar-visible-buttons -r 2>/dev/null
exit 0
