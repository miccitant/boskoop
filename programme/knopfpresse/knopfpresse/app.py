"""Das Fenster der Knopfpresse.

Die Oberfläche ist die Seite in web/ (dieselbe wie die Knopfpresse im Browser). Sie läuft hier in einem WebKit-Fenster
ohne Internet: geladen wird nur aus dem Programmordner, alles andere ist gesperrt. Was die Seite vom System braucht
(sichern, merken, Icons einsetzen), fragt sie über eine Brücke an; geprüft wird jede Anfrage hier und in einsetzen.py.
"""
import base64
import hashlib
import json
import os
import queue
import re
import sys
import threading

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, WebKit2  # noqa: E402

from . import einsetzen  # noqa: E402
from .text import _, NAME, SPRACHE  # noqa: E402

HIER = os.path.dirname(os.path.realpath(__file__))
WEB = next((w for w in (os.path.join(HIER, "web"), os.path.join(os.path.dirname(HIER), "web")) if os.path.isdir(w)), HIER)
START = "knopfpresse://app/index.html"
ARTEN = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2"}
# Kein Netz, keine fremden Skripte. "unsafe-eval" und blob: brauchen die eigenen Zeichenprogramme der Icons
# (sie laufen in einem Arbeiter, der die Seite nicht anfassen kann).
REGELN = ("default-src 'none'; script-src knopfpresse: blob: 'unsafe-eval'; worker-src blob:; style-src knopfpresse: "
          "'unsafe-inline'; img-src knopfpresse: data: blob:; font-src knopfpresse:; form-action 'none'; base-uri 'none'")
MERKEN_MAX = 24 * 1024 * 1024
# Was der Obstkorb nicht im Raster zeigt, wandelt „Alle Apps umwandeln“ auch nicht um. Dieselben Listen wie in
# programme/obstkorb/boskoop-obstkorb (pruefen.py vergleicht sie).
OBEN = {"boskoop-einstellungen", "timeshift-gtk", "mintinstall", "boskoop-appstore", "boskoop-hilfen",
        "org.gnome.Software", "boskoop-akku", "boskoop-akku-limit"}
NUR_SUCHE = ("X-XFCE-SettingsDialog", "X-XFCE-HardwareSettings", "X-XFCE-PersonalSettings",
             "X-XFCE-SystemSettings", "X-GNOME-PersonalSettings", "X-Xfce-Toplevel")
PROGRAMM_KATEGORIEN = {"AudioVideo", "Audio", "Video", "Development", "Education", "Game", "Graphics", "Network",
                       "Office", "Science", "System", "Utility"}
NUR_SUCHE_ID = {"org.kde.kdeconnect.nonplasma"}
NIE = {"boskoop-programme", "xfce4-appfinder", "org.xfce.appfinder", "xfce4-run"}


def echte_app(a):
    """Steht dieses Programm im Raster des Obstkorbs? Einstellungsfenster, Befehle und Bildschirmschoner nicht."""
    n, kat = (a.get_id() or "").removesuffix(".desktop"), set((a.get_categories() or "").split(";"))
    if not a.should_show() or not n or n in NIE or n in NUR_SUCHE_ID or "Screensaver" in kat or kat & set(NUR_SUCHE):
        return False
    return n in OBEN or not ("Settings" in kat and not kat & PROGRAMM_KATEGORIEN or a.get_boolean("Terminal"))


def png_daten(pixbuf):
    ok, b = pixbuf.save_to_bufferv("png", [], [])
    return "data:image/png;base64," + base64.b64encode(b).decode() if ok else ""


def seite(name, sprache=SPRACHE):
    """Eine Datei der Oberfläche. Nicht auf Deutsch? Dann die englischen Texte aus web/en.json an ihre genauen
    Stellen setzen (quelle/englisch.mjs). Passt die Liste nicht zur Datei, bleibt es lieber bei Deutsch."""
    with open(os.path.join(WEB, name), "rb") as f:
        b = f.read()
    liste = None if sprache == "de" else einsetzen.lesen(os.path.join(WEB, "en.json"), {}).get(name)
    if liste and liste["sha256"] == hashlib.sha256(b).hexdigest():
        text, neu, e = b.decode("utf-8"), [], 0
        for von, bis, englisch in liste["stellen"]:
            neu += [text[e:von], englisch]
            e = bis
        b = "".join(neu + [text[e:]]).encode("utf-8")
    return b


