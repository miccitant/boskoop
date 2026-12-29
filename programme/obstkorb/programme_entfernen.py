"""programme_entfernen: Programme löschen wie am Mac (Obstkorb, Papierkorb im Dock, Rechtsklick).

Am Mac zieht man ein Programm in den Papierkorb oder tippt im Launchpad auf das ×. Unter Linux kommen
Programme auf vier Wegen auf den Rechner; dieses Modul findet zu einem Programm-Eintrag (.desktop) heraus,
woher es kommt, ob man es löschen darf, und löscht es dann richtig:

  art "flatpak"    Flatpak (systemweit oder nur fürs eigene Konto): flatpak uninstall
  art "appimage"   AppImage in ~/Programme (boskoop-appimage, Installierfenster): Datei in den Papierkorb
  art "pfluecker"  vom Pflücker oder dem Installierfenster installiert (Archiv, AppImage, Flatpak): dessen Entfernen
  art "deb"        Debian-Paket: über boskoop-programm-entfernen-helfer (Polkit, Passwort wie am Mac)
  art "eintrag"    nur ein eigener Eintrag (z. B. Web-App): Eintrag in den Papierkorb

Geschützt ist, was Linux Mint oder boskoop zum Arbeiten braucht (wie Safari, Mail oder das Terminal am
Mac): Pakete, ohne die ein Mint-/boskoop-Grundpaket wegfiele, wichtige Pakete (Essential, Priorität
required/important), Systemwerkzeuge aus der Erstinstallation (Ordner "Andere") und der Standard-Browser.
Eigene Daten (Einstellungen, Dokumente) bleiben immer erhalten.
"""
import fcntl
import glob
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HOME = os.path.expanduser("~")
DATEN_HOME = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local/share")
EINTRAEGE = os.path.join(DATEN_HOME, "applications")
FLATPAK_SYSTEM = "/var/lib/flatpak/exports/share/applications"
FLATPAK_KONTO = os.path.join(DATEN_HOME, "flatpak/exports/share/applications")
DOCK = os.path.join(HOME, ".config/plank/dock1/launchers")
LAGER = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(HOME, ".cache"), "boskoop",
                     "programme-entfernen.json")
REGELN = "2"       # erhöhen, wenn sich die Schutzregeln ändern: alte Antworten im Lager gelten dann nicht mehr
HELFER = "/usr/local/sbin/boskoop-programm-entfernen-helfer"
ERSTINSTALLATION = "/var/log/installer/initial-status.gz"
PFLUECKER_REGISTER = os.path.join(DATEN_HOME, "boskoop/pfluecker/programme.json")

# ohne diese Pakete fehlt dem Mac etwas Grundlegendes (zusätzlich zu Essential/required/important)
GRUNDPAKETE = re.compile(r"^(boskoop.*|mint-meta-.*|mint-common|mintsystem|ubuntu-minimal|ubuntu-standard|"
                         r"xfce4|xfce4-session|xfwm4|xfdesktop4|xfce4-panel|xfce4-settings|thunar|plank|"
                         r"lightdm|network-manager|pulseaudio|pipewire|policykit-1|polkitd|apt|dpkg|"
                         r"mintupdate|mintinstall|mintsources|mintreport|timeshift|xfce4-terminal|"
                         r"linux-image-.*|linux-generic.*|grub.*|systemd|sudo|flatpak|"
                         r"ufw|apparmor|tuxsitter)$")       # Firewall, Programm-Abschottung, Bildschirmzeit


def _(text):
    return _T(text)


_T = str


def uebersetzen(funktion):
    global _T
    _T = funktion


# ------------------------------------------------------------------------------------------- Einträge lesen
def _eintrag(pfad):
    """Schlüssel=Wert aus [Desktop Entry]"""
    werte = {}
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            drin = False
            for z in f:
                z = z.strip()
                if z.startswith("["):
                    drin = z == "[Desktop Entry]"
                elif drin and "=" in z:
                    k, v = z.split("=", 1)
                    werte.setdefault(k.strip(), v.strip())
    except OSError:
        pass
    return werte


def _datenordner():
    dirs = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    for p in ("/var/lib/flatpak/exports/share", os.path.join(DATEN_HOME, "flatpak/exports/share")):
        if p not in dirs:
            dirs.insert(0, p)
    return [os.path.join(d, "applications") for d in dirs if d]


