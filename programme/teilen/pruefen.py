#!/usr/bin/env python3
"""Prueft boskoop-teilen und das Rechtsklick-Menue ohne Fenster: python3 programme/teilen/pruefen.py"""
import os
import subprocess
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

H = os.path.dirname(os.path.abspath(__file__))
AKTION = os.path.join(H, "..", "mac-gewohnheiten", "localsend-aktion.py")
VORLAGE = os.path.join(H, "..", "..", "config", "skel", ".config", "Thunar", "uca.xml")
TAGS = os.path.join(H, "..", "mac-lieblinge", "tags", "tags-aktion.py")
fehler = 0


def pruefe(name, ok, mehr=""):
    global fehler
    fehler += not ok
    print(("ok      " if ok else "FEHLER  ") + name + ("" if ok else "  " + str(mehr)))


with tempfile.TemporaryDirectory() as t:
    b = os.path.join(t, "bin")
    os.mkdir(b)
    for n in ("thunderbird", "flatpak", "boskoop-brieftaube-iphone", "xdg-open", "notify-send"):
        with open(os.path.join(b, n), "w") as f:
            f.write('#!/bin/sh\nfor a in %s "$@"; do printf "%%s\\n" "$a"; done > "$PROTOKOLL"\n' % n)
        os.chmod(os.path.join(b, n), 0o755)
    with open(os.path.join(b, "xdg-mime"), "w") as f:
        f.write('#!/bin/sh\necho "$MAILAPP"\n')
    os.chmod(os.path.join(b, "xdg-mime"), 0o755)
    prot = os.path.join(t, "protokoll")
    os.makedirs(os.path.join(t, ".local/share/flatpak/app/org.localsend.localsend_app"))

    def teilen(*a, mailapp="thunderbird.desktop"):
        if os.path.exists(prot):
            os.remove(prot)
        env = dict(os.environ, HOME=t, XDG_CACHE_HOME=os.path.join(t, "c"), LANG="de_AT.UTF-8", LANGUAGE="",
                   PATH=b + ":" + os.environ["PATH"], PROTOKOLL=prot, MAILAPP=mailapp)
        r = subprocess.run([sys.executable, os.path.join(H, "boskoop-teilen")] + list(a), env=env, stderr=subprocess.DEVNULL)
        return r.returncode, open(prot).read().splitlines() if os.path.exists(prot) else []

    schwer = os.path.join(t, "Bild, Omas 'Äpfel' 100%.jpg")
    zwei = os.path.join(t, "b.txt")
    ordner = os.path.join(t, "Urlaub 2026")
    os.mkdir(ordner)
    for p in (schwer, zwei, os.path.join(ordner, "a.txt")):
        open(p, "w").close()

    r, z = teilen("mail", schwer, zwei)
    teile = z[2][len("attachment='"):-1].split(",") if len(z) == 3 else []
    pruefe("Mail: beide Anhaenge, auch mit Komma und '", z[:2] == ["thunderbird", "-compose"] and
           [urllib.parse.unquote(u[7:]) for u in teile] == [schwer, zwei] and "'" not in "".join(teile), z)
    r, z = teilen("mail", ordner)
    zipp = urllib.parse.unquote(z[2][len("attachment='file://"):-1]) if len(z) == 3 else ""
    pruefe("Mail: Ordner als .zip", zipp.endswith("/Urlaub 2026.zip") and
           "Urlaub 2026/a.txt" in zipfile.ZipFile(zipp).namelist(), z)
    r, z = teilen("mail", zwei, mailapp="org.gnome.Geary.desktop")
    pruefe("Mail: anderes Mailprogramm", z == ["xdg-open", "mailto:?attach=file://" + zwei], z)
    r, z = teilen("mail", zwei, mailapp="firefox.desktop")
    pruefe("Mail: Browser als Mailprogramm -> Thunderbird", z[:1] == ["thunderbird"], z)
    r, z = teilen("brieftaube", schwer, ordner)
    pruefe("Brieftaube: Dateien und Ordner unveraendert, ins Flatpak hineingereicht",
           z == ["flatpak", "run", "--file-forwarding", "org.localsend.localsend_app", "@@", schwer, ordner, "@@"], z)
    r, z = teilen("iphone", zwei, ordner)
    pruefe("iPhone: Ordner als .zip", z[:3] == ["boskoop-brieftaube-iphone", "--senden", zwei] and z[3].endswith("/Urlaub 2026.zip"), z)
    r, z = teilen("mail", os.path.join(t, "weg"))
    pruefe("Datei verschwunden: Hinweis", r == 1 and z[:1] == ["notify-send"], z)

    # ---- Menue
    uca = os.path.join(t, "uca.xml")

    def lauf(skript, *a, sprache="de_AT.UTF-8"):
        subprocess.run([sys.executable, "-I", skript, uca] + list(a), check=True, env=dict(os.environ, LANGUAGE="", LC_ALL="", LC_MESSAGES="", LANG=sprache))

    def lies():
        return [(a.findtext("submenu") or "", a.findtext("unique-id")) for a in ET.parse(uca).getroot()]

    vorher = open(VORLAGE, encoding="utf-8").read()
    alt = vorher.replace("</actions>", "<action><name>x</name><submenu></submenu><unique-id>boskoop-localsend-1</unique-id>"
                         "<command>flatpak run x %F</command></action>\n</actions>")
    open(uca, "w", encoding="utf-8").write(alt)
    lauf(TAGS)
    lauf(AKTION)
    lauf(AKTION)
    l = lies()
    neu = [i for i, a in enumerate(l) if a[0] == "Teilen"]
    pruefe("Menue: drei Eintraege, alter Eintrag weg, zweimal = einmal", len(neu) == 3 and
           sum(a[1] == "boskoop-localsend-1" for a in l) == 1, l)
    pruefe("Menue: direkt ueber den Tags", l[neu[-1] + 1][0] == "Tags", l)
    lauf(AKTION, sprache="en_US.UTF-8")
    pruefe("Menue: Englisch = Share", sum(a[0] == "Share" for a in lies()) == 3, lies())
    lauf(AKTION, "--weg")
    lauf(TAGS, "--weg")
    pruefe("Menue: --weg stellt alles zurueck", open(uca, encoding="utf-8").read() == vorher)
sys.exit(1 if fehler else 0)
