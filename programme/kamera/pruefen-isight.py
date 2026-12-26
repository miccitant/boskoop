#!/usr/bin/env python3
"""Prüft boskoop-isight ohne Mac und ohne Kamera.

  python3 programme/kamera/pruefen-isight.py

1. Die Firmware wird aus einem nachgebauten Apple-Treiber genau so ausgelesen wie von ift-extract (auch weit
   hinten, wie bei Mac OS X 10.6/10.7); fremde und übergrosse Dateien werden abgelehnt.
2. Apples Update-Pakete nachgebaut (Archive.pax.gz, flaches .pkg mit gzip und pbzx, Abbild für 7-Zip).
3. Wer liest was: von selbst nur die eingebaute Platte; auf einem Datenträger zählt nur die Datei, die wirklich
   dort liegt; eine ausgewählte Datei wird mit den Rechten dessen gelesen, der sie ausgewählt hat.
4. „Von Apple laden“ gegen einen kleinen Server auf diesem Rechner: Arbeitsordner nur für das Programm, Prüfsumme
   muss passen, danach ist alles wieder gelöscht.
Braucht nur Python; mit 7-Zip (7z) und als root laufen ein paar Prüfungen mehr.
"""
import functools
import gzip
import hashlib
import http.server
import json
import lzma
import os
import random
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import zlib
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader

HIER = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HIER, "boskoop-isight")
FEHLER = []
KENNUNG = bytes([0xC2, 0x34, 0x06, 0x7E, 5, 0, 0, 0])
KORREKTUR = [(0x2352, b"\xef\x02\x01"), (0x2373, b"\x08\x0b\x00"), (0x2377, b"\x0e\x03\x00"),
             (0x2364, b"\x0e\x02\x00"), (0x2380, b"\x0e\x01\x00"), (0x23c6, b"\x0e\x02\x00")]
KEXT = ("System/Library/Extensions/IOUSBFamily.kext/Contents/PlugIns/AppleUSBVideoSupport.kext/"
        "Contents/MacOS/AppleUSBVideoSupport")


def ok(bed, text):
    print(("  ok    " if bed else "  FEHLER ") + text)
    if not bed:
        FEHLER.append(text)


def modul():
    sys.dont_write_bytecode = True
    lader = SourceFileLoader("boskoop_isight", PROG)
    m = module_from_spec(spec_from_loader("boskoop_isight", lader))
    lader.exec_module(m)
    return m


def treiber_bauen(rnd, vorne=0x3000, bis=0x2600):
    """Nachgebauter Apple-Treiber -> (Dateiinhalt, erwartete Firmware nach den Korrekturen)."""
    d = bytearray(rnd.randbytes(vorne)) + KENNUNG
    saetze, adr = bytearray(), 0
    while adr < bis:
        n = rnd.choice((16, 50, 64, 200, 512))
        s = bytes([n >> 8, n & 255, adr >> 8 & 255, adr & 255]) + rnd.randbytes(n)
        d += s
        saetze += s
        adr += n
    d += bytes(4) + bytes([0x80, 1, 0, 0]) + rnd.randbytes(5000)
    for o, w in KORREKTUR:
        saetze[o:o + 3] = w
    return bytes(d), bytes(saetze)


def schreibe(pfad, daten):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as d:
        d.write(daten)


