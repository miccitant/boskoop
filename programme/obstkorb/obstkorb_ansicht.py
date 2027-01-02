"""Ansichten des Obstkorbs: was wohin gehoert, ohne Fenster (pruefen: pruefen-ansicht.py).

  eigen       selbst geordnet, wie bisher (Ordner "Andere" auf Wunsch aufgeloest)
  kategorien  eine Karte je Kategorie
  name        alphabetisch, mit Buchstabenleiste
  datum       nach dem Tag, an dem das Programm dazukam
  benutzt     zuletzt oder am haeufigsten geoeffnet

Die Wahl steht in ~/.config/boskoop/obstkorb-ansicht.json, die Zeiten in ~/.local/share/boskoop/obstkorb-zeiten.json.
Beides bleibt auf diesem Mac.
"""
import glob
import gzip
import json
import os
import subprocess
import time
import unicodedata

ARTEN = ("eigen", "kategorien", "name", "datum", "benutzt")
GROESSEN = ("klein", "mittel", "gross")
# je Ansicht eine Feinheit mit zwei Moeglichkeiten (die erste gilt von Haus aus)
FEIN = {"eigen": ("ordner", "einzeln"), "kategorien": ("benutzt", "name"), "name": ("auf", "ab"),
        "datum": ("neu", "alt"), "benutzt": ("zuletzt", "haeufig")}

KATEGORIEN = ("internet", "kommunikation", "buero", "kreativ", "medien", "spiele", "lernen", "entwicklung",
              "werkzeuge", "system", "sonstiges")
# Unterkategorien, die mehr sagen als die Hauptkategorie, in dieser Reihenfolge
GENAUER = (("internet", {"WebBrowser"}),
           ("kommunikation", {"InstantMessaging", "Chat", "IRCClient", "Email", "Telephony", "VideoConference",
                              "ContactManagement"}),
           ("spiele", {"Game"}),
           ("system", {"System", "Settings", "PackageManager"}),
           ("werkzeuge", {"Accessibility"}),
           ("kreativ", {"Photography"}),
           ("lernen", {"Dictionary"}),
           ("internet", {"FileTransfer", "P2P", "RemoteAccess"}))
HAUPT = {"Network": "internet", "Office": "buero", "Graphics": "kreativ", "AudioVideo": "medien", "Audio": "medien",
         "Video": "medien", "Education": "lernen", "Science": "lernen", "Development": "entwicklung",
         "Utility": "werkzeuge"}

TAG = 86400


def schreiben(datei, daten):
    try:
        os.makedirs(os.path.dirname(datei), exist_ok=True)
        tmp = "%s.%d.neu" % (datei, os.getpid())
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=0)
        os.replace(tmp, datei)
    except OSError:
        pass


