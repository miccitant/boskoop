# Spotify (Flatpak) spielt fuer jeden Mausrad-Schritt eine eigene kleine Scroll-Animation ab. Schwung
# schickt beim Nachscrollen viele kleine Schritte; jede Animation faengt bei Tempo null an, darum stockte
# das Scrollen, vor allem kurz nach dem Loslassen (wie Firefox, siehe programme/firefox-scrollen).
# Spotifys Flatpak liest pro Zeile einen Startschalter aus spotify-flags.conf. Vorhandene Zeilen bleiben.
D="$HOME/.var/app/com.spotify.Client/config"
F="$D/spotify-flags.conf"
SCHALTER="--disable-smooth-scrolling"
[ -e "$F" ] && grep -qx -e "$SCHALTER" "$F" && exit 0
mkdir -p "$D" || exit 0
if [ ! -e "$F" ]; then
  printf '%s\n' "# Startschalter fuer Spotify, einer pro Zeile (gilt nach Beenden und neu Oeffnen)." > "$F" || exit 0
elif [ -s "$F" ] && [ "$(tail -c1 "$F" | od -An -c | tr -d ' ')" != '\n' ]; then
  printf '\n' >> "$F"
fi
printf '%s\n%s\n' "# boskoop: keine Scroll-Animation, Schwung scrollt weich nach" "$SCHALTER" >> "$F"
exit 0
