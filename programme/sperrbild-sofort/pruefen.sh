#!/bin/sh
# Prueft boskoop-sperren mit nachgebildeten Befehlen (xprop, gdbus, id): kein echtes X, kein echter Bildschirmschoner.
# Fall: Sperre in den Einstellungen auf "Nie" -> Lock gelingt, Bildschirmschoner wird nie aktiv.
# Dann darf _BOSKOOP_GESPERRT nicht stehen bleiben (sonst malt der Fenstermanager bis zu 30 s nur schwarz).
set -u
HIER=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir "$T/bin"
cat > "$T/bin/xprop" <<'X'
#!/bin/sh
case "$*" in
  *-set\ _BOSKOOP_GESPERRT*) echo 1 > "$ZUSTAND/gesperrt" ;;
  *-remove\ _BOSKOOP_GESPERRT*) rm -f "$ZUSTAND/gesperrt" ;;
esac
exit 0
X
cat > "$T/bin/gdbus" <<'X'
#!/bin/sh
case "$*" in
  *ScreenSaver.Lock*) echo "()"; exit 0 ;;
  *ScreenSaver.GetActive*) if [ -e "$ZUSTAND/aktiv" ]; then echo "(true,)"; else echo "(false,)"; fi; exit 0 ;;
esac
exit 1
X
printf '#!/bin/sh\n[ "$1" = -nG ] && echo "michael adm"\n' > "$T/bin/id"
chmod +x "$T/bin/"*
export ZUSTAND="$T" DISPLAY=:nicht-da PATH="$T/bin:/usr/bin:/bin"
FEHLER=0

# 1) Sperre aus: Lock "gelingt", nie aktiv
rm -f "$T/gesperrt" "$T/aktiv"
sh "$HIER/boskoop-sperren"; rc=$?
if [ -e "$T/gesperrt" ]; then echo "FEHLER: _BOSKOOP_GESPERRT bleibt stehen, obwohl nicht gesperrt (schwarzer Bildschirm)"; FEHLER=1
else echo "ok: Sperre aus -> Eigenschaft wieder weg (rc=$rc)"; fi

# 2) normale Sperre: aktiv -> Eigenschaft bleibt, rc 0
rm -f "$T/gesperrt"; touch "$T/aktiv"
sh "$HIER/boskoop-sperren"; rc=$?
if [ -e "$T/gesperrt" ] && [ $rc -eq 0 ]; then echo "ok: normale Sperre -> Eigenschaft gesetzt"
else echo "FEHLER: normale Sperre setzt die Eigenschaft nicht (rc=$rc)"; FEHLER=1; fi

[ $FEHLER -eq 0 ] && echo "alles gut"
exit $FEHLER
