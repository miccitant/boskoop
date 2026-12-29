"""Kalenderdaten: Konten, Termine und Aufgaben über den Abgleichdienst, den Mint schon mitbringt (Evolution-Data-Server).

Der Dienst kümmert sich um Abgleich, Zwischenspeicher (auch ohne Internet) und Zugangsdaten im Schlüsselbund. Hier wird
nichts blockiert: Lesen und Schreiben laufen in Nebenfäden, das Ergebnis kommt als Signal zurück. Jede Änderung ist ein
Schritt mit Vorher und Nachher; so kann alles widerrufen werden."""
import concurrent.futures
import datetime
import queue
import threading
import time

import gi
for _n, _v in (("EDataServer", "1.2"), ("ECal", "2.0"), ("ICalGLib", "3.0")):
    gi.require_version(_n, _v)
from gi.repository import ECal, EDataServer as E, GLib, GObject, ICalGLib as I  # noqa: E402

from . import ical  # noqa: E402
from .ical import EIN_TAG, P, Termin  # noqa: E402
from .text import C_, _  # noqa: E402

TERMINE, AUFGABEN = "Calendar", "Task List"
ART = {TERMINE: ECal.ClientSourceType.EVENTS, AUFGABEN: ECal.ClientSourceType.TASKS}
GEDULD = 12                         # Sekunden, dann heißt es bei einem Kalender „wird noch geladen“
SOFORT = "sofort"
OHNE_WARTEN = 0xFFFFFFFF            # beim Öffnen nicht auf den Server warten: der Zwischenspeicher reicht
FEIERTAGE = "feiertage"             # eigener, eingebauter Kalender (siehe feiertage.py)
THIS, ALLE = ECal.ObjModType.THIS, ECal.ObjModType.ALL


def _nebenher(lauf):
    """Daemon: Ein Kalender, der hängt, darf auch das Beenden nicht aufhalten"""
    threading.Thread(target=lauf, name="kalender", daemon=True).start()


class Faeden:
    """Bis zu n Nebenfäden, die der Reihe nach abarbeiten; sie entstehen erst, wenn es etwas zu tun gibt"""

    def __init__(self, n):
        self.n, self.da, self.frei = n, 0, 0
        self.schlange = queue.SimpleQueue()
        self.sperre = threading.Lock()

    def submit(self, lauf):
        with self.sperre:
            neu = self.frei <= self.schlange.qsize() and self.da < self.n
            self.da += neu
            self.schlange.put(lauf)
        if neu:
            _nebenher(self._arbeiten)

    def _arbeiten(self):
        while True:
            with self.sperre:
                self.frei += 1
            lauf = self.schlange.get()
            with self.sperre:
                self.frei -= 1
            if lauf is None:
                return
            lauf()

    def ende(self):
        """Was noch wartet, entfällt"""
        try:
            while True:
                self.schlange.get_nowait()
        except queue.Empty:
            pass
        for _i in range(self.n):
            self.schlange.put(None)


class Kalender:
    """Ein Kalender oder eine Aufgabenliste in der Seitenleiste"""

    def __init__(self, quelle, art, konto, konto_art):
        self.quelle, self.art, self.konto, self.konto_art = quelle, art, konto, konto_art
        self.uid = quelle.get_uid()
        self.erw = quelle.get_extension(art)
        self.auffrischen()

    def auffrischen(self):
        self.name = self.quelle.get_display_name() or C_("einer", "Kalender")
        self.farbe = ical.farbe_lesen(self.erw.get_color() or "") or "#007aff"
        self.sichtbar = self.erw.get_selected()
        self.backend = self.erw.get_backend_name() or ""
        self.schreibbar = self.backend not in ("webcal", "contacts", "weather")     # genauer, sobald er offen ist

    @property
    def aufgaben(self):
        return self.art == AUFGABEN


class Schritt:
    """Eine Änderung: [(Kalender, uid, vorher, nachher)], jeweils Listen von iCalendar-Texten (Stamm zuerst)"""

    def __init__(self, text, teile):
        self.text, self.teile = text, teile

    def umgekehrt(self):
        return Schritt(self.text, [(k, u, n, v) for k, u, v, n in reversed(self.teile)])


def leere_huelle(name, konto_art):
    """Apple gibt Erinnerungen seit iOS 13 nicht mehr an andere Programme weiter. Übrig bleibt je Liste eine Hülle mit einem
    Hinweis darin und einem Warnzeichen am Ende des Namens („Reminders ⚠️“)."""
    return konto_art == "icloud" and (name or "").rstrip(" \ufe0f").endswith("\u26a0")


def monat_von(tag):
    return (tag.year, tag.month)


def monate(von, bis):
    """Alle Monate, die [von, bis) berühren"""
    j, m = von.year, von.month
    while (j, m) <= (bis.year, bis.month):
        if datetime.date(j, m, 1) < bis:
            yield (j, m)
        j, m = (j, m + 1) if m < 12 else (j + 1, 1)


def monat_grenzen(m):
    a = datetime.date(m[0], m[1], 1)
    return a, datetime.date(m[0] + (m[1] == 12), m[1] % 12 + 1, 1)


