#!/usr/bin/python3
# Setzling für Linux (EN: Seedling): macht einen boskoop-USB-Stick, ganz ohne Terminal.
# Lädt das aktuelle boskoop-ISO, prüft die Prüfsumme, lässt nur externe Sticks wählen,
# schreibt das Abbild und liest es zur Kontrolle zurück. Gegenstück zur Mac-App programme/setzling.
#
# Braucht nur, was gängige Linux-Schreibtische mitbringen: Python 3.6+, GTK 3 (PyGObject), udisks2.
# Der Stick wird über udisks2 geöffnet (OpenDevice): Das System fragt mit seinem eigenen Passwortfenster
# (polkit), Setzling selbst läuft nie als root. Siehe programme/setzling-linux/LIESMICH.md
#
# Testbetrieb (test/test.py): SETZLING_TEST=Verzeichnis ersetzt udisks durch einen Attrappen-Stick
# (Datei), SETZLING_URL lenkt das Laden um, SETZLING_BILDER=Verzeichnis speichert ein Bild jeder Seite.

import datetime
import hashlib
import locale
import os
import shutil
import sys
import threading
import time
import urllib.request

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

VERSION = '1.0.2'
URL = os.environ.get('SETZLING_URL',
                     'https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso')
# Die gültigen Prüfsummen stehen im Repo auf GitHub (iso/pruefsummen), getrennt vom Download-Ort
LISTE_URL = os.environ.get('SETZLING_LISTE',
                           'https://raw.githubusercontent.com/miccitant/boskoop/main/iso/pruefsummen')
ANLEITUNG_DE = 'https://github.com/miccitant/boskoop/blob/main/docs/SO-GEHTS.md#schritt-4-den-mac-vom-stick-starten'
ANLEITUNG_EN = 'https://github.com/miccitant/boskoop/blob/main/docs/HOW-TO.md'
RUECKMELDUNG = 'https://github.com/miccitant/boskoop/issues/new/choose'
MIN_GROESSE = 4000000000        # kleinere Datenträger passen nicht
MAX_GROESSE = 300000000000      # größere sind fast sicher Festplatten, keine Sticks
BLOCK = 4 * 1024 * 1024
TEST = os.environ.get('SETZLING_TEST', '')
BILDER = os.environ.get('SETZLING_BILDER', '')

# Daten (Setzling-Bilder, Sätze): neben dem Skript (Quellbaum) oder /usr/share/setzling (Paket)
HIER = os.path.dirname(os.path.realpath(__file__))
DATEN = next((d for d in (os.path.join(HIER, 'daten'), '/usr/share/setzling',
                          os.path.join(HIER, '..', 'setzling', 'Setzling.app', 'Contents', 'Resources'))
              if os.path.isdir(os.path.join(d, 'baum'))), '/usr/share/setzling')

ABLAGE = os.path.join(os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache'), 'setzling')
os.makedirs(ABLAGE, exist_ok=True)
LOG = os.path.join(ABLAGE, 'setzling.log')


def log(*teile):
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(t) for t in teile) + '\n')
    except OSError:
        pass


def deutsch():
    for v in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG'):
        w = os.environ.get(v)
        if w:
            return w.split(':')[0].lower().startswith('de')
    try:
        return (locale.getlocale()[0] or '').lower().startswith('de')
    except ValueError:
        return False


DE = deutsch()


def t(de, en):
    return de if DE else en


def gb(n):
    s = '%.1f' % (n / 1e9)
    return s.replace('.', ',') if DE else s


# ---------------------------------------------------------------------------------------------
# Laufwerke über udisks2
# ---------------------------------------------------------------------------------------------
UD = 'org.freedesktop.UDisks2'
UD_PFAD = '/org/freedesktop/UDisks2'
LANG_WARTEN = 10 * 60 * 1000    # Passwortfenster: bis zu 10 Minuten warten


class Stick:
    def __init__(self, kennung, name, groesse, geraet, laufwerk, block):
        self.kennung = kennung      # unverwechselbar (Seriennummer/Objekt), für "derselbe Stick?"
        self.name = name
        self.groesse = groesse
        self.geraet = geraet        # /dev/sdX
        self.laufwerk = laufwerk    # udisks-Objekt des Laufwerks
        self.block = block          # udisks-Objekt des ganzen Datenträgers
        self.zeige = geraet         # was in der Liste steht

    def anzeige(self):
        return '%s (%s GB)' % (self.name, gb(self.groesse))


def geraet_nummern(pfade):
    """st_dev (als (major, minor)) der Dateisysteme, auf denen diese Pfade liegen."""
    n = set()
    for p in pfade:
        try:
            d = os.stat(p).st_dev
            n.add((os.major(d), os.minor(d)))
        except OSError:
            pass
    return n


def stick_waehlbar(drive, block, teile_nummern, verboten, iso_groesse):
    """Reine Regel (ohne D-Bus, damit test.py sie prüfen kann): Ist dieses Laufwerk ein Stick?
    drive/block: Eigenschaften (dict) der udisks-Schnittstellen Drive und Block des ganzen Datenträgers.
    teile_nummern: (major, minor) des Datenträgers und aller seiner Partitionen.
    verboten: (major, minor) von / , /boot, /home und dem ISO."""
    bus = drive.get('ConnectionBus', '')
    extern = bus in ('usb', 'sdio', 'ieee1394') or (drive.get('Removable') and drive.get('MediaRemovable'))
    if not extern:
        return False
    if block.get('HintSystem') and bus not in ('usb', 'sdio'):
        return False
    if not drive.get('MediaAvailable', True):
        return False
    if verboten & teile_nummern:
        return False
    g = block.get('Size') or drive.get('Size') or 0
    return MIN_GROESSE <= g <= MAX_GROESSE and g > iso_groesse


def stick_name(drive):
    teile = [drive.get('Vendor', '').strip(), drive.get('Model', '').strip()]
    name = ' '.join(x for x in teile if x)
    return name or t('USB-Stick', 'USB stick')


