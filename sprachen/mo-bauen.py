"""Uebersetzt sprachen/*.po in .mo-Dateien, ohne das Paket gettext zu brauchen.
Compiles sprachen/*.po into .mo files without needing the gettext package.
Aufruf / usage:  python3 -I sprachen/mo-bauen.py ZIELORDNER     (z. B. .../usr/share/locale)
Ergebnis: ZIELORDNER/<sprache>/LC_MESSAGES/boskoop.mo
Einzelne Datei / single file:  python3 -I sprachen/mo-bauen.py --datei TEXTE.po ZIEL.mo"""
import ast
import glob
import os
import struct
import sys


def lies_po(pfad):
    eintraege, akt, feld = {}, {}, None

    def fertig():
        if "msgid" in akt and not akt.get("fuzzy"):
            if "msgid_plural" in akt:
                schl = akt["msgid"] + "\0" + akt["msgid_plural"]
                wert = "\0".join(akt.get("msgstr[%d]" % i, "") for i in range(len([k for k in akt if k.startswith("msgstr[")])))
            else:
                schl, wert = akt["msgid"], akt.get("msgstr", "")
            if "msgctxt" in akt:              # Zusammenhang (pgettext): "kontext\x04text"
                schl = akt["msgctxt"] + "\x04" + schl
            if wert.replace("\0", ""):        # nur Uebersetztes
                eintraege[schl] = wert
        akt.clear()

    for zeile in open(pfad, encoding="utf-8"):
        zeile = zeile.strip()
        if zeile.startswith("#,") and "fuzzy" in zeile:
            if "msgid" in akt:
                fertig()
            akt["fuzzy"] = True
            continue
        if not zeile or zeile.startswith("#"):
            continue
        if zeile.startswith('"'):
            akt[feld] += ast.literal_eval(zeile)
            continue
        name, rest = zeile.split(" ", 1)
        if name in ("msgid", "msgctxt") and "msgid" in akt:
            fertig()
        feld = name
        akt[feld] = ast.literal_eval(rest)
    fertig()
    return eintraege


def schreibe_mo(eintraege, ziel):
    schl = sorted(eintraege)
    ids = b"".join(k.encode() + b"\0" for k in schl)
    strs = b"".join(eintraege[k].encode() + b"\0" for k in schl)
    n = len(schl)
    kopf = 7 * 4
    o_ids, o_strs = kopf, kopf + n * 8
    daten = o_strs + n * 8
    tab_ids, tab_strs, pos = [], [], daten
    for k in schl:
        b = k.encode()
        tab_ids += [len(b), pos]
        pos += len(b) + 1
    for k in schl:
        b = eintraege[k].encode()
        tab_strs += [len(b), pos]
        pos += len(b) + 1
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "wb") as f:
        f.write(struct.pack("Iiiiiii", 0x950412de, 0, n, o_ids, o_strs, 0, 0))
        f.write(struct.pack("%di" % len(tab_ids), *tab_ids))
        f.write(struct.pack("%di" % len(tab_strs), *tab_strs))
        f.write(ids)
        f.write(strs)


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--datei":
        e = lies_po(sys.argv[2])
        schreibe_mo(e, sys.argv[3])
        print("%s: %d Texte" % (os.path.basename(sys.argv[3]), len(e) - ("" in e)))
        return
    # "-h"/"--help" ist kein Zielordner: sonst legte es einen Ordner "--help" an (so im Repo gelandet)
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    hier = os.path.dirname(os.path.abspath(__file__))
    for po in sorted(glob.glob(os.path.join(hier, "*.po"))):
        sprache = os.path.splitext(os.path.basename(po))[0]
        e = lies_po(po)
        schreibe_mo(e, os.path.join(sys.argv[1], sprache, "LC_MESSAGES", "boskoop.mo"))
        print("%s: %d Texte" % (sprache, len(e) - ("" in e)))


if __name__ == "__main__":
    main()
