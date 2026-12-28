"""Hinweisfenster wie am Mac (macOS-Alert): ohne Titelleiste, runde Ecken, grosses Symbol oben,
fetter Titel und Text mittig, Knoepfe untereinander ueber die ganze Breite (der wichtigste blau oben).
Folgt dem hellen/dunklen Erscheinungsbild des Themas. Selbst gezeichnet, keine Apple-Grafiken.

    from boskoop_hinweis import Hinweis
    h = Hinweis("Titel", "Text", symbol="mintinstall")
    h.knopf("Los", lambda h: ..., haupt=True)
    h.knopf("Abbrechen", lambda h: h.schliessen(), abbrechen=True)
    h.zeigen()                    # blockiert bis zum Schliessen (Gtk.main)
"""
import fcntl
import os
import re
import signal

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib  # noqa: E402

CSS = b"""
window.boskoop-hinweis { background-color: transparent; }
.boskoop-hinweis .karte {
    background-color: @theme_bg_color;
    border-radius: 14px;
    border: 1px solid alpha(@theme_fg_color, 0.14);
    padding: 22px 18px 16px 18px;
}
.boskoop-hinweis .karte.eckig { border-radius: 0; }
.boskoop-hinweis .titel { font-weight: bold; font-size: 11.5pt; }
.boskoop-hinweis .text { font-size: 9.5pt; color: alpha(@theme_fg_color, 0.80); }
.boskoop-hinweis .status { font-size: 9pt; color: alpha(@theme_fg_color, 0.55); }
.boskoop-hinweis button {
    border-radius: 7px; min-height: 26px; padding: 2px 10px;
    font-size: 10pt; box-shadow: none;
    background-image: none; background-color: alpha(@theme_fg_color, 0.13);
    border: 1px solid alpha(@theme_fg_color, 0.24); color: @theme_fg_color;
}
.boskoop-hinweis button:hover { background-color: alpha(@theme_fg_color, 0.18); }
.boskoop-hinweis button:active { background-color: alpha(@theme_fg_color, 0.24); }
.boskoop-hinweis button.haupt {
    background-image: none; background-color: @theme_selected_bg_color;
    color: @theme_selected_fg_color; border-color: transparent;
}
.boskoop-hinweis button.haupt:hover { background-image: none; background-color: shade(@theme_selected_bg_color, 1.08); }
.boskoop-hinweis button.haupt:active { background-color: shade(@theme_selected_bg_color, 0.92); }
.boskoop-hinweis button.haupt:disabled { background-color: alpha(@theme_selected_bg_color, 0.45); }
"""

_sperren = []          # offene Sperrdateien, bis das Programm endet


def nur_einmal(schluessel):
    """Ist zu dieser Sache schon ein Fenster offen (z. B. von der Downloads-Wache, waehrend jemand die Datei
    doppelklickt)? Dann kommt das vorhandene nach vorn und es gibt False. Sonst True, bis das Programm endet."""
    signal.signal(signal.SIGUSR1, signal.SIG_IGN)      # bis das Fenster steht, darf der Ruf es nicht beenden
    ordner = os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache/boskoop")
    name = re.sub(r"[^a-z0-9.]+", "-", schluessel.lower()).strip("-")
    try:
        os.makedirs(ordner, exist_ok=True)
        f = open(os.path.join(ordner, "boskoop-fenster-%s.lock" % name), "a+")
    except OSError:
        return True
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.seek(0)
        try:
            os.kill(int(f.read()), signal.SIGUSR1)
        except (ValueError, OSError):
            pass
        return False
    f.truncate(0)
    f.write(str(os.getpid()))
    f.flush()
    _sperren.append(f)
    return True


