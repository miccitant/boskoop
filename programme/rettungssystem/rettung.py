#!/usr/bin/python3
"""Oberflaeche und Arbeiten des boskoop-Rettungssystems (ohne Stick, startet aus GRUB mit gedrueckter Taste R).

Laeuft als einziges Programm in einer eigenen kleinen Startdatei (boskoop-rettungssystem bauen), nicht im
installierten System: So geht es auch, wenn dort nichts mehr startet. Malt mit Pillow direkt in den Bildspeicher
(/dev/fb0, den richtet schon die Firmware ein: kein Grafiktreiber noetig) und liest die Tastatur direkt
(/dev/input). Bedienung: Pfeiltasten, Eingabe, Esc.

  rettung.py --module            Dateien aller benutzten Python-Module (fuer den Bau)
  rettung.py --bild ORDNER       Pruefbilder aller Seiten malen
"""
import encodings.ascii  # noqa: F401 - im Rettungssystem gibt es nur, was beim Bau geladen ist
import encodings.cp437  # noqa: F401
import encodings.latin_1  # noqa: F401
import encodings.utf_8  # noqa: F401
import fcntl
import glob
import json
import os
import re
import select
import struct
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin  # noqa: F401

ORT = os.environ.get("BOSKOOP_RETTUNG_ORT", "/rettung")
SYSTEM = os.environ.get("BOSKOOP_RETTUNG_SYSTEM", "/system")
SICHERUNG = os.environ.get("BOSKOOP_RETTUNG_SICHERUNG", "/sicherung")
DE = True


def t(de, en):
    return de if DE else en


def kommandozeile():
    try:
        with open("/proc/cmdline", encoding="utf-8") as f:
            return dict(w.partition("=")[::2] for w in f.read().split())
    except OSError:
        return {}


# ---------------------------------------------------------------- Protokoll
PROTOKOLL = []


def log(text):
    PROTOKOLL.append(time.strftime("%Y-%m-%d %H:%M:%S ") + str(text).rstrip())


def log_sichern():
    """Ins installierte System schreiben, damit man spaeter nachsehen kann"""
    if not PROTOKOLL or not os.path.isdir(SYSTEM + "/var/log"):
        return
    try:
        with open(SYSTEM + "/var/log/boskoop-rettungssystem.log", "a", encoding="utf-8") as f:
            f.write("\n".join(PROTOKOLL) + "\n")
        PROTOKOLL.clear()
    except OSError:
        pass


# ---------------------------------------------------------------- Programme aufrufen
def lauf(*cmd, zeile=None, warten=None, umgebung=None):
    """Programm aufrufen: (Rueckgabewert, letzte Zeilen). zeile(text): fuer jede Zeile; warten(): zweimal pro Sekunde"""
    log("$ " + " ".join(cmd))
    env = dict({"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C.UTF-8", "HOME": "/root"}, **(umgebung or {}))
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    except OSError as e:
        log(e)
        return 127, str(e)
    rest, ende = b"", []
    fd = p.stdout.fileno()
    while True:
        if select.select([fd], [], [], 0.5)[0]:
            stueck = os.read(fd, 65536)
            if not stueck:
                break
            *fertig, rest = re.split(rb"[\r\n]", rest + stueck)
            for z in fertig:
                z = z.decode("utf-8", "replace")
                if z.strip():
                    ende = (ende + [z])[-15:]
                    if zeile:
                        zeile(z)
        if warten:
            warten()
    rc = p.wait()
    log("-> %d %s" % (rc, ("\n" + "\n".join(ende)) if rc else ""))
    return rc, "\n".join(ende)


def eingehaengt():
    try:
        with open("/proc/mounts", encoding="utf-8") as f:
            return [z.split()[1].replace("\\040", " ") for z in f if len(z.split()) > 1]
    except OSError:
        return []


def alles_aushaengen():
    os.sync()
    for m in sorted((m for m in eingehaengt() if m == SYSTEM or m.startswith((SYSTEM + "/", SICHERUNG))),
                    key=len, reverse=True):
        if lauf("umount", m)[0]:
            lauf("umount", "-l", m)
    os.sync()


