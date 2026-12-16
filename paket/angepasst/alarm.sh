#!/bin/sh
# Meldet im GitHub-Repo, wenn ein angepasstes Paket nicht mehr gebaut werden kann (ein Issue je Paket, mit Label
# "paketbau"), und schliesst das Issue wieder, sobald der Bau klappt. Laeuft im Workflow paketquelle.yml.
#   sh paket/angepasst/alarm.sh ERGEBNISORDNER     (darin angepasst-ORDNER/status und bau.log)
# Braucht GH_TOKEN (issues: write); LAUF = Link zum Workflow-Lauf.
set -e
C=$(cd "$(dirname "$0")/../.." && pwd)
E=${1:?Ergebnisordner fehlt}
gh label create paketbau --color B60205 --description "Angepasstes Paket laesst sich nicht bauen" 2>/dev/null || true
offen() { gh issue list --label paketbau --state open --limit 100 --json number,title \
          --jq ".[] | select(.title | startswith(\"Paketbau: $1 \")) | .number" | head -1; }
for o in $(sh "$C/paket/angepasst/liste.sh" | awk '{print $1}'); do
    st="$E/angepasst-$o/status"
    if [ -s "$st" ]; then read -r _ paket status ziel mint < "$st"; else paket=?; status=abbruch; ziel=?; mint=?; fi
    nr=$(offen "$o")
    case "$status" in
    neu|vorhanden)
        [ -z "$nr" ] || gh issue close "$nr" --comment "Klappt wieder: \`$paket $ziel\` ist gebaut und in der Paketquelle. ($LAUF)

---
_Automatisch vom Workflow Paketquelle_" && echo "$o: Issue #$nr geschlossen"
        ;;
    abbruch)
        # kein Ergebnis = der Lauf selbst hakte (Docker Hub, Netz), nicht der Patch: kein Issue, keine Mail.
        # Der rote Lauf zeigt es schon; der naechste Lauf baut es wieder.
        echo "$o: kein Ergebnis (Lauf abgebrochen), kein Issue"
        ;;
    *)
        [ -n "$nr" ] && { echo "$o: Issue #$nr ist schon offen"; continue; }
        log=$(tail -n 60 "$E/angepasst-$o/bau.log" 2>/dev/null || echo "(kein Protokoll)")
        gh issue create --label paketbau --title "Paketbau: $o passt nicht auf $paket $mint" --body "Mint/Ubuntu liefert \`$paket $mint\`, aber die boskoop-Fassung \`$ziel\` liess sich nicht bauen ($status). Meist passt ein Patch aus \`programme/$o/\` nicht mehr auf den neuen Code.

**Was das fuer Nutzer heisst:** nichts geht kaputt. Sie behalten die vorige boskoop-Fassung (die Paketquelle hat Vorrang, siehe \`paket/angepasst/LIESMICH.md\`). Sie bekommen aber auch die neue Mint/Ubuntu-Version nicht, bis das hier behoben ist. Ist die neue Version eine **Sicherheitskorrektur**, bald beheben.

**Beheben:** Patch an die neue Quelle anpassen (\`sh programme/$o/deb-bauen.sh /tmp/aus $mint\` in einem Mint-22.3-System), Kennung in \`deb-bauen.sh\` und \`boskoop-wache\` erhoehen, PR. Nach dem Merge baut der Workflow neu und schliesst dieses Issue.

Lauf: $LAUF

<details><summary>Ende des Bauprotokolls</summary>

\`\`\`
$log
\`\`\`
</details>

---
_Automatisch vom Workflow Paketquelle_"
        echo "$o: Issue geoeffnet"
        ;;
    esac
done
# (sonst waere der Rueckgabewert der letzten Pruefung oben der des Skripts)
exit 0
