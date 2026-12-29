"""Der Schreibbereich: formatierter Text, der als Markdown gesichert wird.

Aufzählungszeichen, Nummern und Häkchen stehen nicht im Text, sondern werden links daneben gezeichnet. Listenzeilen
beginnen mit einem unsichtbaren Zeichen (NULL_BREIT), damit auch leere Listenzeilen ihre Art behalten.
"""
import math
import os
import urllib.parse

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo, GObject  # noqa: E402

from . import bilder, markdown as md  # noqa: E402
from .markdown import Absatz, Bild, LISTEN  # noqa: E402
from .text import _  # noqa: E402

NULL_BREIT = "\u200b"
ANKER = "\ufffc"
RAND = 34
EINZUG = 27
ARTEN = ("titel", "kopf", "zwischen", "punkt", "zahl", "haken", "zitat", "code", "roh")
BILD_BREITE, BILD_HOEHE = 640, 460
BILD_ENDUNGEN = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".svg", ".avif")


class Bildfeld(Gtk.EventBox):
    """Ein Bild im Text"""

    def __init__(self, editor, bild):
        super().__init__()
        self.editor, self.bild = editor, bild
        self.set_visible_window(False)
        self.anzeige = Gtk.Image()
        self.add(self.anzeige)
        self.set_margin_top(4)
        self.set_margin_bottom(4)
        self.soll = None
        self.connect("button-press-event", self._maus)
        self.connect("realize", lambda *_a: self.get_window() and self.get_window().set_cursor(
            Gdk.Cursor.new_from_name(self.get_display(), "default")))
        ak = self.get_accessible()
        if ak:
            ak.set_name(bild.text or _("Bild"))
        self.auffrischen()
        self.show_all()

    def pfad(self):
        if "://" in self.bild.pfad:
            return None
        return os.path.normpath(os.path.join(self.editor.ordner, self.bild.pfad))

    def auffrischen(self):
        p = self.pfad()
        m = bilder.masse(p) if p else None
        if not m:
            self.anzeige.set_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
            self.set_tooltip_text(_("Bild nicht gefunden: %s") % self.bild.pfad)
            return
        platz = max(120, min(BILD_BREITE, self.editor.get_allocated_width() - 2 * RAND - 4))
        if self.editor.get_allocated_width() < 100:
            platz = BILD_BREITE
        b, h = bilder.einpassen(m[0], m[1], platz, BILD_HOEHE)
        if self.soll == (b, h):
            return
        self.soll = (b, h)
        self.set_tooltip_text(self.bild.text or None)
        self.anzeige.set_size_request(b, h)
        s = self.editor.get_scale_factor()
        g = (min(b * s, max(m[0], b)), min(h * s, max(m[1], h)))

        def da(pb):
            if self.soll != (b, h) or not self.get_parent():
                return
            if pb is None:
                self.anzeige.set_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
                return
            self.anzeige.set_size_request(-1, -1)
            self.anzeige.set_from_surface(Gdk.cairo_surface_create_from_pixbuf(pb, s if g[0] > b else 1, None))
        bilder.laden(p, g[0], g[1], lambda pb: GLib.idle_add(lambda: da(pb) and False))

    def _maus(self, _w, ev):
        if ev.type == Gdk.EventType.DOUBLE_BUTTON_PRESS and ev.button == 1:
            self.editor.emit("bild-oeffnen", self)
            return True
        if ev.button == 3 and ev.type == Gdk.EventType.BUTTON_PRESS:
            self.editor.emit("bild-menue", self, ev)
            return True
        self.editor.bild_auswaehlen(self)
        return True


