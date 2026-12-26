#!/usr/bin/python3
# Probelauf für Setzling (Linux), ohne echten Stick:
#   python3 programme/setzling-linux/test/test.py [BILDER-VERZEICHNIS]
# 1. Regeln: welche Laufwerke als Stick gelten (interne Platte, 2-TB-Platte, zu klein, ISO darauf …)
# 2. Laden mit Fortsetzen, Prüfsumme, Schreiben + Zurücklesen in eine Datei
# 3. Die ganze Oberfläche unter Xvfb (deutsch und englisch): ein kleiner Server liefert ein Probe-ISO,
#    der "Stick" ist eine Datei; Setzling klickt sich selbst durch (SETZLING_AUTO). Optional Bilder jeder Seite.
import hashlib
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import threading

HIER = os.path.dirname(os.path.abspath(__file__))
PROGRAMM = os.path.join(HIER, '..', 'setzling.py')
fehler = 0


def pruefe(bedingung, text):
    global fehler
    print(('ok    ' if bedingung else 'FEHLER') + ' ' + text, flush=True)
    if not bedingung:
        fehler += 1


# ---------- Probe-Server mit HEAD und Range (wie Cloudflare R2) ----------
DATEN = os.urandom(3 * 1024 * 1024) * 7       # 21 MB
SUMME = hashlib.sha256(DATEN).hexdigest()
BEREICHE = []
ANDERE = '0' * 64
# die Liste der veröffentlichten Prüfsummen, wie sie im Repo auf GitHub liegt (iso/pruefsummen); None = nicht erreichbar
LISTE = ['# Liste\n%s  boskoop-alt.iso\n%s  boskoop-test.iso\n' % (ANDERE, SUMME.upper())]
LISTE_GEHOLT = []


class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _antwort(self, mit_inhalt):
        if self.path.endswith('/pruefsummen'):
            LISTE_GEHOLT.append(1)
            if LISTE[0] is None:
                self.send_error(404)
                return
            b = LISTE[0].encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            if mit_inhalt:
                self.wfile.write(b)
            return
        if self.path.endswith('.sha256'):
            b = (SUMME + '  boskoop.iso\n').encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            if mit_inhalt:
                self.wfile.write(b)
            return
        anfang = 0
        r = self.headers.get('Range')
        if r and not self.command == 'HEAD':
            BEREICHE.append(r)
        if r and r.startswith('bytes='):
            anfang = int(r[6:].split('-')[0])
            self.send_response(206)
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (anfang, len(DATEN) - 1, len(DATEN)))
        else:
            self.send_response(200)
        self.send_header('Content-Length', str(len(DATEN) - anfang))
        self.end_headers()
        if mit_inhalt:
            self.wfile.write(DATEN[anfang:])

    def do_GET(self):
        self._antwort(True)

    def do_HEAD(self):
        self._antwort(False)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/aktuell/boskoop.iso' % srv.server_port

tmp = tempfile.mkdtemp(prefix='setzling-test.')
os.environ['XDG_CACHE_HOME'] = os.path.join(tmp, 'cache')
os.environ['SETZLING_URL'] = URL
os.environ['SETZLING_LISTE'] = 'http://127.0.0.1:%d/iso/pruefsummen' % srv.server_port
os.environ['SETZLING_TEST'] = os.path.join(tmp, 'attrappe')
os.makedirs(os.environ['SETZLING_TEST'])
sys.path.insert(0, os.path.dirname(PROGRAMM))
import setzling as sz  # noqa: E402

# ---------- 1. Regeln ----------
usb = {'ConnectionBus': 'usb', 'Removable': True, 'MediaRemovable': True, 'MediaAvailable': True}
blk = {'Size': 16 * 10**9, 'HintSystem': False}
pruefe(sz.stick_waehlbar(usb, blk, {(8, 16)}, {(8, 1)}, 4 * 10**9), 'USB-Stick 16 GB wird angeboten')
pruefe(not sz.stick_waehlbar({'ConnectionBus': '', 'Removable': False}, {'Size': 250 * 10**9, 'HintSystem': True},
                             {(8, 0)}, set(), 4 * 10**9), 'interne Platte wird nicht angeboten')
