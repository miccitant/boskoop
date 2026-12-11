# iPhone anstecken -> boskoop fragt, ob die neuen Fotos geholt werden sollen (statt Pix-Import).
# Nur wenn noch nichts Eigenes eingetragen ist; wer den Import ausgeschaltet hat, behaelt das.
command -v boskoop-iphone-fotos >/dev/null || exit 1
X="xfconf-query -c thunar-volman"
alt=$($X -p /autophoto/command 2>/dev/null)
case "$alt" in ""|"pix --import-photos"|"shotwell --show-import"|"shotwell")
    $X -p /autophoto/command -n -t string -s boskoop-iphone-fotos
    $X -p /autophoto/enabled >/dev/null 2>&1 || $X -p /autophoto/enabled -n -t bool -s true ;;
esac
exit 0