class Daten(GObject.Object):
    __gsignals__ = {
        "bereit": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "kalender": (GObject.SignalFlags.RUN_FIRST, None, ()),              # Liste, Farbe, Name, Sichtbarkeit
        "termine": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "aufgaben": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "laden": (GObject.SignalFlags.RUN_FIRST, None, (bool,)),            # es wird gerade geladen/abgeglichen
        "anmelden": (GObject.SignalFlags.RUN_FIRST, None, ()),              # ein Konto braucht das Passwort
        "schritte": (GObject.SignalFlags.RUN_FIRST, None, ()),              # Widerrufen/Wiederholen hat sich geändert
    }

    def __init__(self, einst=None):
        super().__init__()
        self.einst = einst
        self.registry = None
        self.kalender = {}                  # uid -> Kalender
        self.clients = {}                   # uid -> ECalClient
        self._ansichten = {}                # uid -> ECalClientView (hält die Benachrichtigung am Leben)
        self._sperre = threading.Lock()
        self._geht_auf = {}                 # uid -> Future mit dem Client, solange er sich öffnet
        self.cache = {}                     # uid -> {monat: [Termin]}
        self._holt = set()                  # (uid, monat), gerade unterwegs
        self.liste_aufgaben = {}            # uid -> [Termin]
        self.braucht_anmeldung = {}         # Quellen-uid -> (Grund, Text)
        self.nicht_erreichbar = {}          # Kalender-uid -> Fehlertext
        self.laedt = set()                  # Kalender-uid: antwortet noch nicht, meist läuft der erste Abgleich
        self._wartet = {}                   # Kalender-uid -> wie viele Fragen offen sind
        self._lauf = {}                     # Kalender-uid -> das wievielte Mal gewartet wird
        self._reihen = {}                   # Kalender-uid -> Faeden: jeder Kalender hat seine eigene Reihe
        self._schreibt = 0
        self._fertig = []                   # Schritte zum Widerrufen
        self._zurueck = []                  # zum Wiederholen
        self._neu = {}                      # uid -> Zeitgeber für das Nachladen
        self._takt = {}                     # uid -> (wann zuletzt, nach wie vielen ms)
        self._laeuft = 0
        self._pool = Faeden(4)
        self.zu = False
        self._neue_konten = set()
        self.feiertage = None               # setzt app/dienst: Objekt mit termine(monat) und kalender()

    # ================================================================ Nebenfäden
    def _los(self, arbeit, fertig=None, still=False, faeden=None):
        """arbeit() im Nebenfaden, danach fertig(ergebnis, fehler) im Hauptfaden. Was einen Kalender fragt, bekommt eigene
        faeden, damit es nichts anderes aufhält (SOFORT: einen nur für sich)"""
        if self.zu:
            return
        if not still:
            self._laeuft += 1
            if self._laeuft == 1:
                self.emit("laden", True)

        def ende(erg, fehler):
            if not still:
                self._laeuft -= 1
                if not self._laeuft:
                    self.emit("laden", False)
            if fertig and not self.zu:
                fertig(erg, fehler)
            return False

        def lauf():
            erg = fehler = None
            try:
                erg = arbeit()
            except Exception as f:      # noqa: BLE001 - jeder Fehler gehört dem Aufrufer, nicht dem Faden
                fehler = f
            GLib.idle_add(ende, erg, fehler, priority=GLib.PRIORITY_DEFAULT)
        _nebenher(lauf) if faeden == SOFORT else (faeden or self._pool).submit(lauf)

    def start(self):
        self._los(lambda: E.SourceRegistry.new_sync(None), self._registry_da)

    def _registry_da(self, reg, fehler):
        if fehler or reg is None:
            self.fehlt = str(fehler)
            self.emit("bereit")
            return
        self.registry = reg
        for s in ("source-added", "source-removed", "source-changed", "source-enabled", "source-disabled"):
            reg.connect(s, lambda *_a: self._liste_spaeter())
        reg.connect("credentials-required", self._zugang_noetig)
        self.liste_lesen()
        self.emit("bereit")

    def ende(self):
        self.zu = True
        for f in (self._pool, *self._reihen.values()):
            f.ende()
        bis = time.monotonic() + 3          # was gerade geschrieben wird, darf noch fertig werden
        while self._schreibt and time.monotonic() < bis:
            time.sleep(0.02)

    # ================================================================ Konten und Kalender
    def _liste_spaeter(self):
        if "liste" not in self._neu:
            self._neu["liste"] = GLib.timeout_add(120, self._liste_jetzt)

    def _liste_jetzt(self):
        self._neu.pop("liste", None)
        self.liste_lesen()
        return False

    def liste_lesen(self):
        neu = {}
        for art in (TERMINE, AUFGABEN):
            for q in self.registry.list_sources(art):
                if not self.registry.check_enabled(q):
                    continue
                b = q.get_extension(art).get_backend_name()
                if b == "weather":
                    continue
                konto, konto_art = self._konto(q)
                if art == AUFGABEN and leere_huelle(q.get_display_name(), konto_art):
                    continue
                k = self.kalender.get(q.get_uid())
                if k and k.quelle == q and k.art == art:
                    schreibbar = k.schreibbar
                    k.auffrischen()
                    k.konto, k.konto_art = konto, konto_art
                    if k.uid in self.clients:
                        k.schreibbar = schreibbar
                else:
                    k = Kalender(q, art, konto, konto_art)
                neu[k.uid] = k
        for uid in set(self.kalender) - set(neu):
            self.clients.pop(uid, None)
            self._ansichten.pop(uid, None)
            self.cache.pop(uid, None)
            self.liste_aufgaben.pop(uid, None)
            self.nicht_erreichbar.pop(uid, None)
        weg = set(self.kalender) != set(neu)
        self.kalender = neu
        for uid in list(self.braucht_anmeldung):
            if not self.registry.ref_source(uid):
                del self.braucht_anmeldung[uid]
        self.emit("kalender")
        self.emit("termine")
        if weg:
            self.emit("aufgaben")
        self._pflegen()
        for k in neu.values():
            if k.aufgaben and k.sichtbar and k.uid not in self.liste_aufgaben:
                self.aufgaben_laden(k.uid)

    def _konto(self, quelle):
        """(Name, Art) des Kontos: Art ist local, webcal, contacts, icloud, google, microsoft, caldav …"""
        eltern = quelle.get_parent()
        if not eltern or eltern == "local-stub":
            return _("Auf diesem Mac"), "local"
        if eltern == "webcal-stub":
            return _("Abonniert"), "webcal"
        if eltern == "contacts-stub":
            return _("Andere"), "contacts"
        q = self.registry.ref_source(eltern)
        if q is None or not q.has_extension("Collection"):
            return (q.get_display_name() if q else eltern), "caldav"
        return q.get_display_name() or q.get_extension("Collection").get_identity() or eltern, self.quellen_art(q)

    @staticmethod
    def quellen_art(q):
        """Art eines Kontos oder Abos: icloud, google, microsoft, yahoo, nextcloud, caldav, webcal, local"""
        if not q.has_extension("Collection"):
            return {"webcal-stub": "webcal", "local-stub": "local"}.get(q.get_parent(), "caldav")
        c = q.get_extension("Collection")
        url = c.get_calendar_url() or ""
        if "icloud.com" in url:
            return "icloud"
        if "/remote.php/" in url:
            return "nextcloud"
        return {"google": "google", "microsoft365": "microsoft", "ews": "microsoft", "yahoo": "yahoo"}.get(c.get_backend_name(), "caldav")

    def konto_quelle(self, k):
        """Die Quelle des Kontos, zu dem ein Kalender gehört (für Zugangsdaten und Entfernen)"""
        q = self.registry.find_extension(k.quelle, "Collection")
        return q or k.quelle

    def sammlungen(self):
        return [q for q in self.registry.list_sources("Collection") if self.registry.check_enabled(q)]

    def schreibbare(self, art=TERMINE):
        return [k for k in self.kalender.values() if k.art == art and k.schreibbar and k.quelle.get_writable()]

    def standard(self, art=TERMINE):
        """Kalender für neue Einträge: der eingestellte, sonst der des Systems, sonst der erste schreibbare"""
        w = self.schreibbare(art)
        wunsch = (self.einst.get("standard" if art == TERMINE else "standard_aufgaben") if self.einst else None)
        if not wunsch and self.registry:
            q = self.registry.ref_default_calendar() if art == TERMINE else self.registry.ref_default_task_list()
            wunsch = q.get_uid() if q else None
        for k in w:
            if k.uid == wunsch:
                return k
        return next((k for k in w if k.sichtbar), w[0] if w else None)

    def sichtbar_setzen(self, uid, ja):
        k = self.kalender.get(uid)
        if not k or k.sichtbar == ja:
            return
        k.sichtbar = ja
        k.erw.set_selected(ja)
        self._los(lambda: k.quelle.write_sync(None), still=True)
        self.emit("kalender")
        self.emit("aufgaben" if k.aufgaben else "termine")
        if ja and k.aufgaben:
            self.aufgaben_laden(uid)

    def kalender_aendern(self, uid, name=None, farbe=None, fertig=None):
        k = self.kalender[uid]
        if name:
            k.quelle.set_display_name(name)
            k.name = name
        if farbe:
            k.erw.set_color(farbe)
            k.farbe = farbe
        self._los(lambda: k.quelle.write_sync(None), lambda _e, f: fertig and fertig(f), still=True)
        self.emit("kalender")
        self.emit("termine")

    def kalender_neu(self, name, farbe, art=TERMINE, konto=None, fertig=None):
        """Neuer Kalender: auf diesem Mac (konto=None) oder auf dem Server eines Kontos"""
        q = E.Source.new(None, None)
        q.set_display_name(name)
        if konto is None:
            q.set_parent("local-stub")
        erw = q.get_extension(art)
        erw.set_backend_name("local")
        erw.set_color(farbe)
        erw.set_selected(True)

        def arbeit():
            if konto is None:
                self.registry.commit_source_sync(q, None)
            else:
                konto.remote_create_sync(q, None)
            return q.get_uid()
        self._los(arbeit, fertig)

    def kalender_loeschen(self, uid, fertig=None):
        k = self.kalender[uid]

        def arbeit():
            if k.quelle.get_remote_deletable():
                k.quelle.remote_delete_sync(None)
            else:
                k.quelle.remove_sync(None)
        self._los(arbeit, lambda _e, f: fertig and fertig(f))

    # ---------------------------------------------------------------- Konten
    def kinder(self, uid):
        return [q for q in self.registry.list_sources(None) if q.get_parent() == uid]

    def konto_entfernen(self, q, fertig=None):
        """Konto samt seinen Kalendern vom Mac nehmen; beim Anbieter bleibt alles"""
        self.braucht_anmeldung.pop(q.get_uid(), None)

        def arbeit():
            try:
                q.delete_password_sync(None)
            except GLib.Error:
                pass
            q.remove_sync(None)
        self._los(arbeit, lambda _e, f: fertig and fertig(f), still=True)

    def konto_umbenennen(self, q, name):
        q.set_display_name(name)
        self._los(lambda: q.write_sync(None), lambda *_a: self.liste_lesen(), still=True)

    def neu_verbinden(self, q):
        """Nach neuer Anmeldung oder einem Fehler: Konto und Kalender noch einmal fragen"""
        self.braucht_anmeldung.pop(q.get_uid(), None)
        self.emit("anmelden")

        def arbeit():
            try:
                self.registry.refresh_backend_sync(q.get_uid(), None)
            except GLib.Error:
                pass
            for k in list(self.kalender.values()):
                if k.uid == q.get_uid() or k.quelle.get_parent() == q.get_uid():
                    try:
                        c = self.client(k.uid)
                        if c.check_refresh_supported():
                            c.refresh_sync(None)
                    except (GLib.Error, KeyError):
                        pass
        self._los(arbeit)

    def konto_pflegen(self, uid):
        """Ein neues Konto: seine Adressbücher liefern auch Geburtstage, sobald sie da sind"""
        self._neue_konten.add(uid)
        self._pflegen()

    def adressbuecher(self):
        return [q for q in self.registry.list_sources("Address Book") if self.registry.check_enabled(q)]

    def geburtstage_setzen(self, q, ja):
        q.get_extension("Contacts Backend").set_include_me(ja)
        self._los(lambda: q.write_sync(None), still=True)

    def _pflegen(self):
        """Adressbücher neuer Konten in den Geburtstagskalender, Abgleich im eingestellten Takt"""
        for q in self.adressbuecher():
            if q.get_parent() in self._neue_konten and not q.has_extension("Contacts Backend"):
                self.geburtstage_setzen(q, True)
        takt = self.einst.get("abgleich") if self.einst else None
        if not takt:
            return
        for k in self.kalender.values():
            if k.konto_art in ("local", "contacts", "webcal"):
                continue
            r = k.quelle.get_extension("Refresh")
            if r.get_interval_minutes() != takt or not r.get_enabled():
                r.set_enabled(True)
                r.set_interval_minutes(takt)
                self._los(lambda q=k.quelle: q.write_sync(None), still=True)

    def uebernehmen(self, name, farbe, eintraege):
        """Neuer Kalender auf diesem Mac mit all diesen Einträgen: Anzahl. Nebenfaden, ohne Widerrufen."""
        n = 0
        for art, sorte in ((TERMINE, I.ComponentKind.VEVENT_COMPONENT), (AUFGABEN, I.ComponentKind.VTODO_COMPONENT)):
            es = [cs for _u, cs in eintraege if cs[0].isa() == sorte]
            if not es:
                continue
            q = E.Source.new(None, None)
            q.set_display_name(name)
            q.set_parent("local-stub")
            erw = q.get_extension(art)
            erw.set_backend_name("local")
            erw.set_color(farbe)
            erw.set_selected(True)
            self.registry.commit_source_sync(q, None)
            quelle = None
            for _i in range(100):           # die Liste zieht gleich nach
                quelle = self.registry.ref_source(q.get_uid())
                if quelle:
                    break
                time.sleep(0.05)
            c = ECal.Client.connect_sync(quelle or q, ART[art], OHNE_WARTEN, None)
            for i in range(0, len(es), 150):
                teil = es[i:i + 150]
                try:
                    c.create_objects_sync([ical.aus_text(ical.ohne_spuren(x.as_ical_string())) for cs in teil for x in cs], 0, None)
                    n += len(teil)
                except GLib.Error:          # ein kaputter Eintrag darf die anderen nicht aufhalten
                    for cs in teil:
                        try:
                            c.create_objects_sync([ical.aus_text(ical.ohne_spuren(x.as_ical_string())) for x in cs], 0, None)
                            n += 1
                        except GLib.Error:
                            continue
        return n

    # ================================================================ Zugang
    def _zugang_noetig(self, _reg, quelle, grund, _pem, _fehler, meldung):
        text = meldung.message if meldung else ""
        if grund == E.SourceCredentialsReason.SSL_FAILED:
            art = "sicherheit"
        elif grund in (E.SourceCredentialsReason.REQUIRED, E.SourceCredentialsReason.REJECTED):
            art = "passwort"
        else:
            art = "fehler"
        oben = self.registry.find_extension(quelle, "Collection") or quelle
        # Ist ein Passwort gespeichert, probiert es der Dienst damit selbst noch einmal
        if grund == E.SourceCredentialsReason.REQUIRED:
            def nachsehen():
                ok, wort = quelle.lookup_password_sync(None)
                if not (ok and wort) and oben is not quelle:
                    ok, wort = oben.lookup_password_sync(None)
                if ok and wort:
                    c = E.NamedParameters.new()
                    c.set("password", wort)
                    quelle.invoke_authenticate_sync(c, None)
                    return True
                return False
            self._los(nachsehen, lambda ok, f: None if ok else self._merken(oben, art, text), still=True)
        else:
            self._merken(oben, art, text)

    def _merken(self, quelle, art, text):
        self.braucht_anmeldung[quelle.get_uid()] = (art, text)
        self.emit("anmelden")

    def passwort_setzen(self, quelle, wort, fertig):
        def arbeit():
            quelle.store_password_sync(wort, True, None)
            c = E.NamedParameters.new()
            c.set("password", wort)
            ziele = [quelle] + [q for q in self.registry.list_sources(None) if q.get_parent() == quelle.get_uid()]
            for q in ziele:
                try:
                    q.invoke_authenticate_sync(c, None)
                except GLib.Error:
                    if q is quelle:
                        raise
        self.braucht_anmeldung.pop(quelle.get_uid(), None)
        self._los(arbeit, lambda _e, f: fertig(f))
        self.emit("anmelden")

    # ================================================================ Verbindungen
    def client(self, uid):
        """Offener Kalender; nur aus Nebenfäden rufen. Geht er nicht rechtzeitig auf: GLib.Error"""
        c = self.clients.get(uid)
        if c:
            return c
        try:
            return self._oeffnen(uid).result(GEDULD)
        except concurrent.futures.TimeoutError:
            raise GLib.Error(_("Der Kalender wird noch geladen. Bitte später noch einmal versuchen."), "boskoop-kalender", 1) from None

    def _oeffnen(self, uid):
        """Öffnet jeden Kalender einmal und in einem eigenen Faden: einer, der hängt, hält so keinen anderen auf"""
        with self._sperre:
            z = self._geht_auf.get(uid)
            if z:
                return z
            z = self._geht_auf[uid] = concurrent.futures.Future()

        def lauf():
            c = fehler = None
            try:
                c = self.clients.get(uid) or self._verbinden(uid)
            except Exception as f:      # noqa: BLE001 - jeder Fehler gehört dem, der wartet
                fehler = f
            with self._sperre:
                self._geht_auf.pop(uid, None)
            z.set_exception(fehler) if fehler else z.set_result(c)
        _nebenher(lauf)
        return z

    def _verbinden(self, uid):
        k = self.kalender.get(uid)
        if not k:
            raise KeyError(uid)
        c = ECal.Client.connect_sync(k.quelle, ART[k.art], OHNE_WARTEN, None)
        z = I.Timezone.get_builtin_timezone(ical.ortszone().key)
        if z:
            c.set_default_timezone(z)
        self._zusehen(uid, c)
        self.clients[uid] = c
        GLib.idle_add(self._beobachten, uid, c)
        return c

    def _lesen(self, uid, arbeit, fertig, still=False):
        """arbeit() in der Reihe dieses Kalenders. Solange der Dienst einen Kalender abgleicht, beantwortet er keine Fragen dazu, und
        das erste Mal kann bei iCloud viele Minuten dauern: Das merken nur dieser Kalender und sein Zeichen in der Seitenleiste."""
        self._wartet[uid] = self._wartet.get(uid, 0) + 1
        if self._wartet[uid] == 1:
            lauf = self._lauf[uid] = self._lauf.get(uid, 0) + 1

            def zu_lang():
                if self._wartet.get(uid) and self._lauf.get(uid) == lauf and uid in self.kalender and not self.zu:
                    self.laedt.add(uid)
                    self.emit("kalender")
                    self._melden("aufgaben" if self.kalender[uid].aufgaben else "termine")
                return False
            GLib.timeout_add(int(GEDULD * 1000), zu_lang)

        def da(erg, fehler):
            self._wartet[uid] -= 1
            if not self._wartet[uid] and uid in self.laedt:
                self.laedt.discard(uid)
                self.emit("kalender")
            fertig(erg, fehler)

        def offen(fehler):
            if self.zu:
                return False
            if fehler:
                da(None, fehler)
            else:
                self._los(arbeit, da, still=still, faeden=self._reihen.setdefault(uid, Faeden(1)))
            return False
        if uid in self.clients:
            offen(None)
        else:
            self._oeffnen(uid).add_done_callback(lambda z: GLib.idle_add(offen, z.exception()))

    def _alle(self, uids, arbeit, geduld):
        """[arbeit(uid)] von allen Kalendern gleichzeitig; wer nicht rechtzeitig antwortet oder scheitert, fehlt. Nebenfaden."""
        zettel = []
        for u in uids:
            z = concurrent.futures.Future()

            def lauf(u=u, z=z):
                try:
                    z.set_result(arbeit(u))
                except Exception as f:      # noqa: BLE001 - ein Kalender darf die anderen nicht aufhalten
                    z.set_exception(f)
            _nebenher(lauf)
            zettel.append(z)
        concurrent.futures.wait(zettel, geduld)
        return [z.result() for z in zettel if z.done() and not z.exception()]

    def _zusehen(self, uid, c):
        """Änderungen melden lassen, und zwar bevor zum ersten Mal gelesen wird: sonst fällt dazwischen etwas durch"""
        try:
            ok, v = c.get_view_sync("#t", None)
            if not ok or self.zu:
                return
            try:
                v.set_flags(ECal.ClientViewFlags.NONE)      # nur Änderungen, nicht alles noch einmal
            except (GLib.Error, AttributeError):
                pass
            for s in ("objects-added", "objects-modified", "objects-removed"):
                v.connect(s, lambda *_a: self._geaendert(uid))
            v.start()
            self._ansichten[uid] = v
        except GLib.Error:
            pass

    def _beobachten(self, uid, c):
        """Änderungen von anderswo (iPhone, anderes Programm) melden sich selbst"""
        GObject.Object.connect(c, "backend-died", lambda *_a: self._gestorben(uid))
        GObject.Object.connect(c, "notify::readonly", lambda *_a: self._nur_lesen(uid, c))
        if c.is_readonly():                 # gleich nach dem Öffnen stimmt das oft noch nicht
            GLib.timeout_add(500, lambda: self._nur_lesen(uid, c) and False)
        else:
            self._nur_lesen(uid, c)
        self.emit("kalender")
        return False

    def _nur_lesen(self, uid, c):
        k = self.kalender.get(uid)
        if k and k.schreibbar == c.is_readonly():
            k.schreibbar = not c.is_readonly()
            self.emit("kalender")

    def _gestorben(self, uid):
        self.clients.pop(uid, None)
        self._ansichten.pop(uid, None)
        self._geaendert(uid)

    def _geaendert(self, uid, gleich=False):
        if uid in self._neu:
            return
        # beim ersten Abgleich kommen minutenlang Änderungen: dann immer seltener nachladen, höchstens alle 5 Sekunden
        davor, takt = self._takt.get(uid, (0, 180))
        takt = min(5000, takt * 2) if time.monotonic() - davor < takt / 1000 + 1 else 180
        self._neu[uid] = GLib.timeout_add(20 if gleich else takt, self._nachladen, uid)
        self._takt[uid] = (time.monotonic(), 180 if gleich else takt)

    def _nachladen(self, uid):
        self._neu.pop(uid, None)
        k = self.kalender.get(uid)
        if not k:
            return False
        if k.aufgaben:
            self.aufgaben_laden(uid)
        else:
            for m in list(self.cache.get(uid, {})):
                self._monat_holen(uid, m, nochmal=True)
        return False

    def abgleichen(self, fertig=None):
        """Jetzt mit allen Servern abgleichen (⌘R)"""
        uids = [k.uid for k in self.kalender.values() if k.sichtbar]

        def arbeit():
            self._alle(uids, lambda u: self.clients[u].check_refresh_supported() and self.clients[u].refresh_sync(None), GEDULD)
            time.sleep(0.6)
        self._los(arbeit, lambda *_a: fertig and fertig())
        for q in self.sammlungen():
            self._los(lambda q=q: self.registry.refresh_backend_sync(q.get_uid(), None), still=True)

    # ================================================================ Termine lesen
    def termine(self, von, bis, alle=False):
        """Alle sichtbaren Termine, die [von, bis) berühren (Tage). Was fehlt, wird geholt und meldet sich per Signal."""
        gesehen, aus = set(), []
        wann_m = list(monate(von, bis))
        for k in self.kalender.values():
            if k.aufgaben or not (k.sichtbar or alle):
                continue
            fach = self.cache.setdefault(k.uid, {})
            for m in wann_m:
                if m not in fach:
                    self._monat_holen(k.uid, m)
                    continue
                for t in fach[m]:
                    if t.erster_tag < bis and t.letzter_tag >= von:
                        if t.id not in gesehen:
                            gesehen.add(t.id)
                            aus.append(t)
        if self.feiertage:
            for m in wann_m:
                for t in self.feiertage.termine(m):
                    if t.erster_tag < bis and t.letzter_tag >= von and t.id not in gesehen:
                        gesehen.add(t.id)
                        aus.append(t)
        aus.sort(key=lambda t: t.ordnung)
        return aus

    def geladen(self, von, bis):
        return self.registry is not None and all(
            m in self.cache.get(k.uid, {}) or k.uid in self.nicht_erreichbar or k.uid in self.laedt
            for k in self.kalender.values() if k.sichtbar and not k.aufgaben for m in monate(von, bis))

    def _monat_holen(self, uid, m, nochmal=False):
        if (uid, m) in self._holt:
            if nochmal:
                self._geaendert(uid)
            return
        if uid in self.nicht_erreichbar and not nochmal and time.time() - self.nicht_erreichbar[uid][1] < 20:
            return
        self._holt.add((uid, m))
        a, b = monat_grenzen(m)

        def fertig(liste, fehler):
            self._holt.discard((uid, m))
            if uid not in self.kalender:
                return
            if fehler:
                neu = uid not in self.nicht_erreichbar
                self.nicht_erreichbar[uid] = (getattr(fehler, "message", str(fehler)), time.time())
                if neu:
                    self.emit("kalender")
                    self._melden("termine")
                return
            if self.nicht_erreichbar.pop(uid, None):
                self.emit("kalender")
            self.cache.setdefault(uid, {})[m] = liste
            self._melden("termine")
        self._lesen(uid, lambda: self.vorkommen(uid, a, b), fertig, still=nochmal)

    def _melden(self, signal):
        """mehrere Antworten kurz hintereinander: einmal neu zeichnen"""
        if ("s", signal) not in self._neu:
            def los():
                self._neu.pop(("s", signal), None)
                self.emit(signal)
                return False
            self._neu[("s", signal)] = GLib.timeout_add(16, los)

    def vorkommen(self, uid, von, bis):
        """[Termin] eines Kalenders in [von, bis); Nebenfaden"""
        c = self.client(uid)
        meine = self.meine_adressen(uid)
        a, b = int(ical.mitternacht(von).timestamp()), int(ical.mitternacht(bis).timestamp())
        gem, aus = {}, []

        def eins(comp, anfang, ende, *_rest):
            u = comp.get_uid()
            ist_serie = comp.get_first_property(P.RRULE_PROPERTY) is not None or \
                comp.get_first_property(P.RDATE_PROPERTY) is not None
            g = gem.get(u) if ist_serie else None
            if g is None:
                g = ical.gemeinsames(comp, meine)
                if ist_serie:
                    gem[u] = g
            beginn, schluss = ical.zu_python(anfang), ical.zu_python(ende)
            if beginn is None:
                return True
            ganz = not isinstance(beginn, datetime.datetime)
            if ganz:
                if schluss is None or isinstance(schluss, datetime.datetime):
                    schluss = ical.lokal(schluss).date() if schluss else beginn + EIN_TAG
                schluss = max(schluss, beginn + EIN_TAG)
                if beginn >= bis or schluss <= von:
                    return True
            else:
                beginn = ical.lokal(beginn)
                schluss = ical.lokal(schluss) if isinstance(schluss, datetime.datetime) else beginn
                schluss = max(schluss, beginn)
            rid = ical.rid_text(comp)
            aus.append(Termin(kal=uid, uid=u, rid=rid, beginn=beginn, ende=schluss, ganztags=ganz, art="termin",
                              serie=ist_serie or bool(rid), ausnahme=bool(rid) and not ist_serie, **g))
            return True
        # Einträge ohne Dauer genau um Mitternacht gehören auch dazu, darum eine Sekunde früher
        c.generate_instances_sync(a - 1, b, None, eins)
        grenze_a = von
        return [t for t in aus if t.letzter_tag >= grenze_a and t.erster_tag < bis]

    def meine_adressen(self, uid):
        """Unter welchen Adressen kennt mich dieser Kalender? (für Einladungen)"""
        k = self.kalender.get(uid)
        aus = []
        c = self.clients.get(uid)
        if c:
            if not hasattr(k, "_adr"):
                try:
                    ok, w = c.get_backend_property_sync(ECal.BACKEND_PROPERTY_CAL_EMAIL_ADDRESS, None)
                    k._adr = w if ok and w else ""
                except (GLib.Error, AttributeError):
                    k._adr = ""
            if k._adr:
                aus.append(k._adr)
        q = self.registry.find_extension(k.quelle, "Collection") if k else None
        if q:
            for w in (q.get_extension("Collection").get_identity(),
                      q.get_extension("Authentication").get_user() if q.has_extension("Authentication") else ""):
                if w and "@" in w:
                    aus.append(w)
        if self.einst and self.einst.get("meine_mail"):
            aus.append(self.einst.get("meine_mail"))
        return [a.lower() for a in dict.fromkeys(aus)]

    def ich(self, uid):
        """(Name, Adresse) für Einladungen aus diesem Kalender oder None"""
        a = self.meine_adressen(uid)
        name = GLib.get_real_name()
        return (name if name and name != "Unknown" else a[0], a[0]) if a else None

    # ================================================================ Aufgaben
    def aufgaben_laden(self, uid):
        def arbeit():
            c = self.client(uid)
            ok, comps = c.get_object_list_sync("#t", None)
            aus = []
            for comp in comps or []:
                g = ical.gemeinsames(comp)
                f = ical.zu_python(comp.get_due()) if comp.get_first_property(P.DUE_PROPERTY) else None
                ganz = f is not None and not isinstance(f, datetime.datetime)
                f = ical.lokal(f)
                aus.append(Termin(kal=uid, uid=comp.get_uid(), rid="", beginn=f, ende=f, faellig=f, ganztags=ganz, art="aufgabe",
                                  serie=comp.get_first_property(P.RRULE_PROPERTY) is not None, ausnahme=False, **g))
            return aus

        def fertig(liste, fehler):
            if fehler:
                self.nicht_erreichbar[uid] = (getattr(fehler, "message", str(fehler)), time.time())
                self.emit("kalender")
            elif uid in self.kalender:
                self.nicht_erreichbar.pop(uid, None)
                self.liste_aufgaben[uid] = liste
                self._melden("aufgaben")
        self._lesen(uid, arbeit, fertig, still=True)

    def aufgaben(self, erledigte=False):
        aus = [t for k in self.kalender.values() if k.aufgaben and k.sichtbar
               for t in self.liste_aufgaben.get(k.uid, ()) if erledigte or not t.erledigt]
        fern = datetime.date.max

        def reihe(t):
            f = t.faellig
            d = (f.date() if isinstance(f, datetime.datetime) else f) or fern
            return (t.erledigt, d, 0 if isinstance(f, datetime.datetime) else 1, f.time() if isinstance(f, datetime.datetime) else
                    datetime.time(), t.prio or 10, t.titel.casefold())
        return sorted(aus, key=reihe)

    # ================================================================ Suchen
    def suchen(self, text, fertig):
        """fertig([Termin]): bei Serien das nächste Vorkommen, sonst das letzte"""
        kals = [k.uid for k in self.kalender.values() if k.sichtbar and not k.aufgaben]
        frage = '(contains? "any" "%s")' % text.replace("\\", "\\\\").replace('"', '\\"')
        jetzt = datetime.datetime.now(ical.UTC)

        def einer(uid):
            c = self.client(uid)
            ok, comps = c.get_object_list_sync(frage, None)
            aus = []
            for comp in comps or []:
                g = ical.gemeinsames(comp, self.meine_adressen(uid))
                serie = comp.get_first_property(P.RRULE_PROPERTY) is not None
                b, e = ical.anfang_ende(comp)
                if b is None:
                    continue
                rid = ical.rid_text(comp)
                if serie:
                    treffer = []
                    heute = jetzt.astimezone(ical.ortszone()).date()
                    for jahre in ((0, 2), (-2, 0)):
                        a_, b_ = (heute + datetime.timedelta(days=365 * j) for j in jahre)

                        def eins(cc, x, y, *_r):
                            treffer.append((ical.zu_python(x), ical.zu_python(y), ical.rid_text(cc)))
                            return jahre[0] < 0 or len(treffer) < 1
                        c.generate_instances_for_object_sync(comp, int(ical.mitternacht(a_).timestamp()),
                                                             int(ical.mitternacht(b_).timestamp()), None, eins)
                        if treffer:
                            break
                    if treffer:
                        b, e, rid = treffer[0] if jahre[0] == 0 else treffer[-1]
                b, e = ical.lokal(b), ical.lokal(e)
                ganz = not isinstance(b, datetime.datetime)
                aus.append(Termin(kal=uid, uid=comp.get_uid(), rid=rid, beginn=b, ende=e, ganztags=ganz, art="termin",
                                  serie=serie or bool(rid), ausnahme=bool(rid) and not serie, **g))
            return aus

        def arbeit():
            return [t for li in self._alle(kals, einer, 5) for t in li]

        def da(liste, _fehler):
            liste = liste or []
            if self.feiertage:
                liste += self.feiertage.suchen(text)
            fertig(sorted(liste, key=lambda t: t.ordnung))
        self._los(arbeit, da)

    def eintrag(self, termin, fertig):
        """Entwurf zu einem Vorkommen laden: fertig(entwurf, fehler)"""
        def arbeit():
            comps = [ical.aus_text(x) for x in zustand(self.client(termin.kal), termin.uid)]
            if not comps:
                raise GLib.Error(_("Diesen Termin gibt es nicht mehr."))
            hier = next((x for x in comps if termin.rid and ical.rid_text(x) and gleiche_rid(x, termin.rid)), comps[0])
            e = ical.lesen(hier, termin if termin.art == "termin" else None)
            if hier is not comps[0]:                # Ausnahme einer Serie: die Regel steht nur im Stammeintrag
                e.regel = ical.lesen(comps[0]).regel
            e.kal = termin.kal
            return e
        self._los(arbeit, fertig, still=True, faeden=SOFORT)

    def finden(self, kennung, fertig):
        """Termin zu „Kalender|uid|Vorkommen“ (aus Widgets und Erinnerungen): fertig(termin, fehler)"""
        teile = (kennung + "||").split("|")
        kal, uid, rid = teile[0], teile[1], teile[2]
        for li in self.liste_aufgaben.get(kal, ()):
            if li.uid == uid:
                fertig(li, None)
                return
        if kal not in self.kalender:
            fertig(None, None)
            return

        def arbeit():
            z = zustand(self.client(kal), uid)
            if not z:
                return None
            c = ical.aus_text(z[0])
            if c.isa() == I.ComponentKind.VTODO_COMPONENT:
                f = ical.lokal(ical.lesen(c).faellig)
                return Termin(kal=kal, uid=uid, rid="", beginn=f, ende=f, faellig=f, ganztags=not isinstance(f, datetime.datetime),
                              art="aufgabe", **ical.gemeinsames(c))
            tag = ical.lokal(rid_wert(rid, None) if rid else ical.anfang_ende(c)[0])
            tag = tag.date() if isinstance(tag, datetime.datetime) else tag
            alle = [t for t in self.vorkommen(kal, tag - EIN_TAG * 35, tag + EIN_TAG * 35) if t.uid == uid]
            return next((t for t in alle if t.rid == rid), alle[0] if alle else None)
        self._los(arbeit, fertig, faeden=SOFORT)

    def text_von(self, termin, fertig):
        """Der ganze Eintrag als .ics-Text"""
        def arbeit():
            return ical.zusammen([ical.aus_text(x) for x in zustand(self.client(termin.kal), termin.uid)])
        self._los(arbeit, fertig, still=True, faeden=SOFORT)

    def ganzer_kalender(self, uid, fertig):
        """Alles aus einem Kalender als .ics-Text"""
        def arbeit():
            ok, comps = self.client(uid).get_object_list_sync("#t", None)
            return ical.zusammen(comps or [], name=self.kalender[uid].name)
        self._los(arbeit, fertig, faeden=SOFORT)

    # ================================================================ Schreiben
    def _schreiben(self, planen, fertig=None, merken=True):
        """planen() liefert im Nebenfaden einen Schritt; er wird ausgeführt und zum Widerrufen gemerkt"""
        def arbeit():
            s = planen()
            if s is None:
                return None
            self._ausfuehren(s)
            return s

        def da(s, fehler):
            if s and merken:
                self._fertig.append(s)
                del self._fertig[:-60]
                self._zurueck.clear()
                self.emit("schritte")
            for k in {t[0] for t in s.teile} if s else ():
                self._geaendert(k, gleich=True)
            if fehler:
                for uid in list(self.cache):        # der Vorgriff war falsch: zurück zum echten Stand
                    self._geaendert(uid, gleich=True)
            if fertig:
                fertig(s, fehler)
        self._los(arbeit, da, faeden=SOFORT)

    def _ausfuehren(self, s):
        """Alle Teile schreiben; scheitert einer, werden die davor zurückgenommen"""
        getan = []
        with self._sperre:
            self._schreibt += 1
        try:
            for i, (k, uid, vorher, nachher) in enumerate(s.teile):
                neu_uid = zustand_schreiben(self.client(k), uid, vorher, nachher)
                getan.append(i)
                if neu_uid and neu_uid != uid:      # manche Server vergeben eigene Kennungen
                    s.teile[i] = (k, neu_uid, [uid_tauschen(x, neu_uid) for x in vorher],
                                  [uid_tauschen(x, neu_uid) for x in nachher])
        except Exception:
            for i in reversed(getan):
                k, uid, vorher, nachher = s.teile[i]
                try:
                    zustand_schreiben(self.client(k), uid, nachher, vorher)
                except GLib.Error:
                    pass
            raise
        finally:
            with self._sperre:
                self._schreibt -= 1

    def widerrufen(self, fertig=None):
        self._gehen(self._fertig, self._zurueck, fertig)

    def wiederholen(self, fertig=None):
        self._gehen(self._zurueck, self._fertig, fertig)

    def _gehen(self, von, nach, fertig):
        if not von:
            return
        s = von.pop()
        r = s.umgekehrt()

        def arbeit():
            self._ausfuehren(r)

        def da(_e, fehler):
            if not fehler:
                nach.append(r)
            for k in {t[0] for t in r.teile}:
                self._geaendert(k, gleich=True)
            self.emit("schritte")
            if fertig:
                fertig(s, fehler)
        self._los(arbeit, da, faeden=SOFORT)
        self.emit("schritte")

    def widerrufbar(self):
        return self._fertig[-1].text if self._fertig else None

    def wiederholbar(self):
        return self._zurueck[-1].text if self._zurueck else None

    # ---------------------------------------------------------------- einzelne Änderungen
    def neu(self, entwurf, fertig=None, text=None):
        def planen():
            c = ical.neuer(entwurf, self.ich(entwurf.kal) if entwurf.gaeste else None)
            return Schritt(text or (_("Neue Aufgabe") if entwurf.art == "aufgabe" else _("Neuer Termin")),
                           [(entwurf.kal, c.get_uid(), [], [c.as_ical_string()])])
        self._schreiben(planen, fertig)

    def einfuegen(self, kal, eintraege, fertig=None, text=None):
        """Fertige Einträge übernehmen ([(uid, [Komponenten])]); vorhandene mit derselben Kennung werden ersetzt"""
        def planen():
            c, teile = self.client(kal), []
            for uid, comps in eintraege:
                vorher = zustand(c, uid)
                teile.append((kal, uid, vorher, [ical.ohne_spuren(x.as_ical_string()) for x in comps]))
            return Schritt(text or _("Importieren"), teile) if teile else None
        self._schreiben(planen, fertig)

    def aendern(self, termin, neu, alt, umfang="alle", fertig=None, text=None):
        """umfang: diese, kuenftige, alle (bei einzelnen Terminen gleichgültig)"""
        self.vorgriff(termin, neu)
        ziel_kal = neu.kal or termin.kal

        def planen():
            c = self.client(termin.kal)
            vorher = zustand(c, termin.uid)
            if not vorher:
                raise GLib.Error(_("Diesen Termin gibt es nicht mehr."))
            teile = aendern_planen(vorher, termin, neu, alt, umfang if termin.serie else "alle", self.ich(termin.kal))
            if ziel_kal != termin.kal:
                return Schritt(text or _("Termin bewegen"),
                               [(ziel_kal, u, [], n) for u, _v, n in teile if n] + [(termin.kal, termin.uid, vorher, [])])
            return Schritt(text or _("Termin ändern"), [(termin.kal, u, v, n) for u, v, n in teile])
        self._schreiben(planen, fertig)

    def loeschen(self, termine, umfang="alle", fertig=None):
        """termine: Liste; umfang gilt für Serien"""
        for t in termine:
            self.vorgriff(t, None, umfang)

        def planen():
            teile, gesehen = [], {}
            for t in termine:
                c = self.client(t.kal)
                vorher = zustand(c, t.uid)
                if not vorher:
                    continue
                basis = gesehen.get((t.kal, t.uid), vorher)
                if umfang == "diese" and t.serie:
                    nachher = ohne_vorkommen(basis, t.rid, t)
                elif umfang == "kuenftige" and t.serie:
                    nachher, _rest = teilen(basis, t)
                else:
                    nachher = []
                gesehen[(t.kal, t.uid)] = nachher
                teile = [x for x in teile if x[:2] != (t.kal, t.uid)] + [(t.kal, t.uid, vorher, nachher)]
            return Schritt(_("Löschen"), teile) if teile else None
        self._schreiben(planen, fertig)

    def antworten(self, termin, antwort, umfang="alle", fertig=None):
        """ACCEPTED, DECLINED oder TENTATIVE; der Server schickt die Antwort an den Organisator"""
        def planen():
            c = self.client(termin.kal)
            vorher = zustand(c, termin.uid)
            meine = self.meine_adressen(termin.kal)
            comps = [ical.aus_text(x) for x in vorher]
            if umfang == "diese" and termin.serie:
                comps, ziel = mit_ausnahme(comps, termin)
                ical.antworten(ziel, meine, antwort)
            else:
                for x in comps:
                    ical.antworten(x, meine, antwort)
            return Schritt(_("Antwort"), [(termin.kal, termin.uid, vorher, [x.as_ical_string() for x in comps])])
        for liste in self.cache.get(termin.kal, {}).values():
            for i, t in enumerate(liste):
                if t.uid == termin.uid and (umfang == "alle" or t.rid == termin.rid):
                    liste[i] = t.kopie(antwort=antwort)
        self.emit("termine")
        self._schreiben(planen, fertig)

    def abhaken(self, aufgabe, ja=True, fertig=None):
        for liste in (self.liste_aufgaben.get(aufgabe.kal, []),):
            for i, t in enumerate(liste):
                if t.uid == aufgabe.uid and not (t.serie and ja):
                    liste[i] = t.kopie(erledigt=ja)
        self.emit("aufgaben")

        def planen():
            vorher = zustand(self.client(aufgabe.kal), aufgabe.uid)
            if not vorher:
                return None
            c = ical.aus_text(vorher[0])
            if ja and c.get_first_property(P.RRULE_PROPERTY) and weiterruecken(c):
                pass            # wiederkehrend: die nächste ist dran
            else:
                ical.erledigen(c, ja)
            return Schritt(_("Aufgabe abhaken"), [(aufgabe.kal, aufgabe.uid, vorher, [c.as_ical_string()] + vorher[1:])])
        self._schreiben(planen, fertig)

    # ---------------------------------------------------------------- Vorgriff
    def vorgriff(self, termin, neu, umfang="diese"):
        """Zeigt das Ergebnis sofort, noch bevor der Dienst geantwortet hat (neu=None: weg)"""
        fach = self.cache.get(termin.kal)
        if termin.art == "aufgabe":
            liste = self.liste_aufgaben.get(termin.kal, [])
            for i, t in enumerate(liste):
                if t.uid == termin.uid:
                    if neu is None:
                        del liste[i]
                    else:
                        f = ical.lokal(neu.faellig)
                        liste[i] = t.kopie(titel=neu.titel, faellig=f, beginn=f, ende=f, ganztags=f is not None and
                                           not isinstance(f, datetime.datetime), prio=neu.prio, notiz=neu.notiz)
                    break
            self.emit("aufgaben")
            return
        if fach is None:
            return
        for m, liste in fach.items():
            if neu is None and umfang == "alle":
                fach[m] = [t for t in liste if t.uid != termin.uid]
            elif neu is None and umfang == "kuenftige":
                fach[m] = [t for t in liste if t.uid != termin.uid or
                           ical.vergleich(t.beginn) < ical.vergleich(termin.beginn)]
            else:
                fach[m] = [t for t in liste if t.id != termin.id]
        if neu is not None:
            t = termin.kopie(titel=neu.titel, ort=neu.ort, beginn=ical.lokal(neu.beginn), ende=ical.lokal(neu.ende),
                             ganztags=neu.ganztags, farbe=neu.farbe, kal=neu.kal or termin.kal, frei=neu.frei, status=neu.status)
            for m, liste in self.cache.setdefault(t.kal, {}).items():
                a, b = monat_grenzen(m)
                if t.erster_tag < b and t.letzter_tag >= a:
                    liste.append(t)
        self.emit("termine")


