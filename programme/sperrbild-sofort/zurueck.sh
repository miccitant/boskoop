#!/bin/sh
# Sperr-Befehl wieder leer: Xfce sperrt wie vorher selbst
xfconf-query -c xfce4-session -p /general/LockCommand -n -t string -s "" && echo "Sperr-Befehl zurueckgesetzt"
