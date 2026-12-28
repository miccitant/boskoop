"""pfluecker_laden: installieren, aktualisieren, entfernen (ohne Fenster).

Jede Funktion bekommt melden(text, anteil) für den Fortschritt (anteil 0..1 oder None = unbestimmt) und
abbruch() -> True, wenn der Mensch "Abbrechen" gedrückt hat. Was Rechte braucht, läuft über pkexec mit
boskoops eigenem Passwortfenster; Flatpak fragt selbst über Polkit.
"""
import glob
import importlib.machinery
import importlib.util
import lzma
import os
import re
import shutil
import subprocess
import tarfile
import time
import zipfile

import pfluecker_kern as kern

ENTFERNEN_HELFER = "/usr/local/sbin/boskoop-programm-entfernen-helfer"   # aus programme/obstkorb, prueft selbst

HOME = kern.HOME
EINTRAEGE = os.path.join(HOME, ".local/share/applications")
APPS = os.path.join(kern.DATEN, "apps")
DOCK = os.path.join(HOME, ".config/plank/dock1/launchers")
FLATPAK_EINTRAEGE = "/var/lib/flatpak/exports/share/applications"


def _(text):
    """Übersetzung; das Fenster setzt die echte mit uebersetzen()."""
    return _T(text)


_T = str


def uebersetzen(funktion):
    global _T
    _T = funktion


class Abbruch(Exception):
    pass


def _laufen(befehl, melden, abbruch, auswerten=None, text=""):
    """Befehl laufen lassen, Ausgabe zeilenweise an auswerten(zeile) -> anteil|None. Gibt (rc, letzte Zeilen)."""
    p = subprocess.Popen(befehl, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         env=dict(os.environ, LC_ALL="C.UTF-8", DEBIAN_FRONTEND="noninteractive"))
    letzte = []
    puffer = ""
    abbrechbar = True
    while True:
        if abbrechbar and abbruch():
            try:
                p.terminate()
            except PermissionError:
                # läuft schon als root (nach der Passwortabfrage): ein Signal von hier aus darf es nicht bekommen,
                # und mitten im Installieren abbrechen ließe dpkg halb eingerichtet. Zu Ende laufen lassen.
                abbrechbar = False
                continue
            p.wait()
            raise Abbruch()
        z = p.stdout.read(1)
        if not z:
            break
        if z in "\r\n":
            if puffer.strip():
                letzte = (letzte + [puffer.strip()])[-12:]
                a = auswerten(puffer) if auswerten else None
                melden(text, a)
            puffer = ""
        else:
            puffer += z
    return p.wait(), letzte


def _prozent(zeile):
    m = re.findall(r"(\d{1,3})\s?%", zeile)
    return min(100, int(m[-1])) / 100 if m else None


def _apt_status(zeile):
    # apt-get -o APT::Status-Fd=1:  "dlstatus:1:42.5:..." und "pmstatus:paket:73.3:..."
    m = re.match(r"^(dl|pm)status:[^:]*:([\d.]+):", zeile)
    if not m:
        return None
    a = float(m.group(2)) / 100
    return a * 0.5 if m.group(1) == "dl" else 0.5 + a * 0.5


