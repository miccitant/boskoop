# ⌥⌘⎋ (Sofort beenden) oeffnete das Schreibtischmenue: mit Toshy sind beide Wahltasten AltGr
# (Umlaute wie am Mac), Xfce sieht dann kein Alt und nur ⌘⎋. Toshy startet Sofort beenden jetzt selbst.
# Nur wo die boskoop-Tasten in Toshy schon stehen (Mac-Gewohnheiten an); der Block wird neu geschrieben.
T="$HOME/.config/toshy/toshy_config.py"
S=/usr/share/boskoop/mac-gewohnheiten/toshy-bildschirmfoto.py
[ -f "$T" ] && [ -f "$S" ] || exit 0
grep -q '# boskoop-bildschirmfoto: Anfang' "$T" || exit 0
grep -q '_boskoop_sofort_beenden' "$T" && exit 0
python3 -I "$S" || exit 1
systemctl --user try-restart toshy-config.service 2>/dev/null
echo "⌥⌘⎋ Sofort beenden ueber Toshy"
exit 0