# ==================================================================== Zustände (Nebenfaden)
def nicht_da(f):
    return f.domain == "e-cal-client-error-quark" and f.code == int(ECal.ClientError.OBJECT_NOT_FOUND)


def zustand(c, uid):
    """Der vollständige Eintrag: [Stamm, Ausnahme, Ausnahme …] als Text, [] wenn es ihn nicht gibt"""
    try:
        ok, liste = c.get_objects_for_uid_sync(uid, None)
    except GLib.Error as f:
        if nicht_da(f):
            return []
        raise
    comps = [x.get_icalcomponent() for x in liste or []]
    comps.sort(key=lambda x: (bool(ical.rid_text(x)), ical.rid_text(x)))
    return [ical.ohne_spuren(x.as_ical_string()) for x in comps]


def zustand_schreiben(c, uid, vorher, nachher):
    """Bringt den Eintrag von vorher auf nachher, ohne ihn zu löschen und neu anzulegen (Eingeladene bekämen sonst eine Absage)"""
    if not nachher:
        if vorher:
            c.remove_object_sync(uid, None, ALLE, 0, None)
        return None
    neu = [ical.aus_text(x) for x in nachher]
    neu_uid = None
    if len(vorher) + len(nachher) > 2 and lokal(c):
        # Der Abgleichdienst zeigt eine neue Ausnahme in Kalendern auf diesem Mac erst nach seinem Neustart an (sie fehlt in
        # seinem Zeitregister). Auf einmal angelegt stimmt es; hier gibt es keinen Server, der etwas davon verschickt.
        if vorher:
            c.remove_object_sync(uid, None, ALLE, 0, None)
        try:
            c.create_objects_sync(neu, 0, None)
        except GLib.Error:
            if vorher:
                c.create_objects_sync([ical.aus_text(x) for x in vorher], 0, None)
            raise
        return None
    if not vorher:
        ok, neu_uid = c.create_object_sync(neu[0], 0, None)
        if neu_uid and neu_uid != uid:
            for x in neu[1:]:
                x.set_uid(neu_uid)
    alt = {ical.rid_text(ical.aus_text(x)): x for x in vorher}
    soll = {ical.rid_text(x) for x in neu}
    # Erst die Ausnahmen, dann die Serie: Beim Entfernen schreibt der Abgleichdienst ein EXDATE in die Serie (mit ONLY_THIS sogar
    # eine EXRULE, die alles davor versteckt). Die Serie danach im Ganzen geschrieben stimmt wieder.
    fort = [rid for rid in alt if rid and rid not in soll]
    for rid in fort:
        try:
            c.remove_object_sync(uid, rid, THIS, 0, None)
        except GLib.Error as f:
            if not nicht_da(f):
                raise
    if vorher and (vorher[0] != nachher[0] or fort):
        c.modify_object_sync(neu[0], ALLE if not ical.rid_text(neu[0]) else THIS, 0, None)
    for x, roh in zip(neu, nachher):
        rid = ical.rid_text(x)
        if rid and x is not neu[0] and alt.get(rid) != roh:
            c.modify_object_sync(x, THIS, 0, None)
    return neu_uid


