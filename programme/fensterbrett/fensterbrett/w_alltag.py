"""Helfer: Zettel, Notizen, Rechner, Umrechner, Programme, Dateien, Fokus, Gewohnheiten, Trinken"""
import math
import os
import time
from datetime import date, timedelta

from gi.repository import Gdk, Gio, GLib, Gtk

from .basis import Option, Widget, dabei
from .bilder import symbolbild
from .kern import (_, AUSWAHLFARBEN, BLAU, GRUEN, KOMMA, MINT, ORANGE, ROT, TAGE_KURZ, app_info, dauer, hat, mischen, oeffnen, rgb, starten)
from .quellen import Erinnerungen, Kurse, Notizen, Ordnerinhalt, Zuletzt
from .rechnen import EINHEITEN, Rechenwerk, umrechnen, zahl_text
from .takt import TAKT


@dabei
class Klebezettel(Widget):
    art, gruppe, symbol, farbe, groessen = "zettel", "alltag", "sticky-note", "#f5c518", "sml"
    name = _("Klebezettel")
    text = _("Schnell etwas aufschreiben. Bleibt kleben, bis du es wegnimmst.")
    suche = "sticky notes stickies notiz merken"
    eigener_grund, hell, tastatur = True, True, True
    FARBEN = {"gelb": ("#fff0a0", "#ffe26a"), "rosa": ("#ffd5e3", "#ffb8d0"), "blau": ("#d3ecff", "#b0dbff"), "gruen": ("#dcf5c4", "#c2eaa0"),
              "lila": ("#e6dbff", "#d0bdff"), "weiss": ("#ffffff", "#f0efec")}
    optionen = (Option("farbe", _("Papier"), "wahl", "gelb", auswahl=[("gelb", _("Gelb")), ("rosa", _("Rosa")), ("blau", _("Blau")),
                                                                      ("gruen", _("Grün")), ("lila", _("Lila")), ("weiss", _("Weiß"))]),
                Option("schrift", _("Schrift"), "wahl", "normal", auswahl=[("klein", _("Klein")), ("normal", _("Normal")), ("gross", _("Groß"))]))
    GR = {"klein": 11.5, "normal": 14, "gross": 20}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.feld = self.rolle = None

    def kinder(self):
        if self.rolle is None:
            self.feld = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, left_margin=2, right_margin=2)
            self.feld.get_style_context().add_class("zettelfeld")
            self.feld.get_buffer().set_text(str(self.opt.get("text") or ""))
            self.feld.get_buffer().connect("changed", self.getippt)
            self.rolle = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            self.rolle.add(self.feld)
        return [(self.rolle, 13, 27, self.b - 24, self.h - 40)]

    def getippt(self, b):
        self.setze("text", b.get_text(b.get_start_iter(), b.get_end_iter(), False))

    def schriftgroesse(self):
        return self.GR[self.o("schrift")]

    def weiter(self):
        f = list(self.FARBEN)
        self.setze("farbe", f[(f.index(self.o("farbe")) + 1) % len(f)])
        self.neu()

    def malen(self, m):
        a, b = self.FARBEN[self.o("farbe")]
        m.grund(a, b)
        m.cr.rectangle(0, 0, m.b, 22)                       # Klebestreifen
        m.farbe((0, 0, 0, .045))
        m.cr.fill()
        if m.flaeche("farbe", m.b - 32, 0, 32, 24, self.weiter):
            m.kreis(m.b - 17, 11, 9, (0, 0, 0, .10))
        m.kreis(m.b - 17, 11, 4.6, mischen(b, "#000000", .28))
        m.cr.move_to(m.b, m.h - 26)                         # umgeknickte Ecke
        m.cr.line_to(m.b - 26, m.h)
        m.cr.line_to(m.b, m.h)
        m.cr.close_path()
        m.farbe((0, 0, 0, .07))
        m.cr.fill()
        if self.probe:
            m.text(15, 30, _("Äpfel holen!\nUnd Zimt für den Strudel nicht vergessen."), 14, "#2a2a2c", breite=m.b - 30, zeilen=0)