# ---------------------------------------------------------------- Einträge und Dock
def eintrag_name(desktop):
    try:
        text = open(desktop, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""
    m = re.search(r"^Name=(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def ins_dock(desktop):
    """Programm ans Ende des Docks legen (Plank liest den Ordner selbst neu)."""
    if not desktop or not os.path.exists(desktop):
        return False
    os.makedirs(DOCK, exist_ok=True)
    for f in glob.glob(os.path.join(DOCK, "*.dockitem")):
        try:
            if desktop in open(f, encoding="utf-8").read():
                return True
        except OSError:
            pass
    name = re.sub(r"\.desktop$", "", os.path.basename(desktop))
    ziel = os.path.join(DOCK, name + ".dockitem")
    with open(ziel, "w", encoding="utf-8") as f:
        f.write("[PlankDockItemPreferences]\nLauncher=file://%s\n" % desktop)
    return True


def im_dock(desktop):
    for f in glob.glob(os.path.join(DOCK, "*.dockitem")):
        try:
            if desktop and desktop in open(f, encoding="utf-8").read():
                return True
        except OSError:
            pass
    return False


def aus_dem_dock(desktop):
    for f in glob.glob(os.path.join(DOCK, "*.dockitem")):
        try:
            if desktop and ("file://%s\n" % desktop) in open(f, encoding="utf-8").read():
                os.remove(f)
        except OSError:
            pass


def _eintraege_neu_lesen():
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", "-q", EINTRAEGE], stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- schon auf dem Mac?
def _flatpak_da(kid):
    """Ist die Flatpak-App schon installiert (System oder Konto)? Gibt den Ort ihres Eintrags oder None."""
    if not kid or not shutil.which("flatpak"):
        return None
    try:
        rc = subprocess.run(["flatpak", "info", kid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=20).returncode
    except (OSError, subprocess.TimeoutExpired):
        return None
    if rc != 0:
        return None
    for ordner in (FLATPAK_EINTRAEGE, os.path.join(HOME, ".local/share/flatpak/exports/share/applications")):
        d = os.path.join(ordner, kid + ".desktop")
        if os.path.exists(d):
            return d
    return ""


def _paket_da(paket):
    try:
        out = subprocess.run(["dpkg-query", "-W", "-f=${Status}", paket], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return out.strip().endswith(" installed")


def schon_da(weg):
    """Wenn das Programm dieses Wegs schon im System ist (z. B. von boskoop mitgebracht oder früher aus dem
    App-Store geholt): Register-Eintrag dafür, sonst None."""
    art, kid = weg.get("art"), weg.get("kennung")
    if art == "flathub":
        d = _flatpak_da(kid)
        if d is None:
            return None
        return {"art": "flathub", "kennung": kid, "desktop": d}
    if art == "apt" and kid and _paket_da(kid):
        e = _paket_eintraege(kid)
        return {"art": "apt", "kennung": kid, "desktop": e[0] if e else ""}
    return None


def uebernehmen(weg, p, e):
    """Ein schon vorhandenes Programm in die Liste des Pflückers aufnehmen (ohne etwas zu laden)."""
    e = dict(e)
    e.update({"titel": eintrag_name(e.get("desktop", "")) or weg.get("titel") or p["name"], "quelle": p["url"],
              "installiert": time.strftime("%Y-%m-%d"), "vorher_da": True,
              "dock": im_dock(e.get("desktop", ""))})
    kern.register_setzen(p["voll"], e)
    return e


def dock_setzen(schluessel, an):
    """Dock-Haken eines Register-Eintrags umschalten."""
    e = kern.register().get(schluessel)
    if not e or not e.get("desktop"):
        return False
    if an:
        e["dock"] = ins_dock(e["desktop"])
    else:
        aus_dem_dock(e["desktop"])
        e["dock"] = False
    kern.register_setzen(schluessel, e)
    return e["dock"]


# ---------------------------------------------------------------- die einzelnen Wege
def flathub(weg, melden, abbruch):
    kid = weg["kennung"]
    da = _flatpak_da(kid)
    if da is None:
        melden(_("Wird aus Flathub geladen …"), None)
        rc, letzte = _laufen(["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", kid],
                             melden, abbruch, _prozent, _("Wird aus Flathub geladen …"))
        da = _flatpak_da(kid)
        if rc != 0 and da is None:
            raise kern.Fehler("installieren", "\n".join(letzte[-4:]))
    return {"art": "flathub", "kennung": kid, "desktop": da or ""}


def _paket_eintraege(paket):
    try:
        out = subprocess.run(["dpkg", "-L", paket], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True).stdout
    except OSError:
        return []
    return [z for z in out.split() if re.match(r"^/usr/share/applications/[^/]+\.desktop$", z)]


def apt(weg, melden, abbruch):
    paket = weg["kennung"]
    if _paket_da(paket):
        e = _paket_eintraege(paket)
        return {"art": "apt", "kennung": paket, "desktop": e[0] if e else ""}
    melden(_("Wird installiert …"), None)
    rc, letzte = _laufen(["pkexec", "apt-get", "install", "-y", "-o", "APT::Status-Fd=1", paket],
                         melden, abbruch, _apt_status, _("Wird installiert …"))
    if rc in (126, 127):
        raise kern.Fehler("passwort")
    if rc != 0:
        raise kern.Fehler("installieren", "\n".join(letzte[-4:]))
    e = _paket_eintraege(paket)
    return {"art": "apt", "kennung": paket, "desktop": e[0] if e else ""}


def _holen(weg, melden, abbruch):
    """Datei des Wegs: schon auf der Platte (weg["datei"], z. B. aus Downloads) oder aus dem Netz in den Cache."""
    if weg.get("datei"):
        return weg["datei"]
    os.makedirs(kern.CACHE, exist_ok=True)
    return _laden(weg, melden, abbruch, os.path.join(kern.CACHE, weg["asset"]))


def _weg_damit(weg, datei):
    """Nur selbst geladene Dateien wegwerfen, nie die des Menschen."""
    if weg.get("datei"):
        return
    try:
        os.remove(datei)
    except OSError:
        pass


def _laden(weg, melden, abbruch, ziel):
    mb = (weg.get("groesse") or 0) / 1e6

    def fort(a, geladen, gesamt):
        melden(_("Wird geladen … {a} von {b} MB").format(a=round(geladen / 1e6), b=round(mb)) if mb
               else _("Wird geladen …"), a * 0.7 if a is not None else None)
    return kern.herunterladen(weg["url"], ziel, fort, abbruch)


def deb_pruefen(datei):
    """(paketname, [.desktop im Paket]) einer .deb-Datei."""
    name = subprocess.run(["dpkg-deb", "-f", datei, "Package"], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True).stdout.strip()
    inhalt = subprocess.run(["dpkg-deb", "-c", datei], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True).stdout
    eintraege = re.findall(r"\./(usr/share/applications/[^/\s]+\.desktop)$", inhalt, re.M)
    return name, ["/" + e for e in eintraege]


def deb(weg, melden, abbruch, ohne_fenster_ok=False):
    datei = _holen(weg, melden, abbruch)
    paket, eintraege = deb_pruefen(datei)
    if not paket:
        raise kern.Fehler("kaputt")
    if not eintraege and not ohne_fenster_ok:
        raise kern.Fehler("kein_fenster")
    quellen_vorher = set(os.listdir("/etc/apt/sources.list.d")) if os.path.isdir("/etc/apt/sources.list.d") else set()
    melden(_("Wird installiert …"), 0.7)
    # apt-get statt dpkg: holt fehlende Abhängigkeiten aus den Paketquellen dazu
    rc, letzte = _laufen(["pkexec", "apt-get", "install", "-y", "--allow-downgrades", "-o", "APT::Status-Fd=1",
                          os.path.abspath(datei)], melden, abbruch,
                         lambda z: (lambda a: None if a is None else 0.7 + a * 0.3)(_apt_status(z)),
                         _("Wird installiert …"))
    if rc in (126, 127):
        raise kern.Fehler("passwort")
    if rc != 0:
        raise kern.Fehler("installieren", "\n".join(letzte[-4:]))
    _weg_damit(weg, datei)
    neu = set(os.listdir("/etc/apt/sources.list.d")) - quellen_vorher if quellen_vorher else set()
    return {"art": "deb", "kennung": paket, "desktop": eintraege[0] if eintraege else "",
            "version": weg.get("version", ""), "asset": weg.get("asset", ""),
            # bringt das Paket seine eigene Paketquelle mit (Chrome, VS Code ...), kommen Updates von dort
            "eigene_quelle": bool(neu)}


def _appimage_helfer():
    for p in ("/usr/local/bin/boskoop-appimage",
              os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fremde-programme", "boskoop-appimage")):
        if os.path.exists(p):
            lader = importlib.machinery.SourceFileLoader("boskoop_appimage", p)
            spec = importlib.util.spec_from_loader("boskoop_appimage", lader)
            m = importlib.util.module_from_spec(spec)
            lader.exec_module(m)
            return m
    raise kern.Fehler("installieren", "boskoop-appimage fehlt")


def appimage(weg, melden, abbruch):
    h = _appimage_helfer()
    datei = _holen(weg, melden, abbruch)
    melden(_("Wird in Programme gelegt …"), 0.85)
    ziel, _name = h.eintragen(datei)          # eigene Datei aus Downloads wird verschoben, wie am Mac
    desktop = os.path.join(h.EINTRAEGE, "boskoop-appimage-%s.desktop" % h.kurzname(ziel))
    return {"art": "appimage", "kennung": ziel, "desktop": desktop if os.path.exists(desktop) else "",
            "version": weg.get("version", ""), "asset": weg.get("asset", "")}


def _eintraege_stand():
    stand = {}
    for d in glob.glob(os.path.join(FLATPAK_EINTRAEGE, "*.desktop")):
        try:
            st = os.stat(d)
            stand[d] = (st.st_ino, st.st_mtime_ns)
        except OSError:
            pass
    return stand


def flatpak_datei(weg, melden, abbruch):
    if weg["art"] == "flatpakref":
        befehl = ["flatpak", "install", "--system", "-y", "--noninteractive", "--from", weg["url"]]
        datei = None
    else:
        os.makedirs(kern.CACHE, exist_ok=True)
        datei = _laden(weg, melden, abbruch, os.path.join(kern.CACHE, weg["asset"]))
        befehl = ["flatpak", "install", "--system", "-y", "--noninteractive", "--bundle", datei]
    vorher = _eintraege_stand()
    rc, letzte = _laufen(befehl, melden, abbruch, _prozent, _("Wird installiert …"))
    if datei:
        try:
            os.remove(datei)
        except OSError:
            pass
    if rc != 0:
        raise kern.Fehler("installieren", "\n".join(letzte[-4:]))
    # neu angelegt oder (bei einer Aktualisierung) neu geschrieben: sonst bliebe die Kennung leer, und "Entfernen"
    # meldete spaeter "Entfernt", ohne das Programm zu deinstallieren
    nachher = _eintraege_stand()
    neu = sorted(d for d, t in nachher.items() if vorher.get(d) != t)
    kid = os.path.basename(neu[0])[:-8] if neu else ""
    return {"art": weg["art"], "kennung": kid, "desktop": neu[0] if neu else "",
            "version": weg.get("version", ""), "asset": weg.get("asset", "")}


def _ist_programm(pfad):
    try:
        with open(pfad, "rb") as f:
            return f.read(4) == b"\x7fELF" and os.access(pfad, os.X_OK)
    except OSError:
        return False


def _ist_startbar(pfad):
    """Wie _ist_programm, aber auch ein Startskript (#!) zaehlt: nur fuer Dateien, die der Eintrag selbst nennt."""
    try:
        with open(pfad, "rb") as f:
            return os.path.isfile(pfad) and os.access(pfad, os.X_OK) and f.read(4)[:2] in (b"\x7fE", b"#!")
    except OSError:
        return False


def _programm_aus_eintrag(text, desktop, wurzel):
    """Welche Datei im Archiv startet dieser .desktop-Eintrag? Meist steht sie gleich hinter Exec=. Der Tor Browser
    schreibt stattdessen sh -c '"$(dirname "$*")"/Browser/start-tor-browser ...': dann zaehlt der erste Pfad in der
    Zeile, den es im Archiv wirklich gibt."""
    m = re.search(r"^Exec=(.+)$", text, re.M)
    if not m:
        return None
    ordner = os.path.dirname(desktop)
    erstes = m.group(1).split()[0].strip("\"'") if m.group(1).split() else ""
    if erstes:
        for p in (os.path.join(ordner, erstes), os.path.join(wurzel, erstes),
                  os.path.join(wurzel, "bin", os.path.basename(erstes))):
            if _ist_programm(p):
                return p
    grenze = os.path.realpath(wurzel) + os.sep
    for stueck in re.findall(r"[\w.+/-]+", m.group(1)):
        stueck = stueck.lstrip("/")
        if not stueck:
            continue
        for p in (os.path.join(ordner, stueck), os.path.join(wurzel, stueck)):
            if _ist_startbar(p) and os.path.realpath(p).startswith(grenze):
                return os.path.normpath(p)
    return None


def _pflegt_sich_selbst(ziel):
    """Liegt hier schon ein Tor Browser? Er aktualisiert sich selbst und hat Lesezeichen und Einstellungen in seinem
    eigenen Ordner: die waeren weg, wenn ein zweites Installieren den Ordner ersetzt."""
    return any(_ist_startbar(p) for p in glob.glob(os.path.join(ziel, "*", "Browser", "start-tor-browser")))


def archiv(weg, melden, abbruch, schluessel, titel, ohne_fenster_ok=False):
    """Archiv auspacken nach ~/.local/share/boskoop/pfluecker/apps/<projekt>, Programm darin finden, eintragen."""
    datei = _holen(weg, melden, abbruch)
    melden(_("Wird ausgepackt …"), 0.75 if not weg.get("datei") else None)
    kurz = re.sub(r"[^a-z0-9]+", "-", schluessel.lower()).strip("-")
    ziel = os.path.join(APPS, kurz)
    behalten = _pflegt_sich_selbst(ziel)
    neu = ziel if behalten else ziel + ".neu"
    if behalten:
        _weg_damit(weg, datei)
    else:
        shutil.rmtree(neu, ignore_errors=True)
        os.makedirs(neu)
        try:
            if datei.lower().endswith(".zip"):
                with zipfile.ZipFile(datei) as z:
                    for info in z.infolist():
                        pfad = os.path.realpath(os.path.join(neu, info.filename))
                        if not pfad.startswith(os.path.realpath(neu) + os.sep):
                            raise kern.Fehler("kaputt")
                        z.extract(info, neu)
                        modus = info.external_attr >> 16
                        if modus & 0o111:
                            os.chmod(pfad, os.stat(pfad).st_mode | 0o755)
            else:
                with tarfile.open(datei) as t:
                    t.extractall(neu, filter="data")
        except (tarfile.TarError, zipfile.BadZipFile, lzma.LZMAError, EOFError, OSError) as e:
            shutil.rmtree(neu, ignore_errors=True)
            raise kern.Fehler("kaputt", str(e)) from e
        finally:
            _weg_damit(weg, datei)
    # nur ein Ordner drin? dann der ist die Wurzel
    wurzel = neu
    inhalt = os.listdir(wurzel)
    if len(inhalt) == 1 and os.path.isdir(os.path.join(wurzel, inhalt[0])):
        wurzel = os.path.join(wurzel, inhalt[0])
    # Programm finden: eigene .desktop-Datei im Archiv, sonst eine ausführbare Datei mit passendem Namen
    programm = None
    symbol = None
    fertiger_eintrag = None
    for d in glob.glob(os.path.join(wurzel, "**", "*.desktop"), recursive=True):
        text = open(d, encoding="utf-8", errors="replace").read()
        programm = _programm_aus_eintrag(text, d, wurzel)
        if programm:
            fertiger_eintrag = text
            break
    if not programm:
        name = schluessel.split("/")[-1].lower()
        kandidaten = [p for p in glob.glob(os.path.join(wurzel, "*")) + glob.glob(os.path.join(wurzel, "bin", "*"))
                      if _ist_programm(p)]
        kandidaten.sort(key=lambda p: (os.path.basename(p).lower() != name,
                                       name not in os.path.basename(p).lower(), len(p)))
        programm = kandidaten[0] if kandidaten else None
    if not programm:
        shutil.rmtree(neu, ignore_errors=True)
        raise kern.Fehler("kein_programm")
    if not fertiger_eintrag and not ohne_fenster_ok:
        # ohne .desktop: Werkzeug fürs Terminal? Ein Fensterprogramm hängt fast immer an GTK/Qt/Electron
        try:
            libs = subprocess.run(["ldd", programm], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            libs = ""
        if not re.search(r"(libgtk|libQt|libX11|libwayland-client|libSDL|libGL|libvulkan|libnss3|libglfw)", libs) \
                and not glob.glob(os.path.join(os.path.dirname(programm), "*.pak")):
            shutil.rmtree(neu, ignore_errors=True)
            raise kern.Fehler("kein_fenster")
    for muster in ("**/%s*.png" % os.path.basename(programm), "**/icons/**/*.png", "**/*.svg", "**/*.png"):
        treffer = sorted(glob.glob(os.path.join(wurzel, muster), recursive=True),
                         key=lambda p: -os.path.getsize(p))
        if treffer:
            symbol = treffer[0]
            break
    if fertiger_eintrag:
        m = re.search(r"^Name=(.+)$", fertiger_eintrag, re.M)
        if m:
            # der Tor Browser heisst bis zum ersten Start "Tor Browser Setup"
            titel = re.sub(r"\s+Setup$", "", m.group(1).strip())
    # fertig: alte Fassung ersetzen
    if not behalten:
        shutil.rmtree(ziel, ignore_errors=True)
        os.replace(neu, ziel)
    programm = programm.replace(neu, ziel, 1)
    symbol = symbol.replace(neu, ziel, 1) if symbol else "application-x-executable"
    os.makedirs(EINTRAEGE, exist_ok=True)
    desktop = os.path.join(EINTRAEGE, "boskoop-pfluecker-%s.desktop" % kurz)
    def feld(name, sonst=""):
        m = re.search(r"^%s=(.+)$" % name, fertiger_eintrag or "", re.M)
        return m.group(1).strip() if m else sonst
    klasse = feld("StartupWMClass")          # daran erkennt das Dock, zu welchem Symbol ein Fenster gehoert
    zeilen = ["[Desktop Entry]", "Type=Application", "Name=%s" % titel,
              "Exec=\"%s\" %%U" % programm, "Path=%s" % os.path.dirname(programm), "Icon=%s" % symbol,
              "Terminal=false", "Categories=%s" % feld("Categories", "Utility;"),
              *(["StartupWMClass=%s" % klasse] if klasse else []), "X-Boskoop-Pfluecker=%s" % schluessel,
              "Actions=Entfernen;", "", "[Desktop Action Entfernen]", "Name=%s" % _("Entfernen …"),
              "Exec=boskoop-pfluecker --entfernen %s" % schluessel]
    with open(desktop, "w", encoding="utf-8") as f:
        f.write("\n".join(zeilen) + "\n")
    _eintraege_neu_lesen()
    return {"art": "archiv", "kennung": ziel, "desktop": desktop, "version": weg.get("version", ""),
            "asset": weg.get("asset", "")}


def installieren(weg, p, melden, abbruch, dock=True, ohne_fenster_ok=False):
    """Einen Weg aus kern.plan() gehen. Ergebnis landet im Register; gibt den Register-Eintrag zurück."""
    schluessel = p["voll"]
    titel = weg.get("titel") or p["name"]
    art = weg["art"]
    if art == "flathub":
        e = flathub(weg, melden, abbruch)
    elif art == "apt":
        e = apt(weg, melden, abbruch)
    elif art == "deb":
        e = deb(weg, melden, abbruch, ohne_fenster_ok)
    elif art == "appimage":
        e = appimage(weg, melden, abbruch)
    elif art in ("flatpakref", "flatpak-datei"):
        e = flatpak_datei(weg, melden, abbruch)
    elif art == "archiv":
        e = archiv(weg, melden, abbruch, schluessel, titel, ohne_fenster_ok)
    else:
        raise kern.Fehler("installieren", art)
    alt = kern.register().get(schluessel) or {}
    if art in ("flatpakref", "flatpak-datei") and not e.get("kennung") and alt.get("kennung"):
        e["kennung"], e["desktop"] = alt["kennung"], e.get("desktop") or alt.get("desktop", "")   # Aktualisierung
    e.update({"titel": eintrag_name(e.get("desktop", "")) or titel, "quelle": p["url"],
              "installiert": time.strftime("%Y-%m-%d"), "dock": False})
    if dock and e.get("desktop"):
        e["dock"] = ins_dock(e["desktop"])
    kern.register_setzen(schluessel, e)
    melden(_("Fertig"), 1.0)
    return e


def entfernen(schluessel, melden=lambda t, a: None, abbruch=lambda: False):
    e = kern.register().get(schluessel)
    if not e:
        return
    art = e.get("art")
    if art in ("flathub", "flatpakref", "flatpak-datei") and e.get("kennung"):
        rc, letzte = _laufen(["flatpak", "uninstall", "--system", "-y", "--noninteractive", e["kennung"]],
                             melden, abbruch, _prozent, _("Wird entfernt …"))
        if rc != 0 and "not installed" not in " ".join(letzte):
            raise kern.Fehler("entfernen", "\n".join(letzte[-3:]))
    elif art in ("apt", "deb"):
        # Ueber denselben Helfer wie Obstkorb und Papierkorb: er prueft per Probelauf, dass nichts mit wegfaellt,
        # was das System braucht (Grundpakete, mint-meta, boskoop ...), statt ohne Pruefung als root zu loeschen.
        if not os.access(ENTFERNEN_HELFER, os.X_OK):
            raise kern.Fehler("entfernen", ENTFERNEN_HELFER)
        rc, letzte = _laufen(["pkexec", ENTFERNEN_HELFER, e["kennung"]],
                             melden, abbruch, _apt_status, _("Wird entfernt …"))
        if rc in (126, 127):
            raise kern.Fehler("passwort")
        if rc != 0:
            raise kern.Fehler("entfernen", "\n".join(letzte[-3:]))
    elif art == "appimage":
        if os.path.exists(e["kennung"]):
            subprocess.run(["gio", "trash", e["kennung"]], stderr=subprocess.DEVNULL)
        try:
            _appimage_helfer().aufraeumen(e["kennung"])
        except kern.Fehler:
            pass
    elif art == "archiv":
        if e["kennung"].startswith(APPS + os.sep):
            shutil.rmtree(e["kennung"], ignore_errors=True)
        try:
            os.remove(e.get("desktop", ""))
        except OSError:
            pass
        _eintraege_neu_lesen()
    aus_dem_dock(e.get("desktop", ""))   # erst wenn wirklich entfernt: bei Abbruch oder Fehler bleibt das Symbol
    kern.register_setzen(schluessel, None)
    melden(_("Entfernt"), 1.0)


def oeffnen(e):
    d = e.get("desktop", "")
    if d and os.path.exists(d):
        subprocess.Popen(["gtk-launch", os.path.basename(d)[:-8]], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    if e.get("art") in ("flathub", "flatpakref", "flatpak-datei") and e.get("kennung"):
        subprocess.Popen(["flatpak", "run", e["kennung"]], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    return False