def lokal(c):
    q = c.get_source()
    return any(q.has_extension(a) and q.get_extension(a).get_backend_name() == "local" for a in (TERMINE, AUFGABEN))


def uid_tauschen(ics, uid):
    c = ical.aus_text(ics)
    c.set_uid(uid)
    return c.as_ical_string()


def stamm_und_ausnahmen(texte):
    comps = [ical.aus_text(x) for x in texte]
    return comps[0], comps[1:]


def mit_ausnahme(comps, termin):
    """Das gezeigte Vorkommen als eigene Ausnahme: (alle Einträge, diese Ausnahme)"""
    for x in comps:
        if ical.rid_text(x) and gleiche_rid(x, termin.rid):
            return comps, x
    stamm = comps[0]
    x = ical.klon(stamm)
    for art in (P.RRULE_PROPERTY, P.RDATE_PROPERTY, P.EXDATE_PROPERTY, P.EXRULE_PROPERTY, P.RECURRENCEID_PROPERTY):
        ical.weg(x, art)
    b0, e0 = ical.anfang_ende(stamm)
    z = b0.tzinfo if isinstance(b0, datetime.datetime) else None
    b = rid_wert(termin.rid, z)
    e = b + (e0 - b0) if z is None else (b.astimezone(ical.UTC) + (e0 - b0)).astimezone(z)
    ical.setzen(x, P.DTSTART_PROPERTY, ical.zeile_zeit("DTSTART", b))
    ical.weg(x, P.DURATION_PROPERTY)
    ical.setzen(x, P.DTEND_PROPERTY, ical.zeile_zeit("DTEND", e))
    ical.dazu(x, ical.zeile_zeit("RECURRENCE-ID", b))
    comps.append(x)
    return comps, x