class UDisks:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

    def _rufen(self, pfad, schnittstelle, methode, parameter, antwort=None, lange=False):
        return self.bus.call_sync(UD, pfad, schnittstelle, methode, parameter,
                                  GLib.VariantType(antwort) if antwort else None,
                                  Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,
                                  LANG_WARTEN if lange else 30000, None)

    def _objekte(self):
        r = self._rufen(UD_PFAD, 'org.freedesktop.DBus.ObjectManager', 'GetManagedObjects', None,
                        '(a{oa{sa{sv}}})')
        return r.unpack()[0]

    def sticks(self, iso_pfad=None):
        obj = self._objekte()
        verboten = geraet_nummern(['/', '/boot', '/boot/efi', '/home', ABLAGE] + ([iso_pfad] if iso_pfad else []))
        # Blöcke je Laufwerk sammeln
        je_laufwerk = {}
        for pfad, schn in obj.items():
            b = schn.get(UD + '.Block')
            if not b or b.get('Drive', '/') == '/':
                continue
            je_laufwerk.setdefault(b['Drive'], []).append((pfad, schn))
        liste = []
        for lw, bloecke in je_laufwerk.items():
            drive = obj.get(lw, {}).get(UD + '.Drive')
            if not drive:
                continue
            ganz = [(p, s) for p, s in bloecke if UD + '.Partition' not in s and UD + '.PartitionTable' in s] or \
                   [(p, s) for p, s in bloecke if UD + '.Partition' not in s]
            if len(ganz) != 1:
                continue
            bpfad, bschn = ganz[0]
            block = bschn[UD + '.Block']
            nummern = set()
            for _, s in bloecke:
                d = s[UD + '.Block'].get('DeviceNumber', 0)
                nummern.add((os.major(d), os.minor(d)))
            if not stick_waehlbar(drive, block, nummern, verboten, os.path.getsize(iso_pfad) if iso_pfad else 0):
                continue
            geraet = bytes(block.get('Device', [])).rstrip(b'\0').decode(errors='replace')
            kennung = '%s|%s|%s' % (lw, drive.get('Serial', ''), block.get('Size', 0))
            liste.append(Stick(kennung, stick_name(drive), block.get('Size', 0), geraet, lw, bpfad))
        liste.sort(key=lambda s: s.geraet)
        return liste

    def beobachten(self, rueckruf):
        """Ruft rueckruf() auf (im GTK-Hauptfaden), wenn ein Laufwerk kommt oder geht."""
        def signal(*_):
            GLib.timeout_add(700, lambda: (rueckruf(), False)[1])
        for name in ('InterfacesAdded', 'InterfacesRemoved'):
            self.bus.signal_subscribe(UD, 'org.freedesktop.DBus.ObjectManager', name, UD_PFAD, None,
                                      Gio.DBusSignalFlags.NONE, signal)

    def aushaengen(self, stick):
        """Alle eingehängten Teile des Sticks aushängen. Wirft GLib.Error bei Problemen."""
        obj = self._objekte()
        for pfad, schn in obj.items():
            b = schn.get(UD + '.Block')
            fs = schn.get(UD + '.Filesystem')
            if b and fs and b.get('Drive') == stick.laufwerk and fs.get('MountPoints'):
                log('haenge aus', pfad)
                self._rufen(pfad, UD + '.Filesystem', 'Unmount', GLib.Variant('(a{sv})', ({},)), lange=True)
            sw = schn.get(UD + '.Swapspace')
            if b and sw and b.get('Drive') == stick.laufwerk and sw.get('Active'):
                raise RuntimeError('swap')

    def oeffnen(self, stick):
        """Öffnet den ganzen Datenträger zum Schreiben und Lesen. polkit fragt nach dem Passwort.
        Gibt einen Dateideskriptor zurück."""
        try:
            r, fds = self.bus.call_with_unix_fd_list_sync(
                UD, stick.block, UD + '.Block', 'OpenDevice',
                GLib.Variant('(sa{sv})', ('rw', {})), GLib.VariantType('(h)'),
                Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, LANG_WARTEN, None, None)
        except GLib.Error as e:
            if 'OpenDevice' not in str(e):      # "No such method 'OpenDevice'": udisks zu alt
                raise
            # sehr altes udisks (vor 2.7.3): OpenForRestore öffnet nur zum Schreiben
            log('OpenDevice fehlt, nehme OpenForRestore')
            r, fds = self.bus.call_with_unix_fd_list_sync(
                UD, stick.block, UD + '.Block', 'OpenForRestore',
                GLib.Variant('(a{sv})', ({},)), GLib.VariantType('(h)'),
                Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, LANG_WARTEN, None, None)
        return fds.get(r.unpack()[0])

    def oeffnen_lesen(self, stick):
        r, fds = self.bus.call_with_unix_fd_list_sync(
            UD, stick.block, UD + '.Block', 'OpenForBackup',
            GLib.Variant('(a{sv})', ({},)), GLib.VariantType('(h)'),
            Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, LANG_WARTEN, None, None)
        return fds.get(r.unpack()[0])

    def auswerfen(self, stick):
        try:
            self._rufen(stick.laufwerk, UD + '.Drive', 'PowerOff', GLib.Variant('(a{sv})', ({},)))
        except GLib.Error as e:
            log('PowerOff ging nicht:', e.message)
            try:
                self._rufen(stick.laufwerk, UD + '.Drive', 'Eject', GLib.Variant('(a{sv})', ({},)))
            except GLib.Error as e2:
                log('Eject ging nicht:', e2.message)


class AttrappenLaufwerke:
    """Nur für test.py: ein Stick, der in Wahrheit eine Datei ist."""

    def __init__(self, verzeichnis):
        self.v = verzeichnis

    def sticks(self, iso_pfad=None):
        if os.path.exists(os.path.join(self.v, 'kein-stick')):
            return []
        d = os.path.join(self.v, 'stick.img')
        s = Stick('attrappe', 'SanDisk Cruzer Blade', 16008609792, d, '/attrappe', '/attrappe/block')
        s.zeige = '/dev/sdb'
        return [s]

    def beobachten(self, rueckruf):
        def schauen():
            m = os.path.exists(os.path.join(self.v, 'kein-stick'))
            if m != getattr(self, '_m', None):
                self._m = m
                rueckruf()
            return True
        GLib.timeout_add(500, schauen)

    def aushaengen(self, stick):
        log('Attrappe: aushaengen')

    def oeffnen(self, stick):
        if os.path.exists(os.path.join(self.v, 'zugang-verweigert')):
            raise GLib.Error('GDBus.Error:org.freedesktop.UDisks2.Error.NotAuthorizedDismissed: Not authorized')
        return os.open(stick.geraet, os.O_RDWR | os.O_CREAT, 0o644)

    def oeffnen_lesen(self, stick):
        return os.open(stick.geraet, os.O_RDONLY)

    def auswerfen(self, stick):
        log('Attrappe: auswerfen')