class Hinweis:
    def __init__(self, titel, text="", symbol="dialog-information", breite=272, programm="boskoop", im_dock=True):
        """im_dock=False: kein eigenes Symbol im Dock (Rueckfragen, die zu einem Dock-Symbol gehoeren, etwa zum
        Papierkorb: sonst stuende waehrend der Frage ein zweiter Papierkorb im Dock)."""
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.win = w = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        w.set_title(programm)          # kurz: die Menueleiste oben zeigt den Fenstertitel als Programmnamen
        w.get_style_context().add_class("boskoop-hinweis")
        w.set_decorated(False)
        w.set_resizable(False)
        w.set_position(Gtk.WindowPosition.CENTER)
        w.set_keep_above(True)
        w.set_skip_taskbar_hint(not im_dock)
        datei = symbol.startswith("/")
        if not datei:
            w.set_icon_name(symbol)
        screen = w.get_screen()
        vis = screen.get_rgba_visual()
        rund = bool(vis and screen.is_composited())
        if rund:
            w.set_visual(vis)
            w.set_app_paintable(True)
        w.connect("destroy", lambda *_: Gtk.main_quit())
        # waehrend die Arbeit laeuft (Knoepfe gesperrt) nicht zumachen: sonst endete das Programm mittendrin
        w.connect("delete-event", lambda *_: self._beschaeftigt())
        w.connect("key-press-event", self._taste)
        # ueberall greifen und verschieben (keine Titelleiste)
        w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        w.connect("button-press-event", self._ziehen)

        self.karte = k = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        k.get_style_context().add_class("karte")
        if not rund:
            k.get_style_context().add_class("eckig")
        k.set_size_request(breite, -1)
        w.add(k)

        bild = None
        if datei:                      # Symbol als Bilddatei (z. B. aus dem Flathub-Katalog)
            try:
                from gi.repository import GdkPixbuf
                bild = Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(symbol, 64, 64))
                w.set_icon(bild.get_pixbuf())
            except Exception:
                bild = None
        if bild is None:
            bild = Gtk.Image.new_from_icon_name("system-software-install" if datei else symbol, Gtk.IconSize.DIALOG)
            bild.set_pixel_size(64)
        bild.set_margin_bottom(12)
        k.pack_start(bild, False, False, 0)

        self.titel = Gtk.Label(label=titel, justify=Gtk.Justification.CENTER)
        self.titel.set_line_wrap(True)
        self.titel.set_max_width_chars(28)
        self.titel.get_style_context().add_class("titel")
        k.pack_start(self.titel, False, False, 0)

        self.text = Gtk.Label(label=text, justify=Gtk.Justification.CENTER)
        self.text.set_line_wrap(True)
        self.text.set_max_width_chars(34)
        self.text.set_margin_top(8)
        self.text.get_style_context().add_class("text")
        k.pack_start(self.text, False, False, 0)

        self.status_label = Gtk.Label(justify=Gtk.Justification.CENTER)
        self.status_label.set_line_wrap(True)
        self.status_label.set_max_width_chars(34)
        self.status_label.get_style_context().add_class("status")
        self.status_label.set_no_show_all(True)
        k.pack_start(self.status_label, False, False, 0)

        self.balken_w = Gtk.ProgressBar()
        self.balken_w.set_margin_top(10)
        self.balken_w.set_no_show_all(True)
        k.pack_start(self.balken_w, False, False, 0)
        self._puls = 0

        self.knopfleiste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.knopfleiste.set_margin_top(18)
        k.pack_start(self.knopfleiste, False, False, 0)
        self.knoepfe = []
        self._haupt = self._abbrechen = None
        self._gesperrt = False
        self._gezeigt = 0

    # ------------------------------------------------------------------ Knoepfe
    def knopf(self, beschriftung, wenn, haupt=False, abbrechen=False, hinweis=None):
        b = Gtk.Button(label=beschriftung)
        b.set_can_focus(True)
        if hinweis:
            b.set_tooltip_text(hinweis)
        if haupt:
            b.get_style_context().add_class("haupt")
            b.set_can_default(True)
            self._haupt = b
        if abbrechen:
            self._abbrechen = b
        b.connect("clicked", lambda _b: wenn(self))
        self.knoepfe.append((b, haupt))
        return b

    def _taste(self, w, e):
        if e.keyval == Gdk.KEY_Escape:
            if self._abbrechen and self._abbrechen.get_sensitive():
                self._abbrechen.clicked()
            elif not self._beschaeftigt():
                self.schliessen()
            return True
        # in der ersten Sekunde keine Tasten (ein schon laufendes Tippen soll nichts ausloesen)
        if GLib.get_monotonic_time() - self._gezeigt < 1000000 and e.keyval in (
                Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            return True
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and self._haupt and self._haupt.get_sensitive():
            if not isinstance(w.get_focus(), Gtk.Button) or w.get_focus() is self._haupt:
                self._haupt.clicked()
                return True
        return False

    def _ziehen(self, w, e):
        if e.button == 1:
            w.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time)
        return False

    # ------------------------------------------------------------------ Steuern
    def status(self, text):
        self.status_label.set_text(text or "")
        self.status_label.set_margin_top(10 if text else 0)
        self.status_label.set_visible(bool(text))

    def balken(self, an, anteil=None):
        """Fortschrittsbalken: an=True pulsiert (oder zeigt anteil 0..1), an=False versteckt."""
        if self._puls:
            GLib.source_remove(self._puls)
            self._puls = 0
        self.balken_w.set_visible(an)
        if an and anteil is None:
            self._puls = GLib.timeout_add(120, lambda: (self.balken_w.pulse(), True)[1])
        elif an:
            self.balken_w.set_fraction(anteil)

    def nur_noch(self, abbrechen_text):
        """Nach getaner Arbeit: nur Hauptknopf und Abbrechen (umbenannt, z. B. "Fertig") bleiben."""
        for b, h in self.knoepfe:
            if not h and b is not self._abbrechen:
                b.hide()
        if self._abbrechen:
            self._abbrechen.set_label(abbrechen_text)

    def gesperrt(self, ja):
        self._gesperrt = ja
        for b, _h in self.knoepfe:
            b.set_sensitive(not ja)

    def _beschaeftigt(self):
        """Arbeit laeuft und laesst sich nicht abbrechen (gesperrt, kein bedienbarer Abbrechen-Knopf)."""
        return self._gesperrt and not (self._abbrechen and self._abbrechen.get_sensitive())

    def schliessen(self):
        self.win.destroy()

    def _nach_vorn(self):
        self.win.present_with_time(Gdk.CURRENT_TIME)
        return True

    def zeigen(self):
        if _sperren:                   # ein zweiter Doppelklick holt dieses Fenster nach vorn (nur_einmal)
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self._nach_vorn)
        # wichtigster Knopf oben, Abbrechen ganz unten (wie macOS bei untereinander stehenden Knoepfen)
        reihe = [b for b, h in self.knoepfe if h] + [b for b, h in self.knoepfe if not h and b is not self._abbrechen]
        if self._abbrechen:
            reihe.append(self._abbrechen)
        for b in reihe:
            self.knopfleiste.pack_start(b, False, False, 0)
        self.win.show_all()
        self._gezeigt = GLib.get_monotonic_time()
        if self._haupt:
            self._haupt.grab_default()
            self._haupt.grab_focus()
        Gtk.main()

    @staticmethod
    def spaeter(f, *a):
        GLib.idle_add(lambda: (f(*a), False)[1])
