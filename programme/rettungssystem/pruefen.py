#!/usr/bin/python3
"""Prueft das Rettungssystem ohne Neustart: welche Staende zaehlen, und dass beim Zurueckholen mit echtem rsync die
Dateien der Benutzer bleiben.  python3 -I programme/rettungssystem/pruefen.py   (braucht rsync, python3-pil)"""
import importlib.machinery
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
r = importlib.machinery.SourceFileLoader("rettung", H + "/rettung.py").load_module()
fehler = 0


def pruefe(was, gut, mehr=""):
    global fehler
    print("  ok     " if gut else "  FEHLER ", was, "" if gut else mehr)
    fehler += not gut


def schreib(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


teile = r.fstab_teile("# UUID=x /var ext4\nUUID=a / ext4 defaults 0 1\nUUID=b /boot/efi vfat umask=0077 0 1\n"
                      "UUID=c /home ext4 defaults 0 2\n/swapfile none swap sw 0 0\nUUID=d /boot ext4 defaults 0 2\n")
pruefe("fstab: /boot vor /boot/efi, nie /home", [x[1] for x in teile] == ["/boot", "/boot/efi"], teile)
pruefe("rsync-Fortschritt", r.prozent_rsync("  1,234,567  42%   12.3MB/s    0:00:01") == 42)

with tempfile.TemporaryDirectory() as T:
    def stand(name, **info):
        o = "%s/%s" % (T, name)
        os.makedirs(o + "/localhost/usr/bin")
        os.makedirs(o + "/localhost/etc")
        schreib(o + "/info.json", json.dumps(dict({"type": "rsync", "sys-uuid": "U", "created": "1"}, **info)))
        return o
    pruefe("Stand dieses Systems", r.stand_lesen(stand("2027-01-01_10-00-00", comments="boskoop: vor"), "U")["update"])
    pruefe("Stand eines anderen Systems nicht", r.stand_lesen(stand("b", **{"sys-uuid": "V"}), "U") is None)
    o = stand("c")
    os.remove(o + "/info.json")
    pruefe("abgebrochene Sicherung nicht", r.stand_lesen(o, "U") is None)

    r.geraete = lambda: [{"DEVNAME": "/dev/sdb2", "UUID": "U-1"}, {"DEVNAME": "/dev/sdc1"}]
    r.uuid_namen(T + "/by-uuid")
    r.uuid_namen(T + "/by-uuid")
    pruefe("Platten haben UUID-Namen (sonst root=/dev/sdb2 im Startmenue)", {n: os.readlink(T + "/by-uuid/" + n) for n in
           os.listdir(T + "/by-uuid")} == {"U-1": "/dev/sdb2"})

    for p, v in (("boot/vmlinuz-7.1", "k"), ("boot/vmlinuz-7.2", "k"), ("boot/vmlinuz-6.0", "k"), ("boot/initrd.img-7.1", "i"),
                 ("boot/initrd.img-7.2", ""), ("lib/modules/7.1/modules.dep", "m"), ("lib/modules/7.2/modules.dep", "m")):
        schreib(T + "/kerne/" + p, v)
    pruefe("fehlende und leere Startabbilder erkannt", r.kerne(T + "/kerne") == {"7.1": True, "7.2": False})

    # Zurueckholen: damals vi 1, heute vi 2 und ein neues Programm; Dateien der Benutzer sind heute anders
    alt, neu = T + "/alt", T + "/neu"
    for d, v in ((alt, "1"), (neu, "2")):
        for p in ("usr/bin/vi", "etc/passwd", "home/anna/Brief.txt", "root/x", "boot/grub/x86_64-efi/normal.mod",
                  "boot/grub/grub.cfg", "var/lib/dpkg/status"):
            schreib("%s/%s" % (d, p), v)
    for p in ("usr/bin/neu", "home/anna/Neu.txt", "home/bert/Foto.jpg", "boot/boskoop-rettung/linux", "timeshift/snapshots/a/x",
              "swapfile", "var/cache/gross", "var/log/syslog"):
        schreib("%s/%s" % (neu, p), "heute")
    # boeswillig guenstig: jemand hat /home ausdruecklich in die Sicherung aufgenommen
    liste = T + "/liste"
    schreib(liste, "\n".join(r.ausnahmen("+ /home/anna/**\n/var/cache/gross\n+ /var/log/**/\n/var/log/**\n")) + "\n")
    subprocess.run(["rsync", "-aH", "--checksum", "--force", "--delete", "--delete-before", "--exclude-from=" + liste,
                    alt + "/", neu + "/"], check=True)

    def inhalt(p):
        try:
            with open("%s/%s" % (neu, p), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None
    soll = {"usr/bin/vi": "1", "etc/passwd": "1", "boot/grub/grub.cfg": "1", "var/lib/dpkg/status": "1", "usr/bin/neu": None,
            "home/anna/Brief.txt": "2", "home/anna/Neu.txt": "heute", "home/bert/Foto.jpg": "heute", "root/x": "2",
            "boot/grub/x86_64-efi/normal.mod": "2", "boot/boskoop-rettung/linux": "heute",
            "timeshift/snapshots/a/x": "heute", "swapfile": "heute", "var/cache/gross": "heute", "var/log/syslog": "heute"}
    for p, v in soll.items():
        pruefe("zurueckgeholt: %s" % p, inhalt(p) == v, "%r statt %r" % (inhalt(p), v))
print("Alles in Ordnung." if not fehler else "%d Fehler." % fehler)
sys.exit(bool(fehler))
