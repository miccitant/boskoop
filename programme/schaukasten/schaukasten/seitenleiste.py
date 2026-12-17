"""Seitenleiste: Miniaturen aller offenen Dokumente (ziehen zum Umsortieren, Zusammenführen, Einfügen von
Dateien) und das Inhaltsverzeichnis eines PDFs."""
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Poppler", "0.18")
from gi.repository import Gtk, Gdk, GLib, Pango, Poppler  # noqa: E402
import cairo  # noqa: E402

from .text import _  # noqa: E402

BREITE = 104          # Miniatur, logische Pixel
ZIEL_SEITEN = "application/x-schaukasten-seiten"


class Miniaturen:
    """berechnet Miniaturen im Leerlauf; merkt sie sich je Seitenstand"""

    def __init__(self):
        self.d = {}
        self.warte = []
        self._arbeit = None

    def holen(self, seite, skala, fertig):
        k = (seite.schluessel(), skala)
        fl = self.d.get(k)
        if fl is None:
            self.warte.append((seite, skala, fertig))
            if self._arbeit is None:
                self._arbeit = GLib.idle_add(self._rechnen, priority=GLib.PRIORITY_LOW + 10)
        return fl

    def _rechnen(self):
        while self.warte:
            seite, skala, fertig = self.warte.pop(0)
            k = (seite.schluessel(), skala)
            if k in self.d:
                fertig()
                continue
            if not seite.bereit():
                seite.quelle.laden(fertig)
                continue
            w, h = seite.groesse()
            m = min(BREITE * skala / max(w, 1), BREITE * 1.4 * skala / max(h, 1))
            try:
                self.d[k] = seite.rendern(m)
            except Exception:       # noqa: BLE001
                self.d[k] = cairo.ImageSurface(cairo.FORMAT_RGB24, 1, 1)
            if len(self.d) > 1500:
                self.d.pop(next(iter(self.d)))
            fertig()
            return True
        self._arbeit = None
        return False


class Zeile(Gtk.ListBoxRow):
    def __init__(self, leiste, dok, n):
        super().__init__()
        self.leiste, self.dok, self.n = leiste, dok, n
        self.get_style_context().add_class("miniatur")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        box.set_margin_top(6)
        box.set_margin_bottom(4)
        self.bild = Gtk.DrawingArea()
        self.groesse_setzen()
        self.bild.set_halign(Gtk.Align.CENTER)
        self.bild.connect("draw", self._malen)
        box.pack_start(self.bild, False, False, 0)
        if dok.art == "pdf":
            lab = Gtk.Label(label=str(n + 1))
        else:
            lab = Gtk.Label(label=dok.titel)
            lab.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
            lab.set_max_width_chars(14)
        lab.get_style_context().add_class("nummer")
        box.pack_start(lab, False, False, 0)
        self.add(box)
        # ziehen
        self.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [], Gdk.DragAction.MOVE | Gdk.DragAction.COPY)
        ziele = Gtk.TargetList.new([Gtk.TargetEntry.new(ZIEL_SEITEN, Gtk.TargetFlags.SAME_APP, 1)])
        ziele.add_uri_targets(2)
        self.drag_source_set_target_list(ziele)
        self.connect("drag-begin", self._zieh_start)
        self.connect("drag-data-get", self._zieh_daten)

    def groesse_setzen(self):
        """Feld passend zum Seitenformat; nach Zuschneiden/Drehen neu, sonst wird die Miniatur verzerrt"""
        if self.n >= len(self.dok.seiten):
            return
        w, h = self.dok.seiten[self.n].groesse()
        m = min(BREITE / max(w, 1), BREITE * 1.4 / max(h, 1))
        g = (int(w * m) + 6, int(h * m) + 6)
        if self.bild.get_size_request() != g:
            self.bild.set_size_request(*g)

    def _malen(self, w, cr):
        s = self.dok.seiten[self.n] if self.n < len(self.dok.seiten) else None
        if s is None:
            return
        a = w.get_allocation()
        skala = w.get_scale_factor()
        fl = self.leiste.mini.holen(s, skala, w.queue_draw)
        b, h = a.width - 6, a.height - 6
        for d, al in ((3, 0.05), (2, 0.07), (1, 0.12)):
            cr.set_source_rgba(0, 0, 0, al)
            cr.rectangle(3 - d, 3 - d + 1, b + 2 * d, h + 2 * d)
            cr.fill()
        if fl is not None:
            # Bildgröße steht erst nach dem Laden sicher fest (vorher nur aus dem Dateikopf geschätzt)
            self.groesse_setzen()
        if fl is None:
            cr.set_source_rgb(0.96, 0.96, 0.96)
            cr.rectangle(3, 3, b, h)
            cr.fill()
            return
        # Seitenverhältnis immer wahren, auch wenn das Feld (noch) ein anderes Format hat
        f = min(b / fl.get_width(), h / fl.get_height())
        cr.translate(3 + (b - fl.get_width() * f) / 2, 3 + (h - fl.get_height() * f) / 2)
        cr.scale(f, f)
        cr.set_source_surface(fl, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_GOOD)
        cr.paint()

    def _zieh_start(self, w, ctx):
        if not self.is_selected():
            self.leiste.liste.unselect_all()
            self.leiste.liste.select_row(self)
        fl = self.leiste.mini.d.get((self.dok.seiten[self.n].schluessel(), 1))
        if fl is not None:
            Gtk.drag_set_icon_surface(ctx, fl)

    def _zieh_daten(self, w, ctx, sel, info, _zeit):
        if info == 1:
            sel.set(sel.get_target(), 8, b"x")         # die Auswahl selbst holt sich der Empfänger
        else:
            uris = self.leiste.fenster.seiten_als_dateien(self.leiste.ausgewaehlt())
            sel.set_uris(uris)


