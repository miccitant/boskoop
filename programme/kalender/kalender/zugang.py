"""Konten und Abos einrichten, ohne Oberfläche: Server erraten, Zugang prüfen, Quelle anlegen. Alles für Nebenfäden."""
import json
import os
import re
import ssl
import threading
import urllib.error
import urllib.parse
import urllib.request

import gi
gi.require_version("EDataServer", "1.2")
from gi.repository import EDataServer as E, Gio, GLib  # noqa: E402

from . import ical  # noqa: E402
from .text import _  # noqa: E402

ICLOUD = ("https://caldav.icloud.com/", "https://contacts.icloud.com/")
APPLE_SEITE = "https://account.apple.com/account/manage"
MICROSOFT_MODUL = "/usr/lib/evolution-data-server/registry-modules/module-microsoft365-backend.so"
GEDULD = 45             # Sekunden, bis eine Anmeldung ohne Antwort aufgegeben wird
WER = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Kalender"}

# Mailadresse -> (Kalender, Kontakte). Bei allen anderen fragt server_raten() das Netz.
ANBIETER = (
    (r"(icloud|me|mac)\.com", ICLOUD),
    (r"gmx\.(com|de|co\.uk|es|fr)", ("https://caldav.gmx.%s", "https://carddav.gmx.%s")),
    (r"gmx\.\w+", ("https://caldav.gmx.net", "https://carddav.gmx.net")),
    (r"web\.de", ("https://caldav.web.de", "https://carddav.web.de")),
    (r"posteo\.\w+", ("https://posteo.de:8443/", "https://posteo.de:8843/")),
    (r"mailbox\.org", ("https://dav.mailbox.org/", "https://dav.mailbox.org/")),
    (r"fastmail\.\w+", ("https://caldav.fastmail.com/", "https://carddav.fastmail.com/")),
    (r"(yahoo|ymail)\.[\w.]+", ("https://caldav.calendar.yahoo.com/", "https://carddav.address.yahoo.com/")),
    (r"(ik\.me|infomaniak\.com)", ("https://sync.infomaniak.com/", "https://sync.infomaniak.com/")),
)
GOOGLE_ADRESSEN = r"(gmail|googlemail)\.com"
MICROSOFT_ADRESSEN = r"(outlook|hotmail|live|msn)\.[\w.]+"


class Zugangsfehler(Exception):
    """art: passwort, zertifikat, netz, server"""

    def __init__(self, art, text):
        super().__init__(text)
        self.art, self.message = art, text


def sauber(adresse):
    """Was jemand als Serveradresse tippt -> vollständige Adresse"""
    a = adresse.strip()
    if not a:
        return ""
    a = re.sub(r"^(webcals?|caldavs?|carddavs?)://", "https://", a, flags=re.I)
    if not re.match(r"https?://", a, re.I):
        a = "https://" + a
    return a


def bekannt(mail):
    """(Kalender, Kontakte) zu einer Mailadresse bei einem bekannten Anbieter, "google", "microsoft" oder None"""
    ort = mail.rpartition("@")[2].strip().lower()
    if re.fullmatch(GOOGLE_ADRESSEN, ort):
        return "google"
    if re.fullmatch(MICROSOFT_ADRESSEN, ort):
        return "microsoft"
    for muster, ziele in ANBIETER:
        m = re.fullmatch(muster, ort)
        if m:
            return tuple(z % m.group(1) if "%s" in z else z for z in ziele)
    return None


def server_raten(mail):
    """Adressen, unter denen der Anbieter dieser Mailadresse seinen Kalender haben könnte (RFC 6764)"""
    b = bekannt(mail)
    if isinstance(b, tuple):
        return [b]
    ort = mail.rpartition("@")[2].strip().lower()
    aus = []
    try:
        for z in Gio.Resolver.get_default().lookup_service("caldavs", "tcp", ort, None):
            if z.get_hostname().strip("."):
                u = "https://%s%s/" % (z.get_hostname().rstrip("."), "" if z.get_port() == 443 else ":%d" % z.get_port())
                aus.append((u, u))
    except GLib.Error:
        pass
    return aus + [("https://%s/" % ort,) * 2, ("https://caldav.%s/" % ort, "https://carddav.%s/" % ort)]


# ==================================================================== CalDAV
def _uri(url):
    """SCHEME_NORMALIZE setzt den üblichen Anschluss ein. Ohne ihn macht EDS aus „https://caldav.icloud.com/“ den
    Anschluss 0, und die Anmeldung wartet, bis das Netz aufgibt."""
    return GLib.Uri.parse(url, GLib.UriFlags.PARSE_RELAXED | GLib.UriFlags.ENCODED | GLib.UriFlags.SCHEME_NORMALIZE)