def lesen(datei):
    try:
        with open(datei, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


class Wahl:
    """Was in diesem Konto eingestellt ist. Unbekanntes in der Datei zaehlt als nicht gesetzt."""

    def __init__(self, datei):
        self.datei = datei
        d = lesen(datei)
        self.art = d.get("art") if d.get("art") in ARTEN else "eigen"
        self.groesse = d.get("groesse") if d.get("groesse") in GROESSEN else "mittel"
        fein = d.get("fein") if isinstance(d.get("fein"), dict) else {}
        self._fein = {a: fein.get(a) if fein.get(a) in FEIN[a] else FEIN[a][0] for a in ARTEN}

    @property
    def fein(self):
        return self._fein[self.art]

    def setzen(self, art=None, groesse=None, fein=None):
        self.art = art or self.art
        self.groesse = groesse or self.groesse
        if fein:
            self._fein[self.art] = fein
        schreiben(self.datei, {"art": self.art, "groesse": self.groesse, "fein": self._fein})


def kategorie(kategorien):
    """Kategorie zu den Categories eines .desktop-Eintrags (Liste in der Reihenfolge der Datei)"""
    menge = set(kategorien)
    for ziel, merkmale in GENAUER:
        if menge & merkmale:
            return ziel
    for k in kategorien:
        if k in HAUPT:
            return HAUPT[k]
    return "sonstiges"


def buchstabe(name):
    """Anfangsbuchstabe fuer die Leiste: Ä zaehlt zu A, Ziffern und Zeichen zu #"""
    for z in unicodedata.normalize("NFD", name.strip()):
        if z.isalpha():
            return z.upper()[0]
        if not unicodedata.combining(z):
            break
    return "#"


def zeitraum(zeit, jetzt=None):
    """heute, gestern, woche, monat oder frueher, nach Kalendertagen (nicht nach Stunden)"""
    jetzt = time.time() if jetzt is None else jetzt
    z, j = time.localtime(zeit), time.localtime(jetzt)
    mittag = time.mktime((j.tm_year, j.tm_mon, j.tm_mday, 12, 0, 0, 0, 0, -1))
    dann = time.mktime((z.tm_year, z.tm_mon, z.tm_mday, 12, 0, 0, 0, 0, -1))
    tage = round((mittag - dann) / TAG)      # Mittag gegen Mittag: die Zeitumstellung verschiebt nichts
    return "heute" if tage <= 0 else "gestern" if tage == 1 else "woche" if tage < 7 else \
        "monat" if tage < 30 else "frueher"


def gruppieren(liste, schluessel):
    """[(schluessel, [programme])], in der Reihenfolge, in der die Schluessel vorkommen"""
    raus = []
    for p in liste:
        s = schluessel(p)
        if not raus or raus[-1][0] != s:
            raus.append((s, []))
        raus[-1][1].append(p)
    return raus


def nach_datum(liste, zeiten, alt_zuerst=False, jetzt=None):
    """Programme nach dem Tag, an dem sie dazukamen. liste ist nach Namen sortiert und bleibt es je Tag."""
    def tag(p):
        z = zeiten.dazu(p.id)
        return time.strftime("%Y%m%d", time.localtime(z)) if z else ""
    return gruppieren(sorted(liste, key=tag, reverse=not alt_zuerst),
                      lambda p: zeitraum(zeiten.dazu(p.id), jetzt) if zeiten.dazu(p.id) else "anfang")


def nach_nutzung(liste, zeiten, haeufig=False, jetzt=None):
    nie = [p for p in liste if not zeiten.anzahl(p.id)]
    war = [p for p in liste if zeiten.anzahl(p.id)]
    if haeufig:
        war.sort(key=lambda p: (-zeiten.anzahl(p.id), -zeiten.zuletzt(p.id)))
        gruppen = [("haeufig", war)] if war else []
    else:
        war.sort(key=lambda p: -zeiten.zuletzt(p.id))
        gruppen = gruppieren(war, lambda p: zeitraum(zeiten.zuletzt(p.id), jetzt))
    return gruppen + ([("nie", nie)] if nie else [])


class Zeiten:
    """Wann ein Programm dazukam und wann es zuletzt geoeffnet wurde."""

    def __init__(self, datei):
        self.datei = datei
        d = lesen(datei)
        self._dazu = {k: v for k, v in (d.get("dazu") or {}).items() if isinstance(v, (int, float))}
        self._benutzt = {k: v for k, v in (d.get("benutzt") or {}).items()
                         if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)}
        self.erfasst = bool(d.get("erfasst"))     # die Installationstage wurden einmal nachgeschlagen
        self._eben = {}

    def dazu(self, pid):
        """Zeit, oder 0: war schon da, als das System eingerichtet wurde"""
        return self._dazu.get(pid, 0)

    def zuletzt(self, pid):
        return self._benutzt.get(pid, (0, 0))[0]

    def anzahl(self, pid):
        return int(self._benutzt.get(pid, (0, 0))[1])

    def sichern(self):
        schreiben(self.datei, {"erfasst": self.erfasst, "dazu": self._dazu, "benutzt": self._benutzt})

    def geoeffnet(self, pid, jetzt=None):
        """Ein Start. Kommt derselbe innerhalb von zwei Sekunden noch einmal an (eigener Start und die Meldung
        davon), zaehlt er einmal."""
        jetzt = time.time() if jetzt is None else jetzt
        if abs(jetzt - self._eben.get(pid, 0)) < 2:
            return False
        self._eben[pid] = jetzt
        self._benutzt[pid] = [int(jetzt), self.anzahl(pid) + 1]
        self.sichern()
        return True

    def vergessen(self, pid):
        """geloescht: kommt es wieder, ist es neu"""
        weg = [self._dazu.pop(pid, None), self._benutzt.pop(pid, None)]
        if weg != [None, None]:
            self.sichern()

    def neue(self, paare):
        """paare: [(id, datei)]. Noch unbekannte Programme bekommen die Zeit, zu der ihre Datei angelegt wurde.
        Bekannte behalten ihre: eine Aktualisierung macht ein Programm nicht neu."""
        fehlen = [(i, d) for i, d in paare if i not in self._dazu]
        if not fehlen or not self.erfasst:
            return
        anfang = angelegt("/") + 2 * 3600
        for i, d in fehlen:
            z = angelegt(d)
            self._dazu[i] = 0 if z <= anfang else int(z)
        self.sichern()