# ---------------------------------------------------------------------------------------------
# Laden, prüfen, schreiben (laufen in einem eigenen Faden, melden über melde(anteil, text))
# ---------------------------------------------------------------------------------------------
class Abbruch(Exception):
    pass


def soll_summe():
    try:
        with urllib.request.urlopen(URL + '.sha256', timeout=30) as r:
            s = r.read(4096).decode('ascii', 'replace')
        import re
        m = re.search(r'\b[0-9a-fA-F]{64}\b', s)
        return m.group(0).lower() if m else None
    except Exception as e:  # noqa: BLE001  (jeder Netzfehler heißt: unbekannt)
        log('Pruefsumme nicht erreichbar:', e)
        return None


def gueltige_summen():
    """Die Prüfsummen, die boskoop im Repo auf GitHub veröffentlicht hat: die letzten zwei Zeilen der Liste (die
    aktuelle Version und, während eine neue hochgeladen wird, die davor). [] = Liste nicht erreichbar."""
    try:
        with urllib.request.urlopen(LISTE_URL, timeout=15) as r:
            s = r.read(65536).decode('ascii', 'replace')
        import re
        return [m.lower() for m in re.findall(r'(?m)^([0-9a-fA-F]{64})\b', s)][-2:]
    except Exception as e:  # noqa: BLE001  (jeder Netzfehler heißt: nicht erreichbar)
        log('Liste der Pruefsummen auf GitHub nicht erreichbar:', e)
        return []


def soll_abgleichen(ort, gueltig, eigene):
    """Gegenprobe der Prüfsumme vom Download-Ort mit der Liste auf GitHub.
    Gibt (Prüfsumme, passt) zurück. passt = False: Am Download-Ort liegt etwas, das boskoop nicht veröffentlicht hat."""
    if not gueltig or ort in gueltig:
        return ort, True            # Liste nicht erreichbar: wie bisher gilt die Prüfsumme vom Download-Ort
    if eigene:
        return gueltig[-1], True    # eigene Datei: mit der veröffentlichten Prüfsumme vergleichen
    return ort, not ort             # Download-Ort gar nicht erreichbar: das meldet der Aufrufer wie bisher


def gesamt_groesse():
    req = urllib.request.Request(URL, method='HEAD')
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers.get('Content-Length') or 0)


def summe(pfad, melde, abbruch):
    h = hashlib.sha256()
    gesamt = os.path.getsize(pfad) or 1
    n = 0
    with open(pfad, 'rb') as f:
        while True:
            if abbruch.is_set():
                raise Abbruch()
            b = f.read(BLOCK)
            if not b:
                break
            h.update(b)
            n += len(b)
            melde(n / gesamt, None)
    return h.hexdigest()


def laden(ziel, gesamt, melde, abbruch):
    teil = ziel + '.teil'
    schon = os.path.getsize(teil) if os.path.exists(teil) else 0
    if schon > gesamt:
        os.remove(teil)
        schon = 0
    if schon == gesamt:
        os.replace(teil, ziel)
        return
    req = urllib.request.Request(URL, headers={'Range': 'bytes=%d-' % schon} if schon else {})
    with urllib.request.urlopen(req, timeout=60) as r:
        if schon and r.status != 206:      # Server kann nicht fortsetzen: von vorn
            schon = 0
        with open(teil, 'ab' if schon else 'wb') as f:
            n = schon
            zuletzt = time.monotonic()
            while True:
                if abbruch.is_set():
                    raise Abbruch()
                b = r.read(1024 * 1024)
                if not b:
                    break
                f.write(b)
                n += len(b)
                if time.monotonic() - zuletzt > 0.2:
                    melde(n / gesamt, n)
                    zuletzt = time.monotonic()
    if os.path.getsize(teil) < gesamt:
        raise IOError('unvollstaendig')
    os.replace(teil, ziel)


def schreiben(fd_rw, iso, melde, oeffne_lesen=None):
    """Schreibt iso auf fd_rw, liest zurück und vergleicht SHA-256. Gibt True bei Erfolg zurück.
    melde(phase, anteil): phase 'schreibe' oder 'pruefe'."""
    groesse = os.path.getsize(iso)
    h = hashlib.sha256()
    n = 0
    seit_sync = 0
    os.lseek(fd_rw, 0, os.SEEK_SET)
    with open(iso, 'rb') as f:
        while True:
            b = f.read(BLOCK)
            if not b:
                break
            h.update(b)
            mv = memoryview(b)
            while mv:
                k = os.write(fd_rw, mv)
                mv = mv[k:]
            n += len(b)
            seit_sync += len(b)
            if seit_sync >= 32 * 1024 * 1024:   # regelmäßig wirklich auf den Stick: ehrlicher Balken
                os.fsync(fd_rw)
                seit_sync = 0
            melde('schreibe', n / groesse)
    os.fsync(fd_rw)
    soll = h.hexdigest()
    log('geschrieben', n, 'Bytes, sha256', soll)

    # Zurücklesen: Zwischenspeicher des Systems verwerfen, damit wirklich vom Stick gelesen wird
    fd_r = fd_rw
    if _nur_schreiben(fd_rw):          # altes udisks (OpenForRestore): zum Lesen extra öffnen
        fd_r = oeffne_lesen() if oeffne_lesen else None
    if fd_r is None:
        log('Zuruecklesen nicht moeglich')
        return 'fehler lesen'
    try:
        os.posix_fadvise(fd_r, 0, 0, os.POSIX_FADV_DONTNEED)
    except (OSError, AttributeError):
        pass
    os.lseek(fd_r, 0, os.SEEK_SET)
    h2 = hashlib.sha256()
    rest = groesse
    while rest > 0:
        b = os.read(fd_r, min(BLOCK, rest))
        if not b:
            break
        h2.update(b)
        rest -= len(b)
        melde('pruefe', (groesse - rest) / groesse)
    if fd_r != fd_rw:
        os.close(fd_r)
    ist = h2.hexdigest()
    log('zurueckgelesen sha256', ist)
    return 'fertig ok' if ist == soll and rest == 0 else 'fehler pruefung'


