"""Termine und Aufgaben: iCalendar lesen, ändern, schreiben. Ohne GTK.

Termin   ein einzelnes Vorkommen, wie es die Ansichten zeigen
Entwurf  was der Editor bearbeitet (gilt auch für Aufgaben)
Geändert wird immer der vorhandene Eintrag: Was diese Oberfläche nicht kennt, bleibt erhalten."""
import datetime
import os
import re
import uuid
import zoneinfo

import gi
gi.require_version("ICalGLib", "3.0")
from gi.repository import ICalGLib as I  # noqa: E402

from .regel import Regel  # noqa: E402

P = I.PropertyKind
UTC = datetime.timezone.utc
EIN_TAG = datetime.timedelta(days=1)
_zonen = {}


def ortszone():
    """Die Zeitzone dieses Macs"""
    if "" not in _zonen:
        name = os.environ.get("TZ", "").lstrip(":")
        if not name:
            try:
                ziel = os.path.realpath("/etc/localtime")
                name = ziel.split("/zoneinfo/", 1)[1] if "/zoneinfo/" in ziel else ""
                name = re.sub(r"^(posix|right)/", "", name)
                if not name:
                    with open("/etc/timezone", encoding="utf-8") as d:
                        name = d.read().strip()
            except (OSError, IndexError):
                pass
        try:
            _zonen[""] = zoneinfo.ZoneInfo(name)
        except (ValueError, zoneinfo.ZoneInfoNotFoundError, OSError):
            _zonen[""] = zoneinfo.ZoneInfo("UTC")
    return _zonen[""]


def zone_vergessen():
    _zonen.pop("", None)


def zone(name):
    """ZoneInfo zu einer TZID, auch in den Schreibweisen anderer Programme; None, wenn unbekannt"""
    if not name:
        return None
    if name in _zonen:
        return _zonen[name]
    z = None
    teile = name.strip('"').split("/")
    for n in ([name] if len(teile) < 3 else []) + ["/".join(teile[-k:]) for k in (3, 2, 1) if len(teile) >= k]:
        try:
            z = zoneinfo.ZoneInfo(n)
            break
        except (ValueError, zoneinfo.ZoneInfoNotFoundError, OSError, IsADirectoryError):
            continue
    if z is None:
        b = I.Timezone.get_builtin_timezone(name) or I.Timezone.get_builtin_timezone_from_tzid(name)
        ort = b.get_location() if b else None
        if ort:
            try:
                z = zoneinfo.ZoneInfo(ort)
            except (ValueError, zoneinfo.ZoneInfoNotFoundError, OSError):
                pass
    _zonen[name] = z
    return z


def zu_python(t, tzid=None):
    """ICalTime -> date oder datetime mit Zone. Ohne Zone gilt die Ortszeit („überall um 8“)."""
    if t is None or t.is_null_time():
        return None
    d = t.get_date()
    if t.is_date():
        return datetime.date(d[0], d[1], d[2])
    u = t.get_time()
    n = datetime.datetime(d[0], d[1], d[2], u[0], u[1], min(u[2], 59))
    if t.is_utc():
        return n.replace(tzinfo=UTC)
    tzid = tzid or t.get_tzid()
    z = zone(tzid)
    if z is None and t.get_timezone() is not None:      # nur im Kalender beschriebene Zone
        return datetime.datetime.fromtimestamp(t.as_timet_with_zone(t.get_timezone()), UTC)
    return n.replace(tzinfo=z or ortszone())


def lokal(w):
    """in der Zeitzone dieses Macs"""
    return w.astimezone(ortszone()) if isinstance(w, datetime.datetime) else w


def mitternacht(tag):
    return datetime.datetime(tag.year, tag.month, tag.day, tzinfo=ortszone())


def maskiert(text):
    return (text or "").replace("\\", "\\\\").replace("\r\n", "\n").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")


def param(text):
    """Wert für einen Parameter wie CN: immer in Anführungszeichen, die selbst nicht vorkommen dürfen"""
    return '"%s"' % re.sub(r'["\r\n\x00-\x1f]', "'", text or "")


# ------------------------------------------------------------------ einzelne Angaben eines Eintrags
def props(comp, art):
    aus, p = [], comp.get_first_property(art)
    while p:
        aus.append(p)
        p = comp.get_next_property(art)
    return aus


def weg(comp, art):
    for p in props(comp, art):
        comp.remove_property(p)


def dazu(comp, zeile):
    p = I.Property.new_from_string(zeile)
    if p is None or p.isa() == P.NO_PROPERTY:
        raise ValueError(zeile)
    comp.add_property(p)
    return p