class Kopf(Gtk.ListBoxRow):
    def __init__(self, dok):
        super().__init__()
        self.dok = dok
        self.set_selectable(False)
        self.set_activatable(False)
        lab = Gtk.Label(label=dok.titel, xalign=0)
        lab.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        lab.get_style_context().add_class("dok-titel")
        self.add(lab)


class Seitenleiste(Gtk.Box):
    def __init__(self, fenster):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.fenster = fenster
        self.mini = Miniaturen()
        self.get_style_context().add_class("seitenleiste")
        self.set_size_request(BREITE + 44, -1)
        # oben: Miniaturen / Inhalt
        self.wahl = Gtk.StackSwitcher()
        self.stapel = Gtk.Stack()
        self.stapel.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stapel.set_transition_duration(160)
        self.wahl.set_stack(self.stapel)
        self.wahl.set_halign(Gtk.Align.CENTER)
        self.wahl.set_margin_top(6)
        self.wahl.set_margin_bottom(4)
        self.pack_start(self.wahl, False, False, 0)
        self.pack_start(self.stapel, True, True, 0)

        self.liste = Gtk.ListBox()
        self.liste.set_selection_mode(Gtk.SelectionMode.MULTIPLE)
        self.liste.set_activate_on_single_click(True)
        self.liste.connect("row-activated", self._gewaehlt)
        self.liste.connect("key-press-event", self._taste)
        self.liste.connect("button-press-event", self._klick)
        self.liste.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.MOVE | Gdk.DragAction.COPY)
        ziele = Gtk.TargetList.new([Gtk.TargetEntry.new(ZIEL_SEITEN, Gtk.TargetFlags.SAME_APP, 1)])
        ziele.add_uri_targets(2)
        self.liste.drag_dest_set_target_list(ziele)
        self.liste.connect("drag-motion", self._zieh_ueber)
        self.liste.connect("drag-leave", lambda *_: self._markierung(None))
        self.liste.connect("drag-data-received", self._abgelegt)
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.add(self.liste)
        self.rollen = rollen
        self.stapel.add_titled(rollen, "miniaturen", _("Miniaturen"))
        # Reiter als Symbole (Name als Hinweis): Textknöpfe machen die Seitenleiste breiter
        self.stapel.child_set_property(rollen, "icon-name", "view-grid-symbolic")

        self.inhalt_modell = Gtk.TreeStore(str, int)
        self.inhalt = Gtk.TreeView(model=self.inhalt_modell)
        self.inhalt.set_headers_visible(False)
        zelle = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
        self.inhalt.append_column(Gtk.TreeViewColumn("", zelle, text=0))
        seite_z = Gtk.CellRendererText(xalign=1.0)
        seite_z.set_property("foreground-rgba", Gdk.RGBA(0.5, 0.5, 0.5, 1))
        spalte = Gtk.TreeViewColumn("", seite_z)
        spalte.set_cell_data_func(seite_z, lambda c, z, m, it, d: z.set_property(
            "text", str(m[it][1] + 1) if m[it][1] >= 0 else ""))
        self.inhalt.append_column(spalte)
        self.inhalt.connect("row-activated", self._inhalt_gewaehlt)
        self.inhalt.get_selection().connect("changed", self._inhalt_auswahl)
        r2 = Gtk.ScrolledWindow()
        r2.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        r2.add(self.inhalt)
        self.stapel.add_titled(r2, "inhalt", _("Inhalt"))
        self.stapel.child_set_property(r2, "icon-name", "view-list-symbolic")

        # Suchergebnisse wie in Vorschau am Mac: Seite und die Zeile mit dem Treffer
        self.trefferliste = Gtk.ListBox()
        self.trefferliste.set_activate_on_single_click(True)
        self.trefferliste.connect("row-selected", self._treffer_gewaehlt)
        r3 = Gtk.ScrolledWindow()
        r3.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        r3.add(self.trefferliste)
        r3.show_all()
        self.stapel.add_titled(r3, "treffer", _("Treffer"))
        self.stapel.child_set_property(r3, "icon-name", "edit-find-symbolic")
        r3.set_visible(False)
        self._inhalt_da = False
        self._treffer_an = False
        self._treffer_zahl = 0
        self._ohne_signal = False
        self._ziel = None

    def do_get_preferred_width(self):
        # immer gleich breit: Trefferliste und Reiter verschieben sonst den Zoom der Seiten
        b = BREITE + 44
        return b, b

    # ---------------------------------------------------------------- Aufbau
    def neu(self):
        """alle Zeilen neu (nach Änderungen an Seiten oder Dokumenten)"""
        alt_auswahl = [(r.dok, r.n) for r in self.liste.get_selected_rows() if isinstance(r, Zeile)]
        for kind in self.liste.get_children():
            self.liste.remove(kind)
        doks = self.fenster.dokumente
        for dok in doks:
            if len(doks) > 1 and dok.art == "pdf":
                self.liste.add(Kopf(dok))
            for n in range(len(dok.seiten)):
                z = Zeile(self, dok, n)
                self.liste.add(z)
        self.liste.show_all()
        self._ohne_signal = True
        for z in self.liste.get_children():
            if isinstance(z, Zeile) and (z.dok, z.n) in alt_auswahl:
                self.liste.select_row(z)
        self._ohne_signal = False
        self.inhalt_fuellen()

    def auffrischen(self):
        for z in self.liste.get_children():
            if isinstance(z, Zeile):
                z.groesse_setzen()
                z.bild.queue_draw()

    def zeile(self, dok, n):
        for z in self.liste.get_children():
            if isinstance(z, Zeile) and z.dok is dok and z.n == n:
                return z
        return None

    def markiere(self, dok, n, rollen=True):
        z = self.zeile(dok, n)
        if z is None or (z.is_selected() and len(self.liste.get_selected_rows()) == 1):
            return
        self._ohne_signal = True
        self.liste.unselect_all()
        self.liste.select_row(z)
        self._ohne_signal = False
        if rollen:
            GLib.idle_add(self._sichtbar_machen, z)

    def _sichtbar_machen(self, z):
        adj = self.rollen.get_vadjustment()
        a = z.get_allocation()
        if a.y < adj.get_value() or a.y + a.height > adj.get_value() + adj.get_page_size():
            adj.set_value(max(0, a.y - (adj.get_page_size() - a.height) / 2))
        return False

    def ausgewaehlt(self):
        """[(dok, n)] in Reihenfolge"""
        return [(r.dok, r.n) for r in sorted(self.liste.get_selected_rows(), key=lambda r: r.get_index())
                if isinstance(r, Zeile)]

    # ---------------------------------------------------------------- Inhaltsverzeichnis
    def inhalt_fuellen(self):
        self.inhalt_modell.clear()
        dok = self.fenster.dok
        da = False
        if dok and dok.art == "pdf" and dok.seiten:
            q = dok.seiten[0].quelle
            try:
                it = Poppler.IndexIter.new(q.doc)
            except Exception:
                it = None
            if it is not None:
                self._inhalt_rek(it, None, q)
                da = True
        r = self.stapel.get_child_by_name("inhalt")
        r.set_visible(da)
        self._inhalt_da = da
        self.wahl.set_visible(da or self._treffer_an)
        if not da and self.stapel.get_visible_child_name() == "inhalt":
            self.stapel.set_visible_child_name("miniaturen")

    # ---------------------------------------------------------------- Suchergebnisse
    GRENZE = 400    # mehr Zeilen bremsen nur; die Pfeile im Suchfeld gehen trotzdem durch alle

    def treffer_beginnen(self):
        for z in self.trefferliste.get_children():
            z.destroy()
        self._treffer_zahl = 0
        self._treffer_an = True
        r = self.stapel.get_child_by_name("treffer")
        r.set_visible(True)
        self.wahl.set_visible(True)
        self.stapel.set_visible_child_name("treffer")

    def treffer_dazu(self, eintraege):
        """eintraege: (Nummer in der Trefferliste, Seitennummer, Zeilentext als Pango-Markup)"""
        for k, seite, text in eintraege:
            if self._treffer_zahl >= self.GRENZE:
                return
            self._treffer_zahl += 1
            zeile = Gtk.ListBoxRow()
            zeile.nummer = k
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            box.set_margin_start(10)
            box.set_margin_end(10)
            box.set_margin_top(5)
            box.set_margin_bottom(5)
            kopf = Gtk.Label(label=_("Seite %d") % (seite + 1), xalign=0)
            kopf.get_style_context().add_class("dim-label")
            kopf.set_attributes(_klein())
            zeile_text = Gtk.Label(xalign=0)
            zeile_text.set_markup(text)
            zeile_text.set_ellipsize(Pango.EllipsizeMode.END)
            zeile_text.set_line_wrap(True)
            zeile_text.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
            zeile_text.set_lines(2)         # höchstens zwei Zeilen, dann …
            zeile_text.set_max_width_chars(1)
            box.pack_start(kopf, False, False, 0)
            box.pack_start(zeile_text, False, False, 0)
            zeile.add(box)
            zeile.show_all()
            self.trefferliste.add(zeile)

    def treffer_markieren(self, k):
        z = next((z for z in self.trefferliste.get_children() if z.nummer == k), None)
        self._ohne_signal = True
        if z is None:
            self.trefferliste.unselect_all()
        else:
            self.trefferliste.select_row(z)
            self._sichtbar_machen_in(self.trefferliste, z)
        self._ohne_signal = False

    def treffer_beenden(self):
        self._treffer_an = False
        for z in self.trefferliste.get_children():
            z.destroy()
        self.stapel.get_child_by_name("treffer").set_visible(False)
        if self.stapel.get_visible_child_name() in ("treffer", None):
            self.stapel.set_visible_child_name("miniaturen")
        self.wahl.set_visible(self._inhalt_da)
        # die markierte Miniatur wieder ins Bild holen (nach dem Überblenden)
        z = next(iter(self.liste.get_selected_rows()), None)
        if z is not None:
            GLib.timeout_add(220, lambda: self._sichtbar_machen(z) and False)

    def _treffer_gewaehlt(self, liste, zeile):
        if zeile is not None and not self._ohne_signal:
            self.fenster.treffer_waehlen(zeile.nummer)

    def _sichtbar_machen_in(self, liste, z):
        a = z.get_allocation()
        adj = liste.get_parent().get_vadjustment() if isinstance(liste.get_parent(), Gtk.Viewport) \
            else liste.get_adjustment()
        if adj is None or a.height <= 1:
            return
        if a.y < adj.get_value() or a.y + a.height > adj.get_value() + adj.get_page_size():
            adj.set_value(max(0, a.y - adj.get_page_size() / 3))

    def _inhalt_rek(self, it, eltern, q):
        while True:
            act = it.get_action()
            titel, seite = "", -1
            if act and act.type == Poppler.ActionType.GOTO_DEST:
                titel = act.goto_dest.title or ""
                seite = self.fenster.ziel_seite(act.goto_dest.dest, q)
            elif act:
                titel = getattr(act.any, "title", "") or ""
            zeile = self.inhalt_modell.append(eltern, [titel, seite])
            kind = it.get_child()
            if kind is not None:
                self._inhalt_rek(kind, zeile, q)
            if not it.next():
                break

    def _inhalt_gewaehlt(self, tv, pfad, _sp):
        n = self.inhalt_modell[pfad][1]
        if n >= 0:
            self.fenster.zu_quellseite(n)

    def _inhalt_auswahl(self, sel):
        m, it = sel.get_selected()
        if it is not None and m[it][1] >= 0:
            self.fenster.zu_quellseite(m[it][1])

    # ---------------------------------------------------------------- Bedienung
    def _gewaehlt(self, liste, zeile):
        if self._ohne_signal or not isinstance(zeile, Zeile):
            return
        if len(liste.get_selected_rows()) <= 1:
            self.fenster.zu_seite(zeile.dok, zeile.n)

    def _klick(self, w, e):
        if e.button == 3:
            z = self.liste.get_row_at_y(int(e.y))
            if isinstance(z, Zeile) and not z.is_selected():
                self.liste.unselect_all()
                self.liste.select_row(z)
            self.fenster.kontextmenue_seiten(e)
            return True
        return False

    def _taste(self, w, e):
        if e.keyval in (Gdk.KEY_Delete, Gdk.KEY_BackSpace, Gdk.KEY_KP_Delete):
            self.fenster.seiten_loeschen()
            return True
        if e.keyval in (Gdk.KEY_Up, Gdk.KEY_Down) and not e.state & (Gdk.ModifierType.SHIFT_MASK |
                                                                      Gdk.ModifierType.CONTROL_MASK):
            zeilen = [z for z in self.liste.get_children() if isinstance(z, Zeile)]
            sel = self.liste.get_selected_rows()
            if not zeilen:
                return True
            i = zeilen.index(sel[-1]) if sel and sel[-1] in zeilen else 0
            i = max(0, min(len(zeilen) - 1, i + (1 if e.keyval == Gdk.KEY_Down else -1)))
            self.liste.unselect_all()
            self.liste.select_row(zeilen[i])
            zeilen[i].grab_focus()
            self.fenster.zu_seite(zeilen[i].dok, zeilen[i].n)
            return True
        return False

    def _einfuegestelle(self, y):
        """(dok, index) vor dem eingefügt wird, für Ziehen und Ablegen"""
        z = self.liste.get_row_at_y(int(y))
        zeilen = [r for r in self.liste.get_children() if isinstance(r, Zeile)]
        if not zeilen:
            return (self.fenster.dok, 0, None, False)
        if z is None:
            letzte = zeilen[-1]
            return (letzte.dok, len(letzte.dok.seiten), letzte, True)
        if isinstance(z, Kopf):
            return (z.dok, 0, None, False)
        a = z.get_allocation()
        unten = y > a.y + a.height / 2
        return (z.dok, z.n + (1 if unten else 0), z, unten)

    def _markierung(self, ziel):
        if self._ziel and self._ziel[2] is not None:
            ctx = self._ziel[2].get_style_context()
            ctx.remove_class("davor")
            ctx.remove_class("danach")
        self._ziel = ziel
        if ziel and ziel[2] is not None:
            ziel[2].get_style_context().add_class("danach" if ziel[3] else "davor")

    def _zieh_ueber(self, w, ctx, x, y, zeit):
        self._markierung(self._einfuegestelle(y))
        # an den Rändern rollen
        adj = self.rollen.get_vadjustment()
        sicht_y = y - adj.get_value()
        if sicht_y < 30:
            adj.set_value(adj.get_value() - 12)
        elif sicht_y > adj.get_page_size() - 30:
            adj.set_value(adj.get_value() + 12)
        return False

    def _abgelegt(self, w, ctx, x, y, sel, info, zeit):
        dok, idx, _z, _u = self._einfuegestelle(y)
        self._markierung(None)
        kopie = ctx.get_selected_action() == Gdk.DragAction.COPY
        if info == 1:
            self.fenster.seiten_verschieben(self.ausgewaehlt(), dok, idx, kopie)
        else:
            uris = sel.get_uris()
            if uris:
                self.fenster.dateien_einfuegen(uris, dok, idx)


def _klein():
    at = Pango.AttrList()
    at.insert(Pango.attr_scale_new(0.85))
    return at