def _nur_schreiben(fd):
    import fcntl
    return (fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE) == os.O_WRONLY


# ---------------------------------------------------------------------------------------------
# Oberfläche
# ---------------------------------------------------------------------------------------------
CSS = b"""
.setzling-titel { font-size: 130%; font-weight: bold; }
.setzling-tipp { color: #cc7333; font-size: 90%; }
.setzling-klein { font-size: 90%; opacity: 0.75; }
"""


def tipps():
    try:
        with open(os.path.join(DATEN, 'tipps.%s.txt' % ('de' if DE else 'en')), encoding='utf-8') as f:
            return [z.strip() for z in f if z.strip()]
    except OSError:
        return []


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=t('Setzling', 'Seedling'))
        self.app = app
        self.set_default_size(600, 360)
        self.set_size_request(600, -1)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.laufwerke = AttrappenLaufwerke(TEST) if TEST else UDisks()
        self.soll = None
        self.iso = os.path.join(ABLAGE, 'boskoop.iso')
        self.eigene = False
        self.abbruch = threading.Event()
        self.beschaeftigt = False       # während des Schreibens: Fenster nicht schließen
        self.inhibit = 0
        self.bilder = {}
        self.stufe, self.wind, self.takt = 0, 0, 0
        self.tipps = tipps()
        self.tipp_nr = 0
        self.stick_liste = []
        self.gewaehlt = None

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        icon = os.path.join(DATEN, 'baum', 'baum-9-0.png')
        if os.path.exists(icon):
            self.set_icon_from_file(icon)

        self.stapel = Gtk.Stack()
        self.stapel.set_transition_type(Gtk.StackTransitionType.CROSSFADE)  # GTK schaltet das bei "Animationen aus" ab
        self.stapel.set_transition_duration(220)
        self.add(self.stapel)
        self.connect('delete-event', self._schliessen)

        self._seite_start()
        self._seite_arbeit()
        self._seite_sticks()
        self._seite_ende()
        self.show_all()
        self.zeige('start')
        GLib.timeout_add(500, self._animieren)
        log('--- Setzling', VERSION, 'Linux', _system_name(), 'Daten', DATEN)

    # ---------- Bausteine ----------
    def baum(self, stufe, wind):
        k = (stufe, wind)
        if k not in self.bilder:
            p = os.path.join(DATEN, 'baum', 'baum-%d-%d.png' % k)
            try:
                self.bilder[k] = GdkPixbuf.Pixbuf.new_from_file(p)
            except GLib.Error:
                self.bilder[k] = None
        return self.bilder[k]

    def _knopfzeile(self, *knoepfe):
        z = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        for k in knoepfe:
            z.pack_start(k, False, False, 0)
        return z

    def _knopf(self, text, aktion, art=None):
        k = Gtk.Button(label=text)
        if art:
            k.get_style_context().add_class(art)
        k.connect('clicked', lambda *_: aktion())
        return k

    def _rahmen(self, name, links, rechts, knoepfe):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=20)
        oben = Gtk.Box(spacing=20)
        oben.pack_start(links, False, False, 0)
        oben.pack_start(rechts, True, True, 0)
        box.pack_start(oben, True, True, 0)
        box.pack_end(knoepfe, False, False, 0)
        self.stapel.add_named(box, name)

    def _text(self, markup='', klasse=None):
        l = Gtk.Label(xalign=0, wrap=True, max_width_chars=1)
        l.set_hexpand(True)
        l.set_markup(markup)
        if klasse:
            l.get_style_context().add_class(klasse)
        return l

    # ---------- Seiten ----------
    def _seite_start(self):
        bild = Gtk.Image.new_from_pixbuf(self.baum(0, 0))
        bild.set_valign(Gtk.Align.START)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        rechts.pack_start(self._text(t('Setzling', 'Seedling'), 'setzling-titel'), False, False, 0)
        rechts.pack_start(self._text(t(
            'Setzling macht einen boskoop-USB-Stick.\n\n'
            '1. boskoop laden (etwa 4 GB)\n'
            '2. prüfen, ob die Datei heil angekommen ist\n'
            '3. auf deinen USB-Stick schreiben und nachprüfen\n\n'
            'Du brauchst einen USB-Stick mit mindestens 8 GB. <b>Alles, was darauf ist, wird gelöscht.</b>',
            'Seedling makes a boskoop USB stick.\n\n'
            '1. download boskoop (about 4 GB)\n'
            '2. check that the file arrived intact\n'
            '3. write it to your USB stick and check it again\n\n'
            'You need a USB stick with at least 8 GB. <b>Everything on it will be erased.</b>')), False, False, 0)
        los = self._knopf(t('Los', 'Start'), self.los, 'suggested-action')
        los.set_can_default(True)
        self.los_knopf = los
        self._rahmen('start', bild, rechts, self._knopfzeile(
            self._knopf(t('Eigene ISO-Datei …', 'Own ISO file …'), self.eigene_datei), los))

    def _seite_arbeit(self):
        self.arbeit_bild = Gtk.Image.new_from_pixbuf(self.baum(0, 0))
        self.arbeit_bild.set_valign(Gtk.Align.START)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.arbeit_titel = self._text('', 'setzling-titel')
        self.arbeit_text = self._text()
        self.balken = Gtk.ProgressBar()
        self.balken.set_pulse_step(0.08)
        self.tipp = self._text('', 'setzling-tipp')
        rechts.pack_start(self.arbeit_titel, False, False, 0)
        rechts.pack_start(self.balken, False, False, 4)
        rechts.pack_start(self.arbeit_text, False, False, 0)
        rechts.pack_end(self.tipp, False, False, 0)
        self.abbrechen_knopf = self._knopf(t('Abbrechen', 'Cancel'), self.abbrechen)
        self._rahmen('arbeit', self.arbeit_bild, rechts, self._knopfzeile(self.abbrechen_knopf))
        if self.tipps:
            self.tipp.set_text(self.tipps[0])

    def _seite_sticks(self):
        bild = Gtk.Image.new_from_pixbuf(self.baum(6, 0))
        bild.set_valign(Gtk.Align.START)
        self.stick_bild = bild
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        rechts.pack_start(self._text(t('Auf welchen Stick soll boskoop?', 'Which stick should boskoop go to?'),
                                     'setzling-titel'), False, False, 0)
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect('row-selected', self._stick_gewaehlt)
        rahmen = Gtk.Frame()
        rahmen.add(self.listbox)
        self.leer = Gtk.Box(spacing=10)
        sp = Gtk.Spinner()
        sp.start()
        self.leer.pack_start(sp, False, False, 0)
        self.leer.pack_start(self._text(t(
            'Steck jetzt den USB-Stick ein (mindestens 8 GB). Er erscheint dann von selbst hier.',
            'Plug in the USB stick now (at least 8 GB). It will show up here by itself.')), True, True, 0)
        rechts.pack_start(rahmen, False, False, 0)
        rechts.pack_start(self.leer, False, False, 0)
        rechts.pack_end(self._text(t(
            'Interne Festplatten und große externe Festplatten zeigt Setzling absichtlich nicht an.',
            'Seedling deliberately never shows internal disks or big external hard drives.'), 'setzling-klein'),
            False, False, 0)
        self.schreiben_knopf = self._knopf(t('Löschen und schreiben …', 'Erase and write …'), self.fragen,
                                           'destructive-action')
        self.schreiben_knopf.set_sensitive(False)
        self._rahmen('sticks', bild, rechts, self._knopfzeile(
            self._knopf(t('Abbrechen', 'Cancel'), self.close), self.schreiben_knopf))

    def _seite_ende(self):
        self.ende_bild = Gtk.Image.new_from_pixbuf(self.baum(9, 0))
        self.ende_bild.set_valign(Gtk.Align.START)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.ende_titel = self._text('', 'setzling-titel')
        self.ende_text = self._text()
        rechts.pack_start(self.ende_titel, False, False, 0)
        rechts.pack_start(self.ende_text, False, False, 0)
        self.ende_links = self._knopf('', lambda: None)
        self.ende_rechts = self._knopf('', lambda: None, 'suggested-action')
        self._rahmen('ende', self.ende_bild, rechts, self._knopfzeile(self.ende_links, self.ende_rechts))

    def zeige(self, name):
        self.stapel.set_visible_child_name(name)
        if name == 'start':
            self.los_knopf.grab_default()
            self.los_knopf.grab_focus()
        if BILDER:
            GLib.timeout_add(600, self._foto, name)

    def _foto(self, name):
        # nur Testbetrieb: Bild des Fensters speichern (für Rückmeldungen und LIESMICH)
        w = self.get_window()
        if w:
            pb = Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height())
            if pb:
                n = len([f for f in os.listdir(BILDER) if f.endswith('.png')])
                pb.savev(os.path.join(BILDER, '%02d-%s.png' % (n + 1, name)), 'png', [], [])
        return False

    def _animieren(self):
        self.takt += 1
        if self.takt % 3 == 0:
            self.wind = 1 - self.wind
            pb = self.baum(self.stufe, self.wind)
            if pb:
                self.arbeit_bild.set_from_pixbuf(pb)
            if self.stapel.get_visible_child_name() == 'ende' and self.ende_gut:
                self.ende_bild.set_from_pixbuf(self.baum(9, self.wind))
        if self.tipps and self.takt % 14 == 0:
            self.tipp_nr = (self.tipp_nr + 1) % len(self.tipps)
            self.tipp.set_text(self.tipps[self.tipp_nr])
        if self.balken_unbestimmt:
            self.balken.pulse()
        return True

    balken_unbestimmt = False
    ende_gut = False

    def stand(self, titel, text, anteil, von, bis):
        """anteil None = unbestimmt. von/bis: Wachstum des Setzlings (Stufen 0..9)."""
        self.arbeit_titel.set_text(titel)
        self.arbeit_text.set_markup(text)
        if anteil is None:
            self.balken_unbestimmt = True
        else:
            self.balken_unbestimmt = False
            self.balken.set_fraction(max(0.0, min(1.0, anteil)))
        st = von + int((anteil or 0) * (bis - von + 1) * 0.999)
        self.stufe = max(self.stufe, min(9, st))

    def faden(self, arbeit):
        def lauf():
            try:
                arbeit()
            except Exception as e:  # noqa: BLE001
                import traceback
                log('Fehler im Ablauf:', traceback.format_exc())
                GLib.idle_add(self.fehler, t('Da ist etwas schiefgegangen: ', 'Something went wrong: ') +
                              GLib.markup_escape_text(str(e)))
        threading.Thread(target=lauf, daemon=True).start()

    def ui(self, f, *a):
        GLib.idle_add(lambda: (f(*a), False)[1])

    def _schlafsperre(self, an):
        if an and not self.inhibit:
            self.inhibit = self.app.inhibit(self, Gtk.ApplicationInhibitFlags.SUSPEND |
                                            Gtk.ApplicationInhibitFlags.IDLE,
                                            t('Setzling schreibt einen USB-Stick', 'Seedling is writing a USB stick'))
        elif not an and self.inhibit:
            self.app.uninhibit(self.inhibit)
            self.inhibit = 0

    # ---------- Ablauf ----------
    def eigene_datei(self):
        d = Gtk.FileChooserNative.new(t('Wähle das boskoop-ISO', 'Choose the boskoop ISO'), self,
                                      Gtk.FileChooserAction.OPEN, None, None)
        f = Gtk.FileFilter()
        f.set_name(t('ISO-Abbild', 'ISO image'))
        f.add_pattern('*.iso')
        f.add_pattern('*.ISO')
        d.add_filter(f)
        if d.run() == Gtk.ResponseType.ACCEPT and d.get_filename():
            self.iso = d.get_filename()
            self.eigene = True
            log('eigene Datei', self.iso)
            self.los()

    def los(self):
        self.abbruch.clear()
        self.stufe = 0
        self.zeige('arbeit')
        self.abbrechen_knopf.show()
        self.stand(t('Verbinde …', 'Connecting …'), t('Frage den boskoop-Server nach der aktuellen Version.',
                                                       'Asking the boskoop server for the current version.'),
                   None, 0, 0)
        self.faden(self._vorbereiten)

    def _vorbereiten(self):
        ort = soll_summe()
        self.soll, passt = soll_abgleichen(ort, gueltige_summen(), self.eigene)
        log('Pruefsumme soll:', self.soll or 'unbekannt', '' if self.soll == ort else '(vom Download-Ort: %s)' % (ort or 'keine'))
        if not passt:
            self.ui(self.fehler, t(
                'Die Datei am Download-Ort passt nicht zu der Prüfsumme, die boskoop auf GitHub veröffentlicht hat. '
                'Bitte versuch es später noch einmal. Bleibt es dabei, sag bitte auf github.com/miccitant/boskoop Bescheid.',
                'The file at the download location does not match the checksum boskoop has published on GitHub. '
                'Please try again later. If it stays that way, please let us know at github.com/miccitant/boskoop.'), True)
            return
        if self.eigene:
            if not self.soll:
                self.ui(self.frage, t(
                    'Ich erreiche den boskoop-Server gerade nicht und kann die Datei deshalb nicht mit der '
                    'offiziellen Prüfsumme vergleichen. Sie wird trotzdem nach dem Schreiben mit dem Stick verglichen.',
                    "I can't reach the boskoop server right now, so I can't compare the file with the official "
                    'checksum. It will still be compared with the stick after writing.'),
                    t('Weiter', 'Continue'), self.sticks_zeigen)
                return
            r = self._pruefen(self.iso)
            if r is None:
                return
            if r:
                self.ui(self.sticks_zeigen)
            else:
                self.ui(self.frage, t(
                    'Diese Datei ist nicht das aktuelle boskoop oder sie ist beim Laden beschädigt worden. '
                    'Lass Setzling lieber selbst laden.',
                    'This file is not the current boskoop, or it got damaged while downloading. '
                    'Better let Seedling download it.'),
                    t('Selbst laden', 'Download'), self._selbst_laden)
            return
        if not self.soll:
            self.ui(self.fehler, t(
                'Keine Verbindung zum boskoop-Server. Ist der Computer mit dem Internet verbunden? '
                'Dann versuch es bitte gleich nochmal.',
                'No connection to the boskoop server. Is the computer connected to the internet? '
                'Then please try again in a moment.'), True)
            return
        # schon geladen (hier oder im Download-Ordner)?
        for kandidat in (self.iso, os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
                                                or os.path.expanduser('~/Downloads'), 'boskoop.iso')):
            if os.path.isfile(kandidat):
                r = self._pruefen(kandidat)
                if r is None:
                    return
                if r:
                    self.iso = kandidat
                    self.eigene = kandidat != os.path.join(ABLAGE, 'boskoop.iso')
                    self.ui(self.sticks_zeigen)
                    return
                if kandidat == self.iso:
                    os.remove(kandidat)
        self._laden()

    def _selbst_laden(self):
        self.eigene = False
        self.iso = os.path.join(ABLAGE, 'boskoop.iso')
        self.los()

    def _pruefen(self, pfad):
        """True/False; None = abgebrochen."""
        if not self.soll:
            return True
        titel = t('Prüfe, ob die Datei heil ist …', 'Checking that the file is intact …')
        self.ui(self.stand, titel, t('Das dauert 1 bis 3 Minuten.', 'This takes 1 to 3 minutes.'), 0, 6, 6)
        try:
            ist = summe(pfad, lambda a, _: self.ui(self.stand, titel, t('Das dauert 1 bis 3 Minuten.',
                                                                         'This takes 1 to 3 minutes.'), a, 6, 6),
                        self.abbruch)
        except Abbruch:
            return None
        log('Pruefsumme ist:', ist, pfad)
        return ist == self.soll

    def _laden(self):
        titel = t('boskoop wird geladen …', 'Downloading boskoop …')
        try:
            gesamt = gesamt_groesse()
        except Exception as e:  # noqa: BLE001
            log('HEAD fehlgeschlagen', e)
            gesamt = 0
        if gesamt < 1000000:
            self.ui(self.fehler, t('Keine Verbindung zum boskoop-Server. Bitte gleich nochmal versuchen.',
                                   'No connection to the boskoop server. Please try again in a moment.'), True)
            return
        teil = self.iso + '.teil'
        schon = os.path.getsize(teil) if os.path.exists(teil) else 0
        frei = shutil.disk_usage(ABLAGE).free
        if gesamt - schon + 200000000 > frei:
            self.ui(self.fehler, t('Auf dem Computer ist zu wenig Platz. Es braucht etwa %s GB freien Platz.',
                                   'Not enough free space on this computer. About %s GB of free space are needed.')
                    % gb(gesamt), True)
            return

        def melde(anteil, n):
            _bremse(0.1)
            self.ui(self.stand, titel, t('%d %% · %s von %s GB\n\nAbbrechen geht jederzeit: Beim nächsten Mal '
                                         'geht es an derselben Stelle weiter.',
                                         '%d %% · %s of %s GB\n\nYou can cancel any time: next time it continues '
                                         'where it stopped.') % (int(anteil * 100), gb(n), gb(gesamt)), anteil, 0, 5)
        melde(schon / gesamt, schon)
        log('lade', URL, gesamt, 'Bytes, schon', schon)
        try:
            laden(self.iso, gesamt, melde, self.abbruch)
        except Abbruch:
            log('Laden abgebrochen')
            return
        except Exception as e:  # noqa: BLE001
            log('Laden fehlgeschlagen:', e)
            self.ui(self.frage, t('Das Laden ist abgebrochen (Internet weg?).', 'The download stopped (internet gone?).'),
                    t('Nochmal', 'Try again'), self.los)
            return
        r = self._pruefen(self.iso)
        if r is None:
            return
        if r:
            self.ui(self.sticks_zeigen)
        else:
            os.remove(self.iso)
            self.ui(self.frage, t('Die Datei ist beim Laden beschädigt worden. Noch einmal laden?',
                                  'The file got damaged while downloading. Download again?'),
                    t('Nochmal', 'Try again'), self.los)

    def frage(self, text, ja, weiter):
        """Fehlerseite mit zweitem Weg (z. B. Nochmal)."""
        self._ende(False, t('Hoppla', 'Oops'), text, (t('Schließen', 'Close'), self.close), (ja, weiter))

    def fehler(self, text, nochmal=False):
        if nochmal:
            self.frage(text, t('Nochmal', 'Try again'), self.los)
        else:
            self._ende(False, t('Das hat nicht geklappt', "That didn't work"), text,
                       (t('Protokoll zeigen', 'Show log'), self._protokoll), (t('Schließen', 'Close'), self.close))

    def _ende(self, gut, titel, text, links, rechts):
        self.beschaeftigt = False
        self._schlafsperre(False)
        self.ende_gut = gut
        self.ende_bild.set_from_pixbuf(self.baum(9 if gut else max(self.stufe, 1), 0))
        self.ende_titel.set_text(titel)
        self.ende_text.set_markup(text)
        for knopf, (beschriftung, aktion) in ((self.ende_links, links), (self.ende_rechts, rechts)):
            knopf.set_label(beschriftung)
            if hasattr(knopf, '_h'):
                knopf.disconnect(knopf._h)
            knopf._h = knopf.connect('clicked', lambda *_, a=aktion: a())
        self.zeige('ende')
        self.ende_rechts.grab_focus()

    def _protokoll(self):
        Gio.AppInfo.launch_default_for_uri(GLib.filename_to_uri(LOG, None), None)

    def abbrechen(self):
        self.abbruch.set()
        self.close()

    def _schliessen(self, *_):
        if self.beschaeftigt:
            d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.INFO,
                                  buttons=Gtk.ButtonsType.OK,
                                  text=t('Bitte noch kurz warten', 'Please wait a moment'))
            d.format_secondary_text(t('Setzling schreibt gerade auf den Stick. Würde es jetzt aufhören, '
                                      'wäre der Stick unbrauchbar, bis man ihn neu beschreibt.',
                                      'Seedling is writing to the stick right now. Stopping now would leave the '
                                      'stick unusable until it is written again.'))
            d.run()
            d.destroy()
            return True
        self.abbruch.set()
        return False

    # ---------- Stick wählen ----------
    def sticks_zeigen(self):
        self.stufe = max(self.stufe, 6)
        self.zeige('sticks')
        if not getattr(self, '_beobachtet', False):
            self._beobachtet = True
            self.laufwerke.beobachten(self.sticks_neu)
        self.sticks_neu()

    def sticks_neu(self):
        if self.stapel.get_visible_child_name() != 'sticks':
            return
        try:
            liste = self.laufwerke.sticks(self.iso)
        except Exception as e:  # noqa: BLE001
            log('Laufwerke nicht lesbar:', e)
            liste = []
        alt = self.gewaehlt.kennung if self.gewaehlt else None
        for r in self.listbox.get_children():
            self.listbox.remove(r)
        self.stick_liste = liste
        self.gewaehlt = None
        for s in liste:
            zeile = Gtk.ListBoxRow()
            box = Gtk.Box(spacing=10, margin=8)
            box.pack_start(Gtk.Image.new_from_icon_name('drive-removable-media', Gtk.IconSize.DND), False, False, 0)
            box.pack_start(self._text('<b>%s</b>\n<small>%s GB · %s</small>' % (
                GLib.markup_escape_text(s.name), gb(s.groesse), GLib.markup_escape_text(s.zeige))), True, True, 0)
            zeile.add(box)
            zeile.stick = s
            self.listbox.add(zeile)
            if s.kennung == alt or len(liste) == 1:
                self.listbox.select_row(zeile)
        self.listbox.show_all()
        self.listbox.get_parent().set_visible(bool(liste))
        self.leer.set_visible(not liste)
        self.schreiben_knopf.set_sensitive(self.gewaehlt is not None)
        log('Sticks:', [s.anzeige() + ' ' + s.geraet for s in liste])

    def _stick_gewaehlt(self, _lb, zeile):
        self.gewaehlt = zeile.stick if zeile else None
        self.schreiben_knopf.set_sensitive(self.gewaehlt is not None)

    def fragen(self):
        s = self.gewaehlt
        if not s:
            return
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING,
                              text=t('Alles auf „%s“ wird gelöscht.', 'Everything on “%s” will be erased.') % s.anzeige())
        d.format_secondary_text(t('Danach steht dort boskoop drauf. Wirklich?',
                                  'Afterwards it will hold boskoop. Are you sure?'))
        d.add_button(t('Abbrechen', 'Cancel'), Gtk.ResponseType.CANCEL)
        k = d.add_button(t('Löschen und schreiben', 'Erase and write'), Gtk.ResponseType.OK)
        k.get_style_context().add_class('destructive-action')
        d.set_default_response(Gtk.ResponseType.CANCEL)
        if TEST and os.environ.get('SETZLING_AUTO'):
            GLib.timeout_add(1500, lambda: (d.response(Gtk.ResponseType.OK), False)[1])
        antwort = d.run()
        d.destroy()
        log('Rueckfrage:', antwort == Gtk.ResponseType.OK)
        if antwort != Gtk.ResponseType.OK:
            return
        # kurz davor noch einmal: ist es derselbe Stick?
        jetzt = [x for x in self.laufwerke.sticks(self.iso) if x.kennung == s.kennung]
        if not jetzt:
            self.fehler(t('Der Stick ist nicht mehr da oder hat sich geändert. Bitte steck ihn wieder ein und '
                          'versuch es nochmal.', 'The stick is gone or has changed. Please plug it in again and '
                          'try once more.'), True)
            return
        self.schreiben(jetzt[0])

    # ---------- Schreiben ----------
    def schreiben(self, s):
        self.beschaeftigt = True
        self._schlafsperre(True)
        self.abbrechen_knopf.hide()
        self.zeige('arbeit')
        self.stand(t('Warte auf dein Passwort …', 'Waiting for your password …'),
                   t('Dein Computer fragt gleich nach deinem Passwort, damit Setzling auf den Stick schreiben darf.',
                     'Your computer will ask for your password so Seedling may write to the stick.'), None, 6, 6)
        iso, groesse = self.iso, os.path.getsize(self.iso)
        log('schreibe', iso, groesse, 'auf', s.geraet, s.anzeige())

        def arbeit():
            try:
                self.laufwerke.aushaengen(s)
            except Exception as e:  # noqa: BLE001
                log('aushaengen:', e)
                self.ui(self.fehler, t('Der Stick lässt sich nicht aushängen. Ist darauf noch eine Datei geöffnet? '
                                       'Schließ sie und versuch es nochmal.',
                                       "The stick can't be unmounted. Is a file on it still open? Close it and "
                                       'try again.'), True)
                return
            try:
                fd = self.laufwerke.oeffnen(s)
            except Exception as e:  # noqa: BLE001
                log('oeffnen:', e)
                abgelehnt = 'NotAuthorized' in str(e) or 'Dismissed' in str(e)
                self.ui(self.fehler, t('Setzling hat keinen Zugriff auf den Stick bekommen%s. Der Stick wurde nicht '
                                       'verändert. Versuch es nochmal.',
                                       "Seedling didn't get access to the stick%s. The stick was not changed. "
                                       'Try again.') % (t(' (Passwort abgebrochen?)', ' (password cancelled?)')
                                                         if abgelehnt else ''), True)
                return
            wt = t('boskoop wird auf den Stick geschrieben …', 'Writing boskoop to the stick …')
            pt = t('Fast fertig: Setzling liest den Stick zur Kontrolle noch einmal …',
                   'Almost done: Seedling reads the stick back to check it …')

            def melde(phase, a):
                _bremse(0.4)
                if phase == 'schreibe':
                    self.ui(self.stand, wt, t('%d %% · %s von %s GB\n\nBitte den Stick nicht abziehen.',
                                              '%d %% · %s of %s GB\n\nPlease don\'t unplug the stick.')
                            % (int(a * 100), gb(a * groesse), gb(groesse)), a, 6, 8)
                else:
                    self.ui(self.stand, pt, t('Bitte den Stick nicht abziehen.', "Please don't unplug the stick."),
                            a, 9, 9)
            try:
                ergebnis = schreiben(fd, iso, melde, lambda: self.laufwerke.oeffnen_lesen(s))
            except OSError as e:
                log('schreiben:', e)
                ergebnis = 'fehler ' + (e.strerror or str(e))
            finally:
                try:
                    os.close(fd)
                except OSError:
                    pass
            log('Ergebnis:', ergebnis)
            if ergebnis == 'fertig ok':
                self.laufwerke.auswerfen(s)
                if not self.eigene:
                    try:
                        os.remove(iso)   # 4 GB nicht versteckt liegen lassen
                    except OSError:
                        pass
            self.ui(self.fertig, ergebnis)
        self.faden(arbeit)

    def fertig(self, ergebnis):
        if ergebnis == 'fertig ok':
            anl = ANLEITUNG_DE if DE else ANLEITUNG_EN
            self._ende(True, t('Fertig!', 'Done!'), t(
                'Der boskoop-Stick ist geschrieben und geprüft. Du kannst ihn jetzt abziehen.\n\n'
                '<b>So startest du boskoop am Mac:</b> Mac ausschalten, Stick einstecken, beim Einschalten die '
                'Wahltaste (Alt) gedrückt halten und „EFI Boot“ wählen.',
                'The boskoop stick is written and checked. You can unplug it now.\n\n'
                '<b>To start boskoop on the Mac:</b> shut down the Mac, plug in the stick, hold the Option (Alt) '
                'key while switching on and choose “EFI Boot”.'),
                (t('Anleitung', 'Guide'), lambda: Gtk.show_uri_on_window(self, anl, Gdk.CURRENT_TIME)),
                (t('Fertig', 'Done'), self.close))
        elif ergebnis == 'fehler pruefung':
            self.fehler(t('Der Stick wurde beschrieben, aber beim Nachprüfen stimmte etwas nicht. Der Stick ist '
                          'vielleicht kaputt. Versuch es bitte mit einem anderen Stick.',
                          'The stick was written, but the check found a problem. The stick may be faulty. '
                          'Please try another stick.'))
        else:
            self.fehler(t('Das Schreiben hat nicht geklappt (%s). Zieh den Stick ab, steck ihn wieder ein und '
                          'versuch es nochmal. Klappt es wieder nicht, schick bitte das Protokoll an boskoop.',
                          'Writing did not work (%s). Unplug the stick, plug it in again and try once more. '
                          'If it fails again, please send the log to boskoop.')
                        % GLib.markup_escape_text(ergebnis))