def _zwillinge(pfad, ohne_eigene=True):
    """gleichnamige Einträge in den folgenden Datenordnern (eigene Kopie in ~/.local, boskoops Mac-Namen in
    /usr/local/share/applications überdecken den Eintrag aus dem Paket)"""
    name = os.path.basename(pfad)
    erg = []
    weiter = False
    for d in _datenordner():
        if ohne_eigene and os.path.normpath(d) == os.path.normpath(EINTRAEGE):
            continue
        if _im(d, pfad):
            weiter = True
            continue
        z = os.path.join(d, name)
        if (weiter or ohne_eigene) and os.path.exists(z) and z not in erg:
            erg.append(z)
    return erg


def _zwilling(pfad):
    z = _zwillinge(pfad)
    return z[0] if z else None


def _pfluecker():
    try:
        with open(PFLUECKER_REGISTER, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _im(ordner, pfad):
    return os.path.normpath(os.path.dirname(pfad)) == os.path.normpath(ordner)


def herkunft(pfad):
    """Woher kommt das Programm hinter diesem Eintrag? dict(art, kennung, ...), ohne Schutzprüfung"""
    werte = _eintrag(pfad)
    extra = []       # eigene Einträge, die mit weg sollen (Überdeckungen)
    if _im(EINTRAEGE, pfad):
        reg = _pfluecker()
        for s, e in reg.items():
            if e.get("desktop") == pfad:
                if e.get("art") in ("apt", "deb"):
                    return dict(art="deb", kennung="", pfad=pfad, register=s, extra=[])
                return dict(art="pfluecker", kennung=s, pfad=pfad, extra=[])
        if werte.get("X-Boskoop-AppImage"):
            return dict(art="appimage", kennung=werte["X-Boskoop-AppImage"], pfad=pfad, extra=[])
        z = _zwilling(pfad)
        if z is None:
            return dict(art="eintrag", kennung=pfad, pfad=pfad, extra=[])
        extra.append(pfad)
        pfad, werte = z, _eintrag(z)
    for s, e in _pfluecker().items():
        if e.get("desktop") == pfad and e.get("art") not in ("apt", "deb"):
            return dict(art="pfluecker", kennung=s, pfad=pfad, extra=extra)
    for ordner, wo in ((FLATPAK_SYSTEM, "system"), (FLATPAK_KONTO, "user")):
        if _im(ordner, pfad):
            kid = werte.get("X-Flatpak") or os.path.basename(pfad)[:-8]
            return dict(art="flatpak", kennung=kid, wo=wo, pfad=pfad, extra=extra)
    return dict(art="deb", kennung="", pfad=pfad, extra=extra)


# ------------------------------------------------------------------------------------------- Pakete
def _besitzer(pfade):
    """{pfad: paket} mit einem einzigen dpkg-query"""
    if not pfade:
        return {}
    erg = {}
    try:
        aus = subprocess.run(["dpkg-query", "-S"] + list(pfade), capture_output=True, text=True,
                             env=dict(os.environ, LC_ALL="C")).stdout
    except OSError:
        return {}
    for z in aus.splitlines():
        if ": " not in z or z.startswith("diversion"):
            continue
        pk, p = z.split(": ", 1)
        erg[p.strip()] = pk.split(",")[0].split(":")[0].strip()
    return erg


def _erstinstallation():
    try:
        with gzip.open(ERSTINSTALLATION, "rt", encoding="utf-8", errors="replace") as f:
            return {z[9:].strip() for z in f if z.startswith("Package: ")}
    except OSError:
        return set()


def geschuetzt(p):
    """Paket (apt_pkg), das nie weg darf? Auch der Helfer (root) prüft damit."""
    v = p.current_ver
    # 1 = required, 2 = important; 0 = gar keine Angabe, das ist bei fremden .deb-Dateien normal und kein Schutz
    return bool(GRUNDPAKETE.match(p.name) or p.essential or (v is not None and v.priority in (1, 2)))


class Pakete:
    """Was fiele beim Löschen eines Pakets mit weg? (wie apt, nur ohne Rechte und viel schneller als
    apt.Cache.mark_delete, das auf alten Macs 2 s je Paket braucht)"""

    def __init__(self):
        import apt_pkg
        apt_pkg.init()
        self.apt = apt_pkg
        self.c = apt_pkg.Cache(None)
        self.dep = apt_pkg.DepCache(self.c)

    def da(self, name):
        try:
            p = self.c[name]
        except KeyError:
            return None
        return p if p.current_ver else None

    def mit_weg(self, name):
        """Pakete, die beim Löschen von name ohne harte Abhängigkeit dastünden (name selbst eingeschlossen)"""
        start = self.da(name)
        if start is None:
            return []
        weg = {start.id: start}
        neu = [start]
        while neu:
            x = neu.pop()
            # wer hängt (direkt oder über "Provides") an x?
            nutzer = list(x.rev_depends_list)
            for prov in x.current_ver.provides_list:
                try:
                    nutzer += list(self.c[prov[0]].rev_depends_list)
                except KeyError:
                    pass
            for d in nutzer:
                if d.dep_type_untranslated not in ("Depends", "PreDepends"):
                    continue
                v = d.parent_ver
                q = d.parent_pkg
                if q.id in weg or q.current_ver is None or v.id != q.current_ver.id:
                    continue
                if self._kaputt_ohne(v, weg):
                    weg[q.id] = q
                    neu.append(q)
        return list(weg.values())

    def _kaputt_ohne(self, v, weg):
        """hat Version v eine harte Abhängigkeit, die nur noch Pakete aus weg erfüllen würden?"""
        for art in ("PreDepends", "Depends"):
            for gruppe in v.depends_list.get(art, []):
                erfuellt = False
                for d in gruppe:
                    for ziel in d.all_targets():
                        q = ziel.parent_pkg
                        if q.current_ver is not None and ziel.id == q.current_ver.id and q.id not in weg:
                            erfuellt = True
                            break
                    if erfuellt:
                        break
                if not erfuellt:
                    return True
        return False

    def pruefen(self, name):
        """(darf, grund, alle_namen)"""
        p = self.da(name)
        if p is None:
            return False, "unbekannt", []
        weg = self.mit_weg(name)
        for q in weg:
            if geschuetzt(q):
                return False, "system", [x.name for x in weg]
        if len(weg) > 12:
            return False, "system", [x.name for x in weg]
        return True, "", [x.name for x in weg]


# ------------------------------------------------------------------------------------------- Prüfen
def _standard_browser():
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio
        a = Gio.AppInfo.get_default_for_uri_scheme("https")
        ident = (a.get_id() or "") if a else ""
    except Exception:
        return ""
    if ident != "xfce4-web-browser.desktop":
        return ident
    # Xfces "Webbrowser" startet den aus helpers.rc (programme/standardbrowser)
    for ort in [os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")] + \
            (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":"):
        try:
            with open(os.path.join(ort, "xfce4", "helpers.rc"), encoding="utf-8") as f:
                m = re.search(r"^WebBrowser=(.+)$", f.read(), re.M)
            if m:
                return m.group(1).strip() + ".desktop"
        except (OSError, ValueError):
            pass
    return ""


def _lager_lesen(schluessel):
    """(pakete, besitzer) vom letzten Mal, solange sich an den Paketen nichts geändert hat"""
    try:
        with open(LAGER, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("schluessel") == schluessel:
            return d.get("pakete", {}), d.get("besitzer", {})
    except (OSError, ValueError, AttributeError):
        pass
    return {}, {}


def _lager_schreiben(schluessel, pakete, besitzer):
    try:
        os.makedirs(os.path.dirname(LAGER), exist_ok=True)
        neu = LAGER + ".neu"
        with open(neu, "w", encoding="utf-8") as f:
            json.dump({"schluessel": schluessel, "pakete": pakete, "besitzer": besitzer}, f)
        os.replace(neu, LAGER)
    except OSError:
        pass


def _dpkg_stand():
    try:
        return "%d %s" % (os.stat("/var/lib/dpkg/status").st_mtime_ns, REGELN)
    except OSError:
        return ""


def pruefen(pfade, nur_schnell=False):
    """{pfad: {"ok": bool, "art":, "grund":, ...}} für viele Einträge auf einmal (die Paketprüfung wird
    zwischengespeichert, bis sich an den installierten Paketen etwas ändert). nur_schnell: nur was ohne
    Paketprüfung geht (Flatpak, AppImage, eigene Einträge), die Pakete kommen dann im zweiten Durchgang."""
    erg = {}
    herk = {p: herkunft(p) for p in pfade}
    if nur_schnell:
        herk = {p: h for p, h in herk.items() if h["art"] != "deb"}
    browser = _standard_browser()
    stand = _dpkg_stand()
    lager, besitzer = _lager_lesen(stand)
    for h in herk.values():
        if h["art"] == "deb":
            h["kette"] = [h["pfad"]] + _zwillinge(h["pfad"], ohne_eigene=False)
    fehlt = [k for h in herk.values() for k in h.get("kette", []) if k not in besitzer]
    if fehlt:
        neu = _besitzer(fehlt)
        for k in fehlt:
            besitzer[k] = neu.get(k, "")
        geaendert = True
    else:
        geaendert = False
    pakete = None
    erst = None
    for p, h in herk.items():
        e = dict(h)
        e["ok"], e["grund"] = True, ""
        sys_pfad = h["pfad"]
        if browser and os.path.basename(sys_pfad) == browser:
            e["ok"], e["grund"] = False, "browser"
        elif h["art"] == "deb":
            # Paket des Eintrags; fehlt es (boskoops Mac-Namen-Kopie), das des überdeckten Eintrags
            pk = next((besitzer[k] for k in h["kette"] if besitzer.get(k)), "")
            if not pk:
                e["ok"], e["grund"] = False, "unbekannt"
            else:
                e["kennung"] = pk
                if pk not in lager:
                    if pakete is None:
                        try:
                            pakete = Pakete()
                        except Exception as fehler:   # ohne python-apt lieber nichts löschen
                            print("programme_entfernen:", fehler, file=sys.stderr)
                            pakete = False
                    if pakete:
                        darf, grund, alle = pakete.pruefen(pk)
                        lager[pk] = [darf, grund, alle]
                        geaendert = True
                darf, grund, alle = lager.get(pk, [False, "unbekannt", []])
                e["ok"], e["grund"], e["pakete"] = darf, grund, alle
                if darf:
                    # Systemwerkzeuge aus der Erstinstallation (am Mac: Festplattendienstprogramm, Terminal …)
                    kat = _eintrag(sys_pfad).get("Categories", "").split(";")
                    if "System" in kat or "Settings" in kat:
                        if erst is None:
                            erst = _erstinstallation()
                        if pk in erst:
                            e["ok"], e["grund"] = False, "system"
        erg[p] = e
    if geaendert:
        _lager_schreiben(stand, lager, besitzer)
    return erg


# ------------------------------------------------------------------------------------------- Löschen
def _laufen(befehl, melden, auswerten=None, text=""):
    p = subprocess.Popen(befehl, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         env=dict(os.environ, LC_ALL="C.UTF-8", DEBIAN_FRONTEND="noninteractive"))
    letzte = []
    for z in p.stdout:
        z = z.strip()
        if not z:
            continue
        letzte = (letzte + [z])[-12:]
        melden(text, auswerten(z) if auswerten else None)
    return p.wait(), letzte


def _prozent(zeile):
    m = re.findall(r"(\d{1,3})\s?%", zeile)
    return min(100, int(m[-1])) / 100 if m else None


def _apt_status(zeile):
    m = re.match(r"^(dl|pm)status:[^:]*:([\d.]+):", zeile)
    return float(m.group(2)) / 100 if m else None


def _papierkorb(pfad):
    if pfad and os.path.lexists(pfad):
        subprocess.run(["gio", "trash", pfad], stderr=subprocess.DEVNULL)


def aus_dem_dock(pfade):
    namen = {os.path.basename(p) for p in pfade if p}
    for f in glob.glob(os.path.join(DOCK, "*.dockitem")):
        try:
            m = re.search(r"^Launcher=file://(.+)$", open(f, encoding="utf-8").read(), re.M)
        except OSError:
            continue
        if m and (m.group(1) in pfade or (m.group(1).endswith(".desktop") and
                                          os.path.basename(m.group(1)) in namen and not os.path.exists(m.group(1)))):
            try:
                os.remove(f)
            except OSError:
                pass


def _eintraege_neu_lesen():
    if shutil.which("update-desktop-database") and os.path.isdir(EINTRAEGE):
        subprocess.run(["update-desktop-database", "-q", EINTRAEGE], stderr=subprocess.DEVNULL)


def _register_weg(kennung, schluessel=None):
    """Pflücker-Register aufräumen, wenn dasselbe Programm anders gelöscht wurde"""
    if not os.path.exists(PFLUECKER_REGISTER):
        return
    # dieselbe Sperre wie pfluecker_kern.register_setzen: nie gleichzeitig mit dem Pflücker schreiben
    neu = None
    try:
        with open(PFLUECKER_REGISTER + ".sperre", "a") as sperre:
            fcntl.flock(sperre, fcntl.LOCK_EX)
            reg = _pfluecker()
            weg = [s for s, e in reg.items() if e.get("kennung") == kennung or s == schluessel]
            if not weg:
                return
            for s in weg:
                reg.pop(s, None)
            fd, neu = tempfile.mkstemp(dir=os.path.dirname(PFLUECKER_REGISTER), prefix=".programme-", suffix=".neu")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(reg, f, indent=1, ensure_ascii=False)
            os.replace(neu, PFLUECKER_REGISTER)
            neu = None
    except OSError:
        pass
    finally:
        if neu:
            try:
                os.unlink(neu)
            except OSError:
                pass


class Fehler(Exception):
    def __init__(self, art, text=""):
        Exception.__init__(self, text or art)
        self.art, self.text = art, text


def entfernen(pfad, melden=lambda text, anteil: None):
    """Programm hinter dem Eintrag pfad löschen. Wirft Fehler("geschuetzt"|"passwort"|"fehler", text)."""
    e = pruefen([pfad])[pfad]
    if not e["ok"]:
        raise Fehler("geschuetzt", e["grund"])
    art = e["art"]
    melden(_("Wird gelöscht …"), None)
    if art == "flatpak":
        wo = "--user" if e.get("wo") == "user" else "--system"
        rc, letzte = _laufen(["flatpak", "uninstall", wo, "-y", "--noninteractive", e["kennung"]],
                             melden, _prozent, _("Wird gelöscht …"))
        if rc != 0 and "not installed" not in " ".join(letzte):
            if any("not allowed" in z.lower() or "authoriz" in z.lower() for z in letzte):
                raise Fehler("passwort")
            raise Fehler("fehler", "\n".join(letzte[-3:]))
        # nicht mehr gebrauchte Laufzeiten gleich mit (gibt oft Hunderte MB frei); schlägt still fehl
        _laufen(["flatpak", "uninstall", wo, "--unused", "-y", "--noninteractive"], lambda *_a: None)
        _register_weg(e["kennung"])
    elif art == "appimage":
        datei = e["kennung"]
        _papierkorb(datei)        # wie am Mac: liegt danach im Papierkorb und lässt sich zurücklegen
        try:
            os.remove(pfad)
        except OSError:
            pass
        _register_weg(datei)
    elif art == "pfluecker":
        sys.path[:0] = ["/usr/share/boskoop/lib"]
        import pfluecker_laden
        pfluecker_laden.uebersetzen(_)
        try:
            pfluecker_laden.entfernen(e["kennung"], melden)
        except Exception as f:
            if getattr(f, "art", "") == "passwort":
                raise Fehler("passwort")
            raise Fehler("fehler", str(getattr(f, "text", "") or f))
    elif art == "deb":
        if not os.access(HELFER, os.X_OK):
            raise Fehler("fehler", _("Zum Löschen dieses Programms fehlt noch ein Teil von boskoop. Er kommt mit dem nächsten Update."))
        befehl = ["pkexec", HELFER] + e.get("pakete", [e["kennung"]])
        rc, letzte = _laufen(befehl, melden, _apt_status, _("Wird gelöscht …"))
        if rc in (126, 127):
            raise Fehler("passwort")
        if rc == 3:
            raise Fehler("geschuetzt", "system")
        if rc != 0:
            raise Fehler("fehler", "\n".join(z for z in letzte if not z.startswith(("pmstatus", "dlstatus")))[-400:])
        _register_weg(e["kennung"], e.get("register"))
    elif art == "eintrag":
        _papierkorb(pfad)
    for x in e.get("extra", []):
        _papierkorb(x)
    aus_dem_dock([pfad, e["pfad"]] + e.get("extra", []))
    _eintraege_neu_lesen()
    melden(_("Gelöscht"), 1.0)
    return e


def grund_text(grund, name):
    if grund == "browser":
        return _("„%s“ ist dein Standard-Browser. Wähle in den Systemeinstellungen erst einen anderen.") % name
    if grund == "unbekannt":
        return _("Woher „%s“ kommt, ist nicht klar. Damit nichts kaputtgeht, bleibt es da.") % name
    return _("„%s“ gehört zu deinem System und wird gebraucht.") % name
