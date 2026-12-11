#!/bin/sh
# Vorab-Test des neuen Energiemodus auf einem installierten boskoop (bevor er mit dem Paket kommt).
# Holt diesen Zweig von GitHub, legt nur die Dateien fuer Energiemodus und Abstimmung an ihre Orte
# (dieselben, die spaeter das Paket bringt), misst Leise / Ausgewogen / Power (ca. 10 Minuten, Luefter laut)
# und laesst den bisher gewaehlten Modus stehen.
#   curl -fsSL https://raw.githubusercontent.com/miccitant/boskoop/claude/project-thread-0x1eq3/programme/leise/vorab-testen.sh | sudo sh
set -e
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
ZWEIG=claude/project-thread-0x1eq3
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
echo ">>> Hole den Zweig $ZWEIG"
curl -fsSL "https://codeload.github.com/miccitant/boskoop/tar.gz/refs/heads/$ZWEIG" | tar -xz -C "$T" --strip-components=1
P=$T/programme/leise; A=$T/programme/abstimmung
echo ">>> Sichere die bisherigen Dateien nach /var/backups/boskoop-vor-energiemodus"
B=/var/backups/boskoop-vor-energiemodus
if [ ! -d "$B" ]; then
    mkdir -p "$B"
    for f in /usr/local/bin/leise /usr/local/bin/leise-leiste /usr/local/bin/leise-power /usr/local/sbin/boskoop-pflege \
             /usr/local/bin/boskoop-einstellungen /etc/systemd/system/leise.service /etc/default/zramswap /etc/mbpfan.conf \
             /etc/firefox/policies/policies.json; do
        [ -e "$f" ] && cp -p --parents "$f" "$B/" || true
    done
fi
echo ">>> Energiemodus"
install -m 755 "$P/leise" "$P/leise-leiste" "$P/leise-power" "$P/leise-spiel" /usr/local/bin/
install -m 755 "$P/leise-messen" /usr/local/sbin/leise-messen
install -m 644 "$P/leise.service" "$P/leise-wechsel.service" "$P/leise-spiel.path" /etc/systemd/system/
install -m 644 "$P/60-leise-strom.rules" /etc/udev/rules.d/60-leise-strom.rules
install -m 644 "$P/leise.tmpfiles" /etc/tmpfiles.d/leise.conf
install -m 644 "$P/gamemode.ini" /etc/gamemode.ini
install -m 644 "$P/at.macfixer.leise.policy" /usr/share/polkit-1/actions/
install -m 644 "$P/leise-power.desktop" /usr/share/applications/
install -m 644 "$P/leise-leiste.desktop" /etc/xdg/autostart/leise-leiste.desktop
grep -q '^AUSGEWOGEN_LUEFTER=' /etc/leise.conf 2>/dev/null || echo 'AUSGEWOGEN_LUEFTER="62 70 86"' >> /etc/leise.conf
install -m 755 "$T/programme/systemeinstellungen/boskoop-einstellungen" /usr/local/bin/boskoop-einstellungen
python3 -I "$T/sprachen/mo-bauen.py" /usr/share/locale >/dev/null 2>&1 || true
echo ">>> Abstimmung (Speicher, Schutz vor Einfrieren, Browser, unnoetige Dienste)"
install -m 755 "$A/boskoop-speicher" /usr/local/sbin/boskoop-speicher
install -m 755 "$T/programme/besser/boskoop-pflege" /usr/local/sbin/boskoop-pflege
install -D -m 644 "$A/zramswap-boskoop.conf" /etc/systemd/system/zramswap.service.d/boskoop.conf
install -D -m 644 "$A/earlyoom-boskoop.conf" /etc/systemd/system/earlyoom.service.d/boskoop.conf
install -D -m 644 "$A/mbpfan-nur-macbook.conf" /etc/systemd/system/mbpfan.service.d/nur-macbook.conf
install -m 644 "$A/boskoop-anpassen.service" /etc/systemd/system/boskoop-anpassen.service
install -m 644 "$A/61-boskoop-mobilfunk.rules" /etc/udev/rules.d/61-boskoop-mobilfunk.rules
install -m 755 "$A/boskoop-speicherhinweis" /usr/local/bin/boskoop-speicherhinweis
install -m 644 "$A/boskoop-speicherhinweis.desktop" /etc/xdg/autostart/boskoop-speicherhinweis.desktop
install -D -m 644 "$T/programme/nachruesten/schritte/60-autostart-schlank.sh" /usr/share/boskoop/nachruesten/60-autostart-schlank.sh
install -D -m 644 "$T/config/root/etc/default/zramswap" /etc/boskoop/geschuetzt/etc/default/zramswap
if [ "$(grep -v '^[[:space:]]*\(#\|$\)' /etc/default/zramswap 2>/dev/null | tr -d ' ' | sort | tr '\n' ' ')" = "ALGO=zstd PERCENT=75 PRIORITY=100 " ]; then
    install -m 644 "$T/config/root/etc/default/zramswap" /etc/default/zramswap      # gilt ab dem naechsten Start