class Zettel:
    """Was die Seite sich merkt (eigene Icons, das offene Icon, Einstellungen), als Datei im Konto."""

    def __init__(self):
        self.datei = einsetzen.ordner("merkzettel.json")
        self.werte = {k: v for k, v in einsetzen.lesen(self.datei, {}).items() if isinstance(v, str)}
        self.uhr = 0

    def setzen(self, k, v):
        if not isinstance(k, str) or not k.startswith("knopfpresse-") or len(k) > 60:
            raise einsetzen.Fehler(_("Unbekannter Merkzettel"))
        if v is None:
            self.werte.pop(k, None)
        elif isinstance(v, str) and len(v) <= MERKEN_MAX:
            self.werte[k] = v
        self.uhr = self.uhr or GLib.timeout_add(400, self.sichern)

    def sichern(self):
        if self.uhr:
            GLib.source_remove(self.uhr)
            self.uhr = 0
            einsetzen.schreiben(self.datei, json.dumps(self.werte, ensure_ascii=False))
        return False


def grafik_schonen(pfad="/proc/cpuinfo"):
    """Ohne den Grafikchip zeichnen? WebKit überfordert die Chips vor 2011: Die GMA X3100 im MacBook 2008 stürzt ab, der
    Bildschirm wird kurz schwarz und die Seite bleibt stehen. Macs mit diesen Chips haben noch einen Prozessor ohne AVX."""
    if os.environ.get("KNOPFPRESSE_GRAFIK") in ("0", "1"):
        return os.environ["KNOPFPRESSE_GRAFIK"] == "0"
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            m = re.search(r"^flags\s*:(.*)$", f.read(), re.M)
    except OSError:
        return False
    return bool(m) and "avx" not in m.group(1).split()


