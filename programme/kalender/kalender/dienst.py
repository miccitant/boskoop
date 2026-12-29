"""Hintergrunddienst ohne Oberfläche: erinnert an Termine und schreibt die Datei für die Widgets am Schreibtisch.

Für die Erinnerungen ist der Wächter des Abgleichdienstes zuständig (ECalReminderWatcher): er kennt Serien, Zeitzonen, Schlaf
des Rechners und „Später“, und er merkt sich alles über Neustarts. Hier entsteht daraus eine Mitteilung mit Knöpfen.
Gibt es keinen einzigen Kalendereintrag und kein Konto, beendet sich der Dienst sofort und kostet nichts."""
import ctypes
import datetime as dt
import gc
import fcntl
import glob
import html
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

LAUFZEIT = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
ZIEL = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "boskoop", "kalender", "termine.json")
VORAUS = 120            # Tage in der Datei für die Widgets
STARTER = os.environ.get("BOSKOOP_KALENDER") or "boskoop-kalender"


def gebraucht():
    """Benutzt hier jemand den Kalender? Billig nachgesehen, ohne den Abgleichdienst zu wecken"""
    k = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    d = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    if os.path.exists(os.path.join(k, "boskoop", "kalender.json")):
        return True
    fest = {"system-proxy.source", "local.source", "birthdays.source", "system-calendar.source", "system-task-list.source", "system-memo-list.source",
            "system-address-book.source", "sendmail.source", "vfolder.source", "local-stub.source"}
    if any(os.path.basename(p) not in fest for p in glob.glob(os.path.join(k, "evolution", "sources", "*.source"))):
        return True
    if any(os.path.getsize(p) > 400 for p in glob.glob(os.path.join(d, "evolution", "calendar", "*", "calendar.ics"))):
        return True
    try:
        with open(os.path.join(k, "goa-1.0", "accounts.conf"), encoding="utf-8") as f:
            return "CalendarEnabled=true" in f.read()
    except OSError:
        return False


def allein():
    """Nur ein Dienst je Anmeldung; die Sperre endet mit dem Programm"""
    f = open(os.path.join(LAUFZEIT, "boskoop-kalender-dienst.sperre"), "w")        # noqa: SIM115 - bleibt offen
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return f