@dabei
class ZettelkastenWidget(Widget):
    art, gruppe, symbol, farbe, groessen = "notizen", "alltag", "notebook-pen", "#f0a51c", "sml"
    name = _("Zettelkasten")
    text = _("Deine neuesten Notizen. Ein Klick öffnet sie zum Weiterschreiben.")
    suche = "notes notizen slip box markdown"

    def anfang(self):
        self.q = self.quelle(Notizen)

    @classmethod
    def verfuegbar(cls):
        return hat("boskoop-notizen") or bool(os.environ.get("FENSTERBRETT_ALLES"))

    def malen(self, m):
        d = self.quelle(Notizen).daten if self.probe else getattr(self, "q", None) and self.q.daten
        gelb = "#f0a51c"
        if not d:
            return m.leer("notebook-pen", _("Noch keine Notizen"), None, _("Neue Notiz"), lambda: starten("boskoop-notizen", "--neu"))
        m.cr.rectangle(0, 0, m.b, 38)
        m.cr.set_source(m.verlauf(0, 0, 0, 38, "#ffd257", "#f7b733"))
        m.cr.fill()
        m.symbol("notebook-pen", 14, 11, 16, "#4a3200", 2.2)
        m.text(36, 10, _("Zettelkasten"), 13, "#4a3200", "halbfett", m.b - 74)
        z = m.flaeche("neu", m.b - 38, 4, 32, 30, lambda: starten("boskoop-notizen", "--neu"))
        m.symbol("square-pen", m.b - 30, 11, 16, "#4a3200" if not z else "#000000", 2.2)
        if self.groesse != "l":
            n = d[0]
            if m.flaeche("n", 0, 38, m.b, m.h - 38, lambda: starten("boskoop-notizen", n["datei"])):
                m.cr.rectangle(0, 38, m.b, m.h - 38)
                m.farbe(m.f.flaeche, .05)
                m.cr.fill()
            y = 48 + m.text(16, 48, n["titel"], 14, None, "halbfett", m.b - 32, 2 if m.b < 200 else 1)[1]
            for t in n["text"][:5]:
                if y + 16 > m.h - 8:
                    break
                m.text(16, y + 1, t, 12, m.f.text2, breite=m.b - 32)
                y += 17
            return
        h = 74
        for i, n in enumerate(d[:4]):
            y = 42 + i * h
            if m.flaeche("n%d" % i, 8, y, m.b - 16, h - 4, lambda n=n: starten("boskoop-notizen", n["datei"])):
                m.kasten(8, y, m.b - 16, h - 4, 10, m.f.flaeche)
            m.text(18, y + 8, n["titel"], 13.5, None, "halbfett", m.b - 110)
            t = time.localtime(n["zeit"])
            m.text(m.b - 18, y + 9, "%d. %d." % (t.tm_mday, t.tm_mon) if TAGE_KURZ[0] == "Mo" and _("Mo") == "Mo" else time.strftime("%b %d", t), 11,
                   m.f.text3, ausrichtung="r", ziffern=True)
            m.text(18, y + 27, " ".join(n["text"][:4]), 12, m.f.text2, breite=m.b - 36, zeilen=2)
            if i < min(3, len(d) - 1):
                m.linie(18, y + h - 2, m.b - 18, y + h - 2)