def setzen(comp, art, zeile):
    weg(comp, art)
    if zeile:
        dazu(comp, zeile)


def x_lesen(comp, name):
    for p in props(comp, P.X_PROPERTY):
        if (p.get_x_name() or "").upper() == name:
            return p.get_value_as_string() or ""
    return ""


def x_setzen(comp, name, wert, param_=""):
    for p in props(comp, P.X_PROPERTY):
        if (p.get_x_name() or "").upper() == name:
            comp.remove_property(p)
    if wert:
        dazu(comp, "%s%s:%s" % (name, param_, wert))


def unbekannt_lesen(comp, name):
    """COLOR und CONFERENCE sind neuer als manche libical-Fassung: notfalls aus dem Text lesen"""
    for z in entfaltet(comp.as_ical_string()):
        if z.upper().startswith(name + ":") or z.upper().startswith(name + ";"):
            return z.partition(":")[2] if ";" not in z.split(":")[0] else re.sub(r'^[^:"]*(?:"[^"]*"[^:"]*)*:', "", z)
        if z.startswith("BEGIN:VALARM"):
            break
    return ""


def entfaltet(text):
    return re.sub(r"\r?\n[ \t]", "", text or "").replace("\r\n", "\n").split("\n")


def wert(comp, art):
    p = comp.get_first_property(art)
    return p.get_value_as_string() if p else ""


def text_von(comp, holen):
    try:
        return getattr(comp, holen)() or ""
    except (TypeError, UnicodeDecodeError):
        return ""


def adresse(mailto):
    return re.sub(r"^mailto:", "", (mailto or "").strip(), flags=re.I).strip().lower()


VIDEO = re.compile(
    r"https://(?:[\w.-]+\.)?(?:zoom\.us/(?:j|my|s|w)/|zoom\.com/(?:j|my)/|meet\.google\.com/|teams\.microsoft\.com/(?:l/meetup-join|meet)/"
    r"|teams\.live\.com/meet/|webex\.com/|whereby\.com/|meet\.jit\.si/|gotomeet(?:ing)?\.(?:com|me)/|bluejeans\.com/|facetime\.apple\.com/join"
    r"|around\.co/|bbb\.[\w.-]+/|meet\.[\w.-]+/|jitsi\.[\w.-]+/|discord\.gg/|discord\.com/channels/)[^\s<>\"'\\)\]]*", re.I)
NETZ = re.compile(r"https?://[^\s<>\"'\\)\]]+", re.I)


def videolink(*texte):
    for t in texte:
        m = VIDEO.search(t or "")
        if m:
            return m.group(0).rstrip(".,;")
    return ""


FARBNAMEN = {"red": "#ff3b30", "orange": "#ff9500", "yellow": "#ffcc00", "green": "#34c759", "blue": "#007aff", "purple": "#af52de",
             "violet": "#af52de", "brown": "#a2845e", "pink": "#ff2d55", "teal": "#30b0c7", "turquoise": "#30b0c7",
             "gray": "#8e8e93", "grey": "#8e8e93", "black": "#1c1c1e", "indigo": "#5856d6", "crimson": "#dc143c",
             "royalblue": "#4169e1", "seagreen": "#2e8b57", "tomato": "#ff6347", "gold": "#ffd700", "magenta": "#ff00ff"}


