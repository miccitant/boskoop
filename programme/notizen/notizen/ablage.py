"""Wo die Notizen liegen: ganz normale Markdown-Dateien in Dokumente › Zettelkasten, Ordner sind Ordner.

Bilder und angehängte Dateien liegen neben den Notizen im Unterordner „Anhänge“. So kann man alles in der Spürnase
sehen, sichern, auf einen Stick kopieren oder mit jedem anderen Programm öffnen.
"""
import json
import os
import re
import shutil
import tempfile
import urllib.parse

from gi.repository import Gio, GLib

from . import markdown as md
from .text import _, NAME

KONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "boskoop", "notizen.json")
ENDUNGEN = (".md", ".markdown", ".txt")
ANHAENGE = ("Anhänge", "Attachments")       # beide Namen gelten, damit ein Wechsel der Sprache nichts verliert
MAX_GROESSE = 4 * 1024 * 1024
_ORT = "|".join(re.escape(x) for a in ANHAENGE for x in sorted({a, urllib.parse.quote(a)}))
VERWEIS = re.compile(r"\]\((?:<((?:%s)/[^>\n]+)>|((?:%s)/[^)\s]+))\)" % (_ORT, _ORT))


class Einstellungen:
    def __init__(self):
        try:
            with open(KONFIG, encoding="utf-8") as d:
                self.werte = json.load(d)
        except (OSError, ValueError):
            self.werte = {}
        if not isinstance(self.werte, dict):
            self.werte = {}

    def get(self, k, vorgabe=None):
        return self.werte.get(k, vorgabe)

    def set(self, k, v):
        if self.werte.get(k) == v:
            return
        self.werte[k] = v
        try:
            sicher_schreiben(KONFIG, json.dumps(self.werte, ensure_ascii=False, indent=1))
        except OSError:
            pass


def sicher_schreiben(pfad, text):
    """Erst daneben schreiben, dann tauschen: bei voller Platte oder Absturz bleibt die alte Fassung heil."""
    ziel = os.path.realpath(pfad)
    ordner = os.path.dirname(ziel)
    os.makedirs(ordner, exist_ok=True)
    try:
        rechte = os.stat(ziel).st_mode & 0o777
    except OSError:
        rechte = 0o600
    nr, neben = tempfile.mkstemp(prefix=".boskoop-", dir=ordner)
    try:
        with os.fdopen(nr, "w", encoding="utf-8", newline="\n") as d:
            d.write(text)
            d.flush()
            os.fsync(d.fileno())
        os.chmod(neben, rechte)
        os.replace(neben, ziel)
    except BaseException:
        try:
            os.unlink(neben)
        except OSError:
            pass
        raise


def lesen(pfad):
    with open(pfad, "rb") as d:
        roh = d.read(MAX_GROESSE + 1)
    if len(roh) > MAX_GROESSE:
        raise OSError(_("Die Datei ist zu groß für eine Notiz."))
    try:
        return roh.decode("utf-8-sig")
    except UnicodeDecodeError:
        return roh.decode("cp1252", "replace")


def dateiname(titel):
    """Aus der ersten Zeile ein Dateiname, der auch auf Sticks (ExFAT) und am Mac geht"""
    n = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|]+', " ", titel)
    n = re.sub(r"\s+", " ", n).strip(" .")
    n = n.encode("utf-8")[:120].decode("utf-8", "ignore").strip(" .")
    return n or _("Neue Notiz")


def freier_pfad(ordner, name, endung, ausser=None):
    """„Name“, „Name 2“, „Name 3“ …  (Groß/klein egal, wie am Mac)"""
    try:
        da = {e.casefold() for e in os.listdir(ordner)}
    except OSError:
        da = set()
    if ausser:
        da.discard(os.path.basename(ausser).casefold())
    k, n = name + endung, 2
    while k.casefold() in da:
        k = "%s %d%s" % (name, n, endung)
        n += 1
    return os.path.join(ordner, k)


class Notiz:
    __slots__ = ("pfad", "titel", "auszug", "bild", "zeit", "stand", "suche")

    def __init__(self, pfad, st, text):
        self.pfad = pfad
        self.stand = (st.st_mtime_ns, st.st_size, st.st_ino)
        self.zeit = st.st_mtime
        titel, self.auszug, bild = md.kurz(text)
        self.titel = titel or os.path.splitext(os.path.basename(pfad))[0]
        self.bild = os.path.join(os.path.dirname(pfad), bild) if bild and "://" not in bild else None
        self.suche = (self.titel + "\n" + text).casefold()