def rid_wert(rid, z):
    """20261208T090000 -> Zeitpunkt in der Zone der Serie"""
    if len(rid) == 8:
        return datetime.datetime.strptime(rid, "%Y%m%d").date()
    if rid.endswith("Z"):
        return datetime.datetime.strptime(rid, "%Y%m%dT%H%M%SZ").replace(tzinfo=ical.UTC).astimezone(z or ical.ortszone())
    return datetime.datetime.strptime(rid, "%Y%m%dT%H%M%S").replace(tzinfo=z or ical.ortszone())


def gleiche_rid(comp, rid):
    a = ical.rid_zeit(comp)
    z = a.tzinfo if isinstance(a, datetime.datetime) else None
    return ical.vergleich(a) == ical.vergleich(rid_wert(rid, z))


def ohne_vorkommen(texte, rid, termin):
    """Ein Vorkommen streichen: EXDATE am Stamm, die Ausnahme dazu fällt weg"""
    stamm, aus = stamm_und_ausnahmen(texte)
    if not stamm.get_first_property(P.RRULE_PROPERTY) and not stamm.get_first_property(P.RDATE_PROPERTY):
        rest = [x for x in [stamm] + aus if not gleiche_rid(x, rid)] if ical.rid_text(stamm) else []
        return [x.as_ical_string() for x in rest]
    b0, _e = ical.anfang_ende(stamm)
    z = b0.tzinfo if isinstance(b0, datetime.datetime) else None
    ical.dazu(stamm, ical.zeile_zeit("EXDATE", rid_wert(rid, z)))
    aus = [x for x in aus if not gleiche_rid(x, rid)]
    return [x.as_ical_string() for x in [stamm] + aus]