@dabei
class Rechner(Widget):
    art, gruppe, symbol, farbe, groessen = "rechner", "alltag", "calculator", "#48484a", "sml"
    name = _("Rechner")
    text = _("Zum Tippen oder Klicken. In Mittel und Groß mit Rechenstreifen zum Nachlesen.")
    suche = "calculator taschenrechner rechnen"
    tastatur = True
    TASTEN = [("C", "C"), ("±", "pm"), ("%", "%"), ("÷", "/"), ("7", "7"), ("8", "8"), ("9", "9"), ("×", "*"),
              ("4", "4"), ("5", "5"), ("6", "6"), ("−", "-"), ("1", "1"), ("2", "2"), ("3", "3"), ("+", "+"),
              ("0", "0"), (KOMMA, "."), ("=", "=")]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.werk = Rechenwerk()
        if self.probe:
            self.werk.eingabe = "1284.5"

    @staticmethod
    def schoen(s):
        """Tausender abteilen, richtige Zeichen"""
        if s.replace(".", "").replace("-", "").isdigit():
            v, _p, n = s.lstrip("-").partition(".")
            v = "{:,}".format(int(v)).replace(",", "\u202f")
            s = ("-" if s.startswith("-") else "") + v + ("." + n if "." in s else "")
        return s.replace(".", KOMMA).replace("-", "−")

    def tippen(self, t):
        self.werk.taste(t)
        if self.werk.zeile:
            a, op, b, _g, e = self.werk.zeile.split(" ")
            z = "%s %s %s = %s" % (self.schoen(a), {"*": "×", "/": "÷", "-": "−", "+": "+"}[op], self.schoen(b), self.schoen(e))
            self.setze("streifen", (self.opt.get("streifen") or [])[-11:] + [z])
        self.neu()

    def taste(self, ev, zeichen):
        t = {Gdk.KEY_Return: "=", Gdk.KEY_KP_Enter: "=", Gdk.KEY_BackSpace: "weg", Gdk.KEY_Delete: "C"}.get(ev.keyval)
        if t is None:
            t = {",": ".", "c": "C", ":": "/", "x": "*"}.get(zeichen, zeichen)
            if not t or t not in "0123456789.+-*/=%C":
                return False
        self.tippen(t)
        return True

    def menue(self):
        return [(_("Ergebnis kopieren"), lambda: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(
            self.werk.eingabe.replace(".", KOMMA), -1))] + ([(_("Streifen abreißen"), lambda: (self.setze("streifen", []), self.neu()))]
                                                           if self.opt.get("streifen") else [])

    def malen(self, m):
        g = self.groesse
        if g == "s":
            x, y, b, h, dy, gr = 10, 8, 144, 148, 36, 25
        elif g == "m":
            x, y, b, h, dy, gr = 152, 10, 182, 144, 34, 24
        else:
            x, y, b, h, dy, gr = 14, 14, 206, 316, 74, 40
        txt = self.schoen(self.werk.eingabe)
        gr = m.passend(txt, gr, "normal", b - 14, 11, ziffern=True)
        m.text(x + b - 5, y + dy - gr * .72 - (4 if g == "l" else 6), txt, gr, None, "mittel" if g != "l" else "normal", ausrichtung="r", mitte_y=True, ziffern=True)
        if self.werk.op:
            m.text(x + 4, y + dy - 18, {"*": "×", "/": "÷", "-": "−", "+": "+"}[self.werk.op], 14, ORANGE, "halbfett", mitte_y=True)
        l = 4 if g != "l" else 7
        tb, th = (b + l) / 4, (h - dy + l) / 5
        sp = z = 0
        for text, t in self.TASTEN:
            breit = 2 if t == "0" else 1
            op = t in "+-*/="
            m.knopf(t, x + sp * tb, y + dy + z * th, tb * breit - l, th - l, lambda t=t: self.tippen(t), text,
                    farbe=ORANGE if op else None, auf="#ffffff" if op else None, r=(th - l) / 2 if g != "m" else 7, groesse=19 if g == "l" else 12.5,
                    dicke="mittel")
            sp += breit
            if sp > 3:
                sp, z = 0, z + 1
        if g == "s":
            return
        # Rechenstreifen
        px, pb = (12, 128) if g == "m" else (234, 98)
        cr = m.cr
        cr.save()
        cr.rectangle(px, 0, pb, m.h)
        cr.clip()
        cr.move_to(px, -4)
        cr.line_to(px + pb, -4)
        unten = m.h - (12 if g == "m" else 18)
        cr.line_to(px + pb, unten)
        n = int(pb / 7)
        for i in range(n * 2, -1, -1):                      # gezackter Rand
            cr.line_to(px + pb * i / (n * 2), unten + (3.5 if i % 2 else 0))
        cr.close_path()
        cr.set_source(m.verlauf(px, 0, px + pb, 0, "#f3f1ea", "#ffffff", "#ecebe4"))
        cr.fill()
        y = unten - 8
        streifen = self.opt.get("streifen") or ([_("12 × 4 = 48"), _("1 200 + 84,5 = 1 284,5")] if self.probe else [])
        for i, s in enumerate(reversed(streifen)):
            links, _g, e = s.rpartition(" = ")
            y -= 34
            if y < 4:
                break
            m.text(px + pb - 9, y, links, 10.5, "#77756f", ausrichtung="r", ziffern=True) if m.messen(links, 10.5, ziffern=True)[0] < pb - 14 else \
                m.text(px + 8, y, links, 9, "#77756f", breite=pb - 14, ausrichtung="r", ziffern=True)
            m.text(px + pb - 9, y + 13, "= " + e, 12.5 if i else 13.5, "#1f1f22", "halbfett", ausrichtung="r", ziffern=True)
        if not streifen:
            m.text(px + 6, m.h / 2 - 16, _("Hier läuft der Streifen mit"), 11, "#9a978e", breite=pb - 12, zeilen=3, ausrichtung="m")
        cr.restore()