# ---------------------------------------------------------------- das installierte System
def geraete():
    """[{DEVNAME, UUID, TYPE, LABEL}] aller Partitionen mit Dateisystem"""
    aus = []
    text = ""
    try:
        text = subprocess.run(["blkid", "-o", "export"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True, check=False).stdout
    except OSError as e:
        log(e)
    for block in text.split("\n\n"):
        d = dict(z.partition("=")[::2] for z in block.splitlines() if "=" in z)
        if d.get("DEVNAME") and d.get("TYPE"):
            aus.append(d)
    return aus


def wurzel_geraet(uuid, versuche=20):
    """Das Geraet des installierten Systems; USB-Platten brauchen ein paar Sekunden, bis sie da sind"""
    for _v in range(versuche):
        for g in geraete():
            if uuid and g.get("UUID") == uuid:
                return g["DEVNAME"]
        time.sleep(0.5)
    return None


def fstab_teile(text):
    """Eigene Partitionen des Systems neben "/" (z. B. /boot, /boot/efi). Nie /home: das fasst die Rettung nicht an."""
    erlaubt = ("/boot", "/usr", "/var", "/opt", "/srv", "/etc", "/lib", "/usr/local")
    aus = []
    for z in text.splitlines():
        f = z.split("#", 1)[0].split()
        if len(f) >= 3 and (f[1] in erlaubt or f[1].startswith("/boot/") or f[1].startswith("/var/")):
            aus.append((f[0], f[1], f[2]))
    return sorted(aus, key=lambda x: x[1])


def system_einhaengen(dev):
    os.makedirs(SYSTEM, exist_ok=True)
    rc, _aus = lauf("mount", "-t", "ext4", dev, SYSTEM)
    if rc:
        return False
    try:
        with open(SYSTEM + "/etc/fstab", encoding="utf-8", errors="replace") as f:
            teile = fstab_teile(f.read())
    except OSError:
        teile = []
    for quelle, ziel, art in teile:
        if os.path.isdir(SYSTEM + ziel):
            lauf("mount", "-t", art, quelle, SYSTEM + ziel)
    return True


def uuid_namen(ordner="/dev/disk/by-uuid"):
    """Hier laeuft kein udev. Ohne diese Namen schreibt update-grub root=/dev/sdb2 statt der UUID ins Startmenue, und
    sobald die Platten in anderer Reihenfolge erscheinen, startet der Mac nicht mehr."""
    os.makedirs(ordner, exist_ok=True)
    for g in geraete():
        ziel = os.path.join(ordner, g.get("UUID") or "")
        if g.get("UUID") and not os.path.lexists(ziel):
            os.symlink(g["DEVNAME"], ziel)


def chroot_bereit():
    try:
        uuid_namen()
    except OSError as e:
        log(e)
    for m in ("dev", "proc", "sys", "run"):
        os.makedirs(os.path.join(SYSTEM, m), exist_ok=True)
        lauf("mount", "--rbind" if m in ("dev", "sys") else "--bind", "/" + m, os.path.join(SYSTEM, m))


def im_system(*cmd, warten=None, zeile=None):
    return lauf("chroot", SYSTEM, *cmd, warten=warten, zeile=zeile,
                umgebung={"DEBIAN_FRONTEND": "noninteractive", "APT_LISTCHANGES_FRONTEND": "none",
                          "NEEDRESTART_MODE": "l"})


# ---------------------------------------------------------------- fruehere Staende (Timeshift)
def stand_lesen(ordner, uuid):
    """Ein Ordner unter timeshift/snapshots -> dict oder None. Nur vollstaendige (info.json schreibt Timeshift erst
    ganz am Ende) und nur von diesem System."""
    try:
        with open(ordner + "/info.json", encoding="utf-8") as f:
            d = json.load(f)
        if d.get("type", "rsync") != "rsync" or d.get("sys-uuid") != uuid:
            return None
        if not os.path.isdir(ordner + "/localhost/usr") or not os.path.isdir(ordner + "/localhost/etc"):
            return None
        return {"name": os.path.basename(ordner), "zeit": int(d.get("created") or 0),
                "text": str(d.get("comments") or ""), "update": str(d.get("comments") or "").startswith("boskoop:")}
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def staende_suchen(dev, uuid):
    """Alle Platten nach Timeshift-Staenden absuchen (nur lesend). [(stand mit "geraet")], neueste zuerst"""
    gefunden = []
    for g in geraete():
        if g["TYPE"] not in ("ext4", "btrfs", "xfs"):
            continue
        os.makedirs(SICHERUNG, exist_ok=True)
        opt = "ro,noload" if g["TYPE"] == "ext4" else "ro"
        if lauf("mount", "-t", g["TYPE"], "-o", opt, g["DEVNAME"], SICHERUNG)[0]:
            continue
        for o in glob.glob(SICHERUNG + "/timeshift/snapshots/*"):
            s = stand_lesen(o, uuid)
            if s:
                s["geraet"], s["art"] = g["DEVNAME"], g["TYPE"]
                gefunden.append(s)
        lauf("umount", SICHERUNG)
    return sorted(gefunden, key=lambda s: s["name"], reverse=True)


# Immer zuerst, rsync nimmt die erste passende Regel: Die Dateien der Benutzer bleiben, egal was in Timeshift steht.
# GRUBs eigene Module passen zum Startprogramm auf der EFI-Partition, beides bleibt zusammen, wie es ist; und das
# Rettungssystem loescht sich nicht selbst (ginge mittendrin der Strom aus, kann man es noch einmal versuchen).
NIE = ["/home/**", "/root/**", "/boot/efi/**", "/boot/grub/x86_64-efi/**", "/boot/grub/i386-efi/**",
       "/boot/grub/i386-pc/**", "/boot/boskoop-rettung/**", "/boot/boskoop-rettung", "/timeshift/**", "/timeshift",
       "/timeshift-btrfs/**", "/dev/**", "/proc/**", "/sys/**", "/run/**", "/tmp/**", "/mnt/**", "/media/**",
       "/lost+found", "/swapfile", "/var/log/boskoop-rettungssystem.log", "/var/lib/boskoop/rettung-stand",
       "/etc/timeshift/timeshift.json"]


def ausnahmen(liste):
    """Ausnahmen fuers Zurueckholen: NIE, dann die Liste, mit der die Sicherung gemacht wurde (was damals nicht
    gesichert wurde, darf jetzt nicht geloescht werden). Einschluesse ("+ ...") unter /home sind durch NIE wirkungslos."""
    aus = list(NIE)
    for z in liste.splitlines():
        z = z.strip()
        if z and z not in aus:
            aus.append(z)
    return aus


def prozent_rsync(z):
    m = re.search(r"\s(\d{1,3})%\s", z)
    return int(m.group(1)) if m else None


def zurueckholen(dev, stand, melden):
    """Den Stand auf das System zurueckspielen, wie Timeshift selbst (rsync --delete-before mit denselben Ausnahmen)"""
    melden(-1, t("Die Festplatte wird geprüft …", "Checking the disk …"))
    rc, _aus = lauf("e2fsck", "-p", dev, warten=lambda: melden(-1, None))
    if rc >= 4:
        return False, t("Auf der Festplatte sind Fehler. Wähle zuerst „Festplatte prüfen“ und versuch es dann noch einmal.",
                        "The disk has errors. Choose “Check Disk” first, then try again.")
    if not system_einhaengen(dev):
        return False, t("Die Festplatte ließ sich nicht öffnen.", "The disk could not be opened.")
    try:
        if stand["geraet"] == dev:
            quelle = SYSTEM
        else:
            os.makedirs(SICHERUNG, exist_ok=True)
            quelle = SICHERUNG
            if lauf("mount", "-t", stand["art"], "-o", "ro", stand["geraet"], SICHERUNG)[0]:
                return False, t("Die Backup-Festplatte ließ sich nicht öffnen.", "The backup disk could not be opened.")
        ordner = "%s/timeshift/snapshots/%s" % (quelle, stand["name"])
        if not os.path.isdir(ordner + "/localhost/usr/bin"):
            return False, t("Dieser Stand ist nicht vollständig.", "This backup is not complete.")
        try:
            with open(ordner + "/exclude.list", encoding="utf-8", errors="replace") as f:
                liste = f.read()
        except OSError:
            # ohne die Liste wuerde geloescht, was nur nicht gesichert war
            return False, t("Dieser Stand ist nicht vollständig.", "This backup is not complete.")
        with open("/run/rettung-ausnahmen", "w", encoding="utf-8") as f:
            f.write("\n".join(ausnahmen(liste)) + "\n")
        text = t("Der frühere Stand wird zurückgeholt …", "Restoring the earlier state …")
        melden(-1, text)

        def zeile(z):
            p = prozent_rsync(z)
            if p is not None:
                melden(p, text)
        rc, aus = lauf("rsync", "-aH", "--force", "--delete", "--delete-before", "--no-inc-recursive",
                       "--info=progress2", "--exclude-from=/run/rettung-ausnahmen", ordner + "/localhost/", SYSTEM + "/",
                       zeile=zeile, warten=lambda: melden(None, None))
        if rc not in (0, 24):
            return False, t("Das Zurückholen ist abgebrochen. Versuch es noch einmal, deine Dateien sind unberührt.",
                            "Restoring stopped early. Please try again, your files are untouched.")
        melden(-1, t("Der Start wird eingerichtet …", "Setting up startup …"))
        chroot_bereit()
        rc, _aus = im_system("update-grub", warten=lambda: melden(-1, None))
        os.makedirs(SYSTEM + "/var/lib/boskoop", exist_ok=True)
        with open(SYSTEM + "/var/lib/boskoop/rettung-stand", "w", encoding="ascii") as f:
            f.write(stand["name"] + "\n")
        if rc:
            return False, t("Der Stand ist zurück, aber das Startmenü ließ sich nicht erneuern. Wähle als Nächstes "
                            "„Update reparieren“.", "The state is back, but the startup menu could not be renewed. "
                            "Choose “Repair Update” next.")
        return True, t("Das System ist wieder wie am {wann}. Deine Dateien sind unverändert.",
                       "The system is back to {wann}. Your files are unchanged.").format(wann=wann(stand))
    finally:
        log_sichern()
        alles_aushaengen()


def kerne(wurzel=SYSTEM):
    """{Kern: hat ein Startabbild} aller vollstaendig installierten Kerne"""
    aus = {}
    for p in glob.glob(wurzel + "/boot/vmlinuz-*"):
        k = os.path.basename(p)[len("vmlinuz-"):]
        if os.path.isfile("%s/lib/modules/%s/modules.dep" % (wurzel, k)):
            bild = "%s/boot/initrd.img-%s" % (wurzel, k)
            aus[k] = os.path.isfile(bild) and os.path.getsize(bild) > 0
    return aus


def reparieren(dev, melden):
    """Ein unterbrochenes Update zu Ende bringen, Startdateien und Startmenue neu machen"""
    def puls():
        melden(-1, None)
    melden(-1, t("Die Festplatte wird geprüft …", "Checking the disk …"))
    rc, _aus = lauf("e2fsck", "-p", dev, warten=puls)
    if rc >= 4:
        return False, t("Auf der Festplatte sind Fehler. Wähle zuerst „Festplatte prüfen“ und versuch es dann noch einmal.",
                        "The disk has errors. Choose “Check Disk” first, then try again.")
    if not system_einhaengen(dev):
        return False, t("Die Festplatte ließ sich nicht öffnen.", "The disk could not be opened.")
    try:
        chroot_bereit()
        melden(-1, t("Das Update wird zu Ende gebracht …", "Finishing the update …"))
        im_system("apt-get", "clean", warten=puls)          # oft ist nur die Platte voll
        rc_dpkg, _aus = im_system("dpkg", "--configure", "-a", "--force-confdef", "--force-confold", warten=puls)
        if rc_dpkg:
            im_system("apt-get", "install", "-f", "-y", "-o", "Dpkg::Options::=--force-confdef",
                      "-o", "Dpkg::Options::=--force-confold", warten=puls)
            rc_dpkg, _aus = im_system("dpkg", "--configure", "-a", "--force-confdef", "--force-confold", warten=puls)
        melden(-1, t("Der Start wird eingerichtet …", "Setting up startup …"))
        for k, da in kerne().items():
            # "-u" erneuert nur, was schon da ist: Nach einem abgebrochenen Kern-Update fehlt das Startabbild aber ganz
            im_system("update-initramfs", "-u" if da else "-c", "-k", k, warten=puls)
        rc_start = not any(kerne().values())
        rc_grub, _aus = im_system("update-grub", warten=puls)
        if rc_start or rc_grub:
            return False, t("Der Start ließ sich nicht erneuern. Hol am besten einen früheren Stand zurück.",
                            "Startup could not be renewed. It is best to restore an earlier state.")
        if rc_dpkg:
            return False, t("Der Start ist erneuert, aber ein Programm ließ sich nicht fertig einrichten. Startet der Mac "
                            "nicht, hol einen früheren Stand zurück.",
                            "Startup is renewed, but one program could not be set up. If the Mac does not start, "
                            "restore an earlier state.")
        return True, t("Alles ist eingerichtet. Starte den Mac jetzt neu.", "Everything is set up. Restart your Mac now.")
    finally:
        log_sichern()
        alles_aushaengen()


def pruefen(dev, melden):
    text = t("Die Festplatte wird geprüft …", "Checking the disk …")
    melden(-1, text)

    def zeile(z):
        m = re.match(r"(\d) (\d+) (\d+) /", z)          # e2fsck -C 1: "Durchgang Stand Gesamt Geraet"
        if m and int(m.group(3)):
            d, a, g = (int(x) for x in m.groups())
            melden(min(99, (d - 1) * 20 + 20 * a // g), text)
    rc, aus = lauf("e2fsck", "-f", "-y", "-C", "1", dev, zeile=zeile, warten=lambda: melden(None, None))
    if system_einhaengen(dev):
        log_sichern()
        alles_aushaengen()
    if rc == 0:
        return True, t("Die Festplatte ist in Ordnung.", "The disk is fine.")
    if rc in (1, 2, 3):
        return True, t("Fehler auf der Festplatte gefunden und behoben.", "Errors on the disk were found and fixed.")
    return False, t("Es blieben Fehler, die sich nicht beheben ließen. Die Festplatte ist vielleicht defekt: Sichere deine "
                    "Dateien mit einem boskoop-Stick.", "Some errors could not be fixed. The disk may be failing: save your "
                    "files with a boskoop stick.")


MONATE = ("Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
          "January February March April May June July August September October November December".split())


def wann(stand):
    """Zeit aus dem Namen (Ortszeit beim Sichern; das Rettungssystem kennt die Zeitzone nicht)"""
    j, m, d, h, mi = (int(x) for x in re.split(r"[-_]", stand["name"])[:5])
    if DE:
        return "%d. %s %d, %02d:%02d" % (d, MONATE[0][m - 1], j, h, mi)
    return "%d %s %d, %02d:%02d" % (d, MONATE[1][m - 1], j, h, mi)


# ---------------------------------------------------------------- Bildschirm
HINTEN, KARTE, WAHL = (12, 10, 14), (34, 32, 38), (199, 91, 57)
HELL, GRAU, AUFWAHL = (245, 243, 246), (160, 155, 166), (255, 236, 228)


class Bildschirm:
    """/dev/fb0. Ohne Bildspeicher (sehr selten) derselbe Inhalt als Text."""

    def __init__(self, groesse=None):
        self.fest = groesse
        self.text_alt = None
        self.schriften = {}
        if not groesse:
            ende = time.time() + 10
            while not os.path.exists("/dev/fb0") and time.time() < ende:
                time.sleep(0.2)
            try:
                fcntl.ioctl(os.open("/dev/tty1", os.O_RDWR), 0x4B3A, 1)     # KDSETMODE KD_GRAPHICS: kein Text darueber
            except OSError:
                pass
            self.einschalten()

    def einschalten(self):
        """Den Bildspeicher auf den Schirm legen. Mit "quiet" wartet der Kern sonst auf den ersten Text der Konsole: Bis
        dahin bliebe das Bild der Firmware stehen und alles Gemalte unsichtbar."""
        try:
            with open("/dev/fb0", "r+b", buffering=0) as f:
                v = bytearray(fcntl.ioctl(f, 0x4600, bytes(160)))       # FBIOGET_VSCREENINFO
                struct.pack_into("I", v, 84, 128)                       # activate = FB_ACTIVATE_NOW | FB_ACTIVATE_FORCE
                fcntl.ioctl(f, 0x4601, bytes(v))                        # FBIOPUT_VSCREENINFO
                fcntl.ioctl(f, 0x4611, 0)                               # FBIOBLANK: an
        except OSError as e:
            log(e)

    def masse(self):
        """(breite, hoehe, bits, zeilenlaenge, versatz rot, gruen, blau) oder None"""
        if self.fest:
            return self.fest + (32, self.fest[0] * 4, 16, 8, 0)
        try:
            with open("/dev/fb0", "rb") as f:
                v = struct.unpack("40I", fcntl.ioctl(f, 0x4600, bytes(160)))
                fx = fcntl.ioctl(f, 0x4602, bytes(80))
            zeile = struct.unpack_from("I", fx, 48)[0]
            return v[0], v[1], v[6], zeile, v[8], v[11], v[14]
        except OSError as e:
            log(e)
            return None

    def schrift(self, groesse, fett=False):
        k = (groesse, fett)
        if k not in self.schriften:
            n = ("fett" if fett else "normal")
            self.schriften[k] = next(ImageFont.truetype(p, groesse) for p in glob.glob("%s/schrift-%s.*" % (ORT, n)))
        return self.schriften[k]

    def zeigen(self, bild):
        m = self.masse()
        if self.fest or not m:
            return
        b, h, bits, zl, rot, gruen, blau = m
        if bits == 32:
            daten = bild.convert("RGB").tobytes("raw", "BGRX" if rot > blau else "RGBX")
            z = b * 4
        elif bits == 16:
            daten = bild.convert("RGB").tobytes("raw", "BGR;16")
            z = b * 2
        elif bits == 24:
            daten = bild.convert("RGB").tobytes("raw", "BGR" if rot > blau else "RGB")
            z = b * 3
        else:
            return
        try:
            with open("/dev/fb0", "r+b", buffering=0) as f:
                if z == zl:
                    f.write(daten)
                else:
                    for y in range(h):
                        f.seek(y * zl)
                        f.write(daten[y * z:(y + 1) * z])
        except OSError as e:
            log(e)


def umbrechen(zeichner, text, schrift, breite):
    zeilen, z = [], ""
    for w in text.split():
        probe = (z + " " + w).strip()
        if z and zeichner.textlength(probe, font=schrift) > breite:
            zeilen.append(z)
            z = w
        else:
            z = probe
    return zeilen + [z] if z else zeilen


class Seite:
    """Eine Bildschirmseite: Titel, Text, Auswahl oder Balken. Malen ist von den Tasten getrennt (Pruefbilder)."""

    def __init__(self, schirm):
        self.schirm = schirm
        self.apfel = None

    def malen(self, titel, text="", wahl=(), aktiv=0, prozent=None, puls=0.0, fuss=""):
        m = self.schirm.masse()
        if not m:
            return self.als_text(titel, text, wahl, aktiv, fuss)
        b, h = m[0], m[1]
        f = max(1.0, min(h / 800.0, b / 1000.0))
        px = lambda n: int(round(n * f))  # noqa: E731
        bild = Image.new("RGB", (b, h), HINTEN)
        d = ImageDraw.Draw(bild)
        gross, normal, klein = self.schirm.schrift(px(28), True), self.schirm.schrift(px(17)), self.schirm.schrift(px(14))
        fett = self.schirm.schrift(px(17), True)
        kb = min(b - px(40), px(640))
        x = (b - kb) // 2
        # nur so viele Zeilen, wie auf den Schirm passen; die gewaehlte ist immer dabei
        zh = px(62)
        texte = umbrechen(d, text, normal, kb - px(20))
        kopf = px(96) + px(44) + len(texte) * px(25) + px(20)
        platz = max(1, (h - px(70) - kopf) // zh) if wahl else 0
        von = max(0, min(aktiv - platz + 1, len(wahl) - platz)) if len(wahl) > platz else 0
        sicht = wahl[von:von + platz]
        hoehe = kopf + (len(sicht) * zh if wahl else px(30))
        y = max(px(12), (h - px(50) - hoehe) // 2)
        if self.apfel is None:
            self.apfel = Image.open(ORT + "/apfel.png").convert("RGBA")
        ap = self.apfel.copy()
        ap.thumbnail((px(76), px(76)), Image.LANCZOS)
        bild.paste(ap, ((b - ap.width) // 2, y), ap)
        y += px(96)
        d.text((b // 2, y), titel, font=gross, fill=HELL, anchor="ma")
        y += px(44)
        for z in texte:
            d.text((b // 2, y), z, font=normal, fill=GRAU, anchor="ma")
            y += px(25)
        y += px(20)
        if wahl:
            d.rounded_rectangle((x, y, x + kb, y + len(sicht) * zh), px(12), fill=KARTE)
            for i, (name, unter) in enumerate(sicht):
                an = von + i == aktiv
                if an:
                    d.rounded_rectangle((x + px(5), y + px(5), x + kb - px(5), y + zh - px(5)), px(9), fill=WAHL)
                mitte = y + zh // 2
                if unter:
                    d.text((x + px(22), mitte - px(11)), name, font=fett, fill=HELL, anchor="lm")
                    d.text((x + px(22), mitte + px(12)), unter, font=klein, fill=AUFWAHL if an else GRAU, anchor="lm")
                else:
                    d.text((x + px(22), mitte), name, font=fett, fill=HELL, anchor="lm")
                y += zh
            if len(sicht) < len(wahl):
                d.text((b // 2, y + px(6)), "%d / %d" % (aktiv + 1, len(wahl)), font=klein, fill=GRAU, anchor="ma")
        elif prozent is not None:
            bb, bh = px(420), px(8)
            bx = (b - bb) // 2
            d.rounded_rectangle((bx, y, bx + bb, y + bh), bh // 2, fill=KARTE)
            if prozent >= 0:
                n = max(bh, bb * min(100, prozent) // 100)
                d.rounded_rectangle((bx, y, bx + n, y + bh), bh // 2, fill=WAHL)
            else:
                n = bb // 4
                p = bx + int((bb - n) * (1 - abs(1 - 2 * (puls % 1.0))))
                d.rounded_rectangle((p, y, p + n, y + bh), bh // 2, fill=WAHL)
        if fuss:
            d.text((b // 2, h - px(34)), fuss, font=klein, fill=GRAU, anchor="ma")
        self.schirm.zeigen(bild)
        return bild

    def als_text(self, titel, text, wahl, aktiv, fuss):
        neu = "\n".join(["", "  " + titel, "  " + text, ""] + ["  %s %s" % (">" if i == aktiv else " ", w[0])
                                                              for i, w in enumerate(wahl)] + ["", "  " + fuss])
        if neu != self.schirm.text_alt:
            self.schirm.text_alt = neu
            try:
                with open("/dev/console", "w", encoding="utf-8") as f:
                    f.write("\033[2J\033[H" + neu + "\n")
            except OSError:
                pass


# ---------------------------------------------------------------- Tastatur
TASTEN = {103: "hoch", 108: "runter", 28: "ja", 96: "ja", 57: "ja", 1: "zurueck", 14: "zurueck", 105: "zurueck", 15: "runter"}


class Tasten:
    def __init__(self):
        self.offen = {}

    def suchen(self):
        for p in glob.glob("/dev/input/event*"):
            if p not in self.offen:
                try:
                    self.offen[p] = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
                except OSError:
                    pass

    def leeren(self):
        while self.lesen(0):
            pass

    def lesen(self, warten=1.0):
        """Naechste Taste oder None. Sucht jedes Mal nach neuen Tastaturen (spaeter angesteckt)."""
        self.suchen()
        if not self.offen:
            time.sleep(min(warten, 0.5))
            return None
        da = select.select(list(self.offen.values()), [], [], warten)[0]
        for fd in da:
            try:
                daten = os.read(fd, 24 * 64)
            except OSError:
                self.offen = {p: f for p, f in self.offen.items() if f != fd}
                os.close(fd)
                continue
            for i in range(0, len(daten) - 23, 24):
                art, code, wert = struct.unpack_from("HHi", daten, i + 16)
                if art == 1 and (wert == 1 or wert == 2 and code in (103, 108)) and code in TASTEN:
                    return TASTEN[code]
        return None


# ---------------------------------------------------------------- Ablauf
def hauptwahl():
    return [(t("Früheren Stand zurückholen", "Restore Earlier State"),
             t("Wie vor einem Update. Deine Dateien bleiben, wie sie sind.", "As before an update. Your files stay as they are.")),
            (t("Update reparieren", "Repair Update"),
             t("Bringt ein unterbrochenes Update zu Ende und richtet den Start neu ein.",
               "Finishes an interrupted update and sets up startup again.")),
            (t("Festplatte prüfen", "Check Disk"),
             t("Sucht und behebt Fehler, zum Beispiel nach einem Stromausfall.",
               "Finds and fixes errors, for example after a power cut.")),
            (t("Neu starten", "Restart"), ""),
            (t("Ausschalten", "Shut Down"), "")]


FUSS = ("↑ ↓ auswählen   ·   Eingabe bestätigen   ·   Esc zurück", "↑ ↓ to choose   ·   Return to confirm   ·   Esc to go back")


class Ablauf:
    def __init__(self):
        self.schirm = Bildschirm()
        self.seite = Seite(self.schirm)
        self.tasten = Tasten()
        self.uuid = kommandozeile().get("boskoop.wurzel", "")
        self.gemalt = 0.0
        self.stand = (None, "")

    def waehlen(self, titel, text, wahl, aktiv=0, zurueck=None):
        self.tasten.leeren()
        neu = True
        while True:
            if neu:
                self.seite.malen(titel, text, wahl, aktiv, fuss=t(*FUSS))
            k = self.tasten.lesen()
            alt = aktiv
            if k == "hoch":
                aktiv = (aktiv - 1) % len(wahl)
            elif k == "runter":
                aktiv = (aktiv + 1) % len(wahl)
            elif k == "ja":
                return aktiv
            elif k == "zurueck" and zurueck is not None:
                return zurueck
            neu = alt != aktiv

    def arbeiten(self, titel, arbeit):
        """arbeit(melden) ausfuehren und zeigen; melden(prozent, text): None = unveraendert, -1 = laeuft ohne Prozent"""
        warnung = t("Bitte nicht ausschalten.", "Please do not turn off your Mac.")
        self.stand = (-1, "")
        self.gemalt = 0.0

        def melden(prozent, text):
            alt = self.stand
            self.stand = (alt[0] if prozent is None else prozent, alt[1] if text is None else text)
            jetzt = time.time()
            if jetzt - self.gemalt < (0.4 if self.stand[1] == alt[1] else 0):
                return
            self.gemalt = jetzt
            self.seite.malen(titel, self.stand[1], prozent=self.stand[0], puls=jetzt / 4, fuss=warnung)
        try:
            gut, text = arbeit(melden)
        except Exception as e:  # noqa: BLE001 - nie ins Leere fallen: lieber melden und zurueck zur Auswahl
            log(repr(e))
            alles_aushaengen()
            gut, text = False, t("Das hat nicht geklappt: %s", "That did not work: %s") % e
        wahl = [(t("Neu starten", "Restart"), ""), (t("Zurück", "Back"), "")]
        if not gut:
            wahl.reverse()
        n = self.waehlen(t("Fertig", "Done") if gut else t("Das hat nicht geklappt", "That did not work"), text, wahl, 0)
        if (n == 0) == gut:
            self.ende("reboot")

    def ende(self, wie):
        self.seite.malen(t("Der Mac startet neu …", "Restarting …") if wie == "reboot"
                         else t("Der Mac schaltet sich aus …", "Shutting down …"))
        alles_aushaengen()
        # direkt an den Kern (s = schreiben, u = nur noch lesen): das busybox aus dem Startabbild kann kein poweroff
        for z in ("s", "u", "b" if wie == "reboot" else "o"):
            try:
                with open("/proc/sysrq-trigger", "w") as f:
                    f.write(z)
            except OSError as e:
                log(e)
            time.sleep(0.5)
        time.sleep(30)

    def frueher(self, dev):
        titel = t("Früheren Stand zurückholen", "Restore Earlier State")
        self.seite.malen(titel, t("Frühere Stände werden gesucht …", "Looking for earlier states …"), prozent=-1)
        staende = staende_suchen(dev, self.uuid)
        if not staende:
            self.waehlen(titel, t("Es gibt noch keine Sicherung. Liegt sie auf einer externen Festplatte, steck sie an und "
                                  "versuch es noch einmal.", "There is no backup yet. If it is on an external disk, connect it "
                                  "and try again."), [(t("Zurück", "Back"), "")], zurueck=0)
            return
        while True:
            wahl = [(wann(s), (t("Vor einem Update", "Before an update") if s["update"] else s["text"] or
                               t("Gesichert mit dem Einmachglas", "Saved with Preserves")) +
                     ("" if s["geraet"] == dev else t(" · externe Festplatte", " · external disk"))) for s in staende]
            n = self.waehlen(titel, t("Welcher Stand soll zurückkommen?", "Which state do you want back?"), wahl, zurueck=-1)
            if n < 0:
                return
            s = staende[n]
            j = self.waehlen(t("Stand vom {wann}", "State from {wann}").format(wann=wann(s)),
                             t("Programme und Systemeinstellungen werden wie damals, auch die Anmelde-Passwörter. Deine "
                               "Dateien im Benutzerordner bleiben unverändert.",
                               "Apps and system settings go back to that time, including login passwords. Your files in your "
                               "home folder stay unchanged."),
                             [(t("Abbrechen", "Cancel"), ""), (t("Zurückholen", "Restore"), "")], zurueck=0)
            if j == 1:
                self.arbeiten(titel, lambda m: zurueckholen(dev, s, m))
                return

    def los(self):
        titel = t("Mac retten", "Rescue Mac")
        self.seite.malen(titel, t("Einen Moment …", "One moment …"), prozent=-1)
        dev = wurzel_geraet(self.uuid)
        aktiv = 0
        while True:
            text = t("Startet dein Mac nicht mehr richtig? Such dir aus, was helfen soll.",
                     "Is your Mac not starting properly? Choose what should help.")
            if not dev:
                text = t("Die Festplatte mit boskoop wurde nicht gefunden. Nur Neustarten und Ausschalten gehen.",
                         "The disk with boskoop was not found. Only restarting and shutting down work.")
            aktiv = self.waehlen(titel, text, hauptwahl(), aktiv)
            if aktiv == 3:
                self.ende("reboot")
            elif aktiv == 4:
                self.ende("poweroff")
            elif not dev:
                dev = wurzel_geraet(self.uuid, 2)
            elif aktiv == 0:
                self.frueher(dev)
            elif aktiv == 1:
                self.arbeiten(t("Update reparieren", "Repair Update"), lambda m: reparieren(dev, m))
            elif aktiv == 2:
                self.arbeiten(t("Festplatte prüfen", "Check Disk"), lambda m: pruefen(dev, m))


def pruefbilder(ordner):
    global DE
    os.makedirs(ordner, exist_ok=True)
    for DE in (True, False):
        for gr in ((1280, 800), (2560, 1600), (800, 600)):
            s = Seite(Bildschirm(gr))
            n = "%s/%s-%d-" % (ordner, "de" if DE else "en", gr[0])
            s.malen(t("Mac retten", "Rescue Mac"), t("Startet dein Mac nicht mehr richtig? Such dir aus, was helfen soll.",
                    "Is your Mac not starting properly? Choose what should help."), hauptwahl(), 0, fuss=t(*FUSS)).save(n + "wahl.png")
            st = [{"name": "2027-01-%02d_09-15-00" % i} for i in range(20, 0, -1)]
            s.malen(t("Früheren Stand zurückholen", "Restore Earlier State"), t("Welcher Stand soll zurückkommen?",
                    "Which state do you want back?"), [(wann(x), t("Vor einem Update", "Before an update")) for x in st], 9,
                    fuss=t(*FUSS)).save(n + "staende.png")
            s.malen(t("Früheren Stand zurückholen", "Restore Earlier State"), t("Der frühere Stand wird zurückgeholt …",
                    "Restoring the earlier state …"), prozent=42, fuss=t("Bitte nicht ausschalten.",
                    "Please do not turn off your Mac.")).save(n + "balken.png")


def main():
    global DE
    if "--module" in sys.argv:
        for m in list(sys.modules.values()):
            d = getattr(m, "__file__", None)
            if d and m.__name__ != "__main__":
                print(d)
        return 0
    if "--bild" in sys.argv:
        pruefbilder(sys.argv[sys.argv.index("--bild") + 1])
        return 0
    DE = kommandozeile().get("boskoop.sprache", "de") == "de"
    Ablauf().los()
    return 0


if __name__ == "__main__":
    sys.exit(main())
