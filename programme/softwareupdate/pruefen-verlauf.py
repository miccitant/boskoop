#!/usr/bin/python3 -I
"""Prueft den Update-Verlauf ohne root und ohne Paketverwaltung.
   python3 -I programme/softwareupdate/pruefen-verlauf.py"""
import gzip
import importlib.machinery
import json
import os
import re
import sys
import tempfile
import time

H = os.path.dirname(os.path.abspath(__file__))
v = importlib.machinery.SourceFileLoader("updateverlauf", os.path.join(H, "updateverlauf.py")).load_module()
FEHLER = 0


def pruef(name, ok):
    global FEHLER
    print(("  ok      " if ok else "  FEHLER  ") + name)
    FEHLER |= not ok


T = tempfile.mkdtemp()
log = os.path.join(T, "dpkg.log")
with open(log, "w") as f:
    f.write("""2026-12-28 09:00:00 startup archives unpack
2026-12-28 09:00:01 upgrade boskoop:amd64 22.3.4+400 22.3.5+405
2026-12-28 09:00:02 status half-configured boskoop:amd64 22.3.4+400
2026-12-28 09:00:03 upgrade plank:amd64 0.11.89-5+stapel36 0.11.89-5+stapel37
2026-12-28 09:00:04 upgrade libreoffice-core:amd64 4:24.2.6-0 4:24.2.7-0
2026-12-28 09:00:05 upgrade libreoffice-calc:amd64 4:24.2.6-0 4:24.2.7-0
2026-12-28 09:00:05 upgrade linux-headers-generic:amd64 1 2
2026-12-28 09:00:06 upgrade linux-generic:amd64 6.14.0-36 6.14.0-37
2026-12-28 09:00:07 upgrade linux-libc-dev:amd64 6.8.0-89 6.8.0-90
2026-12-28 09:00:08 upgrade gleich:all 1.0 1.0
2026-12-28 09:00:09 install neues-paket:all <none> 1.0
2026-12-28 18:00:00 upgrade plank:amd64 0.11.89-5+stapel37 0.11.89-5+stapel38
kaputte zeile upgrade
2026-99-99 09:00:00 upgrade a:all 1 2
""")
with gzip.open(log + ".2.gz", "wt") as f:
    f.write("2026-10-03 10:00:00 upgrade firefox:amd64 143.0 144.0\n2025-01-01 10:00:00 upgrade abbild:all 1 2\n")


def ms(text):
    return str(int(time.mktime(time.strptime(text, "%Y-%m-%d %H:%M")) * 1000000))


def meldung(zeit, op, ref, neu="b", alt="a"):
    return json.dumps({"__REALTIME_TIMESTAMP": ms(zeit), "OPERATION": op, "REF": ref, "COMMIT": neu, "OLD_COMMIT": alt})


flat = "\n".join([meldung("2026-12-27 12:00", "deploy update", "app/org.gimp.GIMP/x86_64/stable"),
                  meldung("2026-12-27 12:00", "deploy update", "runtime/org.gnome.Platform/x86_64/48"),
                  meldung("2026-12-27 12:00", "deploy update", "runtime/org.gnome.Platform.Locale/x86_64/48"),
                  meldung("2026-12-26 12:00", "deploy install", "app/org.neu.App/x86_64/stable"),
                  meldung("2026-12-26 12:00", "deploy update", "app/org.gleich.App/x86_64/stable", "a", "a"),
                  '{"OPERATION": null}', "kein json", '["x"]'])
news = [[406, "zu neu", "too new"], [405, "Fünf", "Five"], [403, "Drei", "Three"], [400, "Alt", "Old"]]
seit = time.mktime((2026, 1, 1, 0, 0, 0, 0, 0, -1))
q = {"libreoffice-core": "libreoffice", "libreoffice-calc": "libreoffice"}
e = v.zusammenstellen(v.dpkg_lesen(log), v.flatpak_lesen(flat), q, {"org.gimp.GIMP": "GIMP"}, news, True, seit)
pruef("Tage, neuester zuerst, nichts von vor der Installation",
      [x["tag"] for x in e] == [(2026, 12, 28), (2026, 12, 27), (2026, 10, 3)])