pruefe(not sz.stick_waehlbar(usb, {'Size': 2 * 10**12}, {(8, 32)}, set(), 4 * 10**9),
       '2-TB-Platte am USB wird nicht angeboten')
pruefe(not sz.stick_waehlbar(usb, {'Size': 2 * 10**9}, {(8, 32)}, set(), 1), '2-GB-Stick ist zu klein')
pruefe(not sz.stick_waehlbar(usb, {'Size': 4 * 10**9 + 1}, {(8, 32)}, set(), 4 * 10**9 + 2),
       'Stick kleiner als das ISO wird nicht angeboten')
pruefe(not sz.stick_waehlbar(usb, blk, {(8, 16), (8, 17)}, {(8, 17)}, 1),
       'Stick, auf dem das ISO oder / liegt, wird nicht angeboten')
pruefe(sz.stick_waehlbar({'ConnectionBus': 'sdio', 'Removable': True, 'MediaRemovable': True}, blk, {(179, 0)},
                         set(), 1), 'SD-Karte wird angeboten')
pruefe(not sz.stick_waehlbar(dict(usb, MediaAvailable=False), blk, {(8, 16)}, set(), 1),
       'Kartenleser ohne Karte wird nicht angeboten')

# ---------- 2. Laden (mit Fortsetzen), prüfen, schreiben ----------
ziel = os.path.join(tmp, 'boskoop.iso')
with open(ziel + '.teil', 'wb') as f:
    f.write(DATEN[:5 * 1024 * 1024])
stände = []
sz.laden(ziel, len(DATEN), lambda a, n: stände.append(n), threading.Event())
pruefe(open(ziel, 'rb').read() == DATEN and BEREICHE == ['bytes=%d-' % (5 * 1024 * 1024)],
       'Laden setzt an der abgebrochenen Stelle fort und die Datei ist vollständig')
pruefe(sz.soll_summe() == SUMME, 'Prüfsumme vom Server gelesen')
# Gegenprobe mit der Liste auf GitHub
pruefe(sz.gueltige_summen() == [ANDERE, SUMME], 'Liste der veröffentlichten Prüfsummen gelesen (ohne Kommentar, klein geschrieben)')
LISTE[0] = '%s  uralt.iso\n%s  alt.iso\n%s  neu.iso\n' % (SUMME, ANDERE, 'f' * 64)
pruefe(sz.gueltige_summen() == [ANDERE, 'f' * 64], 'es gelten nur die letzten zwei Zeilen der Liste')
LISTE[0] = None
pruefe(sz.gueltige_summen() == [], 'Liste nicht erreichbar: leer, kein Abbruch')
LISTE[0] = 'kein Inhalt\n'
pruefe(sz.gueltige_summen() == [], 'Liste ohne Prüfsummen: leer')
LISTE[0] = '# Liste\n%s  boskoop-alt.iso\n%s  boskoop-test.iso\n' % (ANDERE, SUMME)
pruefe(sz.soll_abgleichen(SUMME, [ANDERE, SUMME], False) == (SUMME, True), 'Prüfsumme steht in der Liste: weiter')
pruefe(sz.soll_abgleichen(SUMME, [], False) == (SUMME, True), 'Liste nicht erreichbar: weiter wie bisher')
pruefe(sz.soll_abgleichen(SUMME, [ANDERE, 'f' * 64], False) == (SUMME, False),
       'am Download-Ort liegt etwas, das nicht in der Liste steht: wird abgewiesen')
pruefe(sz.soll_abgleichen(SUMME, [ANDERE, 'f' * 64], True) == ('f' * 64, True),
       'eigene Datei wird dann mit der veröffentlichten Prüfsumme verglichen')
pruefe(sz.soll_abgleichen(None, [ANDERE, SUMME], False) == (None, True),
       'Download-Ort nicht erreichbar: die Meldung dazu bleibt wie bisher')
pruefe(sz.soll_abgleichen(None, [ANDERE, SUMME], True) == (SUMME, True),
       'eigene Datei, Download-Ort nicht erreichbar: Vergleich mit der Liste')
