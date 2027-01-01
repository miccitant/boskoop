#!/usr/bin/env python3
"""Prüft die Flaschenpost ohne iPhone und ohne BlueFerry.

  python3 programme/nachrichten/pruefen.py            alle Prüfungen
  python3 programme/nachrichten/pruefen.py --bilder ORDNER   dazu Bilder vom Fenster

Ein nachgemachtes BlueFerry (gleiche D-Bus-Schnittstelle wie 0.9.1, api_version 2) liefert erfundene Nachrichten.
1. Daten: Codes erkennen, Links, Zeiten, Gliedern. 2. Fenster: Liste, Verlauf, Senden, Fehler, neue Nachricht, Gruppen,
Klick auf eine Mitteilung, Löschen. 3. Koppeln mit einem nachgemachten Befehl „blueferry“.
Braucht python3-gi, GTK 3 und ein Display (sonst startet es Xvfb, falls vorhanden).
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
BILDER = sys.argv[sys.argv.index("--bilder") + 1] if "--bilder" in sys.argv else os.environ.get("NACHRICHTEN_BILDER", "")
ROLLE = os.environ.get("NACHRICHTEN_PRUEFUNG")
NAME, PFAD = "io.weirdware.BlueFerry", "/io/weirdware/BlueFerry"

FALSCH = r'''#!/usr/bin/env python3
import json, os, sys, time
A = sys.argv[1:]
def raus(e): print(json.dumps(e), flush=True)
def ja(): return sys.stdin.readline().strip() == "yes"
ORT = os.path.expanduser("~/.config/blueferry/local.env")
if A[0] == "pairing-devices-json":
    time.sleep(0.2)
    if os.path.exists(os.path.expanduser("~/keins-da")): raus([]); sys.exit()
    raus([{"mac": "AA:BB:CC:DD:EE:FF", "name": "iPhone von Anna", "likely_iphone": True, "paired": False}])
elif A[0] == "pairing-configuration-json":
    raus({"configured": os.path.exists(ORT), "mac": "AA:BB:CC:DD:EE:FF"})
elif A[0] == "pairing-complete":
    open(os.path.expanduser("~/koppeln.args"), "w").write(" ".join(A))
    raus({"event": "confirmation", "passkey": "", "purpose": "bind"})
    if not ja(): raus({"ok": False, "error": "nein"}); sys.exit(2)
    raus({"event": "confirmation", "passkey": "012345"})
    if not ja(): raus({"ok": False, "error": "abgelehnt"}); sys.exit(2)
    os.makedirs(os.path.dirname(ORT), exist_ok=True); open(ORT, "w").close()
    raus({"event": "transports", "map": False, "pbap": False, "ancs": False}); time.sleep(0.6)
    raus({"event": "transports", "map": True, "pbap": False, "ancs": False}); time.sleep(0.6)
    raus({"event": "transports", "map": True, "pbap": True, "ancs": False}); time.sleep(30)   # wartet noch auf ANCS
    raus({"ok": True})
elif A[0] == "pairing-forget":
    raus({"event": "confirmation", "purpose": "forget"})
    if ja(): os.remove(ORT); raus({"ok": True})
'''

if not ROLLE:
    heim = tempfile.mkdtemp()
    umgebung = dict(os.environ, NACHRICHTEN_PRUEFUNG="1", HOME=heim, GTK_USE_PORTAL="0", NO_AT_BRIDGE="1", GTK_MODULES="",
                    NACHRICHTEN_BILDER=os.path.abspath(BILDER) if BILDER else "", PYTHONDONTWRITEBYTECODE="1",
                    GSETTINGS_BACKEND="memory", GDK_BACKEND="x11", PATH=heim + "/bin:" + os.environ.get("PATH", ""))
    umgebung["LANGUAGE"] = "de"         # die Prüfung vergleicht deutsche Texte
    for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        umgebung.pop(k, None)
    os.makedirs(heim + "/bin")
    os.makedirs(heim + "/.config/blueferry")
    open(heim + "/.config/blueferry/local.env", "w").close()
    with open(heim + "/bin/blueferry", "w") as d:
        d.write(FALSCH)
    os.chmod(heim + "/bin/blueferry", 0o755)
    befehl = ["dbus-run-session", "--", sys.executable, os.path.abspath(__file__)]
    if not os.environ.get("DISPLAY") or BILDER:
        befehl = ["xvfb-run", "-a", "-s", "-screen 0 1100x760x24"] + befehl
    try:
        sys.exit(subprocess.run(befehl, env=umgebung).returncode)
    finally:
        shutil.rmtree(heim, ignore_errors=True)

import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gio, GLib  # noqa: E402

SCHNITT = """<node><interface name="io.weirdware.BlueFerry.Messages1">
<method name="Send"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="out"/></method>
<method name="SendToThreadChecked"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="b" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="out"/></method>
<method name="ListThreads"><arg type="u" direction="in"/><arg type="s" direction="out"/></method>
<method name="MarkThreadRead"><arg type="s" direction="in"/><arg type="u" direction="out"/></method>
<method name="SetThreadStarred"><arg type="s" direction="in"/><arg type="b" direction="in"/><arg type="b" direction="out"/></method>
<method name="FindContacts"><arg type="s" direction="in"/><arg type="s" direction="out"/></method>
<method name="GetContactPhoto"><arg type="s" direction="in"/><arg type="ay" direction="out"/></method>
<method name="GetStatus"><arg type="s" direction="out"/></method>
<method name="DeleteThreads"><arg type="as" direction="in"/><arg type="b" direction="in"/><arg type="u" direction="out"/></method>
<method name="ClearHistory"><arg type="b" direction="in"/></method>
<method name="SetOtpAutocopy"><arg type="b" direction="in"/><arg type="s" direction="out"/></method>
<method name="SetContactPhotos"><arg type="b" direction="in"/><arg type="s" direction="out"/></method>
<method name="SetContactsOnlyNotifications"><arg type="b" direction="in"/><arg type="b" direction="out"/></method>
<method name="SetNotificationPolicy"><arg type="s" direction="in"/><arg type="s" direction="out"/></method>
<method name="ReconnectPhone"><arg type="s" direction="out"/></method>
<method name="UnlockStorage"><arg type="s" direction="out"/></method>
</interface></node>"""
JETZT = datetime.datetime.now().replace(microsecond=0)


def vor(minuten):
    return (JETZT - datetime.timedelta(minutes=minuten)).isoformat()


_nr = [0]


def n(text, minuten, ich=False, wer="", gelesen=True):
    _nr[0] += 1
    return {"handle": "h%d" % _nr[0], "address": "", "body": text, "timestamp": vor(minuten), "outgoing": ich, "sender": wer,
            "read": gelesen, "body_truncated": False}


def u(key, name, texte, an=None, **mehr):
    return dict({"key": key, "name": name, "is_group": False, "recipients": [an or "+43 664 1234567"], "reply_ready": True,
                 "messages": texte, "last_ts": texte[-1]["timestamp"], "starred": False, "aliases": []}, **mehr)


class Falsch:
    """BlueFerry zum Üben, im selben Prozess auf eigener Verbindung"""

    def __init__(self):
        self.rufe, self.fehler = [], None
        self.stand = {"api_version": 2, "map": True, "pbap": True, "ancs": False, "storage_state": "ready", "initializing": False,
                      "storage_policy": "encrypted", "history_retention_days": 30, "otp_autocopy": False, "contact_photos": False,
                      "contacts_only_notifications": False, "notification_policy": "messages", "phone_battery_level": 82}
        viele = [n("Nachricht Nummer %d" % i, 9000 - i, i % 3 == 0) for i in range(200)]
        self.us = [
            u("a", "Anna Berger", [
                n("Hast du die Fotos vom Wochenende schon gesehen?", 1500), n("Ja, das vom See ist das beste 😍", 1495, True),
                n("🏔️", 1494, True), n("Kommst du heute mit zum Markt?", 42), n("Ich wär so gegen zehn dort, vor dem Brunnen.", 41),
                n("Gern! Ich bring die Äpfel gleich mit.", 38, True), n("Super, bis dann 👋", 2, gelesen=False),
                n("Hier noch der Plan: https://www.beispiel.at/markt?tag=sa", 1, gelesen=False)], an="+43 664 1111111"),
            u("bank", "MeineBank", [n("Ihre TAN lautet 482913. Geben Sie sie niemandem weiter.", 12, gelesen=False)], an="6226",
              reply_ready=False),
            u("g", "Familie", [n("Wer kocht am Sonntag?", 300, wer="Mama"), n("Ich!", 290, wer="Jonas"), n("Ich bring Nachtisch", 280, True)],
              an="+43 1", is_group=True, recipients=["+43 664 2", "+43 664 3"], roster_warning_id="w1"),
            u("g2", "+43 664 9, +43 664 8", [n("Training fällt aus", 2000, wer="Trainer")], is_group=True, recipients=[], reply_ready=False),
            u("v", "Peter <b>Lang</b>", viele, an="+43 664 5"),
            u("m", "Mia Hofer", [n("Danke dir!", 4000)], an="mia@beispiel.at", starred=True),
            u("p", "Paul Steiner", [n("Passt, bis morgen", 5000, True)], an="+43 664 7", starred=True)]
        self.bus = Gio.DBusConnection.new_for_address_sync(
            os.environ["DBUS_SESSION_BUS_ADDRESS"],
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        self.bus.register_object(PFAD, Gio.DBusNodeInfo.new_for_xml(SCHNITT).interfaces[0], self.ruf, None, None)
        Gio.bus_own_name_on_connection(self.bus, NAME, 0, None, None)

    def melde(self, was="HistoryChanged"):
        self.bus.emit_signal(None, PFAD, NAME + ".Events1", was,
                             GLib.Variant("(a{sv})", ({},)) if was == "HistoryChanged" else None)

    def finde(self, key):
        return next((x for x in self.us if x["key"] == key), None)

    def dazu(self, t, neu):
        t["messages"].append(neu)
        t["last_ts"] = neu["timestamp"]

    def ruf(self, _b, _w, _p, _s, m, werte, antwort):
        w = werte.unpack()
        self.rufe.append((m, w))
        if self.fehler and m in self.fehler:
            return antwort.return_dbus_error(NAME + ".Error." + self.fehler[m], "gewollt")
        e = None
        if m == "ListThreads":
            e = ("s", json.dumps(self.us))
        elif m == "GetStatus":
            e = ("s", json.dumps(self.stand))
        elif m in ("SetOtpAutocopy", "SetContactPhotos"):
            self.stand["otp_autocopy" if m == "SetOtpAutocopy" else "contact_photos"] = w[0]
            e = ("s", "{}")
        elif m == "MarkThreadRead":
            for t in self.finde(w[0])["messages"]:
                t["read"] = True
            e = ("u", 1)
        elif m == "SendToThreadChecked":
            t = self.finde(w[0])
            if t["is_group"] and w[3] != "\n".join([t.get("roster_warning_id", ""), *sorted(t["recipients"])]):
                return antwort.return_dbus_error(NAME + ".Error.ConfirmationRequired", "token")
            self.dazu(t, n(w[1], 0, True))
            e = ("s", "/x")
        elif m == "Send":
            self.us.append(u("neu", "Neu", [n(w[1], 0, True)], an=w[0]))
            e = ("s", "/x")
        elif m == "FindContacts":
            e = ("s", json.dumps([k for k in (
                {"name": "Anna Berger", "address": "+43 664 1111111"}, {"name": "Anton Maier", "address": "+43 699 222"},
                {"name": "Andrea Wolf", "address": "andrea@beispiel.at"}) if w[0].casefold() in k["name"].casefold()]))
        elif m == "GetContactPhoto":
            e = ("ay", b"")
        elif m == "SetThreadStarred":
            self.finde(w[0])["starred"] = w[1]
            e = ("b", w[1])
        elif m == "DeleteThreads":
            self.us = [x for x in self.us if x["key"] not in w[0]]
            e = ("u", 1)
        elif m == "ClearHistory":
            self.us = []
        elif m == "SetContactsOnlyNotifications":
            self.stand["contacts_only_notifications"] = w[0]
            e = ("b", w[0])
        else:
            e = ("s", "started")
        antwort.return_value(GLib.Variant("(%s)" % e[0], (e[1],)) if e else None)
        if m in ("SendToThreadChecked", "Send", "MarkThreadRead"):
            self.melde()

    def wie_oft(self, m):
        return sum(1 for r in self.rufe if r[0] == m)


sys.path.insert(0, HIER)
from nachrichten import daten, dienst  # noqa: E402
FEHLER = []


def ok(bed, text, mehr=""):
    print(("  ok    " if bed else "  FEHLER ") + text + ("" if bed else "  " + str(mehr)))
    if not bed:
        FEHLER.append(text)


print("Daten:")
for text, soll in (("Dein Bestätigungscode lautet 123456.", "123456"), ("123456 ist dein WhatsApp-Code", "123456"),
                   ("G-123456 is your Google verification code", "123456"), ("Ihre mTAN: 83921 für 250,00 EUR", "83921"),
                   ("Your code is 482 913", "482913"), ("TAN 445566 Überweisung", "445566"), ("Rechnung 20261234 über 4500 EUR", None),
                   ("Ruf mich an 0664 1234567", None), ("Treffen um 1830 Uhr", None), ("Türcode 4821", None)):
    ok(daten.code(text) == soll, "Code in „%s“: %s" % (text, soll), daten.code(text))
ok(daten.auszeichnen("<b>x</b> & www.orf.at.") == '&lt;b&gt;x&lt;/b&gt; &amp; <a href="https://www.orf.at">www.orf.at</a>.',
   "Text bleibt wörtlich, Adressen werden Links", daten.auszeichnen("<b>x</b> & www.orf.at."))
ok("<a" not in daten.auszeichnen("https://bank.at@boese.example/ http://a\u202eb.at file:///etc/passwd javascript:alert(1)"),
   "verdächtige Adressen werden kein Link")
ok(daten.sichere_adresse("https://orf.at/a?b=1") and not daten.sichere_adresse("file:///etc/passwd"), "nur http und https öffnen")
ok(daten.nur_emoji("👍🏽") and not daten.nur_emoji("ok 👍") and not daten.nur_emoji("12"), "einzelne Emoji groß")
ok(daten.ist_adresse("+43 (0)664 / 12-34") and daten.ist_adresse("a@b.at") and not daten.ist_adresse("Anna"), "Nummer oder Adresse erkannt")
ok(daten.zeit("quatsch") == 0.0 and daten.zeit("2026-12-31T12:00:00Z") > 0, "unlesbare Zeit stört nicht")
ok(daten.lesen([None, 3, {"key": ""}, {"key": "x", "messages": "nein" and None}])[0].key == "x", "kaputte Einträge stören nicht")

from gi.repository import Gdk, Gtk  # noqa: E402
from nachrichten.app import App  # noqa: E402


def laufen(sekunden=0.25, bis=None):
    ende = time.time() + (sekunden if bis is None else 6)
    while time.time() < ende:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if bis and bis():
            return True
        time.sleep(0.005)
    return bis is None


def bild(name):
    if not BILDER:
        return
    os.makedirs(BILDER, exist_ok=True)
    laufen(0.4)
    w = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(os.path.join(BILDER, name + ".png"), "png", [], [])


def blasen(w):
    from nachrichten.blasen import Blase
    raus = []

    def gehen(k):
        if isinstance(k, Blase):
            raus.append(k)
        elif isinstance(k, Gtk.Container):
            for x in k.get_children():
                gehen(x)
    gehen(w)
    return raus


print("Fenster:")
falsch = Falsch()
app = App()
app.register(None)
f = app._zeigen()
ok(laufen(bis=lambda: f.key == "a"), "öffnet die neueste Unterhaltung", f.key)
f.is_active = lambda: True      # ohne Fensterverwaltung wird kein Fenster aktiv
f._gelesen()
laufen()
ok(("MarkThreadRead", ("a",)) in falsch.rufe and ("MarkThreadRead", ("bank",)) not in falsch.rufe, "nur die offene gilt als gelesen")
ok(len(blasen(f.verlauf)) == 8 and f.titel.get_text() == "Anna Berger", "Verlauf mit allen Nachrichten", len(blasen(f.verlauf)))
ok([b.spitze for b in blasen(f.verlauf)][3:] == [False, True, True, False, True], "Spitze nur an der letzten einer Folge",
   [b.spitze for b in blasen(f.verlauf)])
ok(len(f.oben.get_children()) == 2 and not f.zeilen["m"].get_child_visible(), "angeheftete stehen oben statt in der Liste")
bild("1-verlauf")

f._schreiben("Bis gleich!")
laufen(0.05)
ok(f.aktion["senden"].get_enabled(), "Senden geht, sobald etwas dasteht")
alt = len(blasen(f.verlauf))
f.senden()
ok(len(blasen(f.verlauf)) == alt + 1 and f.geschrieben() == "", "Blase ist sofort da, das Feld leer")
laufen(0.5)
ok([b.text.text for b in blasen(f.verlauf)].count("Bis gleich!") == 1 and not blasen(f.verlauf)[-1].text.stand,
   "nach dem Senden steht sie genau einmal da")
f._schreiben("Bis gleich!")
f.senden()
laufen(0.5)
ok([b.text.text for b in blasen(f.verlauf)].count("Bis gleich!") == 2, "derselbe Text ein zweites Mal geht auch")
falsch.fehler = {"SendToThreadChecked": "NotReady"}
f._schreiben("Geht nicht raus")
f.senden()
laufen(0.4)
ok(blasen(f.verlauf)[-1].text.stand == "fehler" and "nicht verbunden" in f.melde.get_text(), "Fehler steht an der Nachricht")
bild("2-nicht-gesendet")
falsch.fehler = {"SendToThreadChecked": "SendOutcomeUnknown"}
f._nochmal_senden(blasen(f.verlauf)[-1].text)
laufen(0.4)
ok(blasen(f.verlauf)[-1].text.stand == "unklar", "unklarer Ausgang heißt nicht „nicht gesendet“")
falsch.fehler = None
f._nochmal_senden(blasen(f.verlauf)[-1].text)
laufen(0.5)
ok([b.text.text for b in blasen(f.verlauf)].count("Geht nicht raus") == 1 and not blasen(f.verlauf)[-1].text.stand, "nochmal senden klappt")

f._schreiben("Entwurf für Anna")
f.oeffnen("bank")
laufen()
ok(not f.eingabe.is_sensitive() and "nicht antworten" in f.melde.get_text(), "einem Dienst kann man nicht antworten")
ok(f.zeilen["a"].text.get_text().startswith("Entwurf"), "Entwurf steht in der Liste", f.zeilen["a"].text.get_text())
knopf = [k for k in f.verlauf.get_children()[-1].get_children() if isinstance(k, Gtk.Button)]
knopf and knopf[0].clicked()
laufen(0.1)
ok(bool(knopf) and Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() == "482913", "Code mit einem Klick kopiert")
bild("3-code")
f.oeffnen("a")
ok(f.geschrieben() == "Entwurf für Anna", "Entwurf kommt zurück")
f._schreiben("")

f.oeffnen("v")
laufen(0.4)
adj = f.rollen.get_vadjustment()
ok(len(blasen(f.verlauf)) == 60 and adj.get_value() >= adj.get_upper() - adj.get_page_size() - 2, "langer Verlauf: die neuesten 60, ganz unten",
   (len(blasen(f.verlauf)), adj.get_value(), adj.get_upper()))
adj.set_value(20)
laufen(0.5)
ok(len(blasen(f.verlauf)) == 120 and adj.get_value() > 200, "ältere kommen beim Hochrollen, die Stelle bleibt",
   (len(blasen(f.verlauf)), adj.get_value()))
stelle = adj.get_value()
falsch.dazu(falsch.finde("v"), n("Neu herein", 0, gelesen=False))
falsch.melde()
laufen(0.5)
ok(abs(adj.get_value() - stelle) < 80, "neue Nachricht reißt beim Nachlesen nicht nach unten", (stelle, adj.get_value()))
ok(f.titel.get_text() == "Peter <b>Lang</b>", "Name bleibt wörtlich")

f.oeffnen("g")
laufen()
ok(f.eingabe.is_sensitive() and len([1 for z in f.gezeigt if z[0] == "wer"]) == 2, "Gruppe: Namen über den Blasen")
fragen = []
f._fragen = lambda *a, **k: fragen.append(a) or True
f._schreiben("Ich komme")
f.senden()
laufen(0.5)
ok(len(fragen) == 1 and falsch.finde("g")["messages"][-1]["body"] == "Ich komme", "Gruppe: fragt nach und sendet an genau diese Teilnehmer")
f.oeffnen("g2")
laufen()
ok(not f.eingabe.is_sensitive() and "Gruppe" in f.melde.get_text(), "Gruppe ohne bekannte Teilnehmer: nur lesen")
bild("4-gruppe")

f.neu()
f.an.set_text("an")
laufen(bis=lambda: f.treffer.get_visible())
ok(len(f.treffer.get_children()) == 3, "Vorschläge aus den Kontakten", len(f.treffer.get_children()))
bild("5-neu")
f._an_gewaehlt("Anton Maier", "+43 699 222")
f._schreiben("Servus Anton")
f.senden()
laufen(0.6)
ok(("Send", ("+43 699 222", "Servus Anton")) in falsch.rufe and f.key == "neu" and not f.neue, "neue Nachricht öffnet danach ihre Unterhaltung", f.key)
f.neu()
f.an.set_text("Anna Berger")
f._an_gewaehlt("Anna Berger", "+436641111111")
ok(f.key == "a" and not f.neue, "gibt es die Unterhaltung schon, geht sie auf")
f.neu()
f.an.set_text("Unfug")
f._schreiben("Hallo")
davor = falsch.wie_oft("Send")
f.senden()
laufen(0.4)
ok(falsch.wie_oft("Send") == davor and f.neue, "ohne gültigen Empfänger geht nichts hinaus")

nummer = falsch.finde("m")["messages"][0]["handle"]
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
fertig = []
bus.call(NAME + ".Client.Gtk", PFAD + "/Client", NAME + ".Client", "OpenMessage", GLib.Variant("(ss)", (nummer, "")), None, 0, 5000,
         None, lambda b, e: fertig.append(b.call_finish(e)))
laufen(bis=lambda: bool(fertig) and f.key == "m")
ok(f.key == "m" and not f.neue, "Klick auf die Mitteilung öffnet die Unterhaltung", f.key)
spaet = n("Kommt gleich", 0)
f.zeige_nachricht(spaet["handle"])
falsch.dazu(falsch.finde("p"), spaet)
falsch.melde()
laufen(0.5)
ok(f.key == "p", "auch wenn die Nachricht erst danach geladen ist", f.key)

f.suche.set_text("markt")
laufen(0.5)
ok([k for k, z in f.zeilen.items() if z.get_child_visible()] == ["a"], "Suche findet Text in Nachrichten",
   [k for k, z in f.zeilen.items() if z.get_child_visible()])
f.suche.set_text("")
laufen(0.3)
falsch.finde("a")["key"] = "a2"
falsch.finde("a2")["aliases"] = ["a"]
f.oeffnen("a")
falsch.melde()
laufen(0.5)
ok(f.key == "a2", "umbenannte Unterhaltung bleibt offen", f.key)

falsch.stand["map"] = False
falsch.melde("StatusChanged")
laufen(0.4)
ok(f.banner.get_visible() and "Verbinde" in f.banner_text.get_text() and falsch.wie_oft("ReconnectPhone") == 1,
   "getrenntes iPhone: verbindet sich von selbst", f.banner_text.get_text())
f._verbunden_um -= 20
falsch.melde("StatusChanged")
laufen(0.3)
ok("nicht in der Nähe" in f.banner_text.get_text() and falsch.wie_oft("ReconnectPhone") == 1, "klappt das nicht, steht da, woran es liegt")
falsch.stand.update(map=True, storage_state="locked")
falsch.melde("StatusChanged")
laufen(0.4)
ok("gesperrt" in f.banner_text.get_text(), "gesperrter Verlauf lässt sich entsperren")
ok(falsch.wie_oft("UnlockStorage") == 1, "und wird beim ersten Mal von selbst entsperrt", falsch.wie_oft("UnlockStorage"))
falsch.stand["storage_state"] = "ready"
falsch.melde("StatusChanged")
laufen(0.4)
ok(not f.banner.get_visible(), "ist alles gut, steht nichts da")

app._einstellungen()
laufen(0.3)
s = app.einstellfenster.schalter
ok(not s[0][0].get_active() and falsch.wie_oft("SetOtpAutocopy") == 0, "Einstellungen zeigen den Stand, ohne etwas zu ändern")
bild("6-einstellungen")
s[0][0].set_active(True)
laufen(0.4)
ok(falsch.stand["otp_autocopy"] is True and s[0][0].get_active(), "Schalter für die Codes wirkt")
app.einstellfenster.destroy()
f.loeschen(f.offen())
laufen(0.5)
ok(falsch.finde("a2") is None and "a2" not in f.zeilen, "Unterhaltung gelöscht")
falsch.us = []
falsch.melde()
laufen(0.5)
ok(f.key is None and f.nichts.get_visible() and not blasen(f.verlauf), "ohne Nachrichten bleibt alles ruhig")

print("Koppeln:")


def texte(w):
    raus = []
    for k in w.get_children():
        if isinstance(k, Gtk.Label):
            raus.append(k.get_text())
        if isinstance(k, Gtk.Button):
            raus.append("[%s]" % k.get_label())
        elif isinstance(k, Gtk.Container):
            raus += texte(k)
    return raus


def druecken(w, name):
    for k in w.get_children():
        if isinstance(k, Gtk.Button) and k.get_label() == name:
            k.clicked()
            return True
        if isinstance(k, Gtk.Container) and druecken(k, name):
            return True
    return False


wie = ["alt"]
dienst.bluetooth_kann = lambda antwort: antwort(wie[0])
f.entfernen()
ok(laufen(bis=lambda: f.seiten.get_visible_child_name() == "koppeln") and not dienst.eingerichtet(), "iPhone getrennt, Einrichtung geht auf")
ok(any("4.0" in t for t in texte(f.koppeln)), "altes Bluetooth wird vorher erklärt", texte(f.koppeln))
wie[0] = "ja"
open(os.path.expanduser("~/keins-da"), "w").close()
f.koppeln.anfangen()
laufen(1.6)
ok(any("Bluetooth" in t for t in texte(f.koppeln)) and not any(t.startswith("[") for t in texte(f.koppeln)),
   "sucht gleich beim Öffnen, ohne Knopf", texte(f.koppeln))
bild("7-willkommen")
os.remove(os.path.expanduser("~/keins-da"))
ok(laufen(bis=lambda: any("iPhone von Anna" in t for t in texte(f.koppeln))), "sucht von selbst weiter und findet das iPhone", texte(f.koppeln))
bild("7a-gefunden")
druecken(f.koppeln, "Koppeln")
ok(laufen(bis=lambda: "012 345" in texte(f.koppeln)), "Code zum Vergleichen", texte(f.koppeln))
bild("8-code")
ok(not os.path.exists(os.path.expanduser("~/.config/blueferry/local.env")), "ohne Bestätigung ist nichts gekoppelt")
druecken(f.koppeln, "Ja, gleich")
ok(laufen(bis=lambda: "Kontakte synchronisieren" in texte(f.koppeln)), "Schalter am iPhone erklärt", texte(f.koppeln))
bild("9-schalter")
falsch.stand["otp_autocopy"] = False
ok(laufen(bis=lambda: f.seiten.get_visible_child_name() == "chats"), "danach gehen die Nachrichten auf", f.seiten.get_visible_child_name())
laufen(0.3)
ok(falsch.stand["otp_autocopy"] is True, "Codes kopieren ist nach dem Koppeln an")
app._beenden()
laufen(0.1)
ok(app.fenster is None, "beendet sauber")

print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d FEHLER: %s" % (len(FEHLER), "; ".join(FEHLER))))
sys.exit(1 if FEHLER else 0)
