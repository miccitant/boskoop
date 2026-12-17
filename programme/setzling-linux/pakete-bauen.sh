#!/bin/sh
# Baut Setzling für Linux als .deb (Ubuntu, Mint, Debian, Pop!_OS, elementary …) und .rpm (Fedora, openSUSE …).
# Aufruf: sh programme/setzling-linux/pakete-bauen.sh [ZIELVERZEICHNIS]   (braucht dpkg-deb und rpmbuild)
# Ergebnis: Setzling-Linux.deb und Setzling-Linux.rpm (feste Namen für den Download-Link im Release "setzling").
set -eu
HIER="$(cd "$(dirname "$0")" && pwd)"
MAC="$HIER/../setzling/Setzling.app/Contents/Resources"     # Setzling-Bilder und Sätze teilen wir mit der Mac-App
AUS="${1:-$HIER/dist}"
mkdir -p "$AUS"; AUS="$(cd "$AUS" && pwd)"
VERSION="$(sed -n "s/^VERSION = '\(.*\)'/\1/p" "$HIER/setzling.py")"
ID=io.github.miccitant.Setzling
ARBEIT="$(mktemp -d)"; trap 'rm -rf "$ARBEIT"' EXIT

# gemeinsamer Inhalt
W="$ARBEIT/wurzel"
install -Dm755 "$HIER/setzling.py" "$W/usr/bin/setzling"
install -d "$W/usr/share/setzling/baum"
install -m644 "$MAC"/baum/*.png "$W/usr/share/setzling/baum/"
install -m644 "$MAC/tipps.de.txt" "$MAC/tipps.en.txt" "$W/usr/share/setzling/"
install -Dm644 "$HIER/paket/$ID.desktop" "$W/usr/share/applications/$ID.desktop"
install -Dm644 "$HIER/paket/$ID.metainfo.xml" "$W/usr/share/metainfo/$ID.metainfo.xml"
install -Dm644 "$MAC/baum/baum-9-0.png" "$W/usr/share/icons/hicolor/128x128/apps/$ID.png"
install -Dm644 "$HIER/../../LICENSE" "$W/usr/share/doc/setzling/copyright"

# ---------- .deb ----------
D="$ARBEIT/deb"; cp -a "$W" "$D"; mkdir -p "$D/DEBIAN"
cat > "$D/DEBIAN/control" <<EOF
Package: setzling
Version: $VERSION
Architecture: all
Maintainer: boskoop <https://github.com/miccitant/boskoop>
Depends: python3 (>= 3.6), python3-gi, gir1.2-gtk-3.0, udisks2
Section: utils
Priority: optional
Homepage: https://github.com/miccitant/boskoop/tree/main/programme/setzling-linux
Description: Setzling: boskoop-Stick für alte Macs machen / make a boskoop USB stick
 Setzling (Seedling) lädt das aktuelle boskoop, prüft es, schreibt es auf einen
 USB-Stick und prüft den Stick danach noch einmal. Nur externe Sticks.
 .
 Seedling downloads the current boskoop, checks it, writes it to a USB stick
 and checks the stick again. Only external sticks are offered.
EOF
cat > "$D/DEBIAN/postinst" <<'EOF'
#!/bin/sh
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -qtf /usr/share/icons/hicolor || true
command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
EOF
chmod 755 "$D/DEBIAN/postinst"
dpkg-deb --root-owner-group -Zxz --build "$D" "$AUS/Setzling-Linux.deb" >/dev/null

# ---------- .rpm ----------
R="$ARBEIT/rpm"; mkdir -p "$R/SPECS" "$R/BUILD" "$R/RPMS"
cat > "$R/SPECS/setzling.spec" <<EOF
Name:           setzling
Version:        $VERSION
Release:        1
Summary:        Make a boskoop USB stick for old Macs (Setzling)
License:        GPL-3.0-or-later
URL:            https://github.com/miccitant/boskoop/tree/main/programme/setzling-linux
BuildArch:      noarch
Requires:       python3 >= 3.6
Requires:       python3-gobject
Requires:       (gtk3 or typelib-1_0-Gtk-3_0)
Requires:       udisks2
%global __os_install_post %{nil}
%global _build_id_links none

%description
Setzling (Seedling) downloads the current boskoop, checks it, writes it to a USB
stick and checks the stick again. Only external USB sticks and SD cards are offered.

%install
cp -a $W/. %{buildroot}/

%files
/usr/bin/setzling
/usr/share/setzling
/usr/share/applications/$ID.desktop
/usr/share/metainfo/$ID.metainfo.xml
/usr/share/icons/hicolor/128x128/apps/$ID.png
%doc /usr/share/doc/setzling
EOF
rpmbuild --quiet --define "_topdir $R" --define "_rpmdir $R/RPMS" -bb "$R/SPECS/setzling.spec" >/dev/null
cp "$R"/RPMS/noarch/setzling-*.noarch.rpm "$AUS/Setzling-Linux.rpm"

ls -l "$AUS"/Setzling-Linux.*