fi
DEBIAN_FRONTEND=noninteractive apt-get install -y -q earlyoom >/dev/null 2>&1 || echo "HINWEIS: earlyoom nicht installiert (kein Netz?)"
systemctl daemon-reload
systemd-tmpfiles --create /etc/tmpfiles.d/leise.conf 2>/dev/null || true
udevadm control --reload 2>/dev/null || true
systemctl enable -q leise-spiel.path boskoop-anpassen.service 2>/dev/null || true
systemctl start leise-spiel.path 2>/dev/null || true
systemctl try-restart earlyoom.service 2>/dev/null || true
/usr/local/sbin/boskoop-speicher || true
rm -f /var/lib/boskoop/angepasst; systemctl start boskoop-anpassen.service 2>/dev/null || true
# Das Symbol oben in der Leiste: eine persoenliche aeltere Kopie im Konto wuerde das neue verdecken
if [ -n "$SUDO_USER" ]; then
    H=$(getent passwd "$SUDO_USER" | cut -d: -f6)
    f=$H/.config/autostart/leise-leiste.desktop
    if [ -f "$f" ] && ! grep -q '^Exec=/usr/local/bin/leise-leiste' "$f"; then mv "$f" "$f.alt"; echo "   alte Kopie des Leisten-Symbols beiseitegelegt: $f.alt"; fi
fi
echo ">>> Messung: Ausgewogen mit 17, 15 und 13 Watt (ca. 10 Minuten, bitte solange nichts anderes am Mac machen)"
/usr/local/bin/leise probe-ende
AUSGABE=/var/log/leise-messen.txt /usr/local/sbin/leise-messen 150 ausgewogen ausgewogen:15 ausgewogen:13
if [ -n "$SUDO_USER" ] && [ -d "$H/Claude" ]; then
    mkdir -p "$H/Claude/intel-optimal"
    { cat /var/log/leise-messen.txt; echo; echo "--- danach"; /usr/local/bin/leise status; swapon --show; sysctl vm.swappiness vm.page-cluster
      systemctl is-active earlyoom mbpfan leise-spiel.path; cat /etc/firefox/policies/policies.json 2>/dev/null
      echo "--- Browser, Dienste, Ruckelschutz"; /usr/local/sbin/boskoop-pflege status; cat /var/lib/boskoop/entruempelt.json
      cat /sys/kernel/mm/lru_gen/enabled /sys/kernel/mm/lru_gen/min_ttl_ms
      for o in /etc/opt/chrome /etc/chromium /etc/brave; do cat $o/policies/*/boskoop-*.json; done
      systemctl is-enabled irqbalance kerneloops rsyslog ModemManager NetworkManager-wait-online; systemctl status earlyoom --no-pager | head -12
      systemd-analyze 2>/dev/null | head -2; } > "$H/Claude/intel-optimal/messung.txt" 2>&1
    chown -R "$SUDO_USER": "$H/Claude/intel-optimal"
fi
echo
echo "Fertig. Der bisher gewaehlte Modus gilt wieder. Nach dem naechsten Abmelden zeigt das Tacho-Symbol drei Modi."
