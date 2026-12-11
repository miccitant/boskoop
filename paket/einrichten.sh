#!/bin/sh
# boskoop-Updates einschalten: fuer alle, die boskoop 22.3, 22.3.1 oder 22.3.2 installiert haben.
# Danach kommen Verbesserungen an boskoop ganz normal ueber die Aktualisierungsverwaltung.
#   curl -fsSL https://miccitant.github.io/boskoop/einrichten.sh | sudo sh
# Was es tut: Schluessel und Paketquelle eintragen, Paket "boskoop" installieren. Es ersetzt boskoops
# eigene Programme durch die neueste Fassung; Einstellungen in den Benutzerkonten bleiben, wie sie sind.
set -e
Q=${BOSKOOP_QUELLE:-https://miccitant.github.io/boskoop}
SCHLUESSEL=/usr/share/keyrings/boskoop-archiv.gpg
LISTE=/etc/apt/sources.list.d/boskoop.list
[ "$(id -u)" = 0 ] || { echo "Bitte so starten: curl -fsSL $Q/einrichten.sh | sudo sh"; exit 1; }
if [ ! -d /etc/boskoop ] && [ -z "$BOSKOOP_TROTZDEM" ]; then
    echo "Das sieht nicht nach boskoop aus (/etc/boskoop fehlt). Abgebrochen, es wurde nichts geaendert."
    exit 1
fi
echo "1/3 Schluessel und Paketquelle eintragen ..."
curl -fsSL "$Q/boskoop-archiv.gpg" -o "$SCHLUESSEL.neu"
gpg --show-keys "$SCHLUESSEL.neu" >/dev/null 2>&1 || { rm -f "$SCHLUESSEL.neu"; echo "Schluessel ungueltig, abgebrochen."; exit 1; }
chmod 644 "$SCHLUESSEL.neu"; mv "$SCHLUESSEL.neu" "$SCHLUESSEL"
cat > "$LISTE" <<EOT
# boskoop: Updates fuer boskoops eigene Programme (Apfelmenue, Systemeinstellungen, Willkommen ...)
# kommen ueber die Aktualisierungsverwaltung. Quelle: github.com/miccitant/boskoop (paket/)
deb [arch=amd64 signed-by=$SCHLUESSEL] $Q/apt boskoop main
EOT
echo "2/3 Paketliste laden ..."
# nur die boskoop-Quelle: geht schnell, und eine gestoerte andere Quelle haelt nicht auf
apt-get update -q -o Dir::Etc::sourcelist="$LISTE" -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0
echo "3/3 boskoop installieren ..."
DEBIAN_FRONTEND=noninteractive apt-get install -y -q boskoop
echo
echo "Fertig: boskoop $(dpkg-query -W -f='${Version}' boskoop) ist installiert."
echo "Neue Versionen kommen ab jetzt ueber die Aktualisierungsverwaltung."