def _bremse(s):
    if BILDER:              # nur Testbetrieb: langsamer, damit die Bilder den Fortschritt zeigen
        time.sleep(s)


def _system_name():
    try:
        with open('/etc/os-release', encoding='utf-8') as f:
            for z in f:
                if z.startswith('PRETTY_NAME='):
                    return z.split('=', 1)[1].strip().strip('"')
    except OSError:
        pass
    return '?'


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='io.github.miccitant.Setzling',
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        GLib.set_application_name(t('Setzling', 'Seedling'))
        GLib.set_prgname('setzling')

    def do_activate(self):
        w = self.get_active_window() or Fenster(self)
        w.present()
        if TEST and os.environ.get('SETZLING_AUTO'):
            GLib.timeout_add(1200, w.los)
            GLib.timeout_add(500, _auto, w)


def _auto(w):
    """Testbetrieb: klickt sich selbst durch (Stick wählen, schreiben, schließen)."""
    seite = w.stapel.get_visible_child_name()
    if seite == 'sticks' and w.gewaehlt and not getattr(w, '_auto_gefragt', False):
        w._auto_gefragt = True
        GLib.timeout_add(1500, lambda: (w.fragen(), False)[1])
    elif seite == 'ende' and not getattr(w, '_auto_ende', False):
        w._auto_ende = True
        print('ENDE', w.ende_titel.get_text(), flush=True)
        GLib.timeout_add(2500, lambda: (w.app.quit(), False)[1])
    return True


if __name__ == '__main__':
    if '--version' in sys.argv:
        print('Setzling', VERSION)
        sys.exit(0)
    if '--liste' in sys.argv:          # zum Nachsehen ohne Fenster: welche Sticks würde Setzling anbieten?
        for s in (AttrappenLaufwerke(TEST) if TEST else UDisks()).sticks():
            print(s.geraet, s.anzeige())
        sys.exit(0)
    sys.exit(App().run([]))
