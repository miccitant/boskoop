#!/usr/bin/python3
"""Prüft die Entscheidung von boskoop-startplatte ohne Mac: wann die gemerkte Startplatte als „noch da“ gilt und
wann boskoop sich an ihrer Stelle eintragen darf. Es wird nichts geschrieben und keine Firmware gelesen; die
Gerätepfade unten sind so aufgebaut, wie Macs sie in efi-boot-device-data ablegen.

  python3 programme/flink/pruefen-startplatte.py
"""
import importlib.machinery
import importlib.util
import os
import struct
import sys
import uuid

HIER = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
lader = importlib.machinery.SourceFileLoader("startplatte", os.path.join(HIER, "boskoop-startplatte"))
sp = importlib.util.module_from_spec(importlib.util.spec_from_loader("startplatte", lader))
lader.exec_module(sp)

fehler = 0


def pruef(name, ist, soll):
    global fehler
    if ist == soll:
        print("ok    ", name)
    else:
        fehler += 1
        print("FEHLER", name, "ist", repr(ist), "soll", repr(soll))


def kn(typ, unter, inhalt=b""):
    return bytes([typ, unter]) + struct.pack("<H", 4 + len(inhalt)) + inhalt


ACPI = kn(2, 1, struct.pack("<II", 0x0a0341d0, 0))
ENDE = kn(0x7f, 0xff)
U_ALT = "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"
U_VOLUME = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"


def pci(geraet, funktion):
    return kn(1, 1, bytes([funktion, geraet]))


def sata(port=0):
    return kn(3, 18, struct.pack("<HHH", port, 0xffff, 0))


def usb(port=1):
    return kn(3, 5, bytes([port, 0]))


def feuerdraht():
    return kn(3, 4, struct.pack("<IQ", 0, 0x0001020304050607))


def nvme():
    return kn(3, 23, struct.pack("<IQ", 1, 0))


def hd(nummer, u, art=2):
    return kn(4, 1, struct.pack("<IQQ", nummer, 409640, 1000000) + uuid.UUID(u).bytes_le + bytes([2, art]))


def datei(name):
    return kn(4, 4, name.encode("utf-16-le") + b"\0\0")


def apfs(u):
    return kn(4, 3, uuid.UUID("be74fcf7-0b7c-49f3-9147-01f4042e6842").bytes_le + uuid.UUID(u).bytes_le)


def xml(u, name="disk0s2"):
    return ("<array><dict><key>IOMatch</key><dict><key>IOProviderClass</key><string>IOMedia</string>"
            "<key>IOPropertyMatch</key><dict><key>UUID</key><string>%s</string></dict></dict>%s</dict></array>"
            % (u.upper(), "<key>BLLastBSDName</key><string>%s</string>" % name if name else "")).encode() + b"\0"


SATA_INNEN = "/sys/devices/pci0000:00/0000:00:1f.2/ata1/host0/target0:0:0/0:0:0:0/block/sda/sda1"
SSD_PCIE = "/sys/devices/pci0000:00/0000:00:1c.5/0000:04:00.0/ata1/host0/target0:0:0/0:0:0:0/block/sda/sda1"
NVME = "/sys/devices/pci0000:00/0000:00:1c.4/0000:04:00.0/nvme/nvme0/nvme0n1/nvme0n1p1"
USB = "/sys/devices/pci0000:00/0000:00:1d.7/usb1/1-4/1-4:1.0/host4/target4:0:0/4:0:0:0/block/sdb/sdb1"

# --- die Wege lesen
pruef("Weg im System: SATA am Chipsatz", sp.pci_im_system(SATA_INNEN), [(0x1f, 2)])
pruef("Weg im System: SSD an PCIe", sp.pci_im_system(SSD_PCIE), [(0x1c, 5), (0, 0)])
pruef("Weg im System: NVMe", sp.pci_im_system(NVME), [(0x1c, 4), (0, 0)])
pruef("Weg im System: USB (Platte selbst zählt nicht mit)", sp.pci_im_system(USB), [(0x1d, 7)])
pruef("Weg im Gerätepfad", sp.pci_im_pfad(ACPI + pci(0x1c, 5) + pci(0, 0) + sata() + hd(2, U_ALT) + ENDE),
      [(0x1c, 5), (0, 0)])
pruef("Weg im Gerätepfad: Kurzform hat keinen", sp.pci_im_pfad(hd(2, U_ALT) + ENDE), [])

# --- welche Partition nennt der Gerätepfad
pruef("Partition aus dem Gerätepfad (HFS+)", sp.partition_von(ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT) + ENDE), U_ALT)
pruef("Partition aus dem Gerätepfad (APFS: Volume steht dahinter)",
      sp.partition_von(ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT) + apfs(U_VOLUME)
                       + datei("\\" + U_VOLUME.upper() + "\\System\\Library\\CoreServices\\boot.efi") + ENDE), U_ALT)