def farbe_lesen(w):
    """#rrggbb aus dem, was andere Programme schreiben (auch #rrggbbaa und Namen)"""
    w = (w or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", w):
        return w[:7]
    return FARBNAMEN.get(w, "")


# ------------------------------------------------------------------ ein Vorkommen
class Termin:
    """Ein Vorkommen im Kalender. beginn/ende: datetime in Ortszeit, ganztags date; ende ist ausschließlich."""
    __slots__ = ("kal", "uid", "rid", "titel", "ort", "notiz", "url", "link", "beginn", "ende", "ganztags", "farbe", "status",
                 "frei", "privat", "serie", "ausnahme", "wecker", "gaeste", "antwort", "organisator", "reise", "kategorien",
                 "art", "erledigt", "prio", "faellig", "fortschritt", "seq")

    def __init__(self, **k):
        for s in self.__slots__:
            setattr(self, s, k.get(s))

    def kopie(self, **k):
        t = Termin(**{s: getattr(self, s) for s in self.__slots__})
        for s, w in k.items():
            setattr(t, s, w)
        return t

    @property
    def id(self):
        return "%s|%s|%s" % (self.kal, self.uid, self.rid or "")

    @property
    def erster_tag(self):
        return self.beginn if self.ganztags else self.beginn.date()

    @property
    def letzter_tag(self):
        """der letzte Tag, an dem der Termin zu sehen ist (einschließlich)"""
        if self.ganztags:
            return max(self.beginn, self.ende - EIN_TAG)
        e = self.ende
        if e > self.beginn and (e.hour, e.minute, e.second) == (0, 0, 0):
            return max(self.beginn.date(), e.date() - EIN_TAG)
        return e.date()

    @property
    def als_balken(self):
        """Im Kopf der Woche und als Balken im Monat: ganztags oder länger als ein Tag"""
        return self.ganztags or (self.ende - self.beginn) >= EIN_TAG

    @property
    def ordnung(self):
        b = mitternacht(self.beginn) if self.ganztags else self.beginn
        return (b, not self.ganztags, -(self.dauer_minuten), self.titel.casefold(), self.uid)

    @property
    def dauer_minuten(self):
        return int((self.ende - self.beginn).total_seconds() // 60)

    @property
    def vorbei(self):
        if self.ganztags:
            return self.ende <= datetime.date.today()
        return self.ende <= datetime.datetime.now(UTC)


GEMEINSAM = ("titel", "ort", "notiz", "url", "link", "farbe", "status", "frei", "privat", "wecker", "gaeste", "antwort",
             "organisator", "reise", "kategorien", "prio", "erledigt", "fortschritt", "seq")


def gemeinsames(comp, meine=()):
    """Alles, was für jedes Vorkommen einer Serie gleich ist"""
    notiz, ort = text_von(comp, "get_description"), text_von(comp, "get_location")
    url = wert(comp, P.URL_PROPERTY)
    status = wert(comp, P.STATUS_PROPERTY).upper()
    gaeste, antwort = [], ""
    meine = {m.lower() for m in meine if m}
    for p in props(comp, P.ATTENDEE_PROPERTY):
        mail = adresse(p.get_value_as_string())
        antwort_ = (p.get_parameter_as_string("PARTSTAT") or "NEEDS-ACTION").upper()
        gaeste.append((ohne_anfuehrung(p.get_parameter_as_string("CN")) or mail, mail, antwort_,
                       (p.get_parameter_as_string("CUTYPE") or "INDIVIDUAL").upper(),
                       (p.get_parameter_as_string("ROLE") or "REQ-PARTICIPANT").upper()))
        if mail in meine:
            antwort = antwort_
    o = comp.get_first_property(P.ORGANIZER_PROPERTY)
    organisator = (ohne_anfuehrung(o.get_parameter_as_string("CN")) or adresse(o.get_value_as_string()), adresse(o.get_value_as_string())) \
        if o else None
    ics = comp.as_ical_string() or ""
    farbe = farbe_lesen(unbekannt_lesen(comp, "COLOR")) if "COLOR" in ics else ""
    conf = unbekannt_lesen(comp, "CONFERENCE") if "\nCONFERENCE" in ics else ""
    reise = 0
    if "X-APPLE-TRAVEL-DURATION" in ics:
        reise = dauer_lesen(x_lesen(comp, "X-APPLE-TRAVEL-DURATION")) // 60
    prio = wert(comp, P.PRIORITY_PROPERTY)
    proz = wert(comp, P.PERCENTCOMPLETE_PROPERTY)
    klasse = wert(comp, P.CLASS_PROPERTY).upper()
    seq = wert(comp, P.SEQUENCE_PROPERTY)
    return dict(titel=" ".join(text_von(comp, "get_summary").split()), ort=ort.strip(), notiz=notiz, url=url,
                link=videolink(conf, x_lesen(comp, "X-GOOGLE-CONFERENCE") if "X-GOOGLE-CONFERENCE" in ics else "",
                               url, ort, notiz),
                farbe=farbe, status={"TENTATIVE": "vorlaeufig", "CANCELLED": "abgesagt"}.get(status, "fest"),
                erledigt=status == "COMPLETED" or bool(comp.get_first_property(P.COMPLETED_PROPERTY)),
                frei=wert(comp, P.TRANSP_PROPERTY).upper() == "TRANSPARENT", privat=klasse in ("PRIVATE", "CONFIDENTIAL"),
                wecker="BEGIN:VALARM" in ics, gaeste=tuple(gaeste), antwort=antwort, organisator=organisator, reise=reise,
                kategorien=tuple(k.strip() for p in props(comp, P.CATEGORIES_PROPERTY)
                                 for k in (p.get_value_as_string() or "").split(",") if k.strip()),
                prio=int(prio) if prio.isdigit() else 0, fortschritt=int(proz) if proz.isdigit() else 0,
                seq=int(seq) if seq.isdigit() else 0)


def ohne_anfuehrung(t):
    return (t or "").strip().strip('"').strip()


def anfang_ende(comp):
    b = zu_python(comp.get_dtstart())
    e = None
    if comp.get_first_property(P.DTEND_PROPERTY):
        e = zu_python(comp.get_dtend())
    elif comp.get_first_property(P.DURATION_PROPERTY):
        sek = comp.get_duration().as_int()
        if isinstance(b, datetime.datetime):
            e = (b.astimezone(UTC) + datetime.timedelta(seconds=sek)).astimezone(b.tzinfo)
        elif b:
            e = b + datetime.timedelta(days=max(1, sek // 86400))
    if b is None:
        return None, None
    if e is None or isinstance(e, datetime.datetime) != isinstance(b, datetime.datetime) or e < b:
        e = b if isinstance(b, datetime.datetime) else b + EIN_TAG
    if not isinstance(b, datetime.datetime) and e <= b:
        e = b + EIN_TAG
    return b, e


def rid_text(comp):
    """Kennung des Vorkommens (RECURRENCE-ID), "" beim Stammeintrag"""
    p = comp.get_first_property(P.RECURRENCEID_PROPERTY)
    return p.get_value_as_string() if p else ""


def rid_zeit(comp):
    return zu_python(comp.get_recurrenceid()) if comp.get_first_property(P.RECURRENCEID_PROPERTY) else None


# ------------------------------------------------------------------ Dauern und Erinnerungen
def dauer_lesen(t):
    """-PT15M -> -900 Sekunden"""
    m = re.fullmatch(r"([+-]?)P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", (t or "").strip().upper())
    if not m:
        return 0
    w, d, h, mi, s = (int(x or 0) for x in m.groups()[1:])
    return (-1 if m.group(1) == "-" else 1) * (((w * 7 + d) * 24 + h) * 3600 + mi * 60 + s)


def dauer_schreiben(sek):
    v, sek = ("-" if sek < 0 else ""), abs(int(sek))
    t, r = divmod(sek, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    z = "".join("%d%s" % (n, b) for n, b in ((h, "H"), (m, "M"), (s, "S")) if n)
    return v + "P" + ("%dD" % t if t else "") + ("T" + z if z else "" if t else "T0S")


def wecker_lesen(comp):
    """[(Art, Wert, Roh)]: ("vor", Minuten vor Beginn), ("zeit", datetime), ("ende", Minuten); Roh = VALARM als Text"""
    aus = []
    a = comp.get_first_component(I.ComponentKind.VALARM_COMPONENT)
    while a:
        roh = a.as_ical_string()
        t = a.get_first_property(P.TRIGGER_PROPERTY)
        aktion = wert(a, P.ACTION_PROPERTY).upper()
        w = t.get_value_as_string() if t else ""
        if aktion == "NONE" or "X-APPLE-DEFAULT-ALARM:TRUE" in roh.upper() and w.startswith("1976"):
            pass        # Apples Platzhalter „keine Erinnerung“
        elif w[:1] in "+-P" and w:
            bezug = (t.get_parameter_as_string("RELATED") or "START").upper()
            aus.append(("ende" if bezug == "END" else "vor", -dauer_lesen(w) // 60, roh))
        elif w:
            try:
                aus.append(("zeit", datetime.datetime.strptime(w.rstrip("Z"), "%Y%m%dT%H%M%S").replace(tzinfo=UTC), roh))
            except ValueError:
                pass
        a = comp.get_next_component(I.ComponentKind.VALARM_COMPONENT)
    return aus


def wecker_schreiben(comp, liste, titel):
    a = comp.get_first_component(I.ComponentKind.VALARM_COMPONENT)
    alle = []
    while a:
        alle.append(a)
        a = comp.get_next_component(I.ComponentKind.VALARM_COMPONENT)
    for a in alle:
        comp.remove_component(a)
    for art, w, roh in liste:
        if not roh:
            trig = "TRIGGER;VALUE=DATE-TIME:" + w.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ") if art == "zeit" else \
                "TRIGGER%s:%s" % (";RELATED=END" if art == "ende" else "", dauer_schreiben(-w * 60))
            roh = "BEGIN:VALARM\r\nACTION:DISPLAY\r\n%s\r\nDESCRIPTION:%s\r\nX-WR-ALARMUID:%s\r\nEND:VALARM\r\n" % (
                trig, maskiert(titel) or "-", str(uuid.uuid4()).upper())
        n = I.Component.new_from_string(roh)
        if n:
            comp.add_component(n)


# ------------------------------------------------------------------ was der Editor bearbeitet
class Entwurf:
    FELDER = ("titel", "ort", "notiz", "url", "ganztags", "beginn", "ende", "kal", "regel", "wecker", "gaeste", "frei", "privat",
              "status", "farbe", "reise", "kategorien", "prio", "erledigt", "faellig", "art")

    def __init__(self, **k):
        self.titel = self.ort = self.notiz = self.url = self.farbe = ""
        self.ganztags = self.frei = self.privat = self.erledigt = False
        self.beginn = self.ende = self.regel = self.kal = self.faellig = None
        self.wecker, self.gaeste, self.kategorien = [], [], []
        self.status, self.reise, self.prio, self.art = "fest", 0, 0, "termin"
        for a, b in k.items():
            setattr(self, a, b)

    def kopie(self):
        n = Entwurf(**{f: getattr(self, f) for f in self.FELDER})
        n.wecker, n.gaeste, n.kategorien = list(self.wecker), list(self.gaeste), list(self.kategorien)
        n.regel = self.regel.kopie() if self.regel else None
        return n

    def unterschiede(self, alt):
        return {f for f in self.FELDER if getattr(self, f) != getattr(alt, f)}


def lesen(comp, vorkommen=None):
    """Entwurf aus einem Eintrag; beginn/ende vom gezeigten Vorkommen, falls eines gegeben ist"""
    g = gemeinsames(comp)
    e = Entwurf(**{k: g[k] for k in ("titel", "ort", "notiz", "url", "farbe", "frei", "privat", "status", "reise", "prio", "erledigt")})
    e.kategorien = list(g["kategorien"])
    e.gaeste = [list(x) for x in g["gaeste"]]
    e.wecker = wecker_lesen(comp)
    r = comp.get_first_property(P.RRULE_PROPERTY)
    e.regel = Regel.lesen(r.get_value_as_string()) if r else None
    if comp.isa() == I.ComponentKind.VTODO_COMPONENT:
        e.art = "aufgabe"
        e.faellig = zu_python(comp.get_due()) if comp.get_first_property(P.DUE_PROPERTY) else None
        e.ganztags = e.faellig is not None and not isinstance(e.faellig, datetime.datetime)
        e.beginn = zu_python(comp.get_dtstart()) if comp.get_first_property(P.DTSTART_PROPERTY) else None
        return e
    e.beginn, e.ende = anfang_ende(comp)
    if vorkommen is not None:
        z = e.beginn.tzinfo if isinstance(e.beginn, datetime.datetime) else None
        e.beginn, e.ende = vorkommen.beginn, vorkommen.ende
        if z is not None and isinstance(e.beginn, datetime.datetime):
            e.beginn, e.ende = e.beginn.astimezone(z), e.ende.astimezone(z)
    e.ganztags = not isinstance(e.beginn, datetime.datetime)
    return e


def zeile_zeit(name, w):
    """DTSTART;TZID=Europe/Vienna:20261230T150000"""
    if not isinstance(w, datetime.datetime):
        return "%s;VALUE=DATE:%s" % (name, w.strftime("%Y%m%d"))
    schluessel = getattr(w.tzinfo, "key", None)
    if w.tzinfo is UTC or schluessel in ("UTC", "Etc/UTC") or schluessel is None:
        return "%s:%s" % (name, w.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ"))
    return "%s;TZID=%s:%s" % (name, schluessel, w.strftime("%Y%m%dT%H%M%S"))


def anwenden(comp, neu, alt=None, ich=None):
    """Schreibt die Unterschiede zwischen alt und neu in den Eintrag (alt=None: alles)."""
    anders = neu.unterschiede(alt) if alt is not None else set(Entwurf.FELDER)
    aufgabe = neu.art == "aufgabe"
    if "titel" in anders:
        setzen(comp, P.SUMMARY_PROPERTY, "SUMMARY:" + maskiert(neu.titel))
    if "ort" in anders:
        setzen(comp, P.LOCATION_PROPERTY, "LOCATION:" + maskiert(neu.ort) if neu.ort else "")
        x_setzen(comp, "X-APPLE-STRUCTURED-LOCATION", "")       # gehört zur alten Adresse
    if "notiz" in anders:
        setzen(comp, P.DESCRIPTION_PROPERTY, "DESCRIPTION:" + maskiert(neu.notiz) if neu.notiz else "")
        x_setzen(comp, "X-ALT-DESC", "")
    if "url" in anders:
        setzen(comp, P.URL_PROPERTY, "URL;VALUE=URI:" + re.sub(r"\s", "", neu.url) if neu.url.strip() else "")
    if aufgabe:
        if "faellig" in anders:
            setzen(comp, P.DUE_PROPERTY, zeile_zeit("DUE", neu.faellig) if neu.faellig else "")
            b = comp.get_first_property(P.DTSTART_PROPERTY)
            if b and (not neu.faellig or neu.regel is None):
                comp.remove_property(b)
        if neu.regel and neu.faellig:       # Serien brauchen einen Anfang
            setzen(comp, P.DTSTART_PROPERTY, zeile_zeit("DTSTART", neu.faellig))
        if "erledigt" in anders:
            erledigen(comp, neu.erledigt)
        if "prio" in anders:
            setzen(comp, P.PRIORITY_PROPERTY, "PRIORITY:%d" % neu.prio if neu.prio else "")
    elif anders & {"beginn", "ende", "ganztags"}:
        setzen(comp, P.DTSTART_PROPERTY, zeile_zeit("DTSTART", neu.beginn))
        weg(comp, P.DURATION_PROPERTY)
        setzen(comp, P.DTEND_PROPERTY, zeile_zeit("DTEND", neu.ende))
    if "regel" in anders:
        if neu.regel and isinstance(neu.regel.bis, datetime.date) and not isinstance(neu.regel.bis, datetime.datetime) \
                and isinstance(neu.beginn or neu.faellig, datetime.datetime):
            n = neu.regel.kopie()           # bei Uhrzeiten verlangt der Standard UNTIL in UTC
            n.bis = (mitternacht(n.bis) + EIN_TAG - datetime.timedelta(seconds=1)).astimezone(UTC).replace(tzinfo=None)
        else:
            n = neu.regel
        setzen(comp, P.RRULE_PROPERTY, "RRULE:" + n.schreiben() if n else "")
        if not n:
            weg(comp, P.EXDATE_PROPERTY)
            weg(comp, P.RDATE_PROPERTY)
    if "wecker" in anders:
        wecker_schreiben(comp, neu.wecker, neu.titel)
    if "frei" in anders and not aufgabe:
        setzen(comp, P.TRANSP_PROPERTY, "TRANSP:" + ("TRANSPARENT" if neu.frei else "OPAQUE"))
    if "privat" in anders:
        setzen(comp, P.CLASS_PROPERTY, "CLASS:PRIVATE" if neu.privat else ("CLASS:PUBLIC" if alt and alt.privat else ""))
    if "status" in anders and not aufgabe:
        setzen(comp, P.STATUS_PROPERTY, {"vorlaeufig": "STATUS:TENTATIVE", "abgesagt": "STATUS:CANCELLED"}.get(
            neu.status, "STATUS:CONFIRMED"))
    if "farbe" in anders:
        farbe_schreiben(comp, neu.farbe)
    if "reise" in anders:
        x_setzen(comp, "X-APPLE-TRAVEL-DURATION", dauer_schreiben(neu.reise * 60) if neu.reise else "", ";VALUE=DURATION")
    if "kategorien" in anders:
        weg(comp, P.CATEGORIES_PROPERTY)
        for k in neu.kategorien:
            dazu(comp, "CATEGORIES:" + maskiert(k.replace(",", " ")))
    if "gaeste" in anders:
        gaeste_schreiben(comp, neu.gaeste, ich)


def farbe_schreiben(comp, farbe):
    for art in (getattr(P, "COLOR_PROPERTY", None),):
        if art is not None:
            weg(comp, art)
    if farbe:
        dazu(comp, "COLOR:" + farbe)


def erledigen(comp, ja):
    weg(comp, P.COMPLETED_PROPERTY)
    setzen(comp, P.STATUS_PROPERTY, "STATUS:" + ("COMPLETED" if ja else "NEEDS-ACTION"))
    setzen(comp, P.PERCENTCOMPLETE_PROPERTY, "PERCENT-COMPLETE:100" if ja else "")
    if ja:
        dazu(comp, "COMPLETED:" + datetime.datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))


def gaeste_schreiben(comp, gaeste, ich):
    """gaeste: [name, mail, antwort, art, rolle]. Wer schon drinsteht, behält alle Angaben."""
    da = {adresse(p.get_value_as_string()): p for p in props(comp, P.ATTENDEE_PROPERTY)}
    soll = {g[1].lower() for g in gaeste}
    for mail, p in da.items():
        if mail not in soll:
            comp.remove_property(p)
    if not gaeste:
        weg(comp, P.ORGANIZER_PROPERTY)
        return
    if ich and not comp.get_first_property(P.ORGANIZER_PROPERTY):
        dazu(comp, "ORGANIZER;CN=%s:mailto:%s" % (param(ich[0]), ich[1]))
        if ich[1].lower() not in da and ich[1].lower() not in soll:
            dazu(comp, "ATTENDEE;CN=%s;PARTSTAT=ACCEPTED;ROLE=CHAIR:mailto:%s" % (param(ich[0]), ich[1]))
    for name, mail, antwort, _art, rolle in gaeste:
        if mail.lower() not in da and re.fullmatch(r"[^\s@<>\"]+@[^\s@<>\"]+", mail):
            dazu(comp, "ATTENDEE;CN=%s;CUTYPE=INDIVIDUAL;PARTSTAT=%s;ROLE=%s;RSVP=TRUE:mailto:%s" % (
                param(name), antwort or "NEEDS-ACTION", rolle or "REQ-PARTICIPANT", mail))


def antworten(comp, meine, antwort):
    """Zu- oder absagen: PARTSTAT bei den eigenen Adressen; sagt, ob ich eingeladen bin"""
    meine = {m.lower() for m in meine if m}
    treffer = False
    for p in props(comp, P.ATTENDEE_PROPERTY):
        if adresse(p.get_value_as_string()) in meine:
            p.set_parameter_from_string("PARTSTAT", antwort)
            p.remove_parameter_by_name("RSVP")
            treffer = True
    return treffer


# ------------------------------------------------------------------ ganze Einträge
def aus_text(ics):
    c = I.Component.new_from_string(ics)
    if c is None:
        raise ValueError("ics")
    return c


def klon(comp):
    return aus_text(comp.as_ical_string())


def neue_uid():
    return str(uuid.uuid4()).upper()


def neuer(entwurf, ich=None):
    art = "VTODO" if entwurf.art == "aufgabe" else "VEVENT"
    jetzt = datetime.datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    c = aus_text("BEGIN:%s\r\nUID:%s\r\nDTSTAMP:%s\r\nCREATED:%s\r\nSEQUENCE:0\r\nEND:%s\r\n" % (art, neue_uid(), jetzt, jetzt, art))
    leer = Entwurf(art=entwurf.art)
    leer.beginn = leer.ende = leer.titel = None
    anwenden(c, entwurf, leer, ich)
    return c


def hoeher(comp):
    """SEQUENCE erhöhen, damit Eingeladene die Änderung als neuer erkennen"""
    s = wert(comp, P.SEQUENCE_PROPERTY)
    setzen(comp, P.SEQUENCE_PROPERTY, "SEQUENCE:%d" % ((int(s) if s.isdigit() else 0) + 1))


def eintraege(text):
    """Alle VEVENT/VTODO einer .ics-Datei als [(uid, [Stamm, Ausnahmen...])] und der Name des Kalenders"""
    wurzel = I.Parser.parse_string(text)
    if wurzel is None:
        raise ValueError("ics")
    gruppen, name, methode, zonen = {}, "", "", []

    def sammeln(c):
        nonlocal name, methode
        art = c.isa()
        if art in (I.ComponentKind.VEVENT_COMPONENT, I.ComponentKind.VTODO_COMPONENT):
            if not c.get_uid():
                dazu(c, "UID:" + neue_uid())
            if art == I.ComponentKind.VEVENT_COMPONENT and not c.get_first_property(P.DTSTART_PROPERTY):
                return
            gruppen.setdefault(c.get_uid(), []).append(c)
            return
        if art == I.ComponentKind.VTIMEZONE_COMPONENT:
            zonen.append(c)
            return
        if art == I.ComponentKind.VCALENDAR_COMPONENT:
            name = name or x_lesen(c, "X-WR-CALNAME").replace("\\,", ",")
            methode = methode or wert(c, P.METHOD_PROPERTY).upper()
        k = c.get_first_component(I.ComponentKind.ANY_COMPONENT)
        while k:
            sammeln(k)
            k = c.get_next_component(I.ComponentKind.ANY_COMPONENT)
    sammeln(wurzel)
    aus = []
    for uid, cs in gruppen.items():
        cs = [klon(c) for c in cs]
        cs.sort(key=lambda c: rid_text(c))
        aus.append((uid, cs))
    return aus, name, methode, zonen


def zusammen(comps, methode=None, name=None):
    """Ein vollständiger Kalender (zum Exportieren, Mailen, Teilen) samt den benutzten Zeitzonen"""
    kopf = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//boskoop//Kalender//DE\r\nCALSCALE:GREGORIAN\r\n"
    if methode:
        kopf += "METHOD:%s\r\n" % methode
    if name:
        kopf += "X-WR-CALNAME:%s\r\n" % maskiert(name)
    rumpf = "".join(ohne_spuren(c.as_ical_string()) for c in comps)
    zonen = ""
    for tzid in sorted(set(re.findall(r";TZID=\"?([^:;\"\r\n]+)", re.sub(r"\r?\n[ \t]", "", rumpf)))):
        b = I.Timezone.get_builtin_timezone(tzid) or I.Timezone.get_builtin_timezone_from_tzid(tzid)
        if b and b.get_component():
            t = b.get_component().as_ical_string()
            zonen += re.sub(r"\r?\nTZID:[^\r\n]*(\r?\n[ \t][^\r\n]*)*", lambda _m, z=tzid: "\r\nTZID:" + z, t, count=1)
    return (kopf + zonen + rumpf + "END:VCALENDAR\r\n").replace("\r\n", "\n").replace("\n", "\r\n")


def ohne_spuren(ics):
    """ohne die internen Notizen des Abgleichdienstes"""
    ics = re.sub(r"(?m)^X-EVOLUTION-(?:CALDAV|EWS|M365)[^\r\n]*(?:\r?\n[ \t][^\r\n]*)*\r?\n", "", ics)
    return re.sub(r";X-EVOLUTION-ENDDATE=[0-9TZ]+", "", re.sub(r"\r?\n[ \t]", "", ics)) if "X-EVOLUTION-ENDDATE" in ics else ics


# ------------------------------------------------------------------ Serien
def regel_iterator(comp):
    r = comp.get_first_property(P.RRULE_PROPERTY)
    return I.RecurIterator.new(r.get_rrule(), comp.get_dtstart()) if r else None


def vorkommen_vor(comp, zeit, grenze=5000):
    """Wie viele Vorkommen der Regel liegen vor diesem Zeitpunkt? (für COUNT beim Teilen einer Serie)"""
    it, n = regel_iterator(comp), 0
    tz = wert_tzid(comp)
    while it and n < grenze:
        t = it.next()
        if t is None or t.is_null_time():
            break
        w = zu_python(t, tz)
        if vergleich(w) >= vergleich(zeit):
            break
        n += 1
    return n


def wert_tzid(comp):
    p = comp.get_first_property(P.DTSTART_PROPERTY)
    return ohne_anfuehrung(p.get_parameter_as_string("TZID")) if p else None


def vergleich(w):
    return w.astimezone(UTC) if isinstance(w, datetime.datetime) else mitternacht(w).astimezone(UTC)


def ausnahmen_verschieben(comp, delta):
    """EXDATE und RDATE wandern mit, wenn die ganze Serie rückt"""
    for art, name in ((P.EXDATE_PROPERTY, "EXDATE"), (P.RDATE_PROPERTY, "RDATE")):
        for p in props(comp, art):
            tz = ohne_anfuehrung(p.get_parameter_as_string("TZID"))
            neu = []
            for w in (p.get_value_as_string() or "").split(","):
                w = w.strip()
                try:
                    if "/" in w:
                        raise ValueError
                    if len(w) == 8:
                        neu.append((datetime.datetime.strptime(w, "%Y%m%d") + delta).date())
                    elif w.endswith("Z"):
                        # über die Sommerzeit hinweg gilt die Ortszeit des Termins
                        z = zone(wert_tzid(comp)) or UTC
                        o = datetime.datetime.strptime(w, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC).astimezone(z)
                        neu.append(plus(o, delta).astimezone(UTC))
                    else:
                        z = zone(tz) or ortszone()
                        neu.append(plus(datetime.datetime.strptime(w, "%Y%m%dT%H%M%S").replace(tzinfo=z), delta))
                except ValueError:
                    neu = None
                    break
            if neu:
                comp.remove_property(p)
                for n in neu:
                    dazu(comp, zeile_zeit(name, n))


def plus(w, delta):
    """Verschiebt nach der Wanduhr: 9 Uhr bleibt 9 Uhr, auch über die Zeitumstellung"""
    if isinstance(w, datetime.datetime):
        return (w.replace(tzinfo=None) + delta).replace(tzinfo=w.tzinfo)
    return w + datetime.timedelta(days=round(delta.total_seconds() / 86400))