def teilen(texte, termin):
    """Serie vor diesem Vorkommen beenden: (alter Teil, neuer Stamm als Eintrag oder None). Alter Teil [] = es war das erste."""
    stamm, aus = stamm_und_ausnahmen(texte)
    b0, e0 = ical.anfang_ende(stamm)
    z = b0.tzinfo if isinstance(b0, datetime.datetime) else None
    hier = rid_wert(termin.rid, z)
    r = stamm.get_first_property(P.RRULE_PROPERTY)
    if r is None:
        return [], None
    if ical.vergleich(hier) <= ical.vergleich(b0):
        return [], stamm
    regel = ical.Regel.lesen(r.get_value_as_string())
    neu = ical.klon(stamm)
    rest = regel.kopie()
    davor = ical.vorkommen_vor(stamm, hier)
    if regel.anzahl:
        rest.anzahl = max(1, regel.anzahl - davor)
    if z is None:
        regel.bis = hier - EIN_TAG
    else:
        regel.bis = (hier.astimezone(ical.UTC) - datetime.timedelta(seconds=1)).replace(tzinfo=None)
    regel.anzahl = None
    ical.setzen(stamm, P.RRULE_PROPERTY, "RRULE:" + regel.schreiben())
    ical.setzen(neu, P.RRULE_PROPERTY, "RRULE:" + rest.schreiben())
    ical.setzen(neu, P.DTSTART_PROPERTY, ical.zeile_zeit("DTSTART", hier))
    ical.weg(neu, P.DURATION_PROPERTY)
    ende = hier + (e0 - b0) if z is None else (hier.astimezone(ical.UTC) + (e0 - b0)).astimezone(z)
    ical.setzen(neu, P.DTEND_PROPERTY, ical.zeile_zeit("DTEND", ende))
    neu.set_uid(ical.neue_uid())
    grenze = ical.vergleich(hier)
    behalten = [x for x in aus if ical.vergleich(ical.rid_zeit(x)) < grenze]
    return [x.as_ical_string() for x in [stamm] + behalten], neu


