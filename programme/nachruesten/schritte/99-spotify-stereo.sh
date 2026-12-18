# Spotify (Flatpak) meldet seine zwei Kanaele ohne Lage (UNK UNK). PipeWire mischt das zu Mono, und auf
# Geraeten mit vielen Ausgaengen (z. B. PreSonus Studio 1810) kam Musik dann nur links. Die Regel sagt
# Spotify, dass es Links/Rechts ist. Liegt in Spotifys eigenem Konfig-Ordner (Flatpak sieht nur den).
D="$HOME/.var/app/com.spotify.Client/config/pipewire/client.conf.d"
F="$D/50-boskoop-stereo.conf"
[ -e "$F" ] && exit 0
mkdir -p "$D" || exit 0
cat > "$F" <<'KONF'
# boskoop: Spotify meldet seine zwei Kanaele ohne Lage (UNK UNK); PipeWire macht daraus Mono.
stream.rules = [
  {
    matches = [ { application.name = "Spotify" } ]
    actions = { update-props = { audio.position = [ FL FR ] } }
  }
]
KONF
exit 0
