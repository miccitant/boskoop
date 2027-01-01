# Gemeinsame Zwischenablage (KDE Connect): schon gekoppelte Geraete bekommen keine kopierten Passwoerter mehr.
# Neue nimmt boskoop-zwischenablage.path gleich beim Koppeln aus. Wer es in KDE Connect selbst gewaehlt hat, behaelt es.
command -v boskoop-zwischenablage >/dev/null || exit 1
systemctl --user daemon-reload 2>/dev/null
systemctl --user start boskoop-zwischenablage.path 2>/dev/null
boskoop-zwischenablage schutz