def fuer_widgets(daten, einst, heute):
    """Inhalt der Datei für die Widgets oder None, solange noch geladen wird"""
    from . import ical
    von = (heute.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
    bis = heute + dt.timedelta(days=VORAUS)
    ts = daten.termine(von, bis)
    if not daten.geladen(von, bis):
        return None
    kals = []
    for k in daten.kalender.values():
        if k.sichtbar:
            kals.append({"id": k.uid, "name": k.name, "farbe": k.farbe, "art": "aufgaben" if k.aufgaben else
                         "geburtstage" if k.konto_art == "contacts" else "termine"})
    feste = [k for k in kals if k["art"] != "geburtstage"]
    from .text import _
    for art, name in (("feiertage", _("Feiertage")), ("ferien", _("Schulferien"))):
        if einst[art] and einst[art + "_an"] and feste:
            kals.append({"id": art, "name": name, "farbe": einst[art + "_farbe"], "art": "feiertage"})
    farben = {k["id"]: k["farbe"] for k in kals}

    def zeit(w):
        return w.isoformat() if isinstance(w, dt.datetime) else w.isoformat() if w is not None else None
    termine = [{"id": t.id, "titel": t.titel, "beginn": zeit(t.beginn), "ende": zeit(t.ende), "ganztags": bool(t.ganztags),
                "farbe": t.farbe or farben.get(t.kal, "#8e8e93"), "kalender": t.kal, "ort": t.ort.replace("\n", ", "), "link": t.link,
                "status": t.status if t.status in ("vorlaeufig", "abgesagt") else "fest", "wiederholt": bool(t.serie)}
               for t in ts if einst["abgelehnte"] or t.antwort != "DECLINED"]
    aufgaben = [{"id": t.id, "titel": t.titel, "faellig": zeit(t.faellig), "erledigt": bool(t.erledigt), "prio": t.prio or 0,
                 "farbe": t.farbe or farben.get(t.kal, "#8e8e93"), "kalender": t.kal}
                for t in daten.aufgaben(True)][:500]
    return {"fassung": 1, "stand": dt.datetime.now(ical.ortszone()).isoformat(timespec="seconds"), "von": von.isoformat(), "bis": bis.isoformat(),
            "kalender": kals, "termine": termine, "aufgaben": aufgaben}


def schreiben(d, ziel=ZIEL):
    """Ganz oder gar nicht, nur für einen selbst lesbar"""
    ordner = os.path.dirname(ziel)
    os.makedirs(ordner, mode=0o700, exist_ok=True)
    fd, neu = tempfile.mkstemp(dir=ordner, prefix=".termine")       # mkstemp legt mit 600 an
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(neu, ziel)
    except OSError:
        os.unlink(neu)
        raise


class Dienst:
    def __init__(self):
        from gi.repository import Gio, GLib
        from .daten import Daten, ECal
        from .einst import ORT, Einstellungen
        from .feiertage import Feiertage
        self.GLib, self.Gio, self.ECal = GLib, Gio, ECal
        self.einst = Einstellungen()
        self.daten = Daten(self.einst)
        self.daten.feiertage = Feiertage(self.einst, self._spaeter)
        self.waechter = None
        self.offen = {}                 # Kennung -> (Nummer der Mitteilung, [ReminderData])
        self.erledigt = set()           # was schon gezeigt wurde
        self._uhr = self._raeumt = 0
        self._zuletzt = None
        self._heute = dt.date.today()
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.bus.signal_subscribe("org.freedesktop.Notifications", "org.freedesktop.Notifications", "ActionInvoked",
                                  "/org/freedesktop/Notifications", None, Gio.DBusSignalFlags.NONE, self._knopf)
        self.bus.signal_subscribe("org.freedesktop.Notifications", "org.freedesktop.Notifications", "NotificationClosed",
                                  "/org/freedesktop/Notifications", None, Gio.DBusSignalFlags.NONE, self._zu)
        os.makedirs(os.path.dirname(ORT), exist_ok=True)
        self.blick = Gio.File.new_for_path(ORT).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.blick.connect("changed", lambda *_a: self._einst_spaeter())
        self._einst_uhr = 0
        for s in ("termine", "aufgaben", "kalender"):
            self.daten.connect(s, lambda *_a: self._spaeter())
        self.daten.connect("bereit", lambda *_a: self._bereit())
        GLib.timeout_add_seconds(60, self._minute)
        self.daten.start()

    # ---------------------------------------------------------------- Datei für die Widgets
    def _spaeter(self):
        if not self._uhr:
            self._uhr = self.GLib.timeout_add(700, self._schreiben)

    def _aufraeumen(self):
        """Der erste Abgleich großer Kalender braucht viel Speicher; danach geht er ans System zurück (4 GB sind schnell voll)"""
        self._raeumt = 0
        gc.collect()
        try:
            ctypes.CDLL(None).malloc_trim(0)
        except (OSError, AttributeError):
            pass
        return False

    def _schreiben(self):
        self._uhr = 0
        if self._raeumt:
            self.GLib.source_remove(self._raeumt)
        self._raeumt = self.GLib.timeout_add_seconds(10, self._aufraeumen)
        if self.daten.registry is None:
            return False
        d = fuer_widgets(self.daten, self.einst, self._heute)
        if d is None:                   # das nächste Signal kommt mit den fehlenden Monaten
            return False
        ohne = {k: w for k, w in d.items() if k != "stand"}
        if ohne != self._zuletzt or not os.path.exists(ZIEL):
            try:
                schreiben(d)
                self._zuletzt = ohne
            except OSError as f:
                print("boskoop-kalender-dienst:", f, file=sys.stderr)
        return False

    def _minute(self):
        """Mitternacht und Zeitzone: dann verschiebt sich, was in der Datei steht"""
        if dt.date.today() != self._heute:
            self._heute = dt.date.today()
            for fach in self.daten.cache.values():
                grenze = (self._heute - dt.timedelta(days=62)).replace(day=1)
                for m in [m for m in fach if dt.date(m[0], m[1], 1) < grenze]:
                    del fach[m]
            self._spaeter()
        ort = os.path.realpath("/etc/localtime")
        if ort != getattr(self, "_ort", ort):
            from . import ical
            time.tzset()
            ical.zone_vergessen()
            self.daten.cache.clear()
            self._spaeter()
        self._ort = ort
        return True

    def _einst_spaeter(self):
        def los():
            self._einst_uhr = 0
            from .einst import VORGABEN
            for k in VORGABEN:
                if k != "feiertage":
                    dict.__setitem__(self.einst, k, VORGABEN[k])
            self.einst.lesen()
            self.daten.feiertage.vergessen()
            self._waechter()
            self._spaeter()
            return False
        if not self._einst_uhr:
            self._einst_uhr = self.GLib.timeout_add(500, los)

    # ---------------------------------------------------------------- Erinnerungen
    def _bereit(self):
        if self.daten.registry is None:
            print("boskoop-kalender-dienst: kein Kalenderdienst:", self.daten.fehlt, file=sys.stderr)
            sys.exit(1)
        self._waechter()
        self._spaeter()

    def _waechter(self):
        if self.waechter is None:
            if not self.einst["erinnern"]:
                return
            from . import ical
            self.waechter = self.ECal.ReminderWatcher.new(self.daten.registry)
            z = ical.I.Timezone.get_builtin_timezone(ical.ortszone().key)
            if z:
                self.waechter.set_default_zone(z)
            self.waechter.connect("changed", lambda *_a: self._faellig())
            self.GLib.timeout_add(1500, lambda: self._faellig() and False)
        self.waechter.set_timers_enabled(bool(self.einst["erinnern"]))

    def _faellig(self):
        """Neues unter den fälligen Erinnerungen melden"""
        if not self.einst["erinnern"]:
            return
        from . import ical
        neue, noch, jetzt = {}, set(), dt.datetime.now(ical.UTC)
        for r in self.waechter.dup_past():
            i, c = r.get_instance(), r.get_component().get_icalcomponent()
            kennung = "%s|%s|%s" % (r.get_source_uid(), c.get_uid(), ical.rid_text(c))
            marke = (kennung, i.get_time())
            noch.add(kennung)
            if marke in self.erledigt:
                continue
            self.erledigt.add(marke)
            ende = max(i.get_occur_end() or 0, i.get_occur_start() or 0)
            if c.isa() == ical.I.ComponentKind.VEVENT_COMPONENT and ende and jetzt.timestamp() - ende > 3600:
                self._weg([r])          # lange vorbei: nicht mehr stören
                continue
            neue.setdefault(kennung, []).append(r)
        for kennung in list(self.offen):
            if kennung not in noch:     # anderswo erledigt oder gelöscht
                nr = self.offen.pop(kennung)[0]
                self._ruf("CloseNotification", self.GLib.Variant("(u)", (nr,)))
        viele = sorted(neue.items(), key=lambda x: x[1][0].get_instance().get_occur_start())
        for n, (kennung, rs) in enumerate(viele):
            self._melden(kennung, rs, n)

    def _weg(self, rs):
        for r in rs:
            self.waechter.dismiss(r, None, lambda w, e: self._weg_ende(w, e))

    def _weg_ende(self, w, e):
        try:
            w.dismiss_finish(e)
        except self.GLib.Error:         # nur lesbare Kalender merken sich das nicht auf dem Server, hier schon
            pass

    def _melden(self, kennung, rs, n):
        from . import ical
        from .text import C_, _, tag_worte, uhr
        c = rs[-1].get_component().get_icalcomponent()
        g = ical.gemeinsames(c)
        i = rs[-1].get_instance()
        aufgabe = c.isa() == ical.I.ComponentKind.VTODO_COMPONENT
        roh = ical.zu_python(c.get_dtstart()) if not aufgabe else ical.lesen(c).faellig
        ganz = roh is not None and not isinstance(roh, dt.datetime)
        b = dt.datetime.fromtimestamp(i.get_occur_start(), ical.ortszone())
        e = dt.datetime.fromtimestamp(max(i.get_occur_end(), i.get_occur_start()), ical.ortszone())
        if ganz and not aufgabe:        # ganztägig: das Datum selbst, keine Zeitzone
            b = dt.datetime.fromtimestamp(i.get_occur_start(), ical.UTC) if b.hour else b
            wann = tag_worte(b.date())
        elif aufgabe:
            f = ical.lokal(roh) if roh else None
            wann = _("Aufgabe") + ("" if f is None else ", " + tag_worte(f if ganz else f.date()) + ("" if ganz else " " + uhr(f)))
        else:
            wann = tag_worte(b.date()) + ", " + uhr(b) + ("" if e <= b else " – " + uhr(e) if e.date() == b.date() else " – %s, %s" % (
                tag_worte(e.date()), uhr(e)))
        text = html.escape(wann, False) + ("\n" + html.escape(" ".join(g["ort"].split())[:120], False) if g["ort"] and g["ort"] != g["link"] else "")
        knoepfe = ["default", _("Öffnen")]
        if g["link"]:
            knoepfe += ["beitreten", _("Beitreten")]
        elif aufgabe:
            knoepfe += ["erledigt", _("Erledigt")]
        knoepfe += ["spaeter", _("Später")]
        V = self.GLib.Variant
        hinweise = {"desktop-entry": V("s", "boskoop-kalender"), "urgency": V("y", 1), "category": V("s", "x-boskoop.termin")}
        if self.einst["ton"] and n == 0:
            hinweise["sound-name"] = V("s", "message-new-instant")
        else:
            hinweise["suppress-sound"] = V("b", True)
        alt = self.offen.get(kennung)

        def da(bus, erg):
            try:
                nr = bus.call_finish(erg).unpack()[0]
            except self.GLib.Error as f:
                print("boskoop-kalender-dienst:", f.message, file=sys.stderr)
                return
            self.offen[kennung] = (nr, (alt[1] if alt else []) + rs, g["link"])
        self.bus.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
                      V("(susssasa{sv}i)", (C_("einer", "Kalender"), alt[0] if alt else 0, "boskoop-kalender", g["titel"] or _("Ohne Titel"), text, knoepfe,
                                            hinweise, 0 if self.einst["bleiben"] else 20000)),
                      None, self.Gio.DBusCallFlags.NONE, -1, None, da)

    def _ruf(self, was, wert):
        self.bus.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", was, wert, None,
                      self.Gio.DBusCallFlags.NONE, -1, None, None)

    def _von_nummer(self, nr):
        return next((k for k, w in self.offen.items() if w[0] == nr), None)

    def _knopf(self, _bus, _s, _p, _i, _n, werte):
        nr, was = werte.unpack()
        kennung = self._von_nummer(nr)
        if kennung is None:
            return
        _nr, rs, link = self.offen.pop(kennung)
        if was == "spaeter":
            bis = int(time.time()) + self.einst["spaeter"] * 60
            self.waechter.snooze(rs[-1], bis)
            self._weg(rs[:-1])
            self.erledigt = {m for m in self.erledigt if m[0] != kennung}
        else:
            self._weg(rs)
            if was == "beitreten" and link:
                self._starten(["xdg-open", link])
            elif was == "erledigt":
                self._starten([STARTER, "--erledigt", kennung])
            else:
                self._starten([STARTER, "--termin", kennung])
        self._ruf("CloseNotification", self.GLib.Variant("(u)", (nr,)))

    def _zu(self, _bus, _s, _p, _i, _n, werte):
        """Weggeklickt oder abgelaufen heißt gesehen; beim Abmelden bleibt die Erinnerung stehen"""
        nr, grund = werte.unpack()
        kennung = self._von_nummer(nr)
        if kennung and grund in (1, 2):
            self._weg(self.offen.pop(kennung)[1])

    @staticmethod
    def _starten(befehl):
        subprocess.Popen(befehl, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def main():
    if "--anmeldung" in sys.argv:       # die Anmeldung geht vor
        if not gebraucht():
            return 0
        time.sleep(12)
    sperre = allein()
    if sperre is None:
        return 0
    from gi.repository import GLib
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)
    schleife = GLib.MainLoop()
    d = Dienst()
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, s, lambda *_a: schleife.quit() or False)
    schleife.run()
    d.daten.ende()
    return 0