pruef("MBR-Partition zählt nicht", sp.partition_von(ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT, art=1) + ENDE), None)
pruef("leerer Gerätepfad", sp.partition_von(b""), None)
pruef("kein Gerätepfad", sp.partition_von(None), None)
pruef("abgeschnittener Gerätepfad bricht nicht ab", sp.partition_von((ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT))[:40]), None)
pruef("Unsinn bricht nicht ab", sp.partition_von(bytes(range(256)) * 3), None)

# --- darf boskoop sich eintragen? (None = ja)
pruef("macOS war auf der eingebauten Platte, Partition gelöscht: boskoop trägt sich ein",
      sp.bleibt_weil(xml(U_ALT), ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT) + ENDE, SATA_INNEN), None)
pruef("dasselbe mit SSD an PCIe (MacBook Pro ab 2013)",
      sp.bleibt_weil(xml(U_ALT), ACPI + pci(0x1c, 5) + pci(0, 0) + sata() + hd(2, U_ALT) + ENDE, SSD_PCIE), None)
pruef("dasselbe mit NVMe",
      sp.bleibt_weil(xml(U_ALT), ACPI + pci(0x1c, 4) + pci(0, 0) + nvme() + hd(2, U_ALT) + ENDE, NVME), None)
g = sp.bleibt_weil(xml(U_ALT, "disk2s2"), ACPI + pci(0x1d, 7) + usb() + hd(2, U_ALT) + ENDE, SATA_INNEN)
pruef("macOS auf einer USB-Platte, nicht angesteckt: Wahl bleibt", bool(g) and "USB" in g, True)
g = sp.bleibt_weil(xml(U_ALT, "disk0s2"), ACPI + pci(0x1d, 7) + usb() + hd(2, U_ALT) + ENDE, USB)
pruef("USB bleibt auch, wenn boskoop selbst von USB gestartet ist", bool(g) and "USB" in g, True)
g = sp.bleibt_weil(xml(U_ALT, "disk1s2"), ACPI + pci(0x1a, 0) + feuerdraht() + hd(2, U_ALT) + ENDE, SATA_INNEN)
pruef("macOS auf einer FireWire-Platte: Wahl bleibt", bool(g) and "FireWire" in g, True)
g = sp.bleibt_weil(xml(U_ALT, "disk1s2"), ACPI + pci(0x1c, 4) + pci(0, 0) + pci(3, 0) + pci(0, 0) + pci(0, 0) + sata()
                   + hd(2, U_ALT) + ENDE, SSD_PCIE)
pruef("macOS an Thunderbolt (anderer Weg): Wahl bleibt", bool(g) and "anderen Anschluss" in g, True)
g = sp.bleibt_weil(xml(U_ALT), ACPI + pci(0x1f, 2) + sata() + hd(2, U_ALT) + ENDE, USB)
pruef("boskoop auf externer Platte, macOS war eingebaut: Wahl bleibt", bool(g) and "anderen Anschluss" in g, True)
pruef("Kurzform, macOS nannte disk0: boskoop trägt sich ein",
      sp.bleibt_weil(xml(U_ALT, "disk0s3"), hd(3, U_ALT) + datei("\\EFI\\ubuntu\\shimx64.efi") + ENDE, SATA_INNEN), None)
pruef("Kurzform, macOS nannte disk1: Wahl bleibt",
      bool(sp.bleibt_weil(xml(U_ALT, "disk1s3"), hd(3, U_ALT) + ENDE, SATA_INNEN)), True)
pruef("Kurzform ohne Namen: Wahl bleibt", bool(sp.bleibt_weil(xml(U_ALT, None), hd(3, U_ALT) + ENDE, SATA_INNEN)), True)
pruef("gar kein Gerätepfad, disk10 ist nicht disk0: Wahl bleibt",
      bool(sp.bleibt_weil(xml(U_ALT, "disk10s2"), b"", SATA_INNEN)), True)
pruef("gar kein Gerätepfad und kein XML: Wahl bleibt", bool(sp.bleibt_weil(None, None, SATA_INNEN)), True)

# --- das Programm selbst ändert ohne Mac nichts
quelle = open(os.path.join(HIER, "boskoop-startplatte"), encoding="utf-8").read()
pruef("geschrieben wird erst nach der Prüfung", quelle.index("bleibt_weil(alt, alt_pfad") < quelle.index('schreiben("efi-boot-device-data"'), True)
pruef("läuft als Modul nicht los", 'if __name__ == "__main__":' in quelle, True)

print("Alles gut." if not fehler else "%d Fehler" % fehler)
sys.exit(1 if fehler else 0)
