# Signal (Flatpak von Flathub) darf von sich aus keinen einzigen Ordner lesen. Zieht man einen
# Screenshot (Miniatur unten rechts), ein Bild vom Schreibtisch oder aus der Spuernase hinein, bekommt
# Signal nur einen Dateipfad, den es nicht oeffnen kann: "kann nicht geladen werden".
# Darum: Signal darf den persoenlichen Ordner lesen (nur lesen, nicht schreiben), wie am Mac.
# Gilt nur fuer dieses Konto; geht auch, wenn Signal noch nicht installiert ist.
# Rueckgaengig: flatpak override --user --nofilesystem=home:ro org.signal.Signal
command -v flatpak >/dev/null 2>&1 || exit 0
flatpak override --user --filesystem=home:ro org.signal.Signal