a = e[0]
pruef("boskoop: nur Neues zwischen den beiden Fassungen", a["boskoop"]["punkte"] == ["Fünf", "Drei"])
pruef("englisch", v.neu_zwischen(news, "22.3.4+400", "22.3.5+405", False) == ["Five", "Three"])
pruef("ISO ohne Baunummer: nur die neue Fassung", v.neu_zwischen(news, "22.3.4", "22.3.5+405", True) == ["Fünf"])
pruef("angepasstes Dock, zwei Updates am Tag werden eines",
      a["angepasst"] == [{"name": "plank", "alt": "0.11.89-5+stapel36", "neu": "0.11.89-5+stapel38"}])
pruef("Pakete einer Quelle zusammen, Version ohne Epoche",
      a["paket"][0] == {"name": "libreoffice", "alt": "24.2.6-0", "neu": "24.2.7-0"})
pruef("linux-libc-dev ist kein neuer Systemkern", [g["name"] for g in a["paket"]] == ["libreoffice", "linux-libc-dev"])
pruef("Kernel ein Eintrag", len(a["kernel"]) == 1 and a["kernel"][0]["name"] == "linux")
pruef("Kernel nennt die Version des Kernels, nicht eines Teilpakets", a["kernel"][0]["neu"] == "6.14.0-37")
pruef("Flathub: Programm mit Namen, Bausteine getrennt, ohne Sprachpakete",
      e[1]["apps"] == ["GIMP"] and e[1]["grundlagen"] == ["Platform"])
q2 = dict.fromkeys(["libldb2", "libwbclient0", "samba-libs"], "samba")
t = time.mktime((2026, 12, 4, 9, 0, 0, 0, 0, -1))
samba = [(t, "libldb2", "2:2.8.0+samba4.19.4", "2:2.8.0+samba4.19.5"), (t, "libwbclient0", "2:4.19.4", "2:4.19.5"),
         (t, "samba-libs", "2:4.19.4", "2:4.19.5")]
pruef("kein Paket heisst wie die Quelle: haeufigste Version",
      v.zusammenstellen(samba, [], q2, {}, [])[0]["paket"] == [{"name": "samba", "alt": "4.19.4", "neu": "4.19.5"}])
pruef("nur ein Paket der Quelle: Name der Quelle (wpa, nicht wpasupplicant)",
      v.zusammenstellen(samba[:1], [], q2, {}, [])[0]["paket"][0]["name"] == "samba")
pruef("linux-libc-dev aus der Quelle linux heisst nicht wie der Kern",
      v.zusammenstellen([(t, "linux-libc-dev", "1", "2"), (t, "linux-tools-common", "1", "2")], [],
                        {"linux-libc-dev": "linux", "linux-tools-common": "linux"}, {}, [])[0]["paket"][0]["name"]
      == "linux-libc-dev")
pruef("alte Protokolle (.gz)", e[2]["paket"][0]["name"] == "firefox")
pruef("nichts da: leere Liste", v.zusammenstellen([], [], {}, {}, []) == [])

# jede Kennung aus der Wache muss der Verlauf als "von boskoop verbessert" erkennen
with open(os.path.join(H, "..", "updatefest", "boskoop-wache"), encoding="utf-8") as f:
    kennungen = re.findall(r'^bewachen [a-z0-9_]+ "[^"]*" +\S+ +([a-z]+\d*)', f.read(), re.M)
fehlt = [k for k in kennungen + ["boskoop1"] if not v.ANGEPASST.search("1.0+" + k)]
pruef("alle Kennungen der Wache bekannt" + (": fehlt " + ", ".join(fehlt) if fehlt else ""),
      len(kennungen) >= 8 and not fehlt)
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(1 if FEHLER else 0)