def _probe(url, nutzer, quelle=None):
    q = quelle or E.Source.new(None, None)
    w = q.get_extension("WebDAV Backend")
    w.set_uri(_uri(url))
    a = q.get_extension("Authentication")
    a.set_user(nutzer)
    a.set_host(urllib.parse.urlsplit(url).hostname or "")
    a.set_method("plain/password")
    return q


def pruefen(url, nutzer, wort, vertrauen=None):
    """Anmelden und nachsehen, was da ist: {"termine": n, "aufgaben": n, "url": …}. Zugangsfehler, wenn es nicht geht."""
    try:
        return _pruefen(sauber(url), nutzer, wort, vertrauen)
    except Zugangsfehler as f:
        # im eigenen Netz sprechen viele Server nur http
        if f.art in ("zertifikat", "netz") and "://" not in url and _hier(urllib.parse.urlsplit(sauber(url)).hostname or ""):
            try:
                return _pruefen("http://" + url.strip(), nutzer, wort, None)
            except Zugangsfehler as g:
                if g.art == "passwort":
                    raise g from None
        raise


def _pruefen(url, nutzer, wort, vertrauen):
    t = urllib.parse.urlsplit(url)
    if not t.hostname:
        raise Zugangsfehler("server", _("Das ist keine gültige Adresse."))
    if t.scheme == "http" and not _hier(t.hostname):
        raise Zugangsfehler("server", _("Diese Adresse ist nicht verschlüsselt (http). Das Passwort wäre unterwegs lesbar. Nimm die Adresse mit https."))
    basis = "%s://%s" % (t.scheme, t.netloc)
    wege = [url]
    if t.path in ("", "/"):
        wege += [basis + "/remote.php/dav/", basis + "/caldav/", basis + "/caldav.php/", basis + "/dav/"]
    letzter = None
    for u in wege:
        q = _probe(u, nutzer)
        if vertrauen:
            vertrauen_setzen(q, t.hostname, vertrauen)
        c = E.NamedParameters.new()
        c.set("username", nutzer)
        c.set("password", wort)
        halt = Gio.Cancellable()
        uhr = threading.Timer(GEDULD, halt.cancel)
        uhr.daemon = True
        uhr.start()
        try:
            _ok, _pem, _fl, funde, adressen = E.webdav_discover_sources_sync(
                q, None, E.WebDAVDiscoverSupports.EVENTS | E.WebDAVDiscoverSupports.TASKS, c, halt)
        except GLib.Error as f:
            z = Zugangsfehler("netz", _("Der Server antwortet nicht.")) if halt.is_cancelled() else _deuten(f)
            if z.art in ("passwort", "zertifikat", "netz"):
                raise z from None
            letzter = letzter or z
            continue
        finally:
            uhr.cancel()
        n = {"termine": 0, "aufgaben": 0, "url": u, "adressen": list(adressen or [])}
        for x in funde or []:
            n["termine"] += bool(x.supports & E.WebDAVDiscoverSupports.EVENTS)
            n["aufgaben"] += bool(x.supports & E.WebDAVDiscoverSupports.TASKS)
        if n["termine"] or n["aufgaben"]:
            return n
        letzter = Zugangsfehler("server", _("Die Anmeldung klappt, aber hier ist kein Kalender. Stimmt die Adresse?"))
    raise letzter or Zugangsfehler("server", _("Unter dieser Adresse antwortet kein Kalenderserver."))


def _hier(host):
    """Rechner im eigenen Netz: da ist http üblich"""
    return host == "localhost" or host.endswith((".local", ".lan", ".fritz.box", ".home.arpa")) or \
        bool(re.match(r"(127|10|192\.168|172\.(1[6-9]|2\d|3[01]))\.", host))


def _deuten(f):
    """Fehler des Dienstes -> verständlicher Satz"""
    m = f.message or ""
    if f.matches(Gio.resolver_error_quark(), Gio.ResolverError.NOT_FOUND) or f.matches(Gio.resolver_error_quark(), Gio.ResolverError.TEMPORARY_FAILURE):
        return Zugangsfehler("netz", _("Der Server ist nicht zu finden. Stimmt die Adresse, und ist das Internet da?"))
    if f.domain == "g-tls-error-quark" or "certificate" in m.lower() or "zertifikat" in m.lower() or (
            f.domain == "e-soup-session-error-quark" and f.code == 6):
        return Zugangsfehler("zertifikat", _("Der Server weist sich mit einem unbekannten Zertifikat aus."))
    if f.domain == "e-soup-session-error-quark" and f.code in (401, 403) or re.search(r"\b40[13]\b|Unauthori[sz]ed|Forbidden", m):
        return Zugangsfehler("passwort", _("Benutzername oder Passwort stimmen nicht."))
    if f.domain in ("g-io-error-quark", "g-resolver-error-quark"):
        return Zugangsfehler("netz", _("Der Server antwortet nicht.") + (" " + m if m else ""))
    return Zugangsfehler("server", _("Unter dieser Adresse antwortet kein Kalenderserver."))


