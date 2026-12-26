#!/usr/bin/env python3
"""Prüft die Rettungsbefehle von boskoop-pflege ohne echte Platten:
welche Partition als installiertes boskoop in Frage kommt (eingebaute Platten zuerst, Wechselmedien nie)
und dass rettung-pruefen und rettung-start nur vom Stick aus laufen.

  python3 programme/besser/pruefen-pflege.py
"""
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
from contextlib import redirect_stdout

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("pflege", os.path.join(HIER, "boskoop-pflege"))
p = importlib.util.module_from_spec(importlib.util.spec_from_loader("pflege", lader))
lader.exec_module(p)
FEHLER = []


def ok(bed, text):
    print(("  ok    " if bed else "  FEHLER ") + text)
    if not bed:
        FEHLER.append(text)


def teil(pfad, art="ext4", mp=None):
    return {"path": pfad, "type": "part", "fstype": art, "mountpoint": mp}


def platte(pfad, teile, tran="sata", rm=False, hotplug=False):
    return {"path": pfad, "type": "disk", "fstype": None, "mountpoint": None, "rm": rm, "hotplug": hotplug,
            "tran": tran, "children": teile}


def pfade(geraete, aushaengen=lambda mp: False):
    return [g["path"] for g in p.kandidaten_aus(geraete, aushaengen)]


print("Welche Partition kommt in Frage:")
welt = [
    platte("/dev/sdb", [teil("/dev/sdb1", "vfat"), teil("/dev/sdb2")], tran="usb"),            # USB-Festplatte
    platte("/dev/sdc", [teil("/dev/sdc1")], tran="usb", rm=True, hotplug=True),                # Stick
    platte("/dev/mmcblk0", [teil("/dev/mmcblk0p1")], tran="mmc", rm=True),                     # Speicherkarte
    platte("/dev/sda", [teil("/dev/sda1", "vfat"), teil("/dev/sda2"), teil("/dev/sda3", "hfsplus"),
                        teil("/dev/sda4", "btrfs")]),                                          # eingebaut
    platte("/dev/nvme0n1", [teil("/dev/nvme0n1p2", mp="/")], tran="nvme"),                     # laufendes System
]
ok(pfade(welt) == ["/dev/sda2", "/dev/sda4", "/dev/sdb2"],
   "eingebaute Platte zuerst, die USB-Festplatte danach, Stick und Karte nie: %s" % pfade(welt))
ok(pfade([platte("/dev/sdb", [teil("/dev/sdb2")], tran="usb")]) == ["/dev/sdb2"],
   "nur eine externe Platte da (boskoop extern installiert): sie wird gefunden")
ok(pfade([platte("/dev/sda", [teil("/dev/sda2")], tran="sata", hotplug=True)]) == ["/dev/sda2"]
   and pfade([platte("/dev/sdx", [teil("/dev/sdx1")], tran="sata", hotplug=True), welt[3]])[0] == "/dev/sda2",
   "eine ansteckbare Platte (eSATA, Dock) zählt als angesteckt und kommt nach der eingebauten")
alt = [{"path": "/dev/sda", "type": "disk", "rm": "0", "hotplug": "0", "tran": "sata",
        "children": [teil("/dev/sda2")]},
       {"path": "/dev/sdc", "type": "disk", "rm": "1", "hotplug": "1", "tran": "usb", "children": [teil("/dev/sdc1")]}]
ok(pfade(alt) == ["/dev/sda2"], "ältere lsblk-Ausgabe (\"0\"/\"1\" statt false/true) wird genauso gelesen")
weg = []
offen = [platte("/dev/sda", [teil("/dev/sda2", mp="/media/mint/daten"), teil("/dev/sda4", mp="/mnt/x")]),
         platte("/dev/sdc", [teil("/dev/sdc1", mp="/media/mint/stick")], tran="usb", rm=True)]
erg = pfade(offen, lambda mp: weg.append(mp) or True)
ok(erg == ["/dev/sda2"] and weg == ["/media/mint/daten"],
   "unter /media nur lesend Geöffnetes wird ausgehängt und zählt, anderes Eingehängtes und der Stick bleiben")
ok(pfade(offen, lambda mp: False) == [], "lässt es sich nicht aushängen, zählt es nicht")

print("Nur vom Stick aus:")


def aufruf(args, ist_live):
    gerufen = []
    p.live = lambda: ist_live
    p.rettung_pruefen = lambda: gerufen.append("pruefen") or {"ok": True, "was": "keine-fehler"}
    p.rettung_start = lambda: gerufen.append("start") or {"ok": True, "was": "start-ok"}
    p.os.geteuid = lambda: 0
    sys.argv = ["boskoop-pflege"] + args
    aus = io.StringIO()
    with redirect_stdout(aus):
        rc = p.main()
    return rc, json.loads(aus.getvalue()), gerufen


for befehl in ("rettung-pruefen", "rettung-start"):
    rc, erg, gerufen = aufruf([befehl], False)
    ok(rc == 0 and erg == {"fehler": "nur-live"} and not gerufen, "%s im installierten System: abgewiesen, nichts angefasst" % befehl)
    rc, erg, gerufen = aufruf([befehl], True)
    ok(erg.get("ok") is True and len(gerufen) == 1, "%s vom Stick: läuft" % befehl)

print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
sys.exit(1 if FEHLER else 0)