pruefe(sz.soll_abgleichen(None, [], True) == (None, True), 'gar nichts erreichbar: eigene Datei wie bisher')
pruefe(sz.summe(ziel, lambda *a: None, threading.Event()) == SUMME, 'Prüfsumme der Datei stimmt')
stick = os.path.join(tmp, 'stick.img')
with open(stick, 'wb') as f:
    f.write(b'\xee' * (30 * 1024 * 1024))       # alter Inhalt, länger als das ISO
fd = os.open(stick, os.O_RDWR)
pruefe(sz.schreiben(fd, ziel, lambda *a: None) == 'fertig ok', 'Schreiben + Zurücklesen meldet "fertig ok"')
os.close(fd)
pruefe(open(stick, 'rb').read(len(DATEN)) == DATEN, 'auf dem "Stick" steht genau das ISO')
# nur-schreiben (wie OpenForRestore): zum Lesen wird extra geöffnet
fd = os.open(stick, os.O_WRONLY)
pruefe(sz.schreiben(fd, ziel, lambda *a: None, lambda: os.open(stick, os.O_RDONLY)) == 'fertig ok',
       'mit altem udisks (nur Schreiben) wird zum Prüfen extra geöffnet')
os.close(fd)
# ein "kaputter Stick": was zurückkommt, ist anders
fd = os.open(stick, os.O_WRONLY)
kaputt = os.path.join(tmp, 'kaputt.img')
with open(kaputt, 'wb') as f:
    f.write(b'\0' * len(DATEN))
pruefe(sz.schreiben(fd, ziel, lambda *a: None, lambda: os.open(kaputt, os.O_RDONLY)) == 'fehler pruefung',
       'kaputter Stick wird erkannt ("fehler pruefung")')
os.close(fd)

# ---------- 3. Oberfläche ----------
bilder = sys.argv[1] if len(sys.argv) > 1 else ''
if not shutil.which('xvfb-run'):
    print('(xvfb-run fehlt: Oberfläche nicht getestet)')
else:
    for sprache in ('de_AT.UTF-8', 'en_US.UTF-8'):
        cache = os.path.join(tmp, 'cache-' + sprache[:2])
        att = os.path.join(tmp, 'att-' + sprache[:2])
        os.makedirs(att)
        umg = dict(os.environ, XDG_CACHE_HOME=cache, SETZLING_TEST=att, SETZLING_AUTO='1',
                   LANG=sprache, LANGUAGE=sprache.split('.')[0], LC_ALL='', HOME=os.path.join(tmp, 'heim'),
                   GTK_THEME=os.environ.get('GTK_THEME', 'Adwaita'), NO_AT_BRIDGE='1')
        if bilder:
            umg['SETZLING_BILDER'] = os.path.join(bilder, sprache[:2])
            os.makedirs(umg['SETZLING_BILDER'], exist_ok=True)
        geholt = len(LISTE_GEHOLT)
        r = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1280x800x24', sys.executable, PROGRAMM],
                           env=umg, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
        aus = r.stdout.decode(errors='replace')
        titel = 'Fertig!' if sprache.startswith('de') else 'Done!'
        pruefe('ENDE ' + titel in aus, 'Oberfläche %s: ganzer Ablauf bis „%s“' % (sprache[:2], titel))
        if 'ENDE ' + titel not in aus:
            print(aus[-3000:])
            print(open(os.path.join(cache, 'setzling', 'setzling.log')).read()[-3000:])
        img = os.path.join(att, 'stick.img')
        pruefe(os.path.exists(img) and open(img, 'rb').read() == DATEN, 'Oberfläche %s: Stick-Datei = ISO' % sprache[:2])
        pruefe(not os.path.exists(os.path.join(cache, 'setzling', 'boskoop.iso')),
               'Oberfläche %s: geladenes ISO danach aufgeräumt' % sprache[:2])
        pruefe(len(LISTE_GEHOLT) > geholt, 'Oberfläche %s: die Liste der Prüfsummen wurde geholt' % sprache[:2])

shutil.rmtree(tmp, ignore_errors=True)
print('\n%s' % ('ALLES OK' if not fehler else '%d FEHLER' % fehler))
sys.exit(1 if fehler else 0)