def aendern_planen(vorher, termin, neu, alt, umfang, ich):
    """[(uid, vorher, nachher)] für eine Änderung"""
    if umfang == "diese" and termin.serie:
        comps, x = mit_ausnahme([ical.aus_text(v) for v in vorher], termin)
        n = neu.kopie()
        n.regel = alt.regel                 # eine Ausnahme hat keine eigene Regel
        ical.anwenden(x, n, alt, ich)
        ical.weg(x, P.RRULE_PROPERTY)
        ical.hoeher(x)
        if neu.kal and neu.kal != termin.kal:       # nur dieses in einen anderen Kalender: dort ein einzelner Termin
            ical.weg(x, P.RECURRENCEID_PROPERTY)
            x.set_uid(ical.neue_uid())
            return [(x.get_uid(), [], [x.as_ical_string()])]
        return [(termin.uid, vorher, [c.as_ical_string() for c in comps])]
    if umfang == "kuenftige" and termin.serie:
        alter, stamm = teilen(vorher, termin)
        if alter:
            n = neu.kopie()
            if n.regel and alt.regel and n.regel == alt.regel and alt.regel.anzahl:
                n.regel = ical.Regel.lesen(stamm.get_first_property(P.RRULE_PROPERTY).get_value_as_string())
            a = alt.kopie()
            a.regel = n.regel if n.regel == alt.regel or (alt.regel and alt.regel.anzahl) else a.regel
            regel_mitziehen(n, a)
            ical.anwenden(stamm, n, a, ich)
            return [(termin.uid, vorher, alter), (stamm.get_uid(), [], [stamm.as_ical_string()])]
        # vom ersten an = alle
    stamm, aus = stamm_und_ausnahmen(vorher)
    n = neu.kopie()
    b0, e0 = ical.anfang_ende(stamm) if termin.art == "termin" else (None, None)
    if termin.serie and termin.art == "termin" and termin.rid and b0 is not None:
        a = alt.kopie()
        if n.beginn != alt.beginn or n.ende != alt.ende or n.ganztags != alt.ganztags:
            regel_mitziehen(n, a)
            if n.ganztags == alt.ganztags:
                # Die Serie rückt um dieselbe Spanne wie das gezeigte Vorkommen (nach der Wanduhr)
                z = b0.tzinfo if isinstance(b0, datetime.datetime) else None
                ab, nb = alt.beginn, n.beginn
                if z is not None and isinstance(nb.tzinfo, type(z)) and nb.tzinfo != alt.beginn.tzinfo:
                    delta, dauer = nb.replace(tzinfo=None) - ab.astimezone(nb.tzinfo).replace(tzinfo=None), n.ende - n.beginn
                    b1 = ical.plus(b0.astimezone(nb.tzinfo), delta)
                else:
                    delta = (nb.replace(tzinfo=None) - ab.replace(tzinfo=None)) if z is not None else nb - ab
                    dauer = n.ende - n.beginn
                    b1 = ical.plus(b0, delta)
                ical.ausnahmen_verschieben(stamm, delta)
                n.beginn, n.ende = b1, b1 + dauer if z is None else (b1.astimezone(ical.UTC) + dauer).astimezone(b1.tzinfo)
                neu_aus = []
                for x in aus:
                    if delta:
                        rz = ical.rid_zeit(x)
                        ical.setzen(x, P.RECURRENCEID_PROPERTY, ical.zeile_zeit("RECURRENCE-ID", ical.plus(rz, delta)))
                    neu_aus.append(x)
                aus = neu_aus
            else:
                tag = b0.date() if isinstance(b0, datetime.datetime) else b0
                versatz = (n.beginn.date() if not n.ganztags else n.beginn) - alt_tag(alt)
                b1 = tag + versatz
                if n.ganztags:
                    n.beginn, n.ende = b1, b1 + (n.ende - n.beginn)
                else:
                    d = n.ende - n.beginn
                    n.beginn = datetime.datetime.combine(b1, n.beginn.timetz())
                    n.ende = n.beginn + d
                aus = []                    # Ausnahmen passen nicht mehr zu ganztags/mit Uhrzeit
                ical.weg(stamm, P.EXDATE_PROPERTY)
            a.beginn, a.ende = None, None   # sicher schreiben
        ical.anwenden(stamm, n, a, ich)
        # Titel, Ort und Co. gelten auch für die Ausnahmen, wenn sie dort noch gleich waren
        for x in aus:
            hier = ical.lesen(x)
            m = hier.kopie()
            for f in ("titel", "ort", "notiz", "url", "farbe", "wecker", "frei", "privat", "reise", "gaeste", "kategorien"):
                if getattr(neu, f) != getattr(alt, f) and (f == "wecker" or getattr(hier, f) == getattr(alt, f)):
                    setattr(m, f, getattr(neu, f))
            ical.anwenden(x, m, hier, ich)
        if not n.regel:
            aus = []
    else:
        ical.anwenden(stamm, n, alt, ich)
    ical.hoeher(stamm)
    return [(termin.uid, vorher, [x.as_ical_string() for x in [stamm] + aus])]