def lauf(args, t, **mehr):
    env = dict(os.environ, ISIGHT_WURZEL=os.path.join(t, "wurzel"), ISIGHT_LOG=os.path.join(t, "log"),
               LANG="de_DE.UTF-8", no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
    for name in ("PKEXEC_UID", "SUDO_UID", "LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        env.pop(name, None)
    env.update(mehr)
    return subprocess.run([sys.executable, PROG] + args, capture_output=True, text=True, env=env, timeout=120)


# ------------------------------------------------------------------------------------------- 1. Auslesen
def auslesen_pruefen(m, t, rnd):
    print("Firmware auslesen:")
    for name, vorne in (("10.5", 0x3000), ("10.7-zwei-architekturen", 0x24000)):
        datei, erwartet = treiber_bauen(rnd, vorne)
        fw = m.auslesen(datei)
        ok(fw == erwartet, "Treiber wie Mac OS X %s: Firmware gleich wie ift-extract (%d Bytes)" % (name, len(fw or b"")))
    ok(m.auslesen(rnd.randbytes(80000)) is None, "fremde Datei wird abgelehnt")
    riesig, _e = treiber_bauen(rnd, 0x3000, 0x30000)
    ok(m.auslesen(riesig) is None, "übergrosse „Firmware“ (%d KB) wird abgelehnt" % (0x30000 >> 10))
    r = lauf(["status"], t)
    ok(r.stdout.strip() == "keine", "status ohne iSight: keine")
    datei, _e = treiber_bauen(rnd)
    schreibe(os.path.join(t, "treiber"), datei)
    for befehl in ("auslesen", "auspacken"):
        ziel = os.path.join(t, "ziel-" + befehl)
        r = lauf([befehl, os.path.join(t, "treiber"), ziel], t)
        ok(r.returncode == 1 and not os.path.lexists(ziel), "kein Befehl „%s“ mehr, nichts geschrieben" % befehl)


# ------------------------------------------------------------------------------------------- 2. Apple-Pakete
def pakete_pruefen(m, t, rnd):
    print("Apples Update-Pakete (nachgebaut):")
    treiber, _fw = treiber_bauen(rnd, 0x5000)
    pfad = "./" + KEXT
    viel = [("./usr/lib/x%d" % i, rnd.randbytes(rnd.randint(10, 40000))) for i in range(30)]

    def odc(e):
        out = b""
        for name, daten in e + [("TRAILER!!!", b"")]:
            nb = name.encode() + b"\0"
            out += b"070707" + b"000000" * 7 + b"0" * 11 + b"%06o" % len(nb) + b"%011o" % len(daten) + nb + daten
        return out

    def newc(e):
        out = b""
        for name, daten in e + [("TRAILER!!!", b"")]:
            nb = name.encode() + b"\0"
            out += b"070701" + b"".join(b"%08X" % v for v in (1, 0o100644, 0, 0, 1, 0, len(daten), 0, 0, 0, 0,
                                                                 len(nb), 0)) + nb
            out += b"\0" * ((4 - len(out) % 4) % 4) + daten
            out += b"\0" * ((4 - len(out) % 4) % 4)
        return out

    def pbzx(roh):
        out = b"pbzx" + struct.pack(">Q", 1 << 16)
        for i in range(0, len(roh), 1 << 16):
            c = lzma.compress(roh[i:i + (1 << 16)], format=lzma.FORMAT_XZ)
            out += struct.pack(">QQ", 1 << 16, len(c)) + c
        return out

    def xar(dateien):
        heap, xml = b"", "<xar><toc>"
        for teile, daten, stil in dateien:
            roh = zlib.compress(daten) if stil == "application/x-gzip" else daten
            xml += "".join("<file><name>%s</name><type>directory</type>" % x for x in teile[:-1])
            xml += ('<file><data><length>%d</length><encoding style="%s"/><offset>%d</offset><size>%d</size>'
                    "</data><name>%s</name></file>" % (len(roh), stil, len(heap), len(daten), teile[-1]))
            xml += "</file>" * (len(teile) - 1)
            heap += roh
        toc = zlib.compress((xml + "</toc></xar>").encode())
        return b"xar!" + struct.pack(">HHQQI", 28, 1, len(toc), 0, 1) + toc + heap

    proben = {
        "Archive.pax.gz": gzip.compress(odc(viel + [(pfad, treiber)])),
        "alt.pkg": xar([(["Andere.pkg", "Payload"], gzip.compress(odc(viel[:5])), "application/octet-stream"),
                        (["Combo.pkg", "Payload"], gzip.compress(odc(viel + [(pfad, treiber)])),
                         "application/octet-stream")]),
        "neu.pkg": xar([(["Combo.pkg", "Payload"], pbzx(newc(viel + [(pfad, treiber)])), "application/x-gzip")]),
    }
    for name, daten in proben.items():
        schreibe(os.path.join(t, "pakete", name), daten)
    if shutil.which("7z"):
        os.makedirs(os.path.join(t, "abbild", "Combo Update"))
        shutil.copy(os.path.join(t, "pakete", "alt.pkg"), os.path.join(t, "abbild", "Combo Update", "MacOSXUpdCombo.pkg"))
        subprocess.run(["7z", "a", "-tzip", os.path.join(t, "pakete", "abbild.dmg"), "."],
                       cwd=os.path.join(t, "abbild"), capture_output=True)
        proben["abbild.dmg"] = None
    else:
        print("  (ohne 7z: Abbild und „Von Apple laden“ werden nicht geprüft)")
    stumm = m.melden
    m.melden = lambda *a: None
    try:
        for name in proben:
            fund = m.auspacken(os.path.join(t, "pakete", name))
            ok(fund == treiber, "Apple-Paket nachgebaut (%s): Treiber gefunden" % name)
    finally:
        m.melden = stumm
    return treiber


# ------------------------------------------------------------------------------------------- 3. Wer liest was
def platten_pruefen(m, t, rnd):
    print("Platten: eingebaut oder angesteckt:")
    sysfs = os.path.join(t, "sysfs")
    orte = {
        "sda1": "devices/pci0000:00/0000:00:1f.2/ata1/host0/target0:0:0/0:0:0:0/block/sda/sda1",
        "sda2": "devices/pci0000:00/0000:00:1f.2/ata1/host0/target0:0:0/0:0:0:0/block/sda/sda2",
        "sdb1": "devices/pci0000:00/0000:00:1d.7/usb1/1-4/1-4:1.0/host6/target6:0:0/6:0:0:0/block/sdb/sdb1",
        "sdc1": "devices/pci0000:00/0000:00:1e.0/0000:03:03.0/fw0/fw0.0/host7/target7:0:0/7:0:0:0/block/sdc/sdc1",
        "loop3": "devices/virtual/block/loop3",
        "dm-0": "devices/virtual/block/dm-0",
        "mmcblk0p1": "devices/pci0000:00/0000:00:1c.2/0000:04:00.0/mmc_host/mmc0/mmc0:0001/block/mmcblk0/mmcblk0p1",
        "sdd1": "devices/pci0000:00/0000:00:1f.2/ata2/host1/target1:0:0/1:0:0:0/block/sdd/sdd1",
    }
    for name, ort in orte.items():
        os.makedirs(os.path.join(sysfs, "sys", ort))
        os.makedirs(os.path.join(sysfs, "sys/class/block"), exist_ok=True)
        os.symlink(os.path.join(sysfs, "sys", ort), os.path.join(sysfs, "sys/class/block", name))
    m.W = sysfs
    try:
        def k(name, **mehr):
            return dict({"kname": name, "hotplug": False, "rm": False, "tran": None}, **mehr)
        ok(m._eingebaut(k("sda2")), "Platte am SATA/ATA-Anschluss: eingebaut")
        ok(not m._eingebaut(k("sdb1")), "USB-Stick: angesteckt")
        ok(not m._eingebaut(k("sdc1")), "FireWire-Platte: angesteckt")
        ok(not m._eingebaut(k("loop3")), "eingehängtes Abbild (loop): angesteckt")
        ok(not m._eingebaut(k("dm-0")), "zusammengesetztes Laufwerk: angesteckt")
        ok(not m._eingebaut(k("mmcblk0p1")), "Speicherkarte: angesteckt")
        ok(not m._eingebaut(k("sdd1", hotplug=True)), "als wechselbar gemeldet: angesteckt")
        ok(not m._eingebaut(k("sdd1", rm="1")), "als Wechselmedium gemeldet: angesteckt")
        ok(not m._eingebaut(k("gibtsnicht")) and not m._eingebaut(k("../x")), "unbekanntes Gerät: angesteckt")
        # lsblk nachgestellt: verschachtelt, nicht eingehängt (null), Reihenfolge
        baum = {"blockdevices": [
            {"path": "/dev/sdb", "kname": "sdb", "fstype": None, "mountpoints": [None], "hotplug": True, "rm": True,
             "tran": "usb", "children": [
                 {"path": "/dev/sdb1", "kname": "sdb1", "fstype": "hfsplus", "mountpoints": ["/media/x/Stick"],
                  "hotplug": True, "rm": True, "tran": None}]},
            {"path": "/dev/sda", "kname": "sda", "fstype": None, "mountpoints": [None], "hotplug": False,
             "rm": False, "tran": "sata", "children": [
                 {"path": "/dev/sda1", "kname": "sda1", "fstype": "vfat", "mountpoints": ["/boot/efi"],
                  "hotplug": False, "rm": False, "tran": None},
                 {"path": "/dev/sda2", "kname": "sda2", "fstype": "hfsplus", "mountpoints": [None],
                  "hotplug": False, "rm": False, "tran": None}]}]}
        falsch = os.path.join(t, "bin")
        os.makedirs(falsch)
        with open(os.path.join(falsch, "lsblk"), "w") as d:
            d.write("#!/bin/sh\ncat <<'ENDE'\n%s\nENDE\n" % json.dumps(baum))
        os.chmod(os.path.join(falsch, "lsblk"), 0o755)
        pfad = os.environ["PATH"]
        os.environ["PATH"] = falsch + ":" + pfad
        try:
            teile = m.platten()
        finally:
            os.environ["PATH"] = pfad
        ok([(x[0], x[3]) for x in teile] == [("/dev/sda1", True), ("/dev/sda2", True), ("/dev/sdb1", False)],
           "Liste aus lsblk: Eingebautes zuerst (%s)" % ", ".join(
               "%s %s" % (x[0][5:], "eingebaut" if x[3] else "angesteckt") for x in teile))
        ok(dict((x[0], x[2]) for x in teile) == {"/dev/sda2": [], "/dev/sdb1": ["/media/x/Stick"],
                                                "/dev/sda1": ["/boot/efi"]}, "Einhängepunkte richtig gelesen")
    finally:
        m.W = ""

    print("Suchen auf den Platten:")
    gut, fw_gut = treiber_bauen(rnd)
    fremd, fw_fremd = treiber_bauen(rnd)
    intern, stick, leer = (os.path.join(t, "ein", n) for n in ("intern", "stick", "leer"))
    schreibe(os.path.join(intern, KEXT), gut)
    schreibe(os.path.join(stick, KEXT), fremd)
    os.makedirs(leer)
    eingehaengt = []

    def kurz(teil, art):
        eingehaengt.append(teil)
        return gut if teil == "/dev/sda2" else fremd

    m._kurz_einhaengen = kurz
    m.LOG = os.path.join(t, "log")

    def mit(liste, auch):
        m.platten = lambda: sorted(liste, key=lambda x: not x[3])
        del eingehaengt[:]
        return m.suchen(auch)

    fw, quelle = mit([("/dev/sdb1", "hfsplus", [stick], False), ("/dev/sda2", "hfsplus", [intern], True)], True)
    ok(fw == fw_gut and quelle == "/dev/sda2", "eingebaute Platte geht vor, auch wenn ein Stick steckt")
    fw, quelle = mit([("/dev/sdb1", "hfsplus", [stick], False)], False)
    ok(fw is None, "von selbst (auto): Stick mit Treiber wird nicht angerührt")
    fw, quelle = mit([("/dev/sdb1", "hfsplus", [], False)], False)
    ok(fw is None and not eingehaengt, "von selbst (auto): Stick wird auch nicht eingehängt")
    fw, quelle = mit([("/dev/sdb1", "hfsplus", [stick], False)], True)
    ok(fw == fw_fremd and quelle == "/dev/sdb1", "auf Knopfdruck: Stick wird genommen, wenn die Platte nichts hat")
    fw, quelle = mit([("/dev/sda2", "hfsplus", [], True), ("/dev/sda3", "ext4", [], True)], False)
    ok(fw == fw_gut and eingehaengt == ["/dev/sda2"], "nicht eingehängt: nur Mac-Dateisysteme werden kurz eingehängt")
    fw, quelle = mit([("/dev/sda2", "hfsplus", [leer], True)], True)
    ok(fw is None, "Platte ohne Treiber: nichts")

    print("Nur die Datei, die wirklich auf dem Datenträger liegt:")
    ok(m.treiber_in(intern) == gut, "echte Datei wird gelesen")
    verweis = os.path.join(t, "ein", "verweis")
    schreibe(os.path.join(verweis, "anderswo"), gut)
    os.makedirs(os.path.dirname(os.path.join(verweis, KEXT)))
    os.symlink(os.path.join(verweis, "anderswo"), os.path.join(verweis, KEXT))
    ok(m.treiber_in(verweis) is None, "Datei ist ein Verweis: nicht gelesen")
    ordner = os.path.join(t, "ein", "ordnerverweis")
    os.makedirs(ordner)
    os.symlink(os.path.join(intern, "System"), os.path.join(ordner, "System"))
    ok(os.path.isfile(os.path.join(ordner, KEXT)) and m.treiber_in(ordner) is None,
       "Ordner auf dem Weg ist ein Verweis: nicht gelesen")
    rohr = os.path.join(t, "ein", "rohr")
    os.makedirs(os.path.dirname(os.path.join(rohr, KEXT)))
    os.mkfifo(os.path.join(rohr, KEXT))
    ok(m.treiber_in(rohr) is None, "keine gewöhnliche Datei (FIFO): nicht gelesen, kein Hängen")
    ok(m.treiber_in(os.path.join(t, "ein", "fehlt")) is None, "Datenträger fehlt: nichts")


def auswahl_pruefen(t, rnd):
    print("Ausgewählte Datei:")
    datei, fw = treiber_bauen(rnd)
    offen = os.path.join(t, "offen")
    schreibe(os.path.join(offen, "AppleUSBVideoSupport"), datei)
    ziel = os.path.join(t, "wurzel/lib/firmware/isight.fw")
    r = lauf(["einrichten", os.path.join(offen, "AppleUSBVideoSupport")], t)
    ok(r.returncode == 0 and open(ziel, "rb").read() == fw, "passende Datei: Firmware abgelegt")
    os.remove(ziel)
    schreibe(os.path.join(offen, "fremd"), rnd.randbytes(50000))
    r = lauf(["einrichten", os.path.join(offen, "fremd")], t)
    ok(r.returncode == 3 and not os.path.exists(ziel), "fremde Datei: abgelehnt, nichts abgelegt")
    r = lauf(["einrichten", os.path.join(offen, "zeile\numbruch")], t)
    zeilen = open(os.path.join(t, "log")).read().splitlines()
    ok(r.returncode == 3 and all(z[:2] == "20" for z in zeilen), "Dateiname mit Zeilenumbruch: Protokoll bleibt sauber")
    if os.geteuid() != 0:
        print("  (ohne root: Lesen mit den Rechten des Aufrufers wird nicht geprüft)")
        return
    # root, gestartet über pkexec von einem anderen Konto: gelesen wird mit dessen Rechten
    for o in (t, offen, os.path.join(t, "wurzel"), os.path.join(t, "wurzel/lib"), os.path.join(t, "wurzel/lib/firmware")):
        os.chmod(o, 0o755)
    os.chmod(os.path.join(offen, "AppleUSBVideoSupport"), 0o644)
    geheim = os.path.join(offen, "nur-root")
    schreibe(geheim, datei)
    os.chmod(geheim, 0o600)
    r = lauf(["einrichten", geheim], t, PKEXEC_UID="65534")
    ok(r.returncode == 3 and not os.path.exists(ziel), "über pkexec: Datei, die der Aufrufer nicht lesen darf, bleibt zu")
    r = lauf(["einrichten", os.path.join(offen, "AppleUSBVideoSupport")], t, PKEXEC_UID="65534")
    ok(r.returncode == 0 and open(ziel, "rb").read() == fw, "über pkexec: Datei des Aufrufers wird genommen")
    os.remove(ziel)
    r = lauf(["einrichten", geheim], t)
    ok(r.returncode == 0, "direkt als root: wie bisher")
    os.remove(ziel)


def installer_pruefen(t, rnd):
    print("Installer (nachinstallieren):")
    _d, fw = treiber_bauen(rnd)
    quelle = os.path.join(t, "wurzel/lib/firmware/isight.fw")
    schreibe(quelle, fw)
    neu = os.path.join(t, "target")
    os.makedirs(os.path.join(neu, "lib/firmware"))
    z = os.path.join(neu, "lib/firmware/isight.fw")
    r = lauf(["nachinstallieren", neu], t, PKEXEC_UID="1000")
    ok(r.returncode == 1 and not os.path.exists(z), "über pkexec gibt es den Befehl nicht")
    aussen = os.path.join(t, "aussen")
    os.symlink(aussen, z)
    r = lauf(["nachinstallieren", neu], t)
    ok(r.returncode == 0 and not os.path.exists(aussen), "Verweis am Ziel: wird nicht verfolgt")
    os.remove(z)
    r = lauf(["nachinstallieren", neu], t)
    ok(r.returncode == 0 and open(z, "rb").read() == fw and stat.S_IMODE(os.stat(z).st_mode) == 0o644,
       "Firmware ins neue System gelegt (lesbar für alle)")
    schreibe(z, b"schon da")
    r = lauf(["nachinstallieren", neu], t)
    ok(open(z, "rb").read() == b"schon da", "vorhandene Firmware bleibt")
    os.remove(quelle)


# ------------------------------------------------------------------------------------------- 4. Von Apple laden
class Leise(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def laden_pruefen(m, t, treiber):
    print("Von Apple laden (kleiner Server auf diesem Rechner):")
    if not shutil.which("7z"):
        print("  (ohne 7z nicht geprüft)")
        return
    netz = os.path.join(t, "pakete")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Leise, directory=netz))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/abbild.dmg" % server.server_address[1]
    summe = hashlib.sha256(open(os.path.join(netz, "abbild.dmg"), "rb").read()).hexdigest()
    fw = m.auslesen(treiber)
    ziel = os.path.join(t, "wurzel/lib/firmware/isight.fw")
    ablage = os.path.join(t, "ablage")
    try:
        r = lauf(["laden"], t, ISIGHT_QUELLE="test %s %s" % (url, "0" * 64), ISIGHT_ABLAGE=ablage)
        ok(r.returncode == 4 and not os.path.exists(ziel), "Prüfsumme passt nicht: nichts ausgepackt, nichts abgelegt")
        ok(not os.path.exists(ablage), "danach ist der Arbeitsordner wieder weg")
        os.mkdir(ablage, 0o700)
        schreibe(os.path.join(ablage, "alt", "rest"), b"x")
        schreibe(os.path.join(ablage, "anderes.dmg"), b"x")
        r = lauf(["laden"], t, ISIGHT_QUELLE="test %s %s" % (url, summe), ISIGHT_ABLAGE=ablage)
        ok(r.returncode == 0 and os.path.exists(ziel) and open(ziel, "rb").read() == fw,
           "Prüfsumme passt: Firmware abgelegt")
        ok(not os.path.exists(ablage), "Reste früherer Versuche und der Download sind gelöscht")
        os.remove(ziel)
        os.mkdir(ablage, 0o755)
        r = lauf(["laden"], t, ISIGHT_QUELLE="test %s %s" % (url, summe), ISIGHT_ABLAGE=ablage)
        ok(r.returncode == 4 and not os.path.exists(ziel) and os.path.isdir(ablage),
           "Arbeitsordner, in den andere hineinsehen dürfen: wird nicht benutzt")
        os.rmdir(ablage)
        os.symlink(netz, ablage)
        r = lauf(["laden"], t, ISIGHT_QUELLE="test %s %s" % (url, summe), ISIGHT_ABLAGE=ablage)
        ok(r.returncode == 4 and not os.path.exists(ziel) and os.path.exists(os.path.join(netz, "abbild.dmg")),
           "Arbeitsordner ist ein Verweis: wird nicht benutzt, das Ziel bleibt heil")
        os.remove(ablage)
    finally:
        server.shutdown()
    echte = [e for e in m.APPLE if "updates.cdn-apple.com" in e[1]]
    ok(len(echte) == len(m.APPLE) and all(e[1].startswith("https://") for e in echte),
       "Quellen: nur Apples Server, nur https")


def main():
    rnd = random.Random(7)
    m = modul()
    with tempfile.TemporaryDirectory() as t:
        auslesen_pruefen(m, t, rnd)
        treiber = pakete_pruefen(m, t, rnd)
        platten_pruefen(modul(), t, rnd)
        auswahl_pruefen(t, rnd)
        installer_pruefen(t, rnd)
        laden_pruefen(m, t, treiber)
    print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler." % len(FEHLER)))
    return 1 if FEHLER else 0


if __name__ == "__main__":
    sys.exit(main())
