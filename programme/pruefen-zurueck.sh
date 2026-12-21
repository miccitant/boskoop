#!/bin/sh
# Prueft Rueckgaengig-Skripte, soweit das ohne root und ohne Eingriff ins System geht.
#   sh programme/pruefen-zurueck.sh      (nie als root starten: dann liefen die echten Skripte)
[ "$(id -u)" = 0 ] && { echo "Bitte ohne root starten."; exit 2; }
P=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
FEHLER=0
ok() { echo "  ok      $1"; }
fehler() { echo "  FEHLER  $1"; FEHLER=1; }

# 1. mac-gewohnheiten: alles, was einrichten.sh nach /usr/local/bin legt, nimmt zurueck.sh wieder weg
fehlt=
E=$(sed -e ':a' -e '/\\$/N; s/\\\n//; ta' "$P/mac-gewohnheiten/einrichten.sh")
for b in $( { echo "$E" | grep -E 'install .*-t /usr/local/bin' | grep -oE '"\$D/[^"]+"' | sed -E 's|.*/([^/"]+)"$|\1|'
              echo "$E" | grep -oE '/usr/local/bin/boskoop-[a-z-]+' | sed 's|/usr/local/bin/||'; } | sort -u); do
    grep -q "/usr/local/bin/$b\b" "$P/mac-gewohnheiten/zurueck.sh" || fehlt="$fehlt $b"
done
[ -z "$fehlt" ] && ok "mac-gewohnheiten: zurueck.sh entfernt alle Programme" \
    || fehler "mac-gewohnheiten: zurueck.sh laesst liegen:$fehlt"

# 2. pixel-symbole im eigenen Konto ohne WhiteSur: keine Schrottdatei "WhiteSur*"
mkdir -p "$T/home/.local/share/icons"
HOME=$T/home sh "$P/pixel-symbole/zurueck.sh" >/dev/null 2>&1
if ls "$T/home/.local/share/icons" | grep -q .; then
    fehler "pixel-symbole: legt an: $(ls "$T/home/.local/share/icons" | tr '\n' ' ')"
else
    ok "pixel-symbole: ohne WhiteSur bleibt der Ordner leer"
fi

# 3. leise ohne root: bricht sofort ab, statt "Alles wie vorher" zu melden
aus=$(sh "$P/leise/zurueck.sh" 2>&1); rc=$?
[ $rc -ne 0 ] && echo "$aus" | grep -q "Bitte mit" && ok "leise: ohne root sofort Abbruch" \
    || fehler "leise: ohne root Code $rc: $aus"

# 4. mac-kuerzel: "aus" endet mit Code 0 (letzte Befehlszeile)
[ "$(grep -v '^\s*$' "$P/mac-kuerzel/einrichten.sh" | tail -1 | cut -c1-6)" = "exit 0" ] \
    && ok "mac-kuerzel: einrichten.sh endet mit exit 0" || fehler "mac-kuerzel: einrichten.sh endet bei \"aus\" mit Code 1"

# 5. plank-stapel: ohne Plank keine Erfolgsmeldung
grep -q '\[ -n "\$pk" \] ||' "$P/plank-stapel/zurueck.sh" && ok "plank-stapel: prueft, ob es Pakete gibt" \
    || fehler "plank-stapel: meldet Erfolg auch ohne Plank"

# 6. hintergruende: installiert nur wieder, was installiert ist (nicht frueher entfernte Hintergrund-Pakete)
mkdir -p "$T/bin6"
cat > "$T/bin6/dpkg-query" <<'X'
#!/bin/sh
case "$*" in
  *Status-Abbrev*) printf 'un mint-backgrounds-xfce\nii mint-artwork\nrc mint-backgrounds-ulyana\n';;
  *) printf 'mint-backgrounds-xfce\nmint-artwork\nmint-backgrounds-ulyana\n';;
esac
X
printf '#!/bin/sh\necho "$*" >> "%s/apt6"\n' "$T" > "$T/bin6/apt-get"
chmod +x "$T/bin6/"*
sed -n '/^for p in/,/^done/p' "$P/hintergruende/zurueck.sh" > "$T/schleife6"
PATH="$T/bin6:$PATH" sh "$T/schleife6" >/dev/null 2>&1
[ "$(cat "$T/apt6" 2>/dev/null)" = "install --reinstall -y mint-artwork" ] \
    && ok "hintergruende: installiert nur installierte Pakete neu" \
    || fehler "hintergruende: installiert: $(tr '\n' ' ' < "$T/apt6" 2>/dev/null)"

[ $FEHLER = 0 ] && echo "Alles in Ordnung." || echo "Es gab Fehler."
exit $FEHLER