def zertifikat(url):
    t = urllib.parse.urlsplit(sauber(url))
    return ssl.get_server_certificate((t.hostname, t.port or 443), timeout=15)


def fingerabdruck(pem):
    import hashlib
    h = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper()
    return " ".join(h[i:i + 4] for i in range(0, len(h), 4))


def vertrauen_setzen(quelle, host, pem):
    quelle.get_extension("WebDAV Backend").update_ssl_trust(host, Gio.TlsCertificate.new_from_pem(pem, -1), E.TrustPromptResponse.ACCEPT)


def konto_anlegen(registry, name, nutzer, wort, kalender_url, kontakte_url="", kontakte=True, vertrauen=None):
    """CalDAV-Konto (auch iCloud, Nextcloud): Kennung des Kontos. Kalender und Listen erscheinen danach von selbst."""
    q = E.Source.new(None, None)
    q.set_display_name(name)
    c = q.get_extension("Collection")
    c.set_backend_name("webdav")
    c.set_identity(nutzer)
    c.set_calendar_url(sauber(kalender_url))
    c.set_contacts_url(sauber(kontakte_url) if kontakte else "")
    c.set_calendar_enabled(True)
    c.set_contacts_enabled(bool(kontakte and kontakte_url))
    c.set_mail_enabled(False)
    a = q.get_extension("Authentication")
    a.set_user(nutzer)
    a.set_host(urllib.parse.urlsplit(sauber(kalender_url)).hostname or "")
    a.set_method("plain/password")
    if vertrauen:
        vertrauen_setzen(q, urllib.parse.urlsplit(sauber(kalender_url)).hostname, vertrauen)
    q.store_password_sync(wort, True, None)
    registry.commit_source_sync(q, None)
    return q.get_uid()


def vorhanden(registry, nutzer, url):
    """Gibt es dieses Konto schon? (Quelle oder None)"""
    host = urllib.parse.urlsplit(sauber(url)).hostname
    for q in registry.list_sources("Collection"):
        c = q.get_extension("Collection")
        if (c.get_identity() or "").casefold() == nutzer.casefold() and urllib.parse.urlsplit(c.get_calendar_url() or "").hostname == host:
            return q
    return None


# ==================================================================== Anmeldung im Browser oder Anmeldefenster
def oauth_anlegen(registry, art, mail):
    """Konto für Microsoft oder Google; die Anmeldung selbst folgt im Anmeldefenster des Dienstes"""
    q = E.Source.new(None, None)
    q.set_display_name(mail)
    c = q.get_extension("Collection")
    c.set_backend_name({"microsoft": "microsoft365", "google": "google"}[art])
    c.set_identity(mail)
    c.set_calendar_enabled(True)
    c.set_contacts_enabled(True)
    c.set_mail_enabled(False)
    a = q.get_extension("Authentication")
    a.set_user(mail)
    if art == "microsoft":
        a.set_host("graph.microsoft.com")
        a.set_port(442)             # so erkennt das Modul seine eigenen Konten
        a.set_method("Microsoft365")
    else:
        a.set_host("www.google.com")
        a.set_method("Google")
    registry.commit_source_sync(q, None)
    return q.get_uid()


def _post(url, daten=None, zeit=15):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(daten or {}).encode(), method="POST", headers=dict(WER, Accept="application/json"))
    with urllib.request.urlopen(r, timeout=zeit) as a:
        return json.loads(a.read(200_000))


def nextcloud_beginnen(adresse):
    """Anmeldung im Browser (Login Flow v2): (Anmeldeseite, Abfrage-Adresse, Schlüssel)"""
    u = sauber(adresse)
    t = urllib.parse.urlsplit(u)
    if t.scheme == "http" and not _hier(t.hostname or ""):
        u = "https" + u[4:]
    u = re.sub(r"/(index\.php|remote\.php|apps|login)(/.*)?$", "", u.rstrip("/"))
    try:
        d = _post(u + "/index.php/login/v2")
        login, ende, wort = d["login"], d["poll"]["endpoint"], d["poll"]["token"]
    except urllib.error.HTTPError:
        raise Zugangsfehler("server", _("Unter dieser Adresse läuft keine Nextcloud.")) from None
    except urllib.error.URLError as f:
        if isinstance(f.reason, ssl.SSLError):
            raise Zugangsfehler("zertifikat", _("Der Server weist sich mit einem unbekannten Zertifikat aus.")) from None
        raise Zugangsfehler("netz", _("Der Server ist nicht zu finden. Stimmt die Adresse, und ist das Internet da?")) from None
    except (OSError, ValueError, KeyError, TypeError):
        raise Zugangsfehler("server", _("Unter dieser Adresse läuft keine Nextcloud.")) from None
    # Beide Adressen müssen zum selben Server gehören, sonst landet die Anmeldung woanders
    for x in (login, ende):
        if urllib.parse.urlsplit(x).hostname != urllib.parse.urlsplit(u).hostname or not x.startswith(("https://", "http://")):
            raise Zugangsfehler("server", _("Der Server schickt zur Anmeldung an eine fremde Adresse. Das ist nicht sicher."))
    return login, ende, wort