def angelegt(datei):
    """Zeit, zu der die Datei auf diesem Mac angelegt wurde. Flatpak: der Ordner des Programms (der Eintrag selbst
    entsteht bei jeder Aktualisierung neu)."""
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
    for wurzel in ("/var/lib/flatpak", os.path.expanduser("~/.local/share/flatpak")):
        if datei.startswith(wurzel + "/exports/"):
            ordner = os.path.join(wurzel, "app", os.path.basename(datei)[:-8])
            datei = ordner if os.path.isdir(ordner) else datei
    try:
        i = Gio.File.new_for_path(datei).query_info("time::created,time::modified", 0, None)
    except GLib.Error:
        return 0
    return i.get_attribute_uint64("time::created") or i.get_attribute_uint64("time::modified")


def paket_zeiten(dateien, protokolle="/var/log/dpkg.log*", verzeichnis="/var/lib/dpkg/info"):
    """{dateiname: Zeit der Installation} fuer Eintraege aus Paketen; 0 = steht in keinem Protokoll mehr oder
    kam mit dem System. Dauert auf alten Macs ein paar Sekunden, laeuft darum einmal und nebenher."""
    listen = glob.glob(os.path.join(verzeichnis, "*.list"))
    if not listen:
        return {}
    try:
        aus = subprocess.run(["xargs", "-0", "grep", "-H", r"/share/applications/.*\.desktop$"],
                             input="\0".join(listen), capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    gesucht, paket = {os.path.basename(d) for d in dateien}, {}
    for z in aus.splitlines():
        liste, _, datei = z.partition(".list:")
        datei = os.path.basename(datei)
        if datei in gesucht:
            paket[datei] = os.path.basename(liste).split(":")[0]
    zeit = {}
    for p in glob.glob(protokolle):
        try:
            with (gzip.open if p.endswith(".gz") else open)(p, "rt", encoding="utf-8", errors="replace") as f:
                for z in f:
                    t = z.split()
                    if len(t) > 3 and t[2] == "install":
                        try:
                            w = time.mktime(time.strptime(t[0] + " " + t[1], "%Y-%m-%d %H:%M:%S"))
                        except ValueError:
                            continue
                        name = t[3].split(":")[0]
                        zeit[name] = max(zeit.get(name, 0), w)
        except (OSError, EOFError):
            continue
    return {d: int(zeit.get(p, 0)) for d, p in paket.items()}


def erfassen(paare):
    """Einmal je Konto: seit wann gibt es die Programme, die schon da sind? {id: Zeit}"""
    anfang = angelegt("/") + 2 * 3600
    pakete = paket_zeiten([d for _i, d in paare])
    raus = {}
    for i, d in paare:
        # nach dem Dateinamen: liegt im Konto eine eigene Kopie des Eintrags, zaehlt trotzdem das Paket
        name = os.path.basename(d)
        z = pakete[name] if name in pakete and "/flatpak/" not in d else angelegt(d)
        raus[i] = 0 if z <= anfang else int(z)
    return raus
