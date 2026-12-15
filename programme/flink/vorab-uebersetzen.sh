#!/bin/sh
# vorab-uebersetzen.sh ZIEL NAME...  (beim Paketbau, aus paket/inhalt.sh)
# Grosse Python-Programme werden sonst bei jedem Start neu uebersetzt (Systemeinstellungen: ~0,5 s), weil Python
# den uebersetzten Code nur fuer eingebundene Module aufhebt, nie fuer das gestartete Programm selbst.
# Darum: das Programm kommt nach /usr/lib/boskoop/py/NAME.py samt fertig uebersetztem Code (__pycache__), und
# /usr/local/bin/NAME wird ein Zweizeiler mit derselben ersten Zeile, der diesen Code ausfuehrt.
# Passt die Python-Fassung nicht oder wurde die Quelle geaendert, uebersetzt Python wie bisher selbst.
set -e
R=$1; shift
PY=$R/usr/lib/boskoop/py
mkdir -p "$PY"
for n in "$@"; do
    b=$R/usr/local/bin/$n
    head -1 "$b" | grep -q python3 || { echo "vorab-uebersetzen: $n ist kein Python-Programm"; exit 1; }
    install -m 644 "$b" "$PY/$n.py"
    { head -1 "$PY/$n.py"
      echo "# boskoop: startet den vorab uebersetzten Code von /usr/lib/boskoop/py/$n.py (schneller Start)"
      echo "import importlib.machinery as _m"
      echo "exec(_m.SourceFileLoader('__main__', '/usr/lib/boskoop/py/$n.py').get_code('__main__'))"
    } > "$b"
    python3 -c 'import py_compile, sys
q, d = sys.argv[1], sys.argv[2]
py_compile.compile(q, dfile=d, doraise=True, invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)' \
        "$PY/$n.py" "/usr/lib/boskoop/py/$n.py"
done
