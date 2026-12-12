#!/bin/sh
# boskoop-Updates einschalten: fuer alle, die boskoop 22.3, 22.3.1 oder 22.3.2 installiert haben.
# Danach kommen Verbesserungen an boskoop ganz normal ueber die Aktualisierungsverwaltung.
#   curl -fsSL https://miccitant.github.io/boskoop/einrichten.sh | sudo sh
# Was es tut: Schluessel und Paketquelle eintragen, Paket "boskoop" installieren. Es ersetzt boskoops
# eigene Programme durch die neueste Fassung; Einstellungen in den Benutzerkonten bleiben, wie sie sind.
set -e
# Meldungen auf Deutsch oder Englisch, je nach Systemsprache
SPRACHE=${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}
[ -n "$SPRACHE" ] || SPRACHE=$(sed -n 's/^LANG=//p' /etc/default/locale 2>/dev/null | tr -d '"')
case "$SPRACHE" in de*) DE=1 ;; *) DE= ;; esac
sag() { if [ -n "$DE" ]; then echo "$1"; else echo "$2"; fi; }
Q=${BOSKOOP_QUELLE:-https://miccitant.github.io/boskoop}
SCHLUESSEL=/usr/share/keyrings/boskoop-archiv.gpg
LISTE=/etc/apt/sources.list.d/boskoop.list
[ "$(id -u)" = 0 ] || { sag "Bitte so starten: curl -fsSL $Q/einrichten.sh | sudo sh" "Please run it like this: curl -fsSL $Q/einrichten.sh | sudo sh"; exit 1; }
if [ ! -d /etc/boskoop ] && [ -z "$BOSKOOP_TROTZDEM" ]; then
    sag "Das sieht nicht nach boskoop aus (/etc/boskoop fehlt). Abgebrochen, es wurde nichts geaendert." \
        "This does not look like boskoop (/etc/boskoop is missing). Stopped, nothing was changed."
    exit 1
fi
sag "1/3 Schlüssel und Paketquelle eintragen ..." "1/3 Adding key and package repository ..."
curl -fsSL "$Q/boskoop-archiv.gpg" -o "$SCHLUESSEL.neu"
gpg --show-keys "$SCHLUESSEL.neu" >/dev/null 2>&1 || { rm -f "$SCHLUESSEL.neu"; sag "Schlüssel ungültig, abgebrochen." "Invalid key, stopped."; exit 1; }
chmod 644 "$SCHLUESSEL.neu"; mv "$SCHLUESSEL.neu" "$SCHLUESSEL"
cat > "$LISTE" <<EOT
# boskoop: Updates fuer boskoops eigene Programme (Apfelmenue, Systemeinstellungen, Willkommen ...)
# kommen ueber die Aktualisierungsverwaltung. Quelle: github.com/miccitant/boskoop (paket/)
deb [arch=amd64 signed-by=$SCHLUESSEL] $Q/apt boskoop main
EOT
sag "2/3 Paketliste laden ..." "2/3 Loading package list ..."
# nur die boskoop-Quelle: geht schnell, und eine gestoerte andere Quelle haelt nicht auf
apt-get update -q -o Dir::Etc::sourcelist="$LISTE" -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
sag "3/3 boskoop installieren ..." "3/3 Installing boskoop ..."
DEBIAN_FRONTEND=noninteractive apt-get install -y -q boskoop
echo
V=$(dpkg-query -W -f='${Version}' boskoop)
sag "Fertig: boskoop $V ist installiert." "Done: boskoop $V is installed."
sag "Neue Versionen kommen ab jetzt über die Softwareaktualisierung." "From now on new versions arrive through Software Update."
