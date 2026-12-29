"""Umzug aus Thunderbird: findet Kalender in dessen Profil, liest lokale Termine und erkennt Konten und Abos. Ohne GTK.

Thunderbird selbst bleibt unverändert; gelesen wird aus einer Kopie seiner Datenbank, damit es dabei offen sein darf."""
import configparser
import datetime
import os
import re
import shutil
import sqlite3
import tempfile
import urllib.parse

from . import ical

ORTE = ("~/.thunderbird", "~/.var/app/org.mozilla.Thunderbird/.thunderbird", "~/snap/thunderbird/common/.thunderbird")
GANZTAGS = 8


class Fund:
    """art: lokal (Termine liegen in Thunderbird), konto (CalDAV), abo (webcal oder https), datei"""

    def __init__(self, art, name, farbe, uri, nutzer, kennung, profil):
        self.art, self.name, self.farbe, self.uri, self.nutzer, self.kennung, self.profil = art, name, farbe, uri, nutzer, kennung, profil
        self.anzahl = 0

    @property
    def host(self):
        return urllib.parse.urlsplit(self.uri).hostname or ""


def profile():
    aus = []
    for o in ORTE:
        o = os.path.expanduser(o)
        p = configparser.RawConfigParser()
        try:
            p.read(os.path.join(o, "profiles.ini"), encoding="utf-8")
        except (configparser.Error, OSError, UnicodeDecodeError):
            continue
        for s in p.sections():
            if p.has_option(s, "Path"):
                pfad = p.get(s, "Path")
                pfad = os.path.join(o, pfad) if p.get(s, "IsRelative", fallback="1") == "1" else pfad
                if os.path.isdir(pfad) and pfad not in aus:
                    aus.append(pfad)
    return aus


def _prefs(profil):
    """calendar.registry.* aus prefs.js: {Kennung: {Schlüssel: Wert}}"""
    aus = {}
    try:
        with open(os.path.join(profil, "prefs.js"), encoding="utf-8", errors="replace") as d:
            for z in d:
                m = re.match(r'user_pref\("calendar\.registry\.([^."]+)\.([\w.-]+)",\s*(.*)\);\s*$', z)
                if m:
                    w = m.group(3)
                    if w.startswith('"'):
                        w = re.sub(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)",
                                   lambda e: chr(int(e.group(1)[1:], 16)) if e.group(1)[0] in "ux" and len(e.group(1)) > 1 else
                                   {"n": "\n"}.get(e.group(1), e.group(1)), w[1:-1])
                    aus.setdefault(m.group(1), {})[m.group(2)] = w
    except OSError:
        pass
    return aus


def gefunden():
    """Gibt es etwas zu übernehmen? (schnell)"""
    return bool(alle(False))


def alle(zaehlen=True):
    aus = []
    for p in profile():
        for k, w in _prefs(p).items():
            typ, uri = w.get("type"), w.get("uri", "")
            name = w.get("name") or uri or "Thunderbird"
            farbe = ical.farbe_lesen(w.get("color", "")) or "#007aff"
            if typ == "storage":
                f = Fund("lokal", name, farbe, uri, "", k, p)
                if zaehlen:
                    f.anzahl = _zaehlen(f)
                    if not f.anzahl:
                        continue
                elif not os.path.exists(_db(p)):
                    continue
                aus.append(f)
            elif typ == "caldav" and uri.startswith("http"):
                aus.append(Fund("konto", name, farbe, uri, w.get("username", ""), k, p))
            elif typ == "ics" and uri.startswith(("http", "webcal")):
                aus.append(Fund("abo", name, farbe, uri, w.get("username", ""), k, p))
            elif typ == "ics" and uri.startswith("file:"):
                aus.append(Fund("datei", name, farbe, uri, "", k, p))
    return aus


def _db(profil):
    neu, alt = os.path.join(profil, "calendar-data", "local.sqlite"), os.path.join(profil, "storage.sdb")
    return neu if os.path.exists(neu) or not os.path.exists(alt) else alt


class _Kopie:
    """Datenbank in einen eigenen Ordner kopieren und dort öffnen"""

    def __init__(self, profil):
        self.ordner = tempfile.mkdtemp(prefix="kalender-umzug-")
        self.db = None
        try:
            quelle, ziel = _db(profil), os.path.join(self.ordner, "k.sqlite")
            shutil.copyfile(quelle, ziel)
            if os.path.exists(quelle + "-wal"):
                shutil.copyfile(quelle + "-wal", ziel + "-wal")
            self.db = sqlite3.connect(ziel)
            self.db.row_factory = sqlite3.Row
            self.db.text_factory = lambda b: b.decode("utf-8", "replace")
        except (OSError, sqlite3.Error):
            shutil.rmtree(self.ordner, ignore_errors=True)
            raise

    def __enter__(self):
        return self.db

    def __exit__(self, *_a):
        self.db.close()
        shutil.rmtree(self.ordner, ignore_errors=True)


def _zaehlen(f):
    try:
        with _Kopie(f.profil) as db:
            return sum(db.execute("SELECT count(DISTINCT id) FROM %s WHERE cal_id=?" % t, (f.kennung,)).fetchone()[0] for t in ("cal_events", "cal_todos"))
    except (OSError, sqlite3.Error):
        return 0