@dabei
class Umrechner(Widget):
    art, gruppe, symbol, farbe, groessen = "umrechner", "alltag", "ruler", GRUEN, "ml"
    name = _("Umrechner")
    text = _("Längen, Gewichte, Rezepte, Temperaturen und Währungen. In Groß siehst du alle Einheiten auf einmal.")
    suche = "converter units einheiten währung currency zoll fahrenheit"
    tastatur = True

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.neu_tippen = True

    def anfang(self):
        if self.opt.get("was") == len(EINHEITEN):
            self.kurse = self.quelle(Kurse)

    def liste(self):
        """[(Name, Faktor)] der gewählten Größe"""
        i = self.opt.get("was") or 0
        if isinstance(i, int) and 0 <= i < len(EINHEITEN):
            return EINHEITEN[i][1]
        d = self.quelle(Kurse).daten if self.probe else getattr(self, "kurse", None) and self.kurse.daten
        k = (d or {}).get("kurse") or {}
        vorn = [w for w in ("EUR", "USD", "CHF", "GBP", "CZK", "HUF", "PLN", "JPY", "SEK", "TRY") if w in k]
        return [(w, 1 / k[w]) for w in vorn + sorted(set(k) - set(vorn))]

    def zahl(self):
        try:
            return float(str(self.opt.get("wert") or "1").replace(",", "."))
        except ValueError:
            return 0.0

    def was(self, i):
        self.opt.update(was=i, von=0, nach=1)
        self.setze("was", i)
        self.neu_einrichten()

    def wahl_groesse(self):
        namen = [n for n, _e in EINHEITEN] + [_("Währung")]
        jetzt = self.opt.get("was") or 0
        self.kachel.auswahl([(n, i == jetzt, lambda i=i: self.was(i)) for i, n in enumerate(namen)])

    def wahl_einheit(self, k):
        jetzt = self.opt.get(k, 1 if k == "nach" else 0)

        def setzen(i):
            self.setze(k, i)
            self.neu()
        self.kachel.auswahl([(n, i == jetzt, lambda i=i: setzen(i)) for i, (n, _f) in enumerate(self.liste())])

    def tauschen(self):
        a, b = self.opt.get("von", 0), self.opt.get("nach", 1)
        self.opt["von"] = b
        self.setze("nach", a)
        self.neu()

    def taste(self, ev, zeichen):
        w = str(self.opt.get("wert") or "1")
        if ev.keyval == Gdk.KEY_BackSpace:
            w = w[:-1]
        elif zeichen and zeichen in "0123456789":
            w = zeichen if self.neu_tippen or w == "0" else w + zeichen
        elif zeichen in (",", "."):
            w = "0" + KOMMA if self.neu_tippen else w + KOMMA if KOMMA not in w else w
        elif zeichen == "-":
            w = w[1:] if w.startswith("-") else "-" + w
        else:
            return False
        self.neu_tippen = False
        self.setze("wert", w[:12] or "0")
        self.neu()
        return True

    def scrollen(self, dy):
        z = self.zahl()
        s = 1 if abs(z) < 20 else 5 if abs(z) < 100 else 50
        self.setze("wert", zahl_text(round(z - s if dy > 0 else z + s, 6)))
        self.neu()
        return True

    def malen(self, m):
        i = self.opt.get("was") or 0
        namen = [n for n, _e in EINHEITEN] + [_("Währung")]
        liste = self.liste()
        z = m.flaeche("was", 8, 6, 190, 28, self.wahl_groesse)
        if z:
            m.kasten(8, 6, m.messen(namen[i], 13, "halbfett")[0] + 48, 28, 9, m.f.flaeche)
        m.symbol("ruler" if i < len(EINHEITEN) else "coins", 16, 13, 14, GRUEN, 2.3)
        b = m.text(36, 12, namen[i], 13, GRUEN, "halbfett")[0]
        m.symbol("chevron-down", 36 + b + 4, 15, 11, GRUEN, 3)
        if not liste:
            fehler = getattr(getattr(self, "kurse", None), "fehler", False)
            return m.text(m.b / 2, m.h / 2, _("Keine Verbindung ins Internet") if fehler else _("Kurse werden geladen …"), 13, m.f.text2,
                          ausrichtung="m")
        a, e = min(self.opt.get("von", 0), len(liste) - 1), min(self.opt.get("nach", 1), len(liste) - 1)
        wert = self.zahl()
        roh = str(self.opt.get("wert") or "1")
        if self.groesse == "m":
            for k, (nr, txt, y) in enumerate(((a, roh, 42), (e, zahl_text(umrechnen(wert, liste[a][1], liste[e][1])), 100))):
                m.kasten(14, y, 172, 48, 12, m.f.flaeche if k == 0 else (*rgb(GRUEN)[:3], .16))
                gr = m.passend(txt, 25, "halbfett", 148, ziffern=True)
                tb = m.text(174, y + 24, txt, gr, None, "halbfett", ausrichtung="r", mitte_y=True, ziffern=True)
                if k == 0 and self.kachel and self.kachel.hat_fokus():
                    m.kasten(176, y + 11, 1.8, 26, .9, GRUEN)
                del tb
                m.knopf("e%d" % k, 194, y, 136, 48, lambda k=k: self.wahl_einheit("nach" if k else "von"), farbe=None, r=12)
                m.text(206, y + 24, liste[nr][0], 14, None, "mittel", 100, mitte_y=True)
                m.symbol("chevron-down", 308, y + 18, 12, m.f.text2, 2.6)
            m.knopf("tausch", m.b - 42, 8, 26, 26, self.tauschen, symbol="arrow-up-down", symbolgroesse=14)
            return
        m.kasten(14, 42, m.b - 28, 58, 14, (*rgb(GRUEN)[:3], .16))
        gr = m.passend(roh, 32, "halbfett", 170, ziffern=True)
        tb = m.text(28, 71, roh, gr, None, "halbfett", mitte_y=True, ziffern=True)[0]
        if self.kachel and self.kachel.hat_fokus():
            m.kasten(30 + tb, 55, 2, 32, 1, GRUEN)
        m.text(m.b - 30, 71, liste[a][0], 17, m.f.text2, "mittel", ausrichtung="r", mitte_y=True)
        andere = [(k, n, f) for k, (n, f) in enumerate(liste) if k != a][:7]
        h = min(38, (m.h - 116) / max(1, len(andere)))
        for j, (k, n, f) in enumerate(andere):
            y = 106 + j * h

            def nehmen(k=k, f=f):
                self.opt["wert"] = zahl_text(umrechnen(wert, liste[a][1], f))
                self.neu_tippen = True
                self.setze("von", k)
                self.neu()
            if m.flaeche("z%d" % k, 14, y, m.b - 28, h, nehmen):
                m.kasten(14, y, m.b - 28, h, 9, m.f.flaeche)
            m.text(28, y + h / 2, n, 13.5, m.f.text2, mitte_y=True)
            m.text(m.b - 30, y + h / 2, zahl_text(umrechnen(wert, liste[a][1], f)), 15, None, "halbfett", ausrichtung="r", mitte_y=True, ziffern=True)
            if j:
                m.linie(28, y, m.b - 28, y)


