#!/bin/sh
# Startet ein Programm mit der Umgebung der laufenden Xfce-Sitzung (von xfdesktop
# kopiert), nicht mit der Umgebung von Claudes Shell. Aufruf: mit-sitzungsumgebung.sh PROGRAMM [ARGS]
XD=$(pgrep -u "$(id -u)" -x xfdesktop | head -1)
[ -n "$XD" ] || { echo "xfdesktop laeuft nicht" >&2; exit 1; }
cd "$HOME"
exec env -i $(tr '\0' '\n' < /proc/$XD/environ | grep -E '^[A-Za-z_][A-Za-z0-9_]*=' | grep -v ' ' | tr '\n' ' ') setsid -f "$@" >/dev/null 2>&1
