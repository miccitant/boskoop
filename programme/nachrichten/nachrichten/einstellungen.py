"""Einstellungen: nur was man wirklich entscheiden muss, auf Deutsch und ohne Fachwörter."""
from gi.repository import GLib, Gtk

from .text import _, anz


class Einstellungen(Gtk.Window):
    def __init__(self, app):
        super().__init__(title=_("Einstellungen"), transient_for=app.fenster, resizable=False, destroy_with_parent=True)
        self.app, self._zeigt = app, False
        self.set_default_size(500, -1)
        self.get_style_context().add_class("nachrichten")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        v.set_border_width(20)
        self.add(v)
        self.stand = Gtk.Label(xalign=0)
        self.stand.set_line_wrap(True)
        v.pack_start(self.stand, False, False, 0)
        self.schalter, self.zeilen = [], {}
        for name, erklaerung, lesen, methode, wert in (
                (_("Anmeldecodes kopieren"), _("Kommt ein Code per SMS, liegt er gleich in der Zwischenablage. Nur einsetzen: ⌘V."),
                 lambda s: s.get("otp_autocopy"), "SetOtpAutocopy", lambda an: GLib.Variant("(b)", (an,))),
                (_("Mitteilungen nur von Kontakten"), _("Unbekannte Absender melden sich nicht, stehen aber in der Liste."),
                 lambda s: s.get("contacts_only_notifications"), "SetContactsOnlyNotifications", lambda an: GLib.Variant("(b)", (an,))),
                (_("Mitteilungen aller iPhone-Apps zeigen"), _("Auch WhatsApp, Kalender und andere."),
                 lambda s: s.get("notification_policy") == "all", "SetNotificationPolicy",
                 lambda an: GLib.Variant("(s)", ("all" if an else "messages",)))):
            h = Gtk.Box(spacing=16)
            t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            t.pack_start(Gtk.Label(label=name, xalign=0), False, False, 0)
            if erklaerung:
                e = Gtk.Label(label=erklaerung, xalign=0)
                e.set_line_wrap(True)
                e.set_max_width_chars(46)
                e.get_style_context().add_class("klein")
                t.pack_start(e, False, False, 0)
            s = Gtk.Switch(valign=Gtk.Align.CENTER)
            s.get_accessible().set_name(name)
            s.connect("notify::active", self._umgelegt, methode, wert)
            h.pack_start(t, True, True, 0)
            h.pack_end(s, False, False, 0)
            v.pack_start(h, False, False, 0)
            self.schalter.append((s, lesen))
            self.zeilen[methode] = h
        h = Gtk.Box(spacing=8)
        for name, aktion in ((_("iPhone trennen …"), "entfernen"),):
            k = Gtk.Button(label=name)
            k.connect("clicked", lambda _k, a=aktion: (self.destroy(), app.fenster and app.fenster.aktion[a].activate(None)))
            h.pack_start(k, False, False, 0)
        v.pack_start(h, False, False, 4)
        self.show_all()
        self.zeigen()

    def zeigen(self):
        f = self.app.fenster
        s = f.stand if f else {}
        self._zeigt = True
        teile = [_("Das iPhone ist verbunden.") if s.get("map") else _("Das iPhone ist nicht verbunden.")]
        if type(s.get("phone_battery_level")) is int:
            teile.append(_("Akku: %d %%") % s["phone_battery_level"])
        if type(s.get("history_retention_days")) is int and s["history_retention_days"] > 0:
            teile.append(_("Nachrichten bleiben %s auf diesem Mac, verschlüsselt.") % anz(s["history_retention_days"], "%d Tag", "%d Tage")
                         if s.get("storage_policy") == "encrypted" else
                         _("Nachrichten bleiben %s auf diesem Mac.") % anz(s["history_retention_days"], "%d Tag", "%d Tage"))
        self.stand.set_text("  ".join(teile))
        # Mitteilungen anderer Apps gibt das iPhone nur über eine zweite Verbindung her, die nicht jeder Mac schafft
        self.zeilen["SetNotificationPolicy"].set_visible(bool(s.get("ancs")))
        for schalter, lesen in self.schalter:
            schalter.set_active(bool(lesen(s)))
            schalter.set_sensitive(bool(s) and lesen(s) is not None)
        self._zeigt = False

    def _umgelegt(self, s, _p, methode, wert):
        f = self.app.fenster
        if not self._zeigt and f and f.dienst:
            f.dienst.ruf(methode, wert(s.get_active()), lambda *_a: f.dienst and f.stand_lesen())