def programme_vorgabe():
    kandidaten = [("org.xfce.thunar.desktop", "thunar.desktop"), ("firefox.desktop",), ("thunderbird.desktop",), ("boskoop-notizen.desktop",),
                  ("google-chrome.desktop", "brave-browser.desktop", "chromium.desktop"), ("spotify.desktop", "com.spotify.Client.desktop"),
                  ("boskoop-schaukasten.desktop",), ("boskoop-knipskiste.desktop", "boskoop-fotobox.desktop"), ("boskoop-kalender.desktop",),
                  ("boskoop-einstellungen.desktop",), ("libreoffice-writer.desktop",), ("boskoop-kino.desktop",), ("boskoop-appstore.desktop",)]
    aus = []
    for k in kandidaten:
        a = app_info(*k)
        if a:
            aus.append(a.get_id())
    return aus


@dabei
class Programme(Widget):
    art, gruppe, symbol, farbe, groessen = "programme", "alltag", "rocket", BLAU, "sml"
    name = _("Lieblingsprogramme")
    text = _("Was du oft brauchst, mit einem Klick offen.")
    suche = "apps shortcuts starter launcher kurzbefehle"
    optionen = (Option("programme", _("Programme"), "programme", programme_vorgabe),)

    def malen(self, m):
        n, sp = {"s": (4, 2), "m": (8, 4), "l": (16, 4)}[self.groesse]
        zl = n // sp
        liste = [a for a in (app_info(k) for k in (self.o("programme") or [])) if a][:n]
        if self.probe and len(liste) < n:                   # auf einem fremden System
            return self.muster(m, n, sp, zl)
        if not liste:
            return m.leer("rocket", _("Noch leer"), None, _("Auswählen"), lambda: self.kachel.einstellen())
        b, h = (m.b - 20) / sp, (m.h - 20) / zl
        g = 44 if self.groesse != "l" else 48
        for i, a in enumerate(liste):
            x, y = 10 + i % sp * b, 10 + i // sp * h
            z = m.flaeche(a.get_id(), x, y, b, h, lambda a=a: self.los(a))
            if z:
                m.kasten(x + 1, y + 1, b - 2, h - 2, 12, m.f.flaeche if z == 1 else m.f.flaeche2)
            icon = a.get_icon()
            fl = symbolbild(icon, g, self.kachel.massstab() if self.kachel else 2) if icon else None
            if fl:
                m.bild(fl, x + (b - g) / 2, y + (h - g - 14) / 2, g, g)
            else:
                m.marke("rocket", x + (b - g) / 2, y + (h - g - 14) / 2, g, BLAU)
            m.text(x + 2, y + (h - g - 14) / 2 + g + 1, a.get_display_name(), 10, m.f.text2, breite=b - 4, ausrichtung="m")

    @staticmethod
    def muster(m, n, sp, zl):
        b, h, g = (m.b - 20) / sp, (m.h - 20) / zl, 42
        for i in range(n):
            s, f = (("folder", BLAU), ("globe", ORANGE), ("music", GRUEN), ("notebook-pen", "#f0a51c"), ("calendar", ROT), ("image", "#bf5af2"),
                    ("calculator", "#48484a"), ("settings-2", "#8e8e93"))[i % 8]
            m.marke(s, 10 + i % sp * b + (b - g) / 2, 10 + i // sp * h + (h - g) / 2, g, f)

    def los(self, a):
        try:
            a.launch([], Gdk.Display.get_default().get_app_launch_context())
        except GLib.Error:
            pass


@dabei
class Dateien(Widget):
    art, gruppe, symbol, farbe, groessen = "dateien", "alltag", "folder", BLAU, "ml"
    name = _("Dateien")
    text = _("Zuletzt benutzt, der Downloads-Ordner oder ein Ordner deiner Wahl.")
    suche = "files recent zuletzt downloads ordner folder"
    optionen = (Option("was", _("Zeigen"), "wahl", "zuletzt", auswahl=[("zuletzt", _("Zuletzt benutzt")), ("downloads", _("Downloads")),
                                                                     ("ordner", _("Eigener Ordner"))]),
                Option("ordner", _("Ordner"), "ordner", lambda: GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or
                       os.path.expanduser("~"), nur=("was", "ordner")))

    def pfad(self):
        return (GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~")) if self.o("was") == "downloads" \
            else self.o("ordner")

    def anfang(self):
        self.q = self.quelle(Zuletzt) if self.o("was") == "zuletzt" else self.quelle(Ordnerinhalt, self.pfad())

    def malen(self, m):
        d = self.quelle(Zuletzt).daten if self.probe else getattr(self, "q", None) and self.q.daten
        zuletzt = self.o("was") == "zuletzt"
        titel = _("Zuletzt benutzt") if zuletzt else os.path.basename(self.pfad().rstrip("/")) or "/"
        m.kopf("history" if zuletzt else "folder", titel, BLAU)
        if not zuletzt:
            m.flaeche("auf", 10, 8, m.b - 20, 26, lambda: oeffnen(self.pfad()))
        if not d:
            return m.text(m.b / 2, m.h / 2, _("Hier ist noch nichts"), 12.5, m.f.text2, ausrichtung="m")
        n = 8 if self.groesse == "m" else 12
        b, h = (m.b - 20) / 4, (m.h - 42) / (1 if self.groesse == "m" else 3)
        n = 4 if self.groesse == "m" else 12
        g = 52
        for i, e in enumerate(d[:n]):
            x, y = 10 + i % 4 * b, 36 + i // 4 * h
            z = m.flaeche(e["pfad"] or str(i), x, y, b, h, lambda e=e: oeffnen(e["pfad"]))
            if z:
                m.kasten(x + 1, y, b - 2, h, 12, m.f.flaeche)
            icon = Gio.content_type_get_icon(e["art"] or "application/octet-stream")
            fl = symbolbild(icon, g, self.kachel.massstab() if self.kachel else 2) if icon else None
            oben = y + max(2, (h - g - 32) / 2)
            if fl:
                m.bild(fl, x + (b - g) / 2, oben, g, g)
            else:
                m.symbol("file", x + (b - 38) / 2, oben + 7, 38, m.f.text2, 1.4)
            m.text(x + 4, oben + g + 3, e["name"], 10.5, None, breite=b - 8, zeilen=2, ausrichtung="m")


@dabei
class Fokus(Widget):
    art, gruppe, symbol, farbe, groessen = "fokus", "alltag", "target", ROT, "sm"
    name = _("Fokus")
    text = _("25 Minuten arbeiten, 5 Minuten Pause, und nach vier Runden eine lange. Bekannt als Pomodoro.")
    suche = "pomodoro konzentration lernen timer"
    optionen = (Option("arbeit", _("Arbeiten (Minuten)"), "zahl", 25, von=5, bis=90, schritt=5),
                Option("pause", _("Pause (Minuten)"), "zahl", 5, von=1, bis=30, schritt=1),
                Option("still", _("Beim Arbeiten nicht stören"), "schalter", True))

    def start(self):
        super().start()
        self.wecker()

    def ende(self):
        TAKT.ab(("wecker", id(self)))

    def wecker(self):
        if (self.opt.get("ende") or 0) < time.time() - 120:     # der Mac war aus
            self.opt["ende"] = None
        if self.opt.get("ende") and not self.probe:
            TAKT.an(("wecker", id(self)), self.opt["ende"], self.phase_um)
        else:
            TAKT.ab(("wecker", id(self)))

    def laenge(self):
        if self.opt.get("phase", "arbeit") == "arbeit":
            return self.o("arbeit") * 60
        return self.o("pause") * 60 * (3 if self.runden() and self.runden() % 4 == 0 else 1)

    def runden(self):
        if self.probe:
            return 2
        return self.opt.get("runden", 0) if self.opt.get("tag") == date.today().isoformat() else 0

    def still(self, an):
        if self.o("still"):
            starten("xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-n", "-t", "bool", "-s", "true" if an else "false")

    def phase_um(self):
        war = self.opt.get("phase", "arbeit")
        if war == "arbeit":
            self.opt["runden"], self.opt["tag"] = self.runden() + 1, date.today().isoformat()
        self.opt["phase"] = "pause" if war == "arbeit" else "arbeit"
        self.opt["ende"] = time.time() + self.laenge() if war == "arbeit" else None      # die Pause läuft von selbst los
        self.setze("rest", None)
        self.still(False)
        starten("canberra-gtk-play", "-i", "complete", "-d", "Fensterbrett")

        def melden():                                       # erst wenn „Nicht stören“ wieder aus ist
            starten("notify-send", "-i", "boskoop-fensterbrett", "--", _("Geschafft, Zeit für eine Pause") if war == "arbeit" else
                    _("Pause vorbei"), _("Steh kurz auf und schau aus dem Fenster.") if war == "arbeit" else _("Bereit für die nächste Runde?"))
            return False
        GLib.timeout_add(400, melden)
        self.wecker()
        self.neu()
        self.planen()

    def los(self):
        if self.opt.get("ende"):
            self.opt["rest"], self.opt["ende"] = max(1, self.opt["ende"] - time.time()), None
            self.still(False)
        else:
            self.opt["ende"], self.opt["rest"] = time.time() + (self.opt.get("rest") or self.laenge()), None
            self.still(self.opt.get("phase", "arbeit") == "arbeit")
        self.setze("laeuft", bool(self.opt["ende"]))
        self.wecker()
        self.neu()
        self.planen()

    def zurueck(self):
        if self.opt.get("ende"):
            self.still(False)
        self.opt.update(ende=None, rest=None)
        self.setze("phase", "arbeit")
        self.wecker()
        self.neu()

    def takt(self):
        return self.naechste_sekunde() if self.opt.get("ende") else None

    def malen(self, m):
        arbeit = self.opt.get("phase", "arbeit") == "arbeit"
        laeuft = bool(self.opt.get("ende")) or self.probe
        ganz = self.laenge()
        rest = 1104 if self.probe else max(0, self.opt["ende"] - time.time()) if self.opt.get("ende") else self.opt.get("rest") or ganz
        f = ROT if arbeit else GRUEN
        x, y, r = 82, 74, 52
        cr = m.cr                                           # Eieruhr: gefüllter Sektor wie beim Küchenwecker
        m.kreis(x, y, r + 7, m.f.flaeche)
        for i in range(12):
            w = i * math.pi / 6
            m.linie(x + math.sin(w) * (r + 1), y - math.cos(w) * (r + 1), x + math.sin(w) * (r + 5), y - math.cos(w) * (r + 5), m.f.text3, 1.4)
        cr.move_to(x, y)
        cr.arc(x, y, r - 1, -math.pi / 2, -math.pi / 2 + 2 * math.pi * min(1, rest / ganz) * m.a)
        cr.close_path()
        cr.set_source(m.verlauf(0, y - r, 0, y + r, mischen(f, "#ffffff", .15), f))
        cr.fill()
        m.kreis(x, y, 27, m.f.karte)
        m.text(x, y, dauer(math.ceil(rest)), 16 if rest < 3600 else 13, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
        if m.flaeche("los", x - r, y - r, 2 * r, 2 * r, self.los):
            m.kreis(x, y, 27, m.f.karte)
            m.symbol("pause" if laeuft else "play", x - 10, y - 10, 20, None, 1.6, voll=True)
        rd = self.runden()
        for i in range(4):
            voll = i < rd % 4 or (rd and rd % 4 == 0 and not arbeit)
            m.kreis(x + (i - 1.5) * 13, 149, 3.6, ROT if voll else m.f.flaeche2)
        if self.groesse == "m":
            m.text(168, 18, _("Fokus") if arbeit else _("Pause"), 17, f, "fett")
            m.text(168, 41, (_("Ruhig weiterarbeiten") if arbeit else _("Beine vertreten, Augen ausruhen")) if laeuft else
                   _("Bereit, wenn du es bist"), 12, m.f.text2, breite=164, zeilen=2)
            m.text(168, 76, _("Heute: {n} Runden").format(n=rd) if rd != 1 else _("Heute: 1 Runde"), 12.5, None, "mittel")
            m.knopf("los2", 168, 110, 104, 34, self.los, _("Anhalten") if laeuft else _("Los geht’s"), farbe=f)
            m.knopf("weg", 282, 110, 34, 34, self.zurueck, symbol="rotate-ccw", symbolgroesse=15)


@dabei
class Gewohnheiten(Widget):
    art, gruppe, symbol, farbe, groessen = "gewohnheiten", "alltag", "flame", ORANGE, "sm"
    name = _("Gewohnheiten")
    text = _("Jeden Tag ein Haken. Wie lang wird deine Serie?")
    suche = "habits tracker serie streak sport lesen"
    optionen = (Option("g1", _("Erste Gewohnheit"), "text", _("Bewegen")), Option("g2", _("Zweite Gewohnheit"), "text", _("Lesen")),
                Option("g3", _("Dritte Gewohnheit"), "text", _("Rausgehen")))
    FARBEN = [ORANGE, MINT, "#bf5af2"]
    BILDER = ["footprints", "book-open", "tree-deciduous"]

    def takt(self):
        return self.mitternacht()

    def tage(self, i):
        if self.probe:
            h = date.today()
            return {(h - timedelta(days=k)).isoformat() for k in ((0, 1, 2, 3, 5, 6, 7), (1, 2, 4, 5), (0, 1, 3, 4))[i]}
        return set((self.opt.get("tage") or {}).get(str(i), ()))

    def haken(self, i, tag):
        t = self.tage(i) ^ {tag}
        grenze = (date.today() - timedelta(days=500)).isoformat()
        alle = dict(self.opt.get("tage") or {})
        alle[str(i)] = sorted(x for x in t if x > grenze)
        self.setze("tage", alle)
        self.neu()

    def serie(self, i):
        t, h, n = self.tage(i), date.today(), 0
        if h.isoformat() not in t:
            h -= timedelta(days=1)
        while h.isoformat() in t:
            n, h = n + 1, h - timedelta(days=1)
        return n

    def malen(self, m):
        h = date.today()
        namen = [(i, self.o("g%d" % (i + 1)).strip()) for i in range(3)]
        namen = [(i, n) for i, n in namen if n]
        if not namen:
            return m.leer("flame", _("Gewohnheiten"), None, _("Einrichten"), lambda: self.kachel.einstellen())
        if self.groesse == "s":
            for z, (i, n) in enumerate(namen):
                y = 14 + z * 47
                an = h.isoformat() in self.tage(i)
                f = self.FARBEN[i]
                hin = m.flaeche("h%d" % i, 10, y - 4, m.b - 20, 46, lambda i=i: self.haken(i, h.isoformat()))
                m.kreis(33, y + 18, 17, f if an else (*rgb(f)[:3], .30 if hin else .18))
                m.symbol("check" if an else self.BILDER[i], 23, y + 8, 20, "#ffffff" if an else f, 2.4)
                m.text(60, y + 2, n, 13, None, "halbfett", 92)
                s = self.serie(i)
                m.text(60, y + 19, _("1 Tag") if s == 1 else _("{n} Tage").format(n=s), 11.5, m.f.text2)
            return
        montag = h - timedelta(days=h.weekday())
        for t in range(7):
            m.text(150 + t * 27, 13, TAGE_KURZ[t], 10.5, m.f.text if t == h.weekday() else m.f.text2, "halbfett", ausrichtung="m")
        for z, (i, n) in enumerate(namen):
            y, f, da = 32 + z * 43, self.FARBEN[i], self.tage(i)
            m.text(16, y + 3, n, 13, None, "halbfett", 110)
            s = self.serie(i)
            m.symbol("flame", 15, y + 21, 12, f if s else m.f.text3, 2.4, voll=bool(s))
            m.text(31, y + 20, _("1 Tag") if s == 1 else _("{n} Tage").format(n=s), 11, m.f.text2)
            for t in range(7):
                tag = montag + timedelta(days=t)
                x, cy, an = 150 + t * 27, y + 18, tag.isoformat() in da
                hin = m.flaeche("t%d-%d" % (i, t), x - 13, cy - 16, 26, 32, lambda i=i, tag=tag: self.haken(i, tag.isoformat())) if tag <= h else 0
                m.kreis(x, cy, 10.5, f if an else (*rgb(f)[:3], .32 if hin else .16) if tag <= h else m.f.flaeche)
                if an:
                    m.symbol("check", x - 7, cy - 7, 14, "#ffffff", 3)
                elif tag == h:
                    m.cr.new_sub_path()
                    m.cr.arc(x, cy, 9.7, 0, 2 * math.pi)
                    m.cr.set_line_width(1.6)
                    m.farbe(f)
                    m.cr.stroke()


@dabei
class Trinken(Widget):
    art, gruppe, symbol, farbe, groessen = "trinken", "alltag", "glass-water", "#32ade6", "s"
    name = _("Wasserglas")
    text = _("Ein Klick je Glas, und das Wasser steigt. Am nächsten Tag beginnt es von vorn.")
    suche = "water trinken gesundheit glas"
    optionen = (Option("ziel", _("Gläser am Tag"), "zahl", 8, von=2, bis=20, schritt=1),)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.hub = 0.0
        self.pegel = None

    def takt(self):
        return self.mitternacht()

    def stand(self):
        return 5 if self.probe else self.opt.get("glaeser", 0) if self.opt.get("tag") == date.today().isoformat() else 0

    def dazu(self, n):
        alt = self.stand()
        neu = max(0, min(30, alt + n))
        self.opt["tag"] = date.today().isoformat()
        self.setze("glaeser", neu)

        def schritt(t):
            self.pegel = alt + (neu - alt) * t
            self.hub = (1 - t) * 5
            self.neu()

        def fertig():
            self.pegel, self.hub = None, 0.0
            self.neu()
        self.kachel.animieren(.9, schritt, fertig)

    def malen(self, m):
        n, ziel = self.stand(), self.o("ziel")
        a = min(1, (self.pegel if self.pegel is not None else n) / ziel)
        cr = m.cr
        y = m.h - (m.h - 26) * a
        phase = self.hub * 3
        for k, f in enumerate(((.20, .68, .90, .45), (.13, .55, .86, .95))):
            cr.move_to(0, m.h + 1)
            for i in range(42):
                x = i / 41 * m.b
                cr.line_to(x, y + math.sin(x / 24 + k * 2 + phase) * (2.5 + self.hub) - (3 if not k else 0) if a else m.h + 1)
            cr.line_to(m.b, m.h + 1)
            cr.close_path()
            cr.set_source(m.verlauf(0, y, 0, m.h, f, (*[c * .75 for c in f[:3]], f[3])))
            cr.fill()
        for i in range(7 if a > .15 else 0):                # Bläschen
            by = y + 14 + (i * 37 + 9) % max(8, m.h - y - 14)
            m.kreis(18 + (i * 47) % 128, by, 1.5 + i % 3, (1, 1, 1, .30))
        nass = y < 60
        m.flaeche("dazu", 0, 0, m.b, m.h, lambda: self.dazu(1))
        m.text(82, 58, n, 50, "#ffffff" if y < 58 else None, "fett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.text(82, 92, _("von {n} Gläsern").format(n=ziel), 12.5, (1, 1, 1, .9) if y < 92 else m.f.text2, "mittel", ausrichtung="m")
        del nass
        unten_nass = y < 124
        f, auf = ((1, 1, 1, .26), "#ffffff") if unten_nass else (None, None)
        m.knopf("weniger", 48, 118, 30, 30, lambda: self.dazu(-1), symbol="minus", farbe=f, auf=auf, symbolgroesse=14)
        m.knopf("mehr", 86, 118, 30, 30, lambda: self.dazu(1), symbol="plus", farbe=f, auf=auf, symbolgroesse=14)