def nextcloud_fragen(ende, wort):
    """None, solange im Browser noch nichts bestätigt ist; sonst (Server, Name, App-Passwort)"""
    try:
        d = _post(ende, {"token": wort})
        return d["server"], d["loginName"], d["appPassword"]
    except urllib.error.HTTPError as f:
        if f.code == 404:
            return None
        raise Zugangsfehler("server", _("Die Anmeldung ist abgebrochen.")) from None
    except (OSError, ValueError):
        return None


# ==================================================================== Abos
def abo_lesen(adresse, nutzer="", wort=""):
    """Kalenderadresse abrufen: {"url", "name", "farbe", "termine", "naechster"}"""
    url = sauber(adresse)
    if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
        raise Zugangsfehler("server", _("Das ist keine gültige Adresse."))
    kopf = dict(WER, Accept="text/calendar, */*;q=0.5")
    if nutzer:
        import base64
        kopf["Authorization"] = "Basic " + base64.b64encode(("%s:%s" % (nutzer, wort)).encode()).decode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=25) as a:
            roh = a.read(40_000_000)
    except urllib.error.HTTPError as f:
        if f.code in (401, 403):
            raise Zugangsfehler("passwort", _("Dieser Kalender verlangt eine Anmeldung.") if not nutzer else
                                _("Benutzername oder Passwort stimmen nicht.")) from None
        raise Zugangsfehler("server", _("Unter dieser Adresse gibt es keinen Kalender (Fehler %d).") % f.code) from None
    except (OSError, ValueError):
        raise Zugangsfehler("netz", _("Der Server ist nicht zu finden. Stimmt die Adresse, und ist das Internet da?")) from None
    text = roh.decode("utf-8-sig", "replace")
    if "BEGIN:VCALENDAR" not in text[:4000].upper():
        raise Zugangsfehler("server", _("Hinter dieser Adresse steckt eine Webseite, kein Kalender. Gesucht ist der Link, der auf „.ics“ endet oder „iCal“ heißt."))
    try:
        es, name, _m, _z = ical.eintraege(text)
    except ValueError:
        es, name = [], ""
    farbe = re.search(r"^X-APPLE-CALENDAR-COLOR[^:]*:(#[0-9A-Fa-f]{6})", text, re.M)
    if not name:
        name = os.path.splitext(os.path.basename(urllib.parse.unquote(urllib.parse.urlsplit(url).path)))[0]
        name = name if name.lower() not in ("basic", "calendar", "ical", "feed", "") else urllib.parse.urlsplit(url).hostname
    return {"url": url, "name": name.strip()[:80], "farbe": farbe.group(1).lower() if farbe else "", "termine": len(es),
            "naechster": _naechster(es)}


def _naechster(es):
    import datetime
    jetzt, best = datetime.datetime.now(ical.ortszone()), None
    for _u, cs in es[:4000]:
        b, _e = ical.anfang_ende(cs[0])
        if b is None:
            continue
        b = ical.lokal(b)
        v = b if isinstance(b, datetime.datetime) else ical.mitternacht(b)
        if v >= jetzt and (best is None or v < best[0]):
            best = (v, b, ical.gemeinsames(cs[0])["titel"])
    return best[1:] if best else None


def abo_anlegen(registry, url, name, farbe, minuten=60, nutzer="", wort=""):
    q = E.Source.new(None, None)
    q.set_display_name(name)
    q.set_parent("webcal-stub")
    k = q.get_extension("Calendar")
    k.set_backend_name("webcal")
    k.set_color(farbe)
    k.set_selected(True)
    a = q.get_extension("Authentication")
    a.set_host(urllib.parse.urlsplit(url).hostname or "")
    if nutzer:
        a.set_user(nutzer)
        a.set_method("plain/password")
    else:
        a.set_method("none")
    q.get_extension("WebDAV Backend").set_uri(_uri(url))
    r = q.get_extension("Refresh")
    r.set_enabled(True)
    r.set_interval_minutes(minuten)
    q.get_extension("Offline").set_stay_synchronized(True)
    if nutzer:
        q.store_password_sync(wort, True, None)
    registry.commit_source_sync(q, None)
    return q.get_uid()