class Fenster(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME, icon_name="boskoop-knopfpresse")
        self.set_role("knopfpresse")
        schirm = Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)
        platz = schirm.get_workarea() if schirm else Gdk.Rectangle()
        self.set_default_size(min(1240, int((platz.width or 1240) * 0.94)), min(820, int((platz.height or 820) * 0.92)))
        self.zettel = Zettel()
        self.blaetter = {}
        self.arbeit = queue.Queue()
        self.unfrisch = False               # Icons eingesetzt, aber das Dock weiß noch nichts davon
        self.faellig = False                # nach dieser Antwort auffrischen
        self.faden = threading.Thread(target=self._arbeiten, daemon=True)
        self.faden.start()
        self.connect("delete-event", self._zu)
        self._seite()

    # ------------------------------------------------------------------ die Seite
    def _seite(self):
        kontext = WebKit2.WebContext.new_ephemeral()
        kontext.set_cache_model(WebKit2.CacheModel.DOCUMENT_VIEWER)
        kontext.register_uri_scheme("knopfpresse", self._datei)
        sicher = kontext.get_security_manager()
        sicher.register_uri_scheme_as_secure("knopfpresse")
        self.bote = WebKit2.UserContentManager()
        self.bote.connect("script-message-received::heimat", self._post)
        self.bote.register_script_message_handler("heimat")
        start = {"zettel": self.zettel.werte, "pixel": einsetzen.PIXEL, "sprache": SPRACHE}
        self.bote.add_script(WebKit2.UserScript.new(
            "window.HEIMAT_START = " + json.dumps(start).replace("<", "\\u003c") + ";",
            WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserScriptInjectionTime.START, None, None))
        s = WebKit2.Settings()
        for k, v in (("enable-developer-extras", bool(os.environ.get("KNOPFPRESSE_LUPE"))), ("enable-webgl", False),
                     ("enable-media", False), ("enable-webaudio", False), ("enable-html5-database", False),
                     ("enable-page-cache", False), ("javascript-can-open-windows-automatically", False),
                     ("enable-write-console-messages-to-stdout", bool(os.environ.get("KNOPFPRESSE_LUPE"))),
                     ("enable-smooth-scrolling", True)):
            if s.find_property(k):
                s.set_property(k, v)
        if grafik_schonen():
            s.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
        self.web = WebKit2.WebView(web_context=kontext, user_content_manager=self.bote, settings=s)
        farbe = Gdk.RGBA()
        farbe.parse("#262c2e")
        self.web.set_background_color(farbe)
        dunkel = Gtk.CssProvider()          # bis WebKit das erste Mal malt, sonst blitzt das Fenster weiß auf
        dunkel.load_from_data(b"window { background: #262c2e; }")
        self.get_style_context().add_provider(dunkel, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.nachher = []
        self.web.connect("load-changed", self._geladen)
        self.web.connect("decide-policy", self._weg)
        self.web.connect("context-menu", lambda _w, _m, _e, treffer: not treffer.context_is_editable())
        self.web.connect("web-process-terminated", self._abgestuerzt)
        self.web.connect("permission-request", lambda _w, frage: frage.deny() or True)
        self.add(self.web)
        self.web.load_uri(START)

    def _datei(self, anfrage):
        name = os.path.basename(anfrage.get_path() or "")
        art = ARTEN.get(os.path.splitext(name)[1])
        try:
            if not art:
                raise OSError("unbekannte Datei")
            b = seite(name)
        except OSError as e:
            anfrage.finish_error(GLib.Error(str(e)))
            return
        if name == "index.html":
            b = b.replace(b"<head>", b'<head><meta http-equiv="Content-Security-Policy" content="'
                          + REGELN.encode() + b'">', 1)
        anfrage.finish(Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(b)), len(b), art)

    @staticmethod
    def _weg(_web, wahl, art):
        if art == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            ziel = wahl.get_navigation_action().get_request().get_uri()
            if ziel == START or ziel.startswith("about:"):
                wahl.use()
                return True
        elif art == WebKit2.PolicyDecisionType.RESPONSE:
            return False
        wahl.ignore()
        return True

    def _abgestuerzt(self, web, _grund):
        self.zettel.sichern()               # das offene Icon steht auf dem Merkzettel, also einfach neu laden
        web.get_settings().set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
        web.load_uri(START)

    def _geladen(self, _web, was):
        if was == WebKit2.LoadEvent.FINISHED:
            warten, self.nachher = self.nachher, []
            for text in warten:
                self.js(text)

    def js(self, text):
        if self.web.is_loading():           # sonst liefe es noch in der leeren Seite davor
            self.nachher.append(text)
            return
        self.web.evaluate_javascript(text, -1, None, None, None, None, None)

    # ------------------------------------------------------------------ die Brücke
    def _post(self, _bote, ergebnis):
        try:
            p = json.loads(ergebnis.get_js_value().to_string())
            nr, was = int(p.pop("nr")), p.pop("was")
        except (ValueError, KeyError, AttributeError, TypeError):
            return
        try:
            getattr(self, "b_" + str(was))(nr, **p)
        except Exception as e:              # noqa: BLE001 (die Seite soll jede Antwort bekommen)
            self.antwort(nr, fehler=self._klage(e))

    @staticmethod
    def _klage(e):
        if isinstance(e, einsetzen.Fehler):
            return _(str(e))
        if isinstance(e, OSError):
            return _("Das ließ sich nicht schreiben: %s") % (e.strerror or e)
        print("Knopfpresse:", repr(e), file=sys.stderr)
        return _("Das hat nicht geklappt")

    def antwort(self, nr, wert=None, fehler=None):
        self.js("window.heimatAntwort && heimatAntwort(%d, %s, %s)" % (nr, json.dumps(fehler), json.dumps(wert)))

    def _arbeiten(self):
        """Alles, was dauert, der Reihe nach neben dem Fenster."""
        while True:
            auftrag = self.arbeit.get()
            if auftrag is None:
                return
            nr, f = auftrag
            try:
                GLib.idle_add(self.antwort, nr, f(), None)
            except Exception as e:          # noqa: BLE001
                GLib.idle_add(self.antwort, nr, None, self._klage(e))
            if self.faellig:                # dauert ein paar Sekunden, die Seite soll nicht darauf warten
                self.faellig = self.unfrisch = False
                einsetzen.auffrischen(weiter=lambda: not self.arbeit.empty())

    @staticmethod
    def _bilder(b):
        return {int(k): base64.b64decode(v, validate=True) for k, v in b.items() if k.isdigit()}

    def b_merken(self, nr, k, v):
        self.zettel.setzen(k, v)
        self.antwort(nr)

    def b_kopieren(self, nr, text):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(str(text), -1)
        self.antwort(nr)

    def b_sichern(self, nr, name, daten):
        b = base64.b64decode(daten, validate=True)
        name = os.path.basename(str(name)).lstrip(".") or "icon"
        d = Gtk.FileChooserNative.new(_("Sichern"), self, Gtk.FileChooserAction.SAVE, _("Sichern"), _("Abbrechen"))
        d.set_do_overwrite_confirmation(True)
        d.set_current_name(name)
        d.set_current_folder(getattr(self, "zuletzt", None) or GLib.get_user_special_dir(
            GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~"))

        def fertig(d, wahl):
            self.dialog = None
            ziel = d.get_filename() if wahl == Gtk.ResponseType.ACCEPT else None
            d.destroy()
            if not ziel:
                return self.antwort(nr, fehler="declined")
            self.zuletzt = os.path.dirname(ziel)
            try:
                with open(ziel, "wb") as f:
                    f.write(b)
            except OSError as e:
                return self.antwort(nr, fehler=self._klage(e))
            return self.antwort(nr, True)
        self.dialog = d                     # GTK hält den Dialog nicht selbst am Leben
        d.connect("response", fertig)
        d.show()

    def b_ziele(self, nr, orte):
        s, l = einsetzen.stand(), []
        for a in sorted(Gio.AppInfo.get_all(), key=lambda a: GLib.utf8_casefold(a.get_display_name() or "", -1)):
            q = self._programm(a, s) if a.should_show() else None
            if q and not any(q["name"] == x["name"] and q["namen"] == x["namen"] for x in l):
                l.append(q)
        for o in orte[:60]:
            namen = [einsetzen.name_pruefen(n) for n in o["namen"]]
            l.append({"id": str(o["id"]), "name": str(o["name"]), "namen": namen, "bild": self._bild(namen),
                      "eigen": namen[0] in s and not s[namen[0]].get("satz")})
        self.antwort(nr, {"ziele": l, "bereit": einsetzen.bereit()})

    def _programm(self, a, s):
        kennung, bild = a.get_id() or "", a.get_icon()
        q = {"id": kennung, "name": a.get_display_name() or kennung}
        if isinstance(bild, Gio.ThemedIcon):
            namen = [n for n in bild.get_names() if not n.endswith("-symbolic")][:1]
            if not namen or not einsetzen.NAME_OK.fullmatch(namen[0]):
                return None
            return dict(q, namen=namen, bild=self._bild(namen), eigen=namen[0] in s and not s[namen[0]].get("satz"))
        q["namen"] = ["boskoop-eigen-" + "".join(c if c.isalnum() and c.isascii() or c in "._-" else "-"
                                                 for c in kennung.removesuffix(".desktop"))[:100]]
        datei = a.get_filename() if isinstance(a, Gio.DesktopAppInfo) else None
        apps = os.path.join(einsetzen.daten(), "applications")
        eigener = datei and os.path.dirname(datei) == apps and not os.path.islink(datei) and os.access(datei, os.W_OK)
        q.update({"eintrag": kennung} if eigener and isinstance(bild, Gio.FileIcon) else {"fest": True})
        if isinstance(bild, Gio.FileIcon):
            try:
                q["bild"] = png_daten(GdkPixbuf.Pixbuf.new_from_file_at_size(bild.get_file().get_path(), 96, 96))
            except (GLib.Error, TypeError):
                pass
        return q

    def _bild(self, namen):
        # GTK gibt keine neueren Bilder her, solange es sein Thema nicht neu gelesen hat
        t = Gtk.IconTheme.get_default()
        t.rescan_if_needed()
        i = t.choose_icon_for_scale(namen, 48, 2, Gtk.IconLookupFlags.FORCE_SIZE)
        try:
            return png_daten(i.load_icon()) if i else ""
        except GLib.Error:
            return ""

    def b_vorbilder(self, nr):
        """Alle Programme mit ihrem eigenen Original-Icon, als Vorlage zum Umwandeln."""
        l = []
        for a in sorted(Gio.AppInfo.get_all(), key=lambda a: GLib.utf8_casefold(a.get_display_name() or "", -1)):
            q = {"id": a.get_id() or "", "name": a.get_display_name() or a.get_id()}
            if not a.should_show() or not q["id"]:
                continue
            q["namen"], bild = self._original(a, 96)
            if bild and not any(q["name"] == x["name"] and q["namen"] == x["namen"] for x in l):
                l.append(dict(q, bild=bild))
        self.antwort(nr, {"programme": l})

    def b_sammlung(self, nr):
        """Alle echten Apps für „Alle Apps umwandeln“: Original, was gerade eingesetzt ist und wer das Icon zeichnet."""
        s, l, da = einsetzen.stand(), [], {}
        for a in sorted(Gio.AppInfo.get_all(), key=lambda a: GLib.utf8_casefold(a.get_display_name() or "", -1)):
            q = self._programm(a, s) if isinstance(a, Gio.DesktopAppInfo) and echte_app(a) else None
            if not q or not q["namen"]:
                continue
            if q["namen"][0] in da:         # zwei Einträge, ein Icon
                da[q["namen"][0]]["mit"].append(q["name"])
                continue
            (echt, bild), w = self._original(a, 96), s.get(q["namen"][0])
            if not bild:
                continue
            q.update(jetzt=q.get("bild", ""), bild=bild, mit=[], von=self._zeichner(q["namen"][0]),
                     auch=[os.path.basename(n) for n in echt if os.path.isabs(n)])
            if w:
                q["stand"] = {k: w[k] for k in ("satz", "apps", "rezept") if k in w}
            da[q["namen"][0]] = q
            l.append(q)
        self.antwort(nr, {"apps": l, "bereit": einsetzen.bereit(), "thema": einsetzen.thema()})

    @staticmethod
    def _zeichner(name):
        """Zeichnet boskoop dieses Icon im eingestellten Symbolsatz selbst? "hand", "fein" oder ""."""
        i = Gtk.IconTheme.get_default().lookup_icon(name, 48, 0)
        d = (i.get_filename() or "") if i else ""
        return "hand" if "/boskoop-pixel" in d else "fein" if "/boskoop-feinschliff" in d else ""

    def b_vorbild(self, nr, programm):
        a = Gio.DesktopAppInfo.new(str(programm))
        namen, bild = self._original(a, 256) if a else ([], "")
        if not bild:
            raise einsetzen.Fehler(_("Dieses Programm hat kein lesbares Icon"))
        self.antwort(nr, {"bild": bild, "namen": namen})

    @staticmethod
    def _original(a, pixel):
        """Was das Programm selbst mitbringt (hicolor, pixmaps oder eine Bilddatei). Nur wenn es nichts mitbringt, das
        Bild aus dem Symbolthema. Ein eigenes eingesetztes Icon gilt nur, wenn es sonst keines gibt."""
        bild = a.get_icon()
        if isinstance(bild, Gio.ThemedIcon):
            namen = [n for n in bild.get_names() if not n.endswith("-symbolic")]
        else:
            namen = [bild.get_file().get_path() or ""] if isinstance(bild, Gio.FileIcon) else []
        vorher = einsetzen.stand().get(namen[0], {}).get("vorher") if namen else None
        if vorher:                          # Eintrag, in dem gerade ein eigenes Icon steht: die Zeile von davor
            namen = [vorher]
        eigen = Gtk.IconTheme.new()
        eigen.set_custom_theme("hicolor")
        notfalls = ""
        for t in (eigen, Gtk.IconTheme.get_default()):
            for n in namen:
                try:
                    if os.path.isabs(n):
                        return namen, png_daten(GdkPixbuf.Pixbuf.new_from_file_at_size(n, pixel, pixel))
                    i = t.lookup_icon(n, pixel, Gtk.IconLookupFlags.FORCE_SIZE)
                    if i and einsetzen.GRUPPE not in (i.get_filename() or ""):
                        return namen, png_daten(i.load_icon())
                    notfalls = notfalls or (png_daten(i.load_icon()) if i else "")
                except GLib.Error:
                    pass
        return namen, notfalls

    def b_stand(self, nr):
        self.antwort(nr, {"stand": {n: {k: w[k] for k in ("satz", "apps", "ziel", "titel") if k in w}
                                    for n, w in einsetzen.stand().items()}, "bereit": einsetzen.bereit()})

    def b_einsetzen(self, nr, namen, bilder, titel="", ziel="", rezept=None, eintrag=None, gruppe="", frisch=True):
        datei = None
        if eintrag:
            a = Gio.DesktopAppInfo.new(str(eintrag))
            datei = a.get_filename() if a else None
            if not datei:
                raise einsetzen.Fehler(_("Dieses Programm gibt es nicht mehr"))

        def tun():
            einsetzen.einsetzen(namen, self._bilder(bilder), titel, rezept, ziel, datei, gruppe)
            self.unfrisch = True
            self.faellig = self.faellig or frisch
        self.arbeit.put((nr, tun))

    def b_kalenderblatt(self, nr, tag, bilder):
        self.blaetter[int(tag)] = self._bilder(bilder)
        self.antwort(nr)

    def b_kalender(self, nr, namen, titel="", gruppe="satz", rezept=None):
        b, self.blaetter = self.blaetter, {}
        self.arbeit.put((nr, lambda: einsetzen.kalender_einsetzen(namen, b, titel=titel, ziel=titel,
                                                                     rezept=rezept, gruppe=gruppe)))

    def b_zurueck(self, nr, namen):
        def tun():
            n = einsetzen.zuruecksetzen(namen)
            einsetzen.melden()              # gleich danach fragt das Fenster die Icons neu ab
            self.faellig = True
            return n
        self.arbeit.put((nr, tun))

    def b_auffrischen(self, nr):
        self.arbeit.put((nr, lambda: setattr(self, "faellig", True)))

    # ------------------------------------------------------------------ Fenster
    def oeffnen(self, dateien):
        for d in dateien[:1]:
            try:
                ok, b, _etag = d.load_contents(None)
                r = json.loads(b.decode("utf-8")) if ok and len(b) < 2 * 1024 * 1024 else None
            except (GLib.Error, ValueError):
                r = None
            # die Seite prüft das Rezept selbst (pruefRezept)
            self.js("(function w(r, n) { window.Knopfpresse && Knopfpresse.P ? Knopfpresse.rezeptAuf(r) : n && "
                    "setTimeout(w, 100, r, n - 1); })(%s, 100)" % json.dumps(r))

    def klick(self, knopf):
        self.js("document.getElementById(%s).click()" % json.dumps(knopf))

    def _zu(self, *_a):
        self.zettel.sichern()
        self.hide()                         # das Fenster ist weg, was gerade geschrieben wird, wird noch fertig
        self.arbeit.put(None)
        self.faden.join(15)
        if self.unfrisch:
            einsetzen.auffrischen()
        return False


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.boskoop.Knopfpresse", flags=Gio.ApplicationFlags.HANDLES_OPEN)
        GLib.set_application_name(NAME)
        GLib.set_prgname("boskoop-knopfpresse")
        self.fenster = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        for name, f, tasten in (
                ("ueber", self._ueber, None), ("beenden", self._beenden, "<Primary>q"),
                ("neu", lambda: self.js("Knopfpresse.P.geh(1)"), "<Primary>n"),
                ("vorbild", lambda: self.js("Knopfpresse.vonApp()"), None),
                ("sichern", lambda: self.fenster.klick("sichern"), None),
                ("mitnehmen", lambda: self.js("Knopfpresse.paketSichern()"), "<Primary>e"),
                ("benutzen", lambda: self.js("Knopfpresse.auswahl()"), "<Primary>i"),
                ("satz", lambda: self.fenster.klick("satz"), None),
                ("alle-apps", lambda: self.js("Knopfpresse.alleApps()"), None),
                ("originale", self._originale, None),
                ("widerrufen", lambda: self.fenster.klick("zurueck"), None),
                ("wiederholen", lambda: self.fenster.klick("vor"), None),
                ("wuerfeln", lambda: self.fenster.klick("wuerfeln"), None),
                ("ansicht", lambda: self.fenster.klick("ansicht"), None),
                ("anleitung", lambda: self.fenster.klick("anleitung"), "F1"),
                ("fenster-zu", lambda: self.fenster.close(), "<Primary>w"),
                ("minimieren", lambda: self.fenster.iconify(), "<Primary>m")):
            a = Gio.SimpleAction.new(name, None)
            a.connect("activate", lambda _a, _p, f=f, n=name: (self.fenster or n in ("ueber", "beenden")) and f())
            self.add_action(a)
            if tasten:
                self.set_accels_for_action("app." + name, [tasten])
        self.set_menubar(self._menue())
        threading.Thread(target=einsetzen.pflegen, daemon=True).start()

    def do_activate(self):
        if not self.fenster:
            self.fenster = Fenster(self)
            self.fenster.connect("destroy", lambda *_a: setattr(self, "fenster", None))
            self.fenster.show_all()
            self.fenster.web.grab_focus()
        self.fenster.present()

    def do_open(self, dateien, _n, _hinweis):
        self.do_activate()
        self.fenster.oeffnen(dateien)

    def js(self, text):
        self.fenster.js("window.Knopfpresse && Knopfpresse.P && (%s)" % text)

    @staticmethod
    def _abschnitte(*gruppen):
        m = Gio.Menu()
        for g in gruppen:
            t = Gio.Menu()
            for text, aktion in g:
                t.append(text, "app." + aktion)
            m.append_section(None, t)
        return m

    def _menue(self):
        m = Gio.Menu()
        m.append_submenu(NAME, self._abschnitte([(_("Über die Knopfpresse"), "ueber")],
                                                [(_("Knopfpresse beenden"), "beenden")]))
        m.append_submenu(_("Ablage"), self._abschnitte(
            [(_("Neues Icon"), "neu"), (_("App als Vorlage …"), "vorbild"), (_("Zu meinen Icons legen"), "sichern")],
            [(_("Im System benutzen …"), "benutzen"), (_("Ganzer Satz in diesem Stil …"), "satz"),
             (_("Alle Apps umwandeln …"), "alle-apps"), (_("Alle Originale zurückholen"), "originale")],
            [(_("Als Datei mitnehmen …"), "mitnehmen")]))
        m.append_submenu(_("Bearbeiten"), self._abschnitte(
            [(_("Widerrufen"), "widerrufen"), (_("Wiederholen"), "wiederholen")], [(_("Würfeln"), "wuerfeln")]))
        m.append_submenu(_("Darstellung"), self._abschnitte([(_("Bauplan oder genaue Regler"), "ansicht")]))
        m.append_submenu(_("Fenster"), self._abschnitte(
            [(_("Im Dock ablegen"), "minimieren"), (_("Fenster schließen"), "fenster-zu")]))
        m.append_submenu(_("Hilfe"), self._abschnitte([(_("Anleitung"), "anleitung")]))
        return m

    def _originale(self):
        self.js("Knopfpresse.alleZurueck()")

    def _ueber(self):
        d = Gtk.AboutDialog(transient_for=self.fenster, modal=True)
        d.set_program_name(NAME)
        d.set_logo_icon_name("boskoop-knopfpresse")
        d.set_comments(_("Eigene Pixel-Icons machen und gleich benutzen. Teil von boskoop.\n\n"
                         "Formensprache nach dem Pixel-Apfel von Heidi Trimmel."))
        d.set_website("https://github.com/miccitant/boskoop")
        d.set_license_type(Gtk.License.GPL_3_0)
        d.run()
        d.destroy()

    def _beenden(self):
        if self.fenster:
            self.fenster.close()
        self.quit()


def main():
    return App().run(sys.argv)