class Editor(Gtk.TextView):
    __gsignals__ = {
        "bearbeitet": (GObject.SignalFlags.RUN_FIRST, None, ()),        # nach einer Eingabe, sofort
        "stand": (GObject.SignalFlags.RUN_FIRST, None, (str,)),         # Markdown nach kurzer Ruhe: sichern
        "adresse": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
        "bild-oeffnen": (GObject.SignalFlags.RUN_FIRST, None, (object,)),
        "bild-menue": (GObject.SignalFlags.RUN_FIRST, None, (object, object)),
        "dateien": (GObject.SignalFlags.RUN_FIRST, None, (object,)),    # hineingezogen oder eingesetzt
        "bilddaten": (GObject.SignalFlags.RUN_FIRST, None, (object,)),
    }

    def __init__(self):
        super().__init__()
        self.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.set_left_margin(RAND)
        self.set_right_margin(RAND)
        self.set_top_margin(18)
        self.set_bottom_margin(60)
        self.set_pixels_below_lines(3)
        self.set_pixels_inside_wrap(2)
        self.set_accepts_tab(True)
        self.get_style_context().add_class("schreiben")
        self.ordner = ""
        self.puffer = self.get_buffer()
        self.still = 0              # > 0: Änderungen kommen vom Programm
        self.aktiv = None           # Stile fürs nächste Zeichen (nach ⌘B ohne Auswahl), sonst None
        self.wart_art = None        # Art der letzten, noch leeren Zeile (hat kein Zeichen, das eine Marke tragen könnte)
        self.bereich = None         # geänderte Zeilen [von, bis]
        self.getippt = ""
        self.zurueck, self.vor = [], []
        self.jetzt = ("", 0)
        self.uhr = 0
        self.links = {}
        self.kopiert = None         # (nur Text, Absätze): was zuletzt hier kopiert wurde
        self._breite = 0
        self._marken()
        self.puffer.connect("insert-text", self._vor_einfuegen)
        self.puffer.connect_after("insert-text", self._nach_einfuegen)
        self.puffer.connect_after("insert-child-anchor", lambda b, i, a: self._merke(i.get_line(), i.get_line()))
        self.puffer.connect_after("delete-range", self._nach_loeschen)
        self.puffer.connect("end-user-action", self._ende)
        self.puffer.connect("mark-set", self._marke_gesetzt)
        self.connect("key-press-event", self._taste)
        self.connect("button-press-event", self._druck)
        self.connect("button-release-event", self._los)
        self.connect("motion-notify-event", self._bewegt)
        self.connect("style-updated", lambda *_a: self._farben())
        self.connect("size-allocate", self._groesse)
        self.connect("paste-clipboard", self._einsetzen)
        self.connect("copy-clipboard", self._kopieren)
        self.connect("cut-clipboard", self._ausschneiden)
        ziele = self.drag_dest_get_target_list() or Gtk.TargetList.new([])
        ziele.add_uri_targets(77)
        self.drag_dest_set_target_list(ziele)
        self.connect("drag-data-received", self._abgelegt)
        self._druck_ort = None

    # ================================================================ Marken (Text-Tags)
    def _marken(self):
        neu = self.puffer.create_tag
        self.t = {
            "titel": neu("titel", scale=1.62, weight=700, pixels_below_lines=8),
            "kopf": neu("kopf", scale=1.3, weight=700, pixels_above_lines=9),
            "zwischen": neu("zwischen", scale=1.08, weight=700, pixels_above_lines=6),
            "zitat": neu("zitat", left_margin=RAND + 16, style=Pango.Style.ITALIC),
            "code": neu("code", family="monospace", scale=0.93, left_margin=RAND + 10),
            "roh": neu("roh", family="monospace", scale=0.93),
            "punkt": neu("punkt"), "zahl": neu("zahl"), "haken": neu("haken"),
            "erledigt": neu("erledigt"),
        }
        for s in range(md.MAX_STUFE + 1):
            self.t["stufe%d" % s] = neu("stufe%d" % s, left_margin=RAND + EINZUG * (s + 1))
        self.s = {
            "fett": neu("s-fett", weight=700), "kursiv": neu("s-kursiv", style=Pango.Style.ITALIC),
            "unter": neu("s-unter", underline=Pango.Underline.SINGLE), "durch": neu("s-durch", strikethrough=True),
            "code": neu("s-code", family="monospace", scale=0.93),
        }
        self.t_url = neu("url", underline=Pango.Underline.SINGLE)
        self.t_fund = neu("fund", background="#ffd84a", foreground="#1b1b1d")
        self.absatzmarken = list(self.t.values())
        self._farben()

    def _farbe(self, name, ersatz):
        ok, f = self.get_style_context().lookup_color(name)
        if ok:
            return f
        f = Gdk.RGBA()
        f.parse(ersatz)
        return f

    def _farben(self):
        if not hasattr(self, "t_fund"):
            return
        self.f_text = self._farbe("theme_text_color", "#222222")
        self.f_akzent = self._farbe("theme_selected_bg_color", "#c8553d")
        self.f_auf_akzent = self._farbe("theme_selected_fg_color", "#ffffff")
        # Links auf dunklem Grund heller, sonst sind sie bei dunkler Akzentfarbe kaum zu lesen
        self.f_link = self.f_akzent.copy()
        if self.f_text.red + self.f_text.green + self.f_text.blue > 1.8:
            for k in ("red", "green", "blue"):
                setattr(self.f_link, k, 0.55 * getattr(self.f_akzent, k) + 0.45)
        blass = self.f_text.copy()
        blass.alpha = 0.5
        for t in (self.t["erledigt"], self.t["roh"]):
            if t.props.foreground_rgba is None or not t.props.foreground_rgba.equal(blass):
                t.props.foreground_rgba = blass
        for t in [self.t_url] + list(self.links.values()):
            if t.props.foreground_rgba is None or not t.props.foreground_rgba.equal(self.f_link):
                t.props.foreground_rgba = self.f_link

    def _link(self, url):
        t = self.links.get(url)
        if t is None:
            t = self.puffer.create_tag(None, underline=Pango.Underline.SINGLE, foreground_rgba=self.f_link)
            t.url = url
            self.links[url] = t
        return t

    # ================================================================ Laden und Auslesen
    def laden(self, text, ordner, zeiger=0):
        """Neue Notiz zeigen (vergisst die Widerrufen-Schritte)"""
        self.ruhe_jetzt()
        self.ordner = ordner
        self.zurueck, self.vor = [], []
        self.fuellen(md.lesen(text), zeiger)
        self.jetzt = (self.markdown(), zeiger)

    def fuellen(self, doc, zeiger=0):
        self.still += 1
        self.wart_art = None
        self.aktiv = None
        self.puffer.set_text("")
        self._absaetze_einfuegen(self.puffer.get_end_iter(), doc)
        self.puffer.place_cursor(self.puffer.get_iter_at_offset(min(zeiger, self.puffer.get_char_count())))
        self.still -= 1
        self._alle_adressen(0, self.puffer.get_line_count() - 1)
        self.bereich = None
        self._marke_gesetzt(self.puffer, None, self.puffer.get_insert())

    def _absaetze_einfuegen(self, it, doc):
        """Absätze ab hier einfügen; Zeilenumbrüche nur dazwischen. Gibt die Stelle danach zurück."""
        b = self.puffer
        zeile = it.get_line()
        for i, a in enumerate(doc):
            if i:
                b.insert(it, "\n")
            zeile = it.get_line()
            stelle = b.create_mark(None, it, False)
            self._teile_einfuegen(it, a)
            self.setze_art(zeile, a.art, a.stufe, a.erledigt)
            it = b.get_iter_at_mark(stelle)
            if not it.ends_line():
                it.forward_to_line_end()
            b.delete_mark(stelle)
        return it

    def _teile_einfuegen(self, it, a):
        b = self.puffer
        for t in a.teile:
            if isinstance(t, Bild):
                self._bild_einfuegen(it, t)
                continue
            text, stile, url = t
            von = it.get_offset()
            b.insert(it, text.replace(NULL_BREIT, "").replace(ANKER, "").replace("\n", " "))
            start = b.get_iter_at_offset(von)
            for s in self.s.values():
                b.remove_tag(s, start, it)
            for s in stile:
                b.apply_tag(self.s[s], start, it)
            if url:
                b.apply_tag(self._link(url), start, it)

    def _bild_einfuegen(self, it, bild):
        anker = self.puffer.create_child_anchor(it)
        feld = Bildfeld(self, bild)
        anker.bild = bild
        anker.feld = feld
        self.add_child_at_anchor(feld, anker)

    def zeile_iter(self, zeile):
        r = self.puffer.get_iter_at_line(zeile)
        return r[1] if isinstance(r, tuple) else r

    def zeile_ende(self, zeile):
        it = self.zeile_iter(zeile)
        if not it.ends_line():
            it.forward_to_line_end()
        return it

    def art(self, zeile):
        """(art, stufe, erledigt) einer Zeile"""
        it = self.zeile_iter(zeile)
        if it.is_end():
            return (self.wart_art or ("titel" if zeile == 0 else "text"), 0, False)
        art = next((a for a in ARTEN if it.has_tag(self.t[a])), None)
        if art is None:         # gerade das erste Zeichen in eine leere letzte Zeile getippt?
            art = self.wart_art if self.wart_art and zeile == self.puffer.get_line_count() - 1 else "text"
        stufe = next((s for s in range(md.MAX_STUFE + 1) if it.has_tag(self.t["stufe%d" % s])), 0)
        return art, stufe, art == "haken" and it.has_tag(self.t["erledigt"])

    def setze_art(self, zeile, art, stufe=0, erledigt=False):
        b = self.puffer
        self.still += 1
        it = self.zeile_iter(zeile)
        hat = it.get_char() == NULL_BREIT
        if art in LISTEN and not hat:
            b.insert(it, NULL_BREIT)
        elif art not in LISTEN and hat:
            n = it.copy()
            n.forward_char()
            b.delete(it, n)
        von, bis = self.zeile_iter(zeile), self.zeile_iter(zeile)
        if not bis.forward_line():
            bis = b.get_end_iter()
        for t in self.absatzmarken:
            b.remove_tag(t, von, bis)
        letzte_leer = von.equal(bis)
        if letzte_leer:
            self.wart_art = art
        else:
            if von.get_line() == b.get_line_count() - 1:
                self.wart_art = None
            if art != "text":
                b.apply_tag(self.t[art], von, bis)
            if art in LISTEN:
                b.apply_tag(self.t["stufe%d" % min(stufe, md.MAX_STUFE)], von, bis)
                if erledigt:
                    b.apply_tag(self.t["erledigt"], von, bis)
                erstes = von.copy()
                erstes.forward_char()
                for t in self.s.values():
                    b.remove_tag(t, von, erstes)
        self.still -= 1
        self.queue_draw()

    def absaetze(self, von=None, bis=None):
        """Der Inhalt (oder die Auswahl von..bis) als Liste von Absätzen"""
        b = self.puffer
        von, bis = von or b.get_start_iter(), bis or b.get_end_iter()
        doc = []
        for zeile in range(von.get_line(), bis.get_line() + 1):
            art, stufe, erledigt = self.art(zeile)
            it, ende = self.zeile_iter(zeile), self.zeile_ende(zeile)
            if zeile == von.get_line() and von.compare(it) > 0:
                it = von.copy()
            if zeile == bis.get_line() and bis.compare(ende) < 0:
                ende = bis.copy()
            teile = []
            while it.compare(ende) < 0:
                n = it.copy()
                n.forward_to_tag_toggle(None)
                if n.compare(ende) > 0:
                    n = ende.copy()
                stile = frozenset(s for s, t in self.s.items() if it.has_tag(t))
                url = next((t.url for t in it.get_tags() if getattr(t, "url", None)), None)
                stueck = b.get_slice(it, n, True)
                if ANKER in stueck:
                    lauf = it.copy()
                    text = ""
                    for z in stueck:
                        anker = lauf.get_child_anchor() if z == ANKER else None
                        if anker is not None and hasattr(anker, "bild"):
                            if text:
                                teile.append((text, stile, url))
                                text = ""
                            teile.append(anker.bild)
                        elif z not in (ANKER, NULL_BREIT):
                            text += z
                        lauf.forward_char()
                    if text:
                        teile.append((text, stile, url))
                else:
                    stueck = stueck.replace(NULL_BREIT, "")
                    if stueck:
                        teile.append((stueck, stile, url))
                it = n
            doc.append(Absatz(art, teile, stufe, erledigt))
        return doc

    def markdown(self):
        doc = self.absaetze()
        if len(doc) == 1 and not doc[0].teile:
            return ""
        return md.schreiben(doc)

    def titel(self):
        for a in self.absaetze(None, self.zeile_ende(min(3, self.puffer.get_line_count() - 1))):
            if a.text().strip():
                return a.text().strip()
        return ""

    # ================================================================ Widerrufen, Sichern nach kurzer Ruhe
    def _angestossen(self):
        self.emit("bearbeitet")
        if not self.uhr:
            self.uhr = GLib.timeout_add(700, self._ruhe)

    def _ruhe(self):
        self.uhr = 0
        self._stand_merken()
        return False

    def _stand_merken(self):
        text = self.markdown()
        if text == self.jetzt[0]:
            return
        self.zurueck.append(self.jetzt)
        del self.zurueck[:-200]
        self.vor = []
        self.jetzt = (text, self.puffer.props.cursor_position)
        self.emit("stand", text)

    def ruhe_jetzt(self):
        """Sofort sichern, was noch aussteht"""
        if self.uhr:
            GLib.source_remove(self.uhr)
            self._ruhe()

    def widerrufen(self):
        self.ruhe_jetzt()
        self._zeitreise(self.zurueck, self.vor)

    def wiederholen(self):
        self.ruhe_jetzt()
        self._zeitreise(self.vor, self.zurueck)

    def _zeitreise(self, von, nach):
        if not von:
            self.error_bell()
            return
        nach.append(self.jetzt)
        self.jetzt = von.pop()
        self.fuellen(md.lesen(self.jetzt[0]), self.jetzt[1])
        GLib.idle_add(lambda: self.scroll_mark_onscreen(self.puffer.get_insert()) and False)
        self.emit("bearbeitet")
        self.emit("stand", self.jetzt[0])

    # ================================================================ Nach jeder Eingabe die Zeilen in Ordnung bringen
    def _merke(self, a, b):
        if self.bereich is None:
            self.bereich = [a, b]
        else:
            self.bereich = [min(self.bereich[0], a), max(self.bereich[1], b)]

    def _stile_vor(self, it):
        """Stile des Zeichens davor (am Zeilenanfang: danach)"""
        n = it.copy()
        if n.starts_line() or not n.backward_char() or n.get_char() == NULL_BREIT:
            n = it.copy()
            if n.ends_line():
                return set()
        return {s for s, t in self.s.items() if n.has_tag(t)}

    def _vor_einfuegen(self, _b, it, _text, _n):
        if self.still:
            return
        self._stile_neu = self._stile_vor(it) if self.aktiv is None else set(self.aktiv)
        self._ab = it.get_offset()

    def _nach_einfuegen(self, b, it, text, _n):
        if self.still:
            return
        von = b.get_iter_at_offset(self._ab)
        for s, t in self.s.items():
            (b.apply_tag if s in self._stile_neu else b.remove_tag)(t, von, it)
        self._merke(von.get_line(), it.get_line())
        self.getippt = text if self.getippt == "" else "…"

    def _nach_loeschen(self, _b, von, _bis):
        if not self.still:
            self._merke(von.get_line(), von.get_line())
            self.getippt = "…"

    def _ende(self, _b):
        if self.still or self.bereich is None:
            return
        (von, bis), self.bereich = self.bereich, None
        getippt, self.getippt = self.getippt, ""
        letzte = self.puffer.get_line_count() - 1
        self.still += 1
        for z in range(von, min(bis, letzte) + 1):
            self._zeile_richten(z)
        self.still -= 1
        self._alle_adressen(von, min(bis, letzte))
        if getippt == " ":
            self._kuerzel(von)
        self.aktiv = None
        self._angestossen()

    def _zeile_richten(self, zeile):
        art, stufe, erledigt = self.art(zeile)
        if zeile == 0 and art == "text":
            art = "titel"
        it, ende = self.zeile_iter(zeile), self.zeile_ende(zeile)
        # unsichtbare Zeichen, die beim Zusammenziehen von Zeilen in die Mitte gerutscht sind
        text = self.puffer.get_slice(it, ende, True)
        for i in range(len(text) - 1, 0, -1):
            if text[i] == NULL_BREIT:
                a = self.zeile_iter(zeile)
                a.forward_chars(i)
                n = a.copy()
                n.forward_char()
                self.puffer.delete(a, n)
        self.setze_art(zeile, art, stufe, erledigt)

    def _alle_adressen(self, von, bis):
        """www- und https-Adressen als Link zeigen"""
        self.still += 1
        for z in range(von, bis + 1):
            it, ende = self.zeile_iter(z), self.zeile_ende(z)
            self.puffer.remove_tag(self.t_url, it, ende)
            text = self.puffer.get_slice(it, ende, True)
            if "www." not in text and "://" not in text:
                continue
            for m in md.ADRESSE.finditer(text):
                a, e = self.zeile_iter(z), self.zeile_iter(z)
                a.forward_chars(m.start())
                e.forward_chars(m.end())
                self.puffer.apply_tag(self.t_url, a, e)
        self.still -= 1

    def _kuerzel(self, zeile):
        """„- “, „1. “, „[] “ und „# “ am Zeilenanfang werden zur Liste oder Überschrift"""
        if zeile == 0 or self.art(zeile)[0] != "text":
            return
        it = self.zeile_iter(zeile)
        zeiger = self.puffer.get_iter_at_mark(self.puffer.get_insert())
        art = {"- ": "punkt", "* ": "punkt", "1. ": "zahl", "[] ": "haken", "[ ] ": "haken", "# ": "kopf",
               "## ": "kopf", "### ": "zwischen", "> ": "zitat"}.get(self.puffer.get_text(it, zeiger, True))
        if art:
            self.still += 1
            self.puffer.delete(it, zeiger)
            self.still -= 1
            self.setze_art(zeile, art)

    # ================================================================ Zeiger und Tasten
    def _marke_gesetzt(self, b, _it, marke):
        if marke.get_name() != "insert" or self.still:
            return
        self.aktiv = None
        it = b.get_iter_at_mark(b.get_insert())
        if it.starts_line() and it.get_char() == NULL_BREIT and not b.get_has_selection():
            it.forward_char()
            self.still += 1
            b.place_cursor(it)
            self.still -= 1

    def zeilen(self):
        """erste und letzte Zeile der Auswahl"""
        a = self.puffer.get_selection_bounds()
        if not a:
            z = self.puffer.get_iter_at_mark(self.puffer.get_insert()).get_line()
            return z, z
        ende = a[1]
        letzte = ende.get_line()
        if ende.starts_line() and letzte > a[0].get_line():
            letzte -= 1
        return a[0].get_line(), letzte

    def _taste(self, _w, ev):
        ok, k = ev.get_keyval()
        mod = ev.state & Gtk.accelerator_get_default_mod_mask()
        b = self.puffer
        it = b.get_iter_at_mark(b.get_insert())
        zeile = it.get_line()
        art, stufe, erledigt = self.art(zeile)
        if k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and mod in (0, Gdk.ModifierType.SHIFT_MASK):
            if self.im_context_filter_keypress(ev):
                return True
            self._umbruch()
            return True
        if k == Gdk.KEY_BackSpace and not mod and not b.get_has_selection():
            am_anfang = it.get_line_offset() == (1 if art in LISTEN else 0)
            if am_anfang and zeile and art not in ("text", "roh"):
                self.arten_setzen(art if art in LISTEN and stufe else "text", stufe - 1 if stufe else 0, erledigt)
                return True
            if am_anfang and zeile == 0 and art in LISTEN:
                self.arten_setzen("titel")
                return True
        if k == Gdk.KEY_Left and not mod and art in LISTEN and it.get_line_offset() == 1 and zeile \
                and not b.get_has_selection():
            b.place_cursor(self.zeile_ende(zeile - 1))
            self.scroll_mark_onscreen(b.get_insert())
            return True
        if k in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab) and mod in (0, Gdk.ModifierType.SHIFT_MASK):
            von, bis = self.zeilen()
            if any(self.art(z)[0] in LISTEN for z in range(von, bis + 1)):
                self.einruecken(-1 if mod or k == Gdk.KEY_ISO_Left_Tab else 1)
                return True
            if mod:
                return True
        return False

    def _umbruch(self):
        b = self.puffer
        b.begin_user_action()
        b.delete_selection(True, True)
        it = b.get_iter_at_mark(b.get_insert())
        zeile = it.get_line()
        art, stufe, _e = self.art(zeile)
        leer = not b.get_slice(self.zeile_iter(zeile), self.zeile_ende(zeile), True).strip(NULL_BREIT + " ")
        if leer and (art in LISTEN or art == "zitat" or art == "code" and zeile):
            # Eingabetaste in einer leeren Listenzeile beendet die Liste
            if stufe:
                self.setze_art(zeile, art, stufe - 1)
            else:
                self.setze_art(zeile, "text")
            self._merke(zeile, zeile)
        else:
            davor_leer = it.get_line_offset() == 0
            b.insert(it, "\n")
            neu = b.get_iter_at_mark(b.get_insert()).get_line()
            if art in LISTEN:
                self.setze_art(neu, art, stufe)
            elif art in ("titel", "kopf", "zwischen"):
                if davor_leer and zeile:
                    self.setze_art(zeile, "text")       # Leerzeile über der Überschrift
                else:
                    self.setze_art(neu, "text")
            elif art in ("zitat", "code"):
                self.setze_art(neu, art)
            else:
                self.setze_art(neu, "text")
            if art in LISTEN:
                p = self.zeile_iter(neu)
                p.forward_char()
                b.place_cursor(p)
        b.end_user_action()
        self.scroll_mark_onscreen(b.get_insert())

    # ================================================================ Formatieren
    def arten_setzen(self, art, stufe=None, erledigt=False):
        """Absatzart für die Zeilen der Auswahl. Listen und Zitat noch einmal gewählt: zurück zu Text."""
        von, bis = self.zeilen()
        alle = [self.art(z) for z in range(von, bis + 1)]
        if stufe is None and art in LISTEN + ("zitat", "code") and all(a[0] == art for a in alle):
            art = "text"
        self.puffer.begin_user_action()
        for z, alt in zip(range(von, bis + 1), alle):
            s = stufe if stufe is not None else alt[1] if alt[0] in LISTEN else 0
            self.setze_art(z, "titel" if z == 0 and art == "text" else art, s if art in LISTEN else 0,
                           erledigt or art == "haken" and alt[2])
        self._merke(von, bis)
        self.puffer.end_user_action()
        self._marke_gesetzt(self.puffer, None, self.puffer.get_insert())

    def einruecken(self, um):
        von, bis = self.zeilen()
        self.puffer.begin_user_action()
        for z in range(von, bis + 1):
            art, stufe, erledigt = self.art(z)
            if art in LISTEN:
                self.setze_art(z, art, max(0, min(md.MAX_STUFE, stufe + um)), erledigt)
        self._merke(von, bis)
        self.puffer.end_user_action()

    def haken_umschalten(self, zeile=None):
        von, bis = (zeile, zeile) if zeile is not None else self.zeilen()
        alle = [z for z in range(von, bis + 1) if self.art(z)[0] == "haken"]
        if not alle:
            return
        an = not all(self.art(z)[2] for z in alle)
        self.puffer.begin_user_action()
        for z in alle:
            self.setze_art(z, "haken", self.art(z)[1], an)
        self._merke(von, bis)
        self.puffer.end_user_action()

    def stil_umschalten(self, stil):
        b = self.puffer
        a = b.get_selection_bounds()
        if not a:
            jetzt = self.aktiv if self.aktiv is not None else self._stile_vor(b.get_iter_at_mark(b.get_insert()))
            self.aktiv = set(jetzt) ^ {stil}
            return
        von, bis = a
        t = self.s[stil]
        alles, it = True, von.copy()
        while it.compare(bis) < 0:
            if not it.get_char().isspace() and it.get_char() not in (NULL_BREIT, ANKER) and not it.has_tag(t):
                alles = False
                break
            it.forward_char()
        b.begin_user_action()
        (b.remove_tag if alles else b.apply_tag)(t, von, bis)
        self._merke(von.get_line(), bis.get_line())
        b.end_user_action()

    def stile_jetzt(self):
        """Für die Häkchen im Format-Menü"""
        b = self.puffer
        a = b.get_selection_bounds()
        art = self.art(self.zeilen()[0])[0]
        if a:
            it = a[0].copy()
            if it.get_char() == NULL_BREIT:
                it.forward_char()
            return art, {s for s, t in self.s.items() if it.has_tag(t)}
        return art, set(self.aktiv) if self.aktiv is not None else self._stile_vor(b.get_iter_at_mark(b.get_insert()))

    def link_setzen(self, url, text=None):
        b = self.puffer
        b.begin_user_action()
        a = b.get_selection_bounds()
        if not a:
            it = b.get_iter_at_mark(b.get_insert())
            von = it.get_offset()
            b.insert(it, text or url)
            a = (b.get_iter_at_offset(von), it)
        for t in list(self.links.values()):
            b.remove_tag(t, a[0], a[1])
        if url and url != b.get_text(a[0], a[1], False):
            b.apply_tag(self._link(url), a[0], a[1])
        self._merke(a[0].get_line(), a[1].get_line())
        b.end_user_action()

    def anhang_einfuegen(self, verweis, text=""):
        """Bild als Bild, alles andere als Link auf die Datei"""
        b = self.puffer
        b.begin_user_action()
        b.delete_selection(True, True)
        it = b.get_iter_at_mark(b.get_insert())
        if self.art(it.get_line())[0] in ("titel", "code", "roh") and it.get_line() == 0:
            it = self.zeile_ende(it.get_line())
            b.insert(it, "\n")
            self.setze_art(it.get_line(), "text")
            it = b.get_iter_at_mark(b.get_insert())
            it.forward_line()
        if verweis.lower().endswith(BILD_ENDUNGEN):
            zeile = it.get_line()
            allein = not b.get_slice(self.zeile_iter(zeile), self.zeile_ende(zeile), True).strip(NULL_BREIT + " ")
            if not allein:
                it = self.zeile_ende(zeile)
                b.insert(it, "\n")
                self.setze_art(it.get_line(), "text")
                it = self.zeile_ende(zeile + 1)
            self._bild_einfuegen(it, Bild(verweis, text))
            self._merke(it.get_line(), it.get_line())
            if it.is_end():
                b.insert(it, "\n")
                self.setze_art(it.get_line(), "text")
                b.place_cursor(b.get_end_iter())
            else:
                b.place_cursor(it)
        else:
            von = it.get_offset()
            b.insert(it, text or os.path.basename(verweis))
            b.apply_tag(self._link(verweis), b.get_iter_at_offset(von), it)
        b.end_user_action()
        GLib.idle_add(lambda: self.scroll_mark_onscreen(b.get_insert()) and False)

    # ================================================================ Kopieren und Einsetzen
    def _ablage(self):
        return self.get_clipboard(Gdk.SELECTION_CLIPBOARD)

    def _kopieren(self, *_a):
        self.stop_emission_by_name("copy-clipboard")
        self.kopieren()

    def kopieren(self):
        a = self.puffer.get_selection_bounds()
        if not a:
            return False
        doc = self.absaetze(*a)
        if len(doc) == 1:           # ein Stück aus einer Zeile bleibt ein Stück
            doc[0] = Absatz("text", doc[0].teile)
        text = md.nur_text(doc)
        self.kopiert = (text, doc)
        self._ablage().set_text(text, -1)
        self._ablage().store()
        return True

    def _ausschneiden(self, *_a):
        self.stop_emission_by_name("cut-clipboard")
        self.ausschneiden()

    def ausschneiden(self):
        if self.kopieren():
            self.puffer.begin_user_action()
            self.puffer.delete_selection(True, True)
            self.puffer.end_user_action()

    def alles_auswaehlen(self):
        self.puffer.select_range(self.puffer.get_start_iter(), self.puffer.get_end_iter())

    def _einsetzen(self, *_a):
        self.stop_emission_by_name("paste-clipboard")
        self.einsetzen()

    def einsetzen(self, nur_text=False):
        c = self._ablage()
        text = c.wait_for_text()
        if text is not None and self.kopiert and self.kopiert[0] == text and not nur_text:
            self.doc_einsetzen(self.kopiert[1])
            return
        if not nur_text:
            uris = c.wait_for_uris()
            dateien = [p for p in (_lokal(u) for u in uris or []) if p and os.path.isfile(p)]
            if dateien:
                self.emit("dateien", dateien)
                return
            if c.wait_is_image_available() and not text:
                pb = c.wait_for_image()
                if pb:
                    self.emit("bilddaten", pb)
                    return
        if text:
            text = text.replace("\r\n", "\n").replace("\r", "\n").replace(NULL_BREIT, "").replace(ANKER, "")
            auswahl = self.puffer.get_selection_bounds()
            if auswahl and md.ADRESSE.fullmatch(text.strip()) and not nur_text:
                self.link_setzen(text.strip())      # Adresse auf markierten Text: wird zum Link
                return
            self.puffer.begin_user_action()
            self.puffer.delete_selection(True, True)
            self.puffer.insert_at_cursor(text)
            self.puffer.end_user_action()
            self.scroll_mark_onscreen(self.puffer.get_insert())

    def doc_einsetzen(self, doc):
        b = self.puffer
        b.begin_user_action()
        b.delete_selection(True, True)
        it = b.get_iter_at_mark(b.get_insert())
        zeile = it.get_line()
        leer = not b.get_slice(self.zeile_iter(zeile), self.zeile_ende(zeile), True).strip(NULL_BREIT)
        self.still += 1
        if len(doc) == 1:
            self._teile_einfuegen(it, doc[0])
            ende = it.get_offset()
        else:
            # den Rest der Zeile hinter das Eingesetzte schieben
            alt = self.art(zeile)
            rest = self.absaetze(it, self.zeile_ende(zeile))[0].teile
            b.delete(it, self.zeile_ende(zeile))
            it = b.get_iter_at_mark(b.get_insert())
            erster = doc[0] if leer else Absatz(alt[0], doc[0].teile, alt[1], alt[2])
            self._teile_einfuegen(it, erster)
            if leer:
                self.setze_art(zeile, erster.art, erster.stufe, erster.erledigt)
            it = self.zeile_ende(zeile)
            b.insert(it, "\n")
            it = self._absaetze_einfuegen(it, doc[1:])
            ende = it.get_offset()
            if rest:
                self._teile_einfuegen(it, Absatz("text", rest))
        self.still -= 1
        b.place_cursor(b.get_iter_at_offset(ende))
        self._merke(zeile, zeile + len(doc) - 1)
        b.end_user_action()
        self.scroll_mark_onscreen(b.get_insert())

    def _abgelegt(self, _w, ctx, x, y, daten, _info, zeit):
        dateien = [p for p in (_lokal(u) for u in daten.get_uris() or []) if p and os.path.isfile(p)]
        if not dateien:
            return
        self.stop_emission_by_name("drag-data-received")
        bx, by = self.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, x, y)
        r = self.get_iter_at_location(bx, by)
        it = r[1] if isinstance(r, tuple) else r
        self.puffer.place_cursor(it if it is not None else self.puffer.get_end_iter())
        Gtk.drag_finish(ctx, True, False, zeit)
        self.emit("dateien", dateien)

    # ================================================================ Suchen
    def fundstellen(self, woerter, hinrollen=False):
        b = self.puffer
        self.still += 1
        b.remove_tag(self.t_fund, b.get_start_iter(), b.get_end_iter())
        erste = None
        for w in woerter:
            it = b.get_start_iter()
            while True:
                f = it.forward_search(w, Gtk.TextSearchFlags.CASE_INSENSITIVE, None)
                if not f:
                    break
                b.apply_tag(self.t_fund, f[0], f[1])
                if erste is None or f[0].get_offset() < erste:
                    erste = f[0].get_offset()
                it = f[1]
        self.still -= 1
        if hinrollen and erste is not None:
            marke = b.create_mark("fund", b.get_iter_at_offset(erste), True)
            GLib.idle_add(lambda: self.scroll_to_mark(marke, 0.1, False, 0, 0) and False)

    # ================================================================ Maus
    def _ort(self, ev):
        bx, by = self.window_to_buffer_coords(Gtk.TextWindowType.TEXT, int(ev.x), int(ev.y))
        zeile = self.get_line_at_y(by)[0].get_line()
        return bx, by, zeile

    def _auf_haken(self, bx, by, zeile):
        art, stufe, _e = self.art(zeile)
        if art != "haken":
            return False
        r = self.get_iter_location(self.zeile_iter(zeile))
        links = RAND + EINZUG * stufe
        return links - 4 <= bx <= links + EINZUG - 3 and r.y - 3 <= by <= r.y + r.height + 3

    def _adresse_bei(self, bx, by):
        r = self.get_iter_at_location(bx, by)
        treffer, it = r if isinstance(r, tuple) else (True, r)
        if not treffer or it is None:
            return None
        url = next((t.url for t in it.get_tags() if getattr(t, "url", None)), None)
        if url:
            return url
        if it.has_tag(self.t_url):
            a, e = it.copy(), it.copy()
            if not a.starts_tag(self.t_url):
                a.backward_to_tag_toggle(self.t_url)
            e.forward_to_tag_toggle(self.t_url)
            t = self.puffer.get_text(a, e, False)
            return t if "://" in t else "https://" + t
        return None

    def _druck(self, _w, ev):
        self._druck_ort = None
        if ev.window != self.get_window(Gtk.TextWindowType.TEXT) or ev.button != 1 \
                or ev.type != Gdk.EventType.BUTTON_PRESS:
            return False
        bx, by, zeile = self._ort(ev)
        if self._auf_haken(bx, by, zeile):
            self.haken_umschalten(zeile)
            return True
        self._druck_ort = (ev.x, ev.y)
        return False

    def _los(self, _w, ev):
        o, self._druck_ort = self._druck_ort, None
        if not o or math.hypot(ev.x - o[0], ev.y - o[1]) > 4 or self.puffer.get_has_selection() \
                or ev.state & Gtk.accelerator_get_default_mod_mask():
            return False
        bx, by, _z = self._ort(ev)
        url = self._adresse_bei(bx, by)
        if url:
            self.emit("adresse", url)
        return False

    def _bewegt(self, _w, ev):
        w = self.get_window(Gtk.TextWindowType.TEXT)
        if ev.window != w:
            return False
        bx, by, zeile = self._ort(ev)
        hand = self._auf_haken(bx, by, zeile) or bool(self._adresse_bei(bx, by))
        if hand != getattr(self, "_hand", None):
            self._hand = hand
            w.set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "pointer" if hand else "text"))
        return False

    def bild_auswaehlen(self, feld):
        it = self._feld_iter(feld)
        if it:
            n = it.copy()
            n.forward_char()
            self.puffer.select_range(n, it)
            self.grab_focus()

    def _feld_iter(self, feld):
        it = self.puffer.get_start_iter()
        while True:
            anker = it.get_child_anchor()
            if anker is not None and getattr(anker, "feld", None) is feld:
                return it
            f = it.forward_search(ANKER, 0, None)
            if anker is not None:
                it.forward_char()
                f = it.forward_search(ANKER, 0, None) if it.get_child_anchor() is None else (it.copy(), None)
            if not f:
                return None
            it = f[0]

    def bild_entfernen(self, feld):
        it = self._feld_iter(feld)
        if it:
            n = it.copy()
            n.forward_char()
            self.puffer.begin_user_action()
            self.puffer.delete(it, n)
            self.puffer.end_user_action()

    def _groesse(self, _w, a):
        if a.width != self._breite:
            self._breite = a.width
            GLib.idle_add(self._bilder_anpassen)

    def _bilder_anpassen(self):
        for k in self.get_children():
            if isinstance(k, Bildfeld):
                k.auffrischen()
        return False

    # ================================================================ Zeichnen: Punkte, Nummern, Kreise mit Haken
    def do_draw_layer(self, schicht, cr):
        if schicht != Gtk.TextViewLayer.BELOW_TEXT:
            return
        # GTK zeichnet auf Vorrat mehr als das Sichtbare: der Ausschnitt von cairo gilt, nicht get_visible_rect
        _x, oben, _b, unten = cr.clip_extents()
        zeile = self.get_line_at_y(int(oben))[0].get_line()
        letzte = self.get_line_at_y(int(unten) + 1)[0].get_line()
        nummern = {}
        while zeile <= letzte:
            it = self.zeile_iter(zeile)
            art, stufe, erledigt = self.art(zeile)
            if art == "text" or art == "roh":
                nummern.clear()
                zeile += 1
                continue
            r = self.get_iter_location(it)
            cr.new_path()
            if art == "zitat" or art == "code":
                y, h = self.get_line_yrange(it)
                f = self.f_akzent if art == "zitat" else self.f_text
                cr.set_source_rgba(f.red, f.green, f.blue, 0.8 if art == "zitat" else 0.07)
                if art == "zitat":
                    cr.rectangle(RAND + 1, y, 3, h)
                else:
                    cr.rectangle(RAND, y, max(10, self.get_allocated_width() - 2 * RAND), h)
                cr.fill()
            elif art in LISTEN:
                x, my = RAND + EINZUG * stufe, r.y + r.height / 2
                t = self.f_text
                if art == "punkt":
                    cr.set_source_rgba(t.red, t.green, t.blue, 0.75)
                    rad = max(2.2, r.height * 0.13)
                    cr.arc(x + EINZUG - 13, my, rad, 0, 2 * math.pi)
                    if stufe % 2:
                        cr.set_line_width(1.2)
                        cr.stroke()
                    else:
                        cr.fill()
                elif art == "zahl":
                    n = nummern.get(stufe)
                    n = self._nummer(zeile, stufe) if n is None or n[0] != zeile - 1 else n[1] + 1
                    nummern[stufe] = (zeile, n)
                    pl = self.create_pango_layout("%d." % n)
                    b, h = pl.get_pixel_size()
                    cr.set_source_rgba(t.red, t.green, t.blue, 0.75)
                    cr.move_to(x + EINZUG - 7 - b, my - h / 2)
                    PangoCairo.show_layout(cr, pl)
                else:
                    self._kreis(cr, x + 9.5, my, max(6.5, min(9, r.height * 0.42)), erledigt)
            zeile += 1

    def _kreis(self, cr, x, y, rad, voll):
        t, a, w = self.f_text, self.f_akzent, self.f_auf_akzent
        cr.arc(x, y, rad, 0, 2 * math.pi)
        if not voll:
            cr.set_source_rgba(t.red, t.green, t.blue, 0.45)
            cr.set_line_width(1.4)
            cr.stroke()
            return
        cr.set_source_rgba(a.red, a.green, a.blue, 1)
        cr.fill()
        cr.set_source_rgba(w.red, w.green, w.blue, 1)
        cr.set_line_width(rad * 0.26)
        cr.move_to(x - rad * 0.45, y + rad * 0.05)
        cr.line_to(x - rad * 0.12, y + rad * 0.38)
        cr.line_to(x + rad * 0.48, y - rad * 0.36)
        cr.stroke()

    def _nummer(self, zeile, stufe):
        n = 1
        for z in range(zeile - 1, -1, -1):
            art, s, _e = self.art(z)
            if art not in LISTEN or s < stufe or s == stufe and art != "zahl":
                break
            n += s == stufe
        return n


def _lokal(uri):
    t = urllib.parse.urlsplit(uri)
    return urllib.parse.unquote(t.path) if t.scheme == "file" else None
