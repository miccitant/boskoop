#!/usr/bin/python3 -I
# -*- coding: utf-8 -*-
"""Plank's deutsche Uebersetzung um die Texte des Papierkorbs und der Stapel ergaenzen (Plank liefert sie nur Englisch).
Adds German texts for Plank's trash docklet and boskoop's stacks to Plank's German catalogue.
Aufruf / usage:  plank-deutsch.py ORIGINAL.mo ZIEL.mo
Bestehende Uebersetzungen bleiben, nur Fehlendes wird ergaenzt (Begriffe wie am Mac)."""
import struct
import sys

PAPIERKORB = {
    "Trash": "Papierkorb",
    "Have a look at your trash!": "Zeigt den Papierkorb",
    "No items in Trash": "Keine Objekte im Papierkorb",
    "%u item in Trash\0%u items in Trash": "%u Objekt im Papierkorb\0%u Objekte im Papierkorb",
    "Drop to move to Trash": "Loslassen, um in den Papierkorb zu legen",
    "Restore Files": "Zurücklegen",
    "_Open Trash": "Papierkorb _öffnen",
    "Empty _Trash": "Papierkorb _entleeren",
    "Empty all items from Trash?": "Alle Objekte im Papierkorb endgültig löschen?",
    "All items in the Trash will be permanently deleted.":
        "Die Objekte im Papierkorb werden sofort gelöscht. Das kann nicht widerrufen werden.",
    "_Cancel": "_Abbrechen",
}

# Ordner im Dock als Stapel wie am Mac (plank-stapel.patch)
STAPEL = {
    "Sort by": "Sortieren nach",
    "Name": "Name",
    "Date Added": "Hinzugefügt am",
    "Date Modified": "Änderungsdatum",
    "Date Created": "Erstellungsdatum",
    "Kind": "Art",
    "Display as": "Anzeigen als",
    "Folder": "Ordner",
    "Stack": "Stapel",
    "View content as": "Inhalt anzeigen als",
    "Automatic": "Automatisch",
    "Fan": "Fächer",
    "Grid": "Raster",
    "List": "Liste",
    "Open \u201c%s\u201d": "\u201e%s\u201c öffnen",
    "Open in Sniffer": "In der Spürnase öffnen",
    "%u more in Sniffer": "%u weitere in der Spürnase",
    "Open in Finder": "In der Spürnase öffnen",           # aelteres Dock (bis stapel15)
    "%u more in Finder": "%u weitere in der Spürnase",
    "Back": "Zurück",
    "Folder is empty": "Ordner ist leer",
    "Drop to put into \u201c%s\u201d": "Loslassen, um es in \u201e%s\u201c abzulegen",
    "\u201c%s\u201d can\u2019t be deleted": "\u201e%s\u201c kann nicht gelöscht werden",
}
PAPIERKORB.update(STAPEL)


def lies_mo(pfad):
    daten = open(pfad, "rb").read()
    magic = struct.unpack("<I", daten[:4])[0]
    e = "<" if magic == 0x950412de else ">"
    _, _, n, o_ids, o_strs = struct.unpack(e + "5I", daten[:20])
    eintraege = {}
    for i in range(n):
        la, pa = struct.unpack(e + "2I", daten[o_ids + 8 * i:o_ids + 8 * i + 8])
        lb, pb = struct.unpack(e + "2I", daten[o_strs + 8 * i:o_strs + 8 * i + 8])
        eintraege[daten[pa:pa + la]] = daten[pb:pb + lb]
    return eintraege


def schreibe_mo(eintraege, ziel):
    schl = sorted(eintraege)
    n = len(schl)
    o_ids, o_strs = 28, 28 + n * 8
    pos = o_strs + n * 8
    tab_ids, tab_strs, blob = [], [], b""
    for k in schl:
        tab_ids += [len(k), pos + len(blob)]
        blob += k + b"\0"
    for k in schl:
        v = eintraege[k]
        tab_strs += [len(v), pos + len(blob)]
        blob += v + b"\0"
    kopf = struct.pack("<7I", 0x950412de, 0, n, o_ids, o_strs, 0, 0)
    with open(ziel, "wb") as f:
        f.write(kopf + struct.pack("<%dI" % (2 * n), *tab_ids) + struct.pack("<%dI" % (2 * n), *tab_strs) + blob)


if __name__ == "__main__":
    original, ziel = sys.argv[1], sys.argv[2]
    try:
        eintraege = lies_mo(original)
    except OSError:
        eintraege = {b"": b"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=(n != 1);\n"}
    for k, v in PAPIERKORB.items():
        kb = k.encode()
        if not eintraege.get(kb):
            eintraege[kb] = v.encode()
    schreibe_mo(eintraege, ziel)