def _zeit(name, wert, zone, ganztags):
    """Mikrosekunden seit 1970 und Zone -> DTSTART-Zeile"""
    if wert is None:
        return ""
    d = datetime.datetime.fromtimestamp(0, ical.UTC) + datetime.timedelta(microseconds=int(wert))
    if ganztags:
        return ical.zeile_zeit(name, d.date())
    if zone == "floating":
        return "%s:%s" % (name, d.strftime("%Y%m%dT%H%M%S"))
    z = ical.zone(zone) if zone and zone != "UTC" else None
    return ical.zeile_zeit(name, d.astimezone(z) if z else d)


def _einzeilig(t):
    """Eine fertige iCalendar-Angabe aus der Datenbank, ohne dass sie mehr als sich selbst einschleppt"""
    zeilen = [z for z in ical.entfaltet((t or "").strip()) if z.strip()]
    return zeilen


def termine(f):
    """[(uid, [Stamm, Ausnahmen …])] eines lokalen Kalenders"""
    teile = []
    with _Kopie(f.profil) as db:
        def zu(tabelle, spalten="icalString"):
            aus = {}
            try:
                felder = {r[1] for r in db.execute("PRAGMA table_info(%s)" % tabelle)}
                rid = "recurrence_id" if "recurrence_id" in felder else "NULL"
                for r in db.execute("SELECT item_id, %s AS rid, %s FROM %s WHERE cal_id=?" % (rid, spalten, tabelle), (f.kennung,)):
                    aus.setdefault((r["item_id"], r["rid"]), []).append(tuple(r)[2:])
            except sqlite3.Error:
                pass
            return aus
        regeln, wecker, gaeste, eigen = zu("cal_recurrence"), zu("cal_alarms"), zu("cal_attendees"), zu("cal_properties", "key, value")
        for tabelle, art in (("cal_events", "VEVENT"), ("cal_todos", "VTODO")):
            try:
                reihen = db.execute("SELECT * FROM %s WHERE cal_id=?" % tabelle, (f.kennung,)).fetchall()
            except sqlite3.Error:
                continue
            for r in reihen:
                ganz, uid, rid = bool(r["flags"] & GANZTAGS), r["id"], r["recurrence_id"]
                z = ["BEGIN:" + art, "UID:" + ical.maskiert(uid), "SUMMARY:" + ical.maskiert(r["title"] or "")]
                if art == "VEVENT":
                    z += [_zeit("DTSTART", r["event_start"], r["event_start_tz"], ganz), _zeit("DTEND", r["event_end"], r["event_end_tz"], ganz)]
                else:
                    z += [_zeit("DTSTART", r["todo_entry"], r["todo_entry_tz"], False), _zeit("DUE", r["todo_due"], r["todo_due_tz"], False),
                          _zeit("COMPLETED", r["todo_completed"], "UTC", False)]
                    if r["todo_complete"]:
                        z.append("PERCENT-COMPLETE:%d" % int(r["todo_complete"]))
                if rid is not None:
                    z.append(_zeit("RECURRENCE-ID", rid, r["recurrence_id_tz"], bool(r["flags"] & 512) or ganz))
                else:
                    for (s,) in regeln.get((uid, None), []):
                        z += [x for x in _einzeilig(s) if x.upper().startswith(("RRULE", "EXDATE", "RDATE"))]
                if r["ical_status"]:
                    z.append("STATUS:" + re.sub(r"[^A-Z-]", "", r["ical_status"].upper()))
                if r["priority"]:
                    z.append("PRIORITY:%d" % int(r["priority"]))
                if r["privacy"]:
                    z.append("CLASS:" + re.sub(r"[^A-Z-]", "", r["privacy"].upper()))
                for k, w in eigen.get((uid, rid), []):
                    if isinstance(w, bytes):
                        w = w.decode("utf-8", "replace")
                    k, w = str(k).upper(), str(w)
                    if k in ("LOCATION", "DESCRIPTION"):
                        z.append("%s:%s" % (k, ical.maskiert(w)))
                    elif k == "CATEGORIES":
                        z += ["CATEGORIES:" + ical.maskiert(x.replace("\\", "")) for x in re.split(r"(?<!\\),", w) if x.strip()]
                    elif k in ("URL", "TRANSP", "SEQUENCE", "COLOR") and "\n" not in w:
                        z.append("%s:%s" % (k, w))
                for (s,) in gaeste.get((uid, rid), []):
                    z += [x for x in _einzeilig(s) if x.upper().startswith(("ATTENDEE", "ORGANIZER"))]
                for (s,) in wecker.get((uid, rid), []):
                    zeilen = _einzeilig(s)
                    if zeilen and zeilen[0] == "BEGIN:VALARM" and zeilen[-1] == "END:VALARM":
                        z += zeilen
                teile.append("\r\n".join([x for x in z if x] + ["END:" + art]))
    if not teile:
        return []
    return ical.eintraege("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n" + "\r\n".join(teile) + "\r\nEND:VCALENDAR\r\n")[0]


def datei(f):
    with open(urllib.parse.unquote(urllib.parse.urlsplit(f.uri).path), encoding="utf-8", errors="replace") as d:
        return ical.eintraege(d.read(60_000_000))[0]
