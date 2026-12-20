#!/bin/sh
# Mac-Kuerzel wieder abschalten (alle Konten). Aufruf: sudo sh zurueck.sh
sh "$(dirname "$(readlink -f "$0")")/einrichten.sh" aus && echo "Mac-Kürzel sind wieder aus."
