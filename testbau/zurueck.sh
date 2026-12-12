#!/bin/sh
PP=$(pgrep -u "$(id -u)" -x xfce4-panel | head -n1)
SM=$(tr '\0' '\n' < /proc/$PP/environ 2>/dev/null | sed -n 's/^SESSION_MANAGER=//p')
SESSION_MANAGER="$SM" setsid /usr/bin/xfwm4 --replace >/dev/null 2>&1 &
sleep 2; pgrep -af xfwm4