def alt_tag(e):
    return e.beginn if e.ganztags else e.beginn.date()


def regel_mitziehen(neu, alt):
    """Rückt der Termin auf einen anderen Tag, wandern Wochentag und Monatstag der Regel mit (wenn man sie nicht selbst änderte)"""
    if neu.regel and alt.regel and neu.regel == alt.regel:
        a, b = alt_tag(alt), alt_tag(neu)
        if a != b:
            neu.regel = neu.regel.kopie()
            neu.regel.verschieben(a, b)
            if isinstance(neu.regel.bis, datetime.datetime):
                neu.regel.bis += b - a


def weiterruecken(comp):
    """Wiederkehrende Aufgabe: Fälligkeit auf das nächste Mal; False, wenn keines mehr kommt"""
    r = comp.get_first_property(P.RRULE_PROPERTY)
    f = ical.zu_python(comp.get_due()) if comp.get_first_property(P.DUE_PROPERTY) else None
    if f is None:
        return False
    regel = ical.Regel.lesen(r.get_value_as_string())
    it = I.RecurIterator.new(r.get_rrule(), comp.get_due())
    ab = max(ical.vergleich(f), ical.vergleich(datetime.date.today()) - datetime.timedelta(seconds=1)) if not isinstance(
        f, datetime.datetime) else max(ical.vergleich(f), datetime.datetime.now(ical.UTC))
    z, n = getattr(f, "tzinfo", None), 0
    while n < 4000:
        t = it.next()
        if t is None or t.is_null_time():
            return False
        w = ical.zu_python(t, getattr(z, "key", None))
        n += 1
        if ical.vergleich(w) > ab:
            break
    else:
        return False
    if regel.anzahl:
        if regel.anzahl <= n - 1:
            return False
        regel.anzahl -= n - 1
        ical.setzen(comp, P.RRULE_PROPERTY, "RRULE:" + regel.schreiben())
    ical.setzen(comp, P.DUE_PROPERTY, ical.zeile_zeit("DUE", w))
    ical.setzen(comp, P.DTSTART_PROPERTY, ical.zeile_zeit("DTSTART", w))
    ical.erledigen(comp, False)
    return True
