"""Einrichtung im Fenster: BlueFerry laden, iPhone suchen, koppeln, Schalter am iPhone. Ohne Terminal."""
import json
import subprocess
import threading

from gi.repository import GLib, Gtk, Pango

from . import dienst
from .text import _

PAKET = "blueferry-backend"
RUNDEN = 12         # so oft sucht es von selbst (gut zwei Minuten), dann fragt es


def text(t, *klassen, mitte=True):
    l = Gtk.Label(label=t)
    l.set_line_wrap(True)
    l.set_max_width_chars(52)
    l.set_justify(Gtk.Justification.CENTER if mitte else Gtk.Justification.LEFT)
    for k in klassen:
        l.get_style_context().add_class(k)
    return l


class Koppeln(Gtk.Box):
    """fertig(): das iPhone ist gekoppelt"""

    def __init__(self, fertig):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.fertig = fertig
        self.suche_nr = 0
        self.geraet = None
        self.lauf = None            # der laufende Befehl zum Koppeln
        self.runde = 0              # was aus einer früheren Runde noch ankommt, zählt nicht mehr
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.CENTER)
        self.set_margin_top(24)
        self.set_margin_bottom(24)
        self.get_style_context().add_class("koppeln")
        self.connect("destroy", lambda *_a: self._abbrechen())

    # ------------------------------------------------ Seiten
    def _seite(self, titel, erklaerung="", symbol=True):
        self.runde += 1
        for k in self.get_children():
            k.destroy()
        if symbol:
            b = Gtk.Image.new_from_icon_name("boskoop-nachrichten", Gtk.IconSize.DIALOG)
            b.set_pixel_size(96)
            self.pack_start(b, False, False, 0)
        self.pack_start(text(titel, "titel"), False, False, 0)
        if erklaerung:
            self.pack_start(text(erklaerung, "blass"), False, False, 0)

    def _knoepfe(self, *paare):
        h = Gtk.Box(spacing=8)
        h.set_halign(Gtk.Align.CENTER)
        h.set_margin_top(6)
        for i, (name, tun) in enumerate(paare):
            k = Gtk.Button(label=name)
            k.connect("clicked", lambda _k, t=tun: t())
            if i == len(paare) - 1:
                k.get_style_context().add_class("suggested-action")
            h.pack_start(k, False, False, 0)
        self.pack_start(h, False, False, 0)
        self.show_all()

    def _warten(self, t):
        h = Gtk.Box(spacing=8)
        h.set_halign(Gtk.Align.CENTER)
        s = Gtk.Spinner()
        s.start()
        h.pack_start(s, False, False, 0)
        h.pack_start(text(t), False, False, 0)
        self.pack_start(h, False, False, 6)
        self.show_all()

    def anfangen(self):
        self._abbrechen()
        self._seite(_("SMS und iMessage auf diesem Mac"))
        self._warten(_("Bluetooth wird geprüft …"))
        runde = self.runde

        def da(was):
            if runde != self.runde:
                return
            if was == "ja":
                self._willkommen()
            elif was == "aus":
                self._seite(_("Bluetooth ist ausgeschaltet"), _("Schalte Bluetooth oben in der Leiste ein."))
                self._knoepfe((_("Nochmal prüfen"), self.anfangen))
            elif was == "alt":
                self._seite(_("Dieser Mac kann das leider nicht"), _(
                    "Das iPhone gibt Nachrichten nur an Geräte mit Bluetooth 4.0 oder neuer weiter. "
                    "Ein kleiner USB-Stecker mit Bluetooth 4.0 oder neuer hilft."))
                self._knoepfe((_("Nochmal prüfen"), self.anfangen))
            else:
                self._seite(_("Kein Bluetooth gefunden"), _("Ist Bluetooth eingeschaltet? Sonst starte den Mac einmal neu."))
                self._knoepfe((_("Nochmal prüfen"), self.anfangen))
        dienst.bluetooth_kann(da)

    def _willkommen(self):
        if dienst.befehl():             # kommt mit boskoop; nur wer das Paket abgewählt hat, muss laden
            self.suche_nr = 0
            return self.suchen()
        self._seite(_("SMS und iMessage auf diesem Mac"), _("Dafür lädt boskoop einmal das freie Programm BlueFerry (wenige MB)."))
        self._knoepfe((_("Laden und weiter"), self.laden))

    def laden(self):
        self._seite(_("BlueFerry wird geladen"))
        self._warten(_("Das dauert meist unter einer Minute."))
        runde = self.runde

        def tun():
            return subprocess.run(["pkexec", "apt-get", "-o", "DPkg::Lock::Timeout=300", "install", "-y", PAKET], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2400).returncode

        def da(e):
            if runde != self.runde:
                return
            if e == 0 and dienst.befehl():
                self._willkommen()
            elif e in (126, 127):           # Passwort abgebrochen
                self._willkommen()
            else:
                self._seite(_("Das Laden hat nicht geklappt"), _("Bist du mit dem Internet verbunden? Läuft gerade ein Update?"))
                self._knoepfe((_("Nochmal versuchen"), self.laden))
        dienst.im_hintergrund(tun, da)

    # ------------------------------------------------ Suchen
    def suchen(self):
        """Sucht gleich beim Öffnen und von selbst weiter, bis ein iPhone da ist"""
        self.suche_nr += 1
        if self.suche_nr == 1:
            self._seite(_("SMS und iMessage auf diesem Mac"), _(
                "Entsperr dein iPhone und öffne dort Einstellungen › Bluetooth. Lass die Seite offen."))
            self._warten(_("Suche dein iPhone …"))
        runde = self.runde

        def da(e):
            if runde != self.runde:
                return
            if isinstance(e, list):
                geraete = [g for g in e if isinstance(g, dict) and g.get("mac")]
                # Andere Geräte stehen erst nach zwei Runden da, falls jemand sein iPhone ganz anders genannt hat
                zeigen = [g for g in geraete if g.get("likely_iphone")] or (geraete if self.suche_nr > 2 else [])
                if zeigen:
                    return self._gefunden(zeigen)
            if self.suche_nr < RUNDEN:
                GLib.timeout_add(1000 if isinstance(e, list) else 4000, lambda: runde == self.runde and self.suchen() and False)
                return
            self._seite(_("Kein iPhone gefunden"), _(
                "Ist es entsperrt und die Seite Einstellungen › Bluetooth offen? Dann such nochmal."))
            self._knoepfe((_("Nochmal suchen"), self._willkommen))
        dienst.im_hintergrund(lambda: dienst.json_befehl("pairing-devices-json", "--scan-seconds", "8"), da)

    def _gefunden(self, geraete):
        geraete.sort(key=lambda g: str(g.get("name") or "").casefold())
        if len(geraete) == 1:
            self._seite(_("„%s“ gefunden") % str(geraete[0].get("name") or "iPhone"), _("Lass das iPhone entsperrt."))
            self._knoepfe((_("Nicht meines"), self._willkommen), (_("Koppeln"), lambda: self.koppeln(geraete[0])))
            return
        self._seite(_("Welches ist dein iPhone?"))
        liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        liste.get_style_context().add_class("geraete")
        for g in geraete[:8]:
            h = Gtk.Box(spacing=12)
            h.pack_start(Gtk.Image.new_from_icon_name("phone-symbolic", Gtk.IconSize.LARGE_TOOLBAR), False, False, 0)
            l = Gtk.Label(label=str(g.get("name") or g["mac"]), xalign=0)
            l.set_ellipsize(Pango.EllipsizeMode.END)
            h.pack_start(l, True, True, 0)
            k = Gtk.Button(label=_("Koppeln"))
            k.connect("clicked", lambda _k, g=g: self.koppeln(g))
            h.pack_start(k, False, False, 0)
            z = Gtk.ListBoxRow(activatable=False)
            z.add(h)
            liste.add(z)
        liste.set_size_request(380, -1)
        self.pack_start(liste, False, False, 4)
        self._knoepfe((_("Nochmal suchen"), self._willkommen))

    # ------------------------------------------------ Koppeln
    def koppeln(self, geraet, altes_ios=False):
        self._abbrechen()
        self.geraet = geraet
        name = str(geraet.get("name") or "iPhone")
        self._seite(_("Verbinde mit „%s“") % name, _("Gleich fragt das iPhone, ob es sich koppeln soll. Das kann 15 Sekunden dauern."))
        self._warten(_("Warte auf das iPhone …"))
        args = [dienst.befehl() or "blueferry", "pairing-complete", geraet["mac"], "--interactive-agent"]
        if altes_ios:
            args.append("--compatibility-mode")
        try:
            lauf = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError as e:
            return self._misslungen(str(e))
        self.lauf = lauf

        def lesen():
            ende = None
            for z in lauf.stdout:
                try:
                    e = json.loads(z)
                except ValueError:
                    continue
                if isinstance(e, dict):
                    ende = e if "ok" in e else ende
                    GLib.idle_add(lambda e=e: self._meldung(lauf, e) and False)
            lauf.wait()
            if ende is None:
                GLib.idle_add(lambda: self._meldung(lauf, {"ok": False}) and False)
        threading.Thread(target=lesen, daemon=True).start()

    def _antworten(self, ja):
        try:
            self.lauf.stdin.write("yes\n" if ja else "no\n")
            self.lauf.stdin.flush()
        except (OSError, AttributeError, ValueError):
            pass

    def _meldung(self, lauf, e):
        if lauf is not self.lauf:
            return
        art = e.get("event")
        if art == "confirmation" and e.get("purpose") == "bind":
            self._antworten(True)       # die Zustimmung war der Klick auf „Koppeln“
        elif art in ("confirmation", "display"):
            nummer = str(e.get("passkey") or "")
            self._seite(_("Zeigt das iPhone denselben Code?") if nummer else _("Am iPhone bestätigen"),
                        _("Tippe auch am iPhone auf „Koppeln“."), symbol=False)
            if nummer:
                l = text("%s %s" % (nummer[:3], nummer[3:]), "code")
                self.pack_start(l, False, False, 6)
            if art == "display":
                self.show_all()
                return

            def ja():
                self._antworten(True)
                self._seite(_("Verbindung wird eingerichtet"), _("Lass das iPhone entsperrt und die Bluetooth-Seite offen."))
                self._warten(_("Einen Moment noch …"))
            self._knoepfe((_("Nein, abbrechen"), lambda: (self._antworten(False), self.anfangen())), (_("Ja, gleich"), ja))
        elif art == "transports":
            self._schalter(e)
        elif "ok" in e:
            self.lauf = None
            if e["ok"]:
                self.fertig()
            else:
                self._misslungen(str(e.get("error") or ""))

    def _schalter(self, stand=None):
        """Die zwei Schalter am iPhone; Haken, sobald das iPhone sie freigibt. Sind beide da, geht es von selbst weiter."""
        stand = stand or {}
        if stand.get("map") and stand.get("pbap"):
            return self._weiter()
        self._seite(_("Noch zwei Schalter am iPhone"), _(
            "Tippe in Einstellungen › Bluetooth neben diesem Mac auf ⓘ und schalte beides ein. "
            "Fehlen die Schalter, geh zurück und öffne die Seite nochmal."), symbol=False)
        for name, da in ((_("Mitteilungen zu Nachrichten anzeigen"), stand.get("map")),
                         (_("Kontakte synchronisieren"), stand.get("pbap"))):
            h = Gtk.Box(spacing=10)
            h.set_halign(Gtk.Align.CENTER)
            h.pack_start(Gtk.Image.new_from_icon_name("object-select-symbolic" if da else "content-loading-symbolic",
                                                      Gtk.IconSize.BUTTON), False, False, 0)
            h.pack_start(text(name, "schalter" if da else "blass"), False, False, 0)
            self.pack_start(h, False, False, 0)
        self._warten(_("Warte auf das iPhone. Das kann zwei Minuten dauern …"))
        if stand.get("map"):            # ohne Kontakte geht es auch, dann stehen Nummern statt Namen da
            self._knoepfe((_("Ohne Kontakte weiter"), self._weiter))

    def _weiter(self):
        if dienst.eingerichtet():
            self.lauf = None        # BlueFerry wartet noch auf die übrigen Mitteilungen des iPhones: laufen lassen
            self.fertig()

    def _misslungen(self, grund):
        self._seite(_("Das Koppeln hat nicht geklappt"), _(
            "Entferne diesen Mac am iPhone unter Einstellungen › Bluetooth › ⓘ › „Dieses Gerät ignorieren“, falls er dort "
            "steht, und versuch es nochmal."))
        if grund:
            l = text(grund, "blass", "klein")
            l.set_selectable(True)
            self.pack_start(l, False, False, 0)
        # Ältere iPhones brauchen eine andere Art zu koppeln. Gefragt wird erst, wenn es normal nicht ging.
        self._knoepfe((_("Mein iPhone hat iOS 18 oder älter"), lambda: self.koppeln(self.geraet, True)),
                      (_("Nochmal versuchen"), self._willkommen))

    def _abbrechen(self):
        lauf, self.lauf = self.lauf, None
        if lauf and lauf.poll() is None:
            lauf.terminate()