class Ablage:
    def __init__(self, einst):
        self.einst = einst
        ort = einst.get("ordner")
        if not ort or not os.path.isabs(ort):
            dok = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~")
            ort = os.path.join(dok, NAME)
        self.wurzel = os.path.realpath(ort)
        self.notizen = {}           # Pfad -> Notiz
        self.ordner = []            # Unterordner, relativ, sortiert
        self.waechter = {}
        self.geaendert = None       # Funktion: von außen hat sich etwas geändert
        self._uhr = 0

    def anlegen(self):
        os.makedirs(self.wurzel, exist_ok=True)
        self.einst.set("ordner", self.wurzel)

    # ------------------------------------------------------------ Einlesen
    def einlesen(self):
        """Ordner durchsehen; unveränderte Dateien werden nicht noch einmal gelesen"""
        neu, ordner = {}, []
        for d, unter, dateien in os.walk(self.wurzel):
            unter[:] = sorted((u for u in unter if not u.startswith(".") and u not in ANHAENGE), key=str.casefold)
            rel = os.path.relpath(d, self.wurzel)
            if rel != ".":
                ordner.append(rel)
                if rel.count(os.sep) >= 4:
                    unter[:] = []
            for f in dateien:
                if f.startswith(".") or not f.lower().endswith(ENDUNGEN):
                    continue
                p = os.path.join(d, f)
                n = self._notiz(p)
                if n:
                    neu[p] = n
        self.notizen, self.ordner = neu, ordner
        self._bewachen()

    def _notiz(self, p):
        try:
            st = os.stat(p)
            alt = self.notizen.get(p)
            if alt and alt.stand == (st.st_mtime_ns, st.st_size, st.st_ino):
                return alt
            if not os.path.isfile(p):
                return None
            return Notiz(p, st, lesen(p))
        except OSError:
            return None

    def auffrischen(self, pfad):
        n = self._notiz(pfad)
        if n:
            self.notizen[pfad] = n
        else:
            self.notizen.pop(pfad, None)
        return n

    def _bewachen(self):
        soll = {self.wurzel} | {os.path.join(self.wurzel, o) for o in self.ordner}
        for d in [d for d in self.waechter if d not in soll]:
            self.waechter.pop(d).cancel()
        for d in soll - set(self.waechter):
            try:
                w = Gio.File.new_for_path(d).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
            except GLib.Error:
                continue
            w.connect("changed", self._ereignis)
            self.waechter[d] = w

    def _ereignis(self, _w, datei, _andere, _art):
        name = datei.get_basename() or ""
        if name.startswith(".") or self._uhr or not self.geaendert:
            return
        self._uhr = GLib.timeout_add(400, self._melden)

    def _melden(self):
        self._uhr = 0
        self.geaendert()
        return False

    # ------------------------------------------------------------ Notizen
    def ordner_von(self, pfad):
        rel = os.path.relpath(os.path.dirname(pfad), self.wurzel)
        return "" if rel == "." else rel

    def drin(self, pfad):
        return os.path.realpath(pfad).startswith(self.wurzel + os.sep)

    def neuer_pfad(self, ordner, titel):
        d = os.path.join(self.wurzel, ordner)
        os.makedirs(d, exist_ok=True)
        return freier_pfad(d, dateiname(titel), ".md")

    def schreiben(self, pfad, text):
        sicher_schreiben(pfad, text)
        return self.auffrischen(pfad)

    def passend_benennen(self, pfad, alter_titel, titel):
        """Datei heißt wie die erste Zeile. Wer der Datei selbst einen anderen Namen gegeben hat, behält ihn."""
        stamm, endung = os.path.splitext(os.path.basename(pfad))
        if re.sub(r" \d+$", "", stamm) not in (dateiname(alter_titel), re.sub(r" \d+$", "", dateiname(alter_titel))):
            return pfad
        if dateiname(titel) == dateiname(alter_titel):
            return pfad
        neu = freier_pfad(os.path.dirname(pfad), dateiname(titel), endung, ausser=pfad)
        return self._umziehen(pfad, neu)

    def _umziehen(self, alt, neu):
        os.rename(alt, neu)
        fest = self.angeheftet()
        rel_alt, rel_neu = os.path.relpath(alt, self.wurzel), os.path.relpath(neu, self.wurzel)
        if rel_alt in fest:
            self.einst.set("angeheftet", [rel_neu if f == rel_alt else f for f in fest])
        self.notizen.pop(alt, None)
        self.auffrischen(neu)
        return neu

    def angeheftet(self):
        a = self.einst.get("angeheftet", [])
        return [x for x in a if isinstance(x, str)] if isinstance(a, list) else []

    def ist_fest(self, pfad):
        return os.path.relpath(pfad, self.wurzel) in self.angeheftet()

    def anheften(self, pfad, an):
        rel = os.path.relpath(pfad, self.wurzel)
        fest = [f for f in self.angeheftet() if f != rel]
        self.einst.set("angeheftet", fest + [rel] if an else fest)

    def verschieben(self, pfad, ordner):
        """In einen anderen Ordner, mitsamt den Anhängen. Benutzt sie dort noch eine andere Notiz, wird kopiert."""
        ziel = os.path.join(self.wurzel, ordner)
        if os.path.dirname(pfad) == ziel:
            return pfad
        os.makedirs(ziel, exist_ok=True)
        text = neuer_text = lesen(pfad)
        weg = []
        for v in self.anhaenge(text):
            quelle = os.path.join(os.path.dirname(pfad), v)
            if not os.path.isfile(quelle):
                continue
            neu = self.anhang_kopieren(quelle, ordner)
            if neu != v:
                neuer_text = self._verweis_tauschen(neuer_text, v, neu)
            if not self._gebraucht(quelle, ausser=pfad):
                weg.append(quelle)
        stamm, endung = os.path.splitext(os.path.basename(pfad))
        neu = freier_pfad(ziel, stamm, endung)
        if neuer_text != text:
            st = os.stat(pfad)
            sicher_schreiben(pfad, neuer_text)
            os.utime(pfad, ns=(st.st_atime_ns, st.st_mtime_ns))     # Verschieben ist keine Änderung
        self._umziehen(pfad, neu)
        for q in weg:
            try:
                os.unlink(q)
            except OSError:
                pass
        return neu

    def loeschen(self, pfad):
        """In den Papierkorb, mit den Bildern, die sonst keiner braucht"""
        text = lesen(pfad)
        Gio.File.new_for_path(pfad).trash(None)
        self.notizen.pop(pfad, None)
        self.anheften(pfad, False)
        self.aufraeumen(os.path.dirname(pfad), self.anhaenge(text))

    # ------------------------------------------------------------ Anhänge
    @staticmethod
    def anhaenge(text):
        """Verweise wie „Anhänge/Bild.png“ (immer direkt im Ordner Anhänge, nie woanders hin)"""
        aus = []
        for v in VERWEIS.findall(text):
            v = urllib.parse.unquote(v[0] or v[1])
            teile = v.split("/")
            if len(teile) == 2 and teile[1] not in ("", ".", "..") and v not in aus:
                aus.append(v)
        return aus

    @staticmethod
    def _verweis_tauschen(text, alt, neu):
        def einer(m):
            if urllib.parse.unquote(m.group(1) or m.group(2)) != alt:
                return m.group(0)
            return "](%s)" % md.pfad_ziel(neu)
        return VERWEIS.sub(einer, text)

    def _gebraucht(self, datei, ausser=None):
        ordner, name = os.path.dirname(os.path.dirname(datei)), os.path.basename(datei)
        for p in list(self.notizen):
            if p == ausser or os.path.dirname(p) != ordner:
                continue
            try:
                if any(os.path.basename(v) == name for v in self.anhaenge(lesen(p))):
                    return True
            except OSError:
                return True
        return False

    def aufraeumen(self, ordner, verweise):
        """Anhänge, auf die keine Notiz mehr zeigt, in den Papierkorb"""
        for v in verweise:
            p = os.path.join(ordner, v)
            if os.path.isfile(p) and not os.path.islink(p) and not self._gebraucht(p):
                try:
                    Gio.File.new_for_path(p).trash(None)
                except GLib.Error:
                    pass

    def _anhangordner(self, ordner):
        d = os.path.join(self.wurzel, ordner)
        name = next((a for a in ANHAENGE if os.path.isdir(os.path.join(d, a))), _("Anhänge"))
        if name not in ANHAENGE:
            name = ANHAENGE[1]
        os.makedirs(os.path.join(d, name), exist_ok=True)
        return os.path.join(d, name)

    def anhang_kopieren(self, quelle, ordner):
        """Datei in den Ordner Anhänge kopieren, gibt den Verweis zurück"""
        d = self._anhangordner(ordner)
        stamm, endung = os.path.splitext(os.path.basename(quelle))
        ziel = freier_pfad(d, dateiname(stamm), re.sub(r"[^\w.]", "", endung))
        neben = ziel + ".teil"
        try:
            shutil.copyfile(quelle, neben)
            os.replace(neben, ziel)
        except BaseException:
            try:
                os.unlink(neben)
            except OSError:
                pass
            raise
        return os.path.relpath(ziel, os.path.join(self.wurzel, ordner))

    def bild_sichern(self, pixbuf, ordner):
        ziel = freier_pfad(self._anhangordner(ordner), _("Bild"), ".png")
        pixbuf.savev(ziel, "png", [], [])
        return os.path.relpath(ziel, os.path.join(self.wurzel, ordner))

    # ------------------------------------------------------------ Ordner
    def ordner_neu(self, name, in_ordner=""):
        d = os.path.join(self.wurzel, in_ordner)
        name = dateiname(name)
        if name in ANHAENGE:
            name += " 2"
        p = freier_pfad(d, name, "")
        os.makedirs(p)
        return os.path.relpath(p, self.wurzel)

    def ordner_umbenennen(self, rel, name):
        alt = os.path.join(self.wurzel, rel)
        name = dateiname(name)
        if name in ANHAENGE:
            name += " 2"
        neu = freier_pfad(os.path.dirname(alt), name, "", ausser=alt)
        if neu == alt:
            return rel
        os.rename(alt, neu)
        rel_neu = os.path.relpath(neu, self.wurzel)
        self.einst.set("angeheftet", [rel_neu + f[len(rel):] if f.startswith(rel + os.sep) else f
                                      for f in self.angeheftet()])
        self.einlesen()
        return rel_neu

    def ordner_loeschen(self, rel):
        Gio.File.new_for_path(os.path.join(self.wurzel, rel)).trash(None)
        self.einst.set("angeheftet", [f for f in self.angeheftet() if not f.startswith(rel + os.sep)])
        self.einlesen()

    # ------------------------------------------------------------ Übernehmen (z. B. aus Notizen am iPhone)
    def uebernehmen(self, quelle, ordner):
        """Markdown- oder Textdatei als Kopie aufnehmen, mit den Bildern, die daneben liegen"""
        text = lesen(quelle)
        st = os.stat(quelle)
        nah = os.path.realpath(os.path.dirname(quelle))
        roh = quelle.lower().endswith(".txt")
        doc = [md.Absatz("text", [z] if z else []) for z in text.replace("\r\n", "\n").rstrip("\n").split("\n")] \
            if roh else md.lesen(text)
        for a in doc:
            for i, t in enumerate(a.teile):
                if isinstance(t, md.Bild):
                    ziel = t.pfad
                elif t[2]:
                    ziel = urllib.parse.unquote(t[2])
                else:
                    continue
                if "://" in ziel or ziel.startswith(("mailto:", "tel:", "#", "/")):
                    continue
                p = os.path.realpath(os.path.join(nah, ziel))
                if not p.startswith(nah + os.sep) or not os.path.isfile(p):
                    continue            # nur was neben der Notiz liegt, nie etwas von anderswo
                neu = self.anhang_kopieren(p, ordner)
                a.teile[i] = md.Bild(neu, t.text) if isinstance(t, md.Bild) else (t[0], t[1], neu)
        titel = md.kurz(md.schreiben(doc[:40]))[0]
        stamm = os.path.splitext(os.path.basename(quelle))[0]
        if not titel or roh and dateiname(titel) != dateiname(stamm):
            doc.insert(0, md.Absatz("titel", [stamm]))
            titel = stamm
        pfad = self.neuer_pfad(ordner, titel)
        sicher_schreiben(pfad, md.schreiben(doc))
        os.utime(pfad, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.auffrischen(pfad)
        return pfad
