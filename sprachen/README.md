# Sprachen / Languages

**Deutsch:** Die eigenen boskoop-Programme (Willkommen, Daten vom Mac übernehmen, Akku-Limit) sind auf Deutsch geschrieben. Übersetzungen liegen hier als gettext-Dateien (`.po`). Beim ISO-Bau macht `mo-bauen.py` daraus `.mo`-Dateien in `/usr/share/locale/<sprache>/LC_MESSAGES/boskoop.mo`. Die Programme nehmen die Systemsprache (`LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`); gibt es dafür keine Übersetzung, zeigen sie Englisch.

**English:** boskoop's own apps (Welcome, Import Data from Mac, Battery Limit) are written in German. Translations live here as gettext files (`.po`). When the ISO is built, `mo-bauen.py` turns them into `.mo` files in `/usr/share/locale/<language>/LC_MESSAGES/boskoop.mo`. The apps follow the system language (`LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`); if there is no translation for it, they show English.

| Datei / file | Zweck / purpose |
|---|---|
| `boskoop.pot` | Vorlage mit allen Texten / template with all texts |
| `en.po` | Englisch / English |
| `aktualisieren.sh` | Texte neu einsammeln und `.po` abgleichen (braucht `gettext`) / re-extract texts and merge `.po` (needs `gettext`) |
| `mo-bauen.py` | `.po` → `.mo`, ohne zusätzliche Pakete / without extra packages |
| `po-fuellen.py` | Hilfe: `.po` aus einem Python-Wörterbuch füllen / helper: fill a `.po` from a Python dict |

## Add a language

1. `sudo apt install gettext poedit`
2. `msginit -i sprachen/boskoop.pot -o sprachen/fr.po -l fr` (example: French)
3. Translate `sprachen/fr.po`, for example with Poedit. Keep placeholders such as `%s`, `%d` and `{ordner}` exactly as they are.
4. Test without building an ISO:
   ```sh
   python3 -I sprachen/mo-bauen.py /tmp/locale
   LANG=fr_FR.UTF-8 BOSKOOP_LOCALEDIR=/tmp/locale python3 programme/willkommen/willkommen
   ```
5. Open a pull request.

After changing texts in the programs, run `sh sprachen/aktualisieren.sh` so that `boskoop.pot` and all `.po` files stay up to date. New or changed texts show up empty in the `.po` files and are shown in German until they are translated.
