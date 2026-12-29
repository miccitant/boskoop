"""Dein Mac: Batterien, Auslastung, Speicherplatz, Netz, Schalter"""
import math
import os
import time

import cairo
from gi.repository import Gio, GLib

from .basis import Option, Widget, dabei
from .kern import (_, BLAU, GELB, GRUEN, INDIGO, LILA, MINT, ORANGE, PINK, ROT, TAGE_KURZ, ausgabe, bytes_text, dauer_wort, hat, mischen,
                   oeffnen, starten, uhrzeit, zahl)
from .quellen import Batterien, Bildschirmzeit, Platten, Prozesse, System, WlanName


def akkufarbe(g):
    return GRUEN if g["prozent"] > 20 or g["strom"] else (ORANGE if g["prozent"] > 10 else ROT)


@dabei
class Batterie(Widget):
    art, gruppe, symbol, farbe, groessen = "batterie", "mac", "battery-charging", GRUEN, "sm"
    name = _("Batterien")
    text = _("Dein Mac, dazu Maus, Tastatur, Kopfhörer und Handy, wenn sie ihren Stand verraten.")
    suche = "battery akku laden bluetooth"

    def anfang(self):
        self.q = self.quelle(Batterien)

    def klick(self):
        starten("boskoop-einstellungen", "batterie")

    def malen(self, m):
        d = self.quelle(Batterien).daten if self.probe else getattr(self, "q", None) and self.q.daten
        if not d:
            return m.leer("battery", _("Keine Batterie"), _("Geräte mit Akku erscheinen hier."))
        if self.groesse == "s" and len(d) == 1:
            g = d[0]
            m.ring(82, 74, 48, g["prozent"] / 100, akkufarbe(g), 10)
            m.symbol(g["symbol"], 69, 52, 26, None, 1.9)
            m.text(82, 90, "%d %%" % g["prozent"], 17, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
            if g["laedt"]:
                self.blitz(m, 82, 26, 9)
            return m.text(8, 136, self.rest(g), 11.5, m.f.text2, breite=148, ausrichtung="m")
        plaetze = [(47, 47), (117, 47), (47, 117), (117, 117)] if self.groesse == "s" else [(52 + i * 80, 66) for i in range(4)]
        r = 26 if self.groesse == "s" else 29
        for i, (x, y) in enumerate(plaetze):
            if i >= len(d):
                m.ring(x, y, r, 0, GRUEN, 6.5, m.f.flaeche)
                continue
            g = d[i]
            m.ring(x, y, r, g["prozent"] / 100, akkufarbe(g), 6.5)
            m.symbol(g["symbol"], x - 11, y - 11, 22, None, 1.9)
            if g["laedt"]:
                self.blitz(m, x, y - r, 7.5)
            if self.groesse == "m":
                m.text(x, 106, "%d %%" % g["prozent"], 16, None, "halbfett", ausrichtung="m", ziffern=True)
                m.text(x - 37, 128, g["name"], 10.5, m.f.text2, breite=74, ausrichtung="m")

    @staticmethod
    def blitz(m, x, y, r):
        m.kreis(x, y, r + 1.5, m.f.karte)
        m.symbol("zap", x - r * .8, y - r * .8, r * 1.6, GRUEN, 1.5, voll=True)

    @staticmethod
    def rest(g):
        if g["laedt"] and g["rest"]:
            return _("voll in {d}").format(d=dauer_wort(g["rest"] / 60))
        if g["strom"]:
            return _("am Netzteil")
        return _("noch {d}").format(d=dauer_wort(g["rest"] / 60)) if g["rest"] else g["name"]


class MitSystem(Widget):
    gruppe = "mac"

    def anfang(self):
        self.q = self.quelle(System)

    def daten(self):
        return self.quelle(System).daten if self.probe else getattr(self, "q", None) and self.q.daten

    def klick(self):
        starten("boskoop-einstellungen", "allgemein/tempo")


def ampel(a):
    return GRUEN if a < .6 else ORANGE if a < .85 else ROT


@dabei
class Auslastung(MitSystem):
    art, symbol, farbe, groessen = "auslastung", "cpu", BLAU, "sml"
    name = _("Auslastung")
    text = _("Was Prozessor und Speicher gerade leisten, und welches Programm am meisten braucht.")
    suche = "cpu ram prozessor arbeitsspeicher aktivitätsanzeige activity monitor istat temperatur"

    def anfang(self):
        super().anfang()
        if self.groesse == "l":
            self.p = self.quelle(Prozesse)

    def malen(self, m):
        d = self.daten()
        if not d:
            return m.leer("cpu", _("Auslastung"), _("Misst …"))
        g = self.groesse
        if g == "s":
            m.kopf("cpu", _("Prozessor"), BLAU)
            m.text(16, 36, "%d %%" % round(d["cpu"] * 100), 32, None, "halbfett", ziffern=True)
            m.kurve(0, 84, m.b, 38, d["verlauf"]["cpu"], BLAU, 0, max(.25, max(d["verlauf"]["cpu"] or [0])))
            m.cr.rectangle(0, 122, m.b, m.h - 122)
            m.farbe(BLAU, .03)
            m.cr.fill()
            m.text(16, 134, _("Speicher"), 11.5, m.f.text2)
            m.text(m.b - 16, 134, "%d %%" % round(d["ram"] * 100), 11.5, ampel(d["ram"]) if d["ram"] > .6 else m.f.text, "halbfett", ausrichtung="r",
                   ziffern=True)
            return
        ringe = [("cpu", _("Prozessor"), d["cpu"], "%d" % round(d["cpu"] * 100), "%", (BLAU, "#5ac8fa")),
                 ("memory-stick", _("Speicher"), d["ram"], "%d" % round(d["ram"] * 100), "%", (LILA, PINK))]
        if d["temp"] is not None:
            ringe.append(("thermometer", _("Wärme"), (d["temp"] - 25) / 75, "%d" % round(d["temp"]), "°C", (GELB, ORANGE, ROT)))
        b = (m.b - 16) / len(ringe)
        for i, (sym, name, a, w, e, f) in enumerate(ringe):
            x = 8 + (i + .5) * b
            m.ring(x, 68, 38, a, f[0], 8, verlauf=f)
            m.text(x, 63, w, 23, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
            m.text(x, 82, e, 10.5, m.f.text2, "mittel", ausrichtung="m", mitte_y=True)
            m.text(x, 119, name, 12, None, "halbfett", ausrichtung="m")
            zusatz = {"cpu": _("Last {n}").format(n=(d["last"] or ["0"])[0].replace(".", _(","))),
                      "memory-stick": _("{n} frei").format(n=bytes_text(d["ram_frei"])),
                      "thermometer": _("{n} U/min").format(n=d["luefter"][0]) if d["luefter"] else ""}[sym]
            m.text(x, 135, zusatz, 11, m.f.text2, ausrichtung="m", ziffern=True)
        if g == "l":
            m.linie(16, 164, m.b - 16, 164)
            p = self.quelle(Prozesse).daten if self.probe else self.p.daten if getattr(self, "p", None) else None
            m.text(16, 174, _("Fleißigste Programme"), 12, m.f.text2, "halbfett")
            for i, (name, a, ram) in enumerate((p or [])[:6]):
                y = 198 + i * 23
                m.text(16, y, name, 12.5, None, "mittel", 130)
                m.balken(150, y + 6, 84, 5, a, BLAU)
                m.text(274, y, "%d %%" % round(a * 100), 12, None, ausrichtung="r", ziffern=True)
                m.text(m.b - 16, y, bytes_text(ram, 0), 11, m.f.text2, ausrichtung="r", ziffern=True)


@dabei
class Waerme(MitSystem):
    art, symbol, farbe, groessen = "waerme", "fan", ORANGE, "s"
    name = _("Wärme und Lüfter")
    text = _("Wie warm ist der Prozessor, wie schnell dreht der Lüfter?")
    suche = "temperatur fan lüfter hitze grad"

    def malen(self, m):
        d = self.daten()
        if not d or d["temp"] is None:
            return m.leer("fan", _("Wärme"), _("Dieser Computer verrät seine Temperatur nicht.") if d else _("Misst …"))
        t = d["temp"]
        x, y, r = 82, 78, 54
        m.ring(x, y, r, (t - 25) / 75, ORANGE, 10, bogen=.75, verlauf=(GRUEN, GELB, ORANGE, ROT))
        m.text(x + 3, y - 4, "%d°" % round(t), 34, None, "halbfett", ausrichtung="m", mitte_y=True, ziffern=True)
        m.text(x, y + 22, _("kühl") if t < 50 else _("angenehm") if t < 70 else _("warm") if t < 88 else _("heiß"), 11.5, m.f.text2, "mittel",
               ausrichtung="m", mitte_y=True)
        if d["luefter"]:
            w = _("{n} U/min").format(n=d["luefter"][0])
            b = m.messen(w, 12, "mittel", ziffern=True)[0]
            m.symbol("fan", x - b / 2 - 11, 133, 14, m.f.text2, 2)
            m.text(x - b / 2 + 8, 133, w, 12, None, "mittel", ziffern=True)
        else:
            m.text(x, 133, _("Prozessor"), 12, None, "mittel", ausrichtung="m")


@dabei
class Speicherplatz(Widget):
    art, gruppe, symbol, farbe, groessen = "speicherplatz", "mac", "hard-drive", "#8e8e93", "sm"
    name = _("Speicherplatz")
    text = _("Wie viel ist auf dem Mac und auf angesteckten Laufwerken noch frei?")
    suche = "festplatte ssd disk storage usb stick"

    def anfang(self):
        self.q = self.quelle(Platten)

    def malen(self, m):
        d = self.quelle(Platten).daten if self.probe else getattr(self, "q", None) and self.q.daten
        if not d:
            return m.leer("hard-drive", _("Speicherplatz"), _("Misst …"))
        p = d[0]
        voll = 1 - p["frei"] / max(1, p["gesamt"])
        if self.groesse == "s":
            m.kopf("hard-drive", p["name"], m.f.text2)
            z = bytes_text(p["frei"], 0).split(" ")
            b = m.text(15, 40, z[0], 36, None, "halbfett", ziffern=True, eng=-1)[0]
            m.text(15 + b + 4, 60, z[1], 15, m.f.text2, "halbfett")
            m.text(16, 86, _("frei von {g}").format(g=bytes_text(p["gesamt"], 0)), 12, m.f.text2)
            self.stueck(m, 16, 122, m.b - 32, 14, voll)
            m.text(16, 141, _("{n} % belegt").format(n=round(voll * 100)), 10.5, m.f.text2, ziffern=True)
            m.flaeche("auf", 0, 0, m.b, m.h, lambda: oeffnen(p["ort"]))
            return
        n = min(3, len(d))
        h = (m.h - 24) / max(2, n)
        for i, p in enumerate(d[:3]):
            y, voll = 12 + (i + (0 if len(d) > 1 else .5)) * h, 1 - p["frei"] / max(1, p["gesamt"])
            if m.flaeche("p%d" % i, 8, y, m.b - 16, h, lambda p=p: oeffnen(p["ort"])):
                m.kasten(8, y, m.b - 16, h, 12, m.f.flaeche)
            g = 34 if n < 3 else 28
            m.marke("hard-drive", 18, y + (h - g) / 2, g, "#8e8e93" if p["ort"] == "/" else ORANGE)
            m.text(62, y + h / 2 - 18, p["name"], 13, None, "halbfett", 120)
            m.text(m.b - 20, y + h / 2 - 17, _("{n} frei").format(n=bytes_text(p["frei"], 0)), 12, m.f.text2, ausrichtung="r", ziffern=True)
            self.stueck(m, 62, y + h / 2 + 4, m.b - 82, 9, voll)

    @staticmethod
    def stueck(m, x, y, b, h, voll):
        m.kasten(x, y, b, h, h / 2.4, m.f.flaeche2)
        w = max(h, b * voll * m.a)
        m.rund(x, y, w, h, h / 2.4)
        f = (BLAU, "#5ac8fa") if voll < .8 else (ORANGE, GELB) if voll < .92 else (ROT, ORANGE)
        m.cr.set_source(m.verlauf(x, 0, x + b, 0, *f))
        m.cr.fill()


@dabei
class Netz(MitSystem):
    art, symbol, farbe, groessen = "netz", "wifi", INDIGO, "sm"
    name = _("Netzwerk")
    text = _("Was gerade durch die Leitung geht, hinein und hinaus.")
    suche = "network wlan internet geschwindigkeit download upload"

    def anfang(self):
        super().anfang()
        self.w = self.quelle(WlanName)

    def klick(self):
        starten("boskoop-einstellungen", "wlan")

    def malen(self, m):
        d = self.daten()
        w = (self.quelle(WlanName).daten if self.probe else self.w.daten if getattr(self, "w", None) else None) or {"art": "", "name": "…"}
        if w["art"] == "aus":
            return m.leer("wifi-off", _("Nicht verbunden"), _("Zum Verbinden hier klicken"))
        if not d:
            return m.leer("wifi", _("Netzwerk"), _("Misst …"))
        m.kopf("wifi" if w["art"] != "kabel" else "arrow-left-right", w["name"], INDIGO)
        rein, raus = d["verlauf"]["rein"], d["verlauf"]["raus"]
        hoch = max(5e4, max(rein or [0]), max(raus or [0]))
        if self.groesse == "s":
            for i, (sym, v, f) in enumerate((("arrow-down", d["rein"], INDIGO), ("arrow-up", d["raus"], PINK))):
                y = 40 + i * 28
                m.symbol(sym, 15, y + 3, 16, f, 2.8)
                m.text(36, y, bytes_text(v) + "/s", 16, None, "halbfett", ziffern=True)
            x, y, b, h = 0, 104, m.b, 60
        else:
            for i, (sym, v, f, n) in enumerate((("arrow-down", d["rein"], INDIGO, _("Laden")), ("arrow-up", d["raus"], PINK, _("Senden")))):
                x = 16 + i * 150
                m.symbol(sym, x, 43, 18, f, 2.8)
                m.text(x + 23, 38, bytes_text(v) + "/s", 19, None, "halbfett", ziffern=True)
                m.text(x + 24, 61, n, 11, m.f.text2)
            x, y, b, h = 0, 86, m.b, 78
        m.kurve(x, y, b, h, raus, PINK, 0, hoch, 1.6)
        m.kurve(x, y, b, h, rein, INDIGO, 0, hoch, 2)


def lies(pfad):
    try:
        with open(pfad, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


@dabei
class MeinMac(Widget):
    art, gruppe, symbol, farbe, groessen = "meinmac", "mac", "laptop", "#8e8e93", "sm"
    name = _("Mein Mac")
    text = _("Modell, Baujahr und wie lange er schon durchläuft. Ein kleiner Orden für alte Macs.")
    suche = "about this mac modell uptime laufzeit info"

    def takt(self):
        return self.naechste_minute()

    def klick(self):
        starten("boskoop-einstellungen", "allgemein/info")

    def anfang(self):
        self.modell()

    _mod = [None]

    def modell(self):
        """Name aus der Liste der Systemeinstellungen (dort steht sie nur einmal)"""
        if self._mod[0] is None:
            import re
            k = lies("/sys/class/dmi/id/product_name")
            text = lies("/usr/local/bin/boskoop-einstellungen") if k.startswith(("Mac", "iMac")) else ""
            t = re.search(r'"%s": "([^"]+)"' % re.escape(k), text)
            n = t[1] if t else k or _("Computer")
            if _("Zoll") != "Zoll":
                for a, b in (("Zoll", "inch"), ("Anfang", "Early"), ("Mitte", "Mid"), ("Ende", "Late")):
                    n = n.replace(a, b)
            self._mod[0] = (*(n.rstrip(")").split(" (", 1) if " (" in n else (n, "")), k)
        return self._mod[0]

    @staticmethod
    def geraet(m, x, y, b, art, bildfarben):
        """kleines MacBook oder iMac"""
        cr = m.cr
        h = b * .62
        alu, dunkel = ("#d4d6da", "#a5a8ae")
        if art == "imac":
            m.rund(x, y, b, h * 1.12, 5)
            m.farbe(alu)
            cr.fill()
            m.kasten(x + 3, y + 3, b - 6, h * .90 - 3, 3, "#111114")
            bx, by, bb, bh = x + 5, y + 5, b - 10, h * .90 - 8
            cr.move_to(x + b * .38, y + h * 1.12)
            cr.line_to(x + b * .62, y + h * 1.12)
            cr.line_to(x + b * .66, y + h * 1.34)
            cr.line_to(x + b * .34, y + h * 1.34)
            cr.close_path()
            cr.set_source(m.verlauf(0, y + h * 1.12, 0, y + h * 1.34, dunkel, alu))
            cr.fill()
        else:
            m.kasten(x + b * .08, y, b * .84, h * .90, 5, "#1a1a1d")
            bx, by, bb, bh = x + b * .08 + 3.5, y + 4, b * .84 - 7, h * .90 - 8
            m.rund(x, y + h * .88, b, h * .085, 3)
            cr.set_source(m.verlauf(0, y + h * .88, 0, y + h * .965, "#eceef0", dunkel))
            cr.fill()
            m.kasten(x + b * .42, y + h * .88, b * .16, h * .032, 1.5, dunkel)
        cr.rectangle(bx, by, bb, bh)
        cr.set_source(m.verlauf(bx, by, bx + bb, by + bh, *bildfarben))
        cr.fill()
        cr.save()
        cr.rectangle(bx, by, bb, bh)
        cr.clip()
        cr.set_source_rgba(1, 1, 1, .10)
        cr.move_to(bx + bb * .55, by)
        cr.line_to(bx + bb, by)
        cr.line_to(bx + bb, by + bh)
        cr.line_to(bx + bb * .25, by + bh)
        cr.fill()
        cr.restore()
        m.symbol("apple", bx + bb / 2 - bh * .19, by + bh * .31, bh * .38, (1, 1, 1, .92), 1.8)

    def malen(self, m):
        name, jahr, kennung = ("MacBook Pro", _("13 Zoll, Ende 2013"), "MacBookPro11,1") if self.probe else self.modell()
        try:
            lauf = 3 * 86400 + 5 * 3600 if self.probe else float(lies("/proc/uptime").split()[0])
        except (IndexError, ValueError):
            lauf = 0
        t, s = int(lauf // 86400), int(lauf // 3600 % 24)
        seit = (_("1 Tag") if t == 1 else _("{n} Tage").format(n=t)) if t else (dauer_wort(lauf / 60 if lauf < 3600 else s * 60))
        a = "imac" if kennung.startswith("iMac") else "buch"
        farben = (mischen(m.f.akzent, "#ffffff", .25), mischen(m.f.akzent, "#2a1040", .45))
        if self.groesse == "s":
            self.geraet(m, 37, 18, 90, a, farben)
            m.text(8, 86, name, 14, None, "halbfett", 148, ausrichtung="m")
            m.text(8, 105, jahr or kennung, 11, m.f.text2, breite=148, ausrichtung="m")
            m.text(8, 134, _("wach seit {d}").format(d=seit), 11, m.f.text2, breite=148, ausrichtung="m")
        else:
            self.geraet(m, 18, 38, 124, a, farben)
            x = 162
            m.text(x, 17, name, 17, None, "fett", m.b - x - 14)
            m.text(x, 39, jahr or kennung, 12, m.f.text2, breite=m.b - x - 14)
            ram = 8 if self.probe else round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30 + .3)
            s_ = os.statvfs("/")
            platz = 251e9 if self.probe else s_.f_blocks * s_.f_frsize
            for i, (n, w) in enumerate(((_("Speicher"), "%d GB" % ram), (_("Laufwerk"), bytes_text(platz, 0)), (_("Wach seit"), seit))):
                y = 72 + i * 25
                m.text(x, y, n, 12.5, m.f.text2)
                m.text(m.b - 18, y, w, 12.5, None, "halbfett", ausrichtung="r", ziffern=True)
                if i < 2:
                    m.linie(x, y + 20, m.b - 18, y + 20)


# ---------------------------------------------------------------- Schalter
class Schaltzustand:
    """liest und setzt, was das Kontrollzentrum auch kann"""
    W = {}

    @staticmethod
    def lesen(fertig):
        ausgabe(["sh", "-c", "echo wlan=$(nmcli radio wifi 2>/dev/null)\n"
                 "echo bt=$(rfkill -n -o TYPE,SOFT 2>/dev/null | grep '^bluetooth' | head -n1)\n"
                 "echo modus=$(xfconf-query -c xsettings -p /Net/ThemeName 2>/dev/null)\n"
                 "echo stoer=$(xfconf-query -c xfce4-notifyd -p /do-not-disturb 2>/dev/null)\n"
                 "echo wach=$(xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/presentation-mode 2>/dev/null)\n"
                 "echo kerze=$(boskoop-nachtschicht status 2>/dev/null | head -n1)\n"
                 "echo stumm=$(pactl get-sink-mute @DEFAULT_SINK@ 2>/dev/null)"],
                lambda t: fertig(Schaltzustand.deuten(t or "")))

    @staticmethod
    def deuten(t):
        w = dict(z.split("=", 1) for z in t.splitlines() if "=" in z)
        k = w.get("kerze", "").lower()
        return {"wlan": w.get("wlan") == "enabled", "bluetooth": w.get("bt", "").strip().endswith("unblocked") and
                not w.get("bt", "").strip().endswith(" blocked"),
                "dunkel": "dark" in w.get("modus", "").lower(), "stoeren": w.get("stoer") == "true", "wach": w.get("wach") == "true",
                "kerzenlicht": k.startswith(("an", "on", "ein")) or " an" in k or "aktiv" in k,
                "stumm": w.get("stumm", "").strip().lower().endswith(("yes", "ja"))}

    @staticmethod
    def setzen(was, an):
        janein = "true" if an else "false"
        starten(*{"wlan": ["nmcli", "radio", "wifi", "on" if an else "off"],
                  "bluetooth": ["rfkill", "unblock" if an else "block", "bluetooth"],
                  "dunkel": ["boskoop-einstellungen", "--modus", "dunkel" if an else "hell"],
                  "kerzenlicht": ["boskoop-nachtschicht", "an" if an else "aus"],
                  "stoeren": ["xfconf-query", "-c", "xfce4-notifyd", "-p", "/do-not-disturb", "-n", "-t", "bool", "-s", janein],
                  "wach": ["xfconf-query", "-c", "xfce4-power-manager", "-p", "/xfce4-power-manager/presentation-mode", "-n", "-t", "bool", "-s",
                           janein],
                  "stumm": ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1" if an else "0"]}[was])


@dabei
class Schalter(Widget):
    art, gruppe, symbol, farbe, groessen = "schalter", "mac", "settings-2", BLAU, "sm"
    name = _("Schalter")
    text = _("WLAN, Bluetooth, Dunkelmodus, Kerzenlicht und mehr mit einem Klick.")
    suche = "control center kontrollzentrum wlan bluetooth dunkelmodus nachtschicht nicht stören toggle"
    TEILE = [("wlan", "wifi", _("WLAN"), BLAU), ("bluetooth", "bluetooth", _("Bluetooth"), BLAU), ("dunkel", "moon", _("Dunkel"), INDIGO),
             ("kerzenlicht", "sun-moon", _("Kerzenlicht"), ORANGE), ("stoeren", "bell-off", _("Nicht stören"), LILA),
             ("wach", "coffee", _("Wachhalten"), "#a2845e"), ("stumm", "volume-x", _("Stumm"), ROT), ("sperren", "lock", _("Sperren"), "#8e8e93")]

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.z = {"wlan": True, "bluetooth": True, "dunkel": False, "stoeren": False, "wach": True} if self.probe else {}

    def takt(self):
        return time.time() + 15

    def _dran(self):
        self.lesen()
        self.planen()

    def aufwachen(self):
        super().aufwachen()
        self.lesen()

    def lesen(self):
        def da(z):
            if z != self.z:
                self.z = z
                self.neu()
        Schaltzustand.lesen(da)

    def tippen(self, was):
        if was == "sperren":
            starten("xflock4")
            return
        self.z[was] = not self.z.get(was)
        Schaltzustand.setzen(was, self.z[was])
        self.neu()
        GLib.timeout_add(2500, lambda: (self.lesen(), False)[1])

    def malen(self, m):
        s = self.groesse == "s"
        teile = self.TEILE[:4] if s else self.TEILE
        b = (m.b - 20) / (2 if s else 4)
        h = (m.h - 16) / 2
        for i, (was, sym, name, f) in enumerate(teile):
            x, y = 10 + i % (2 if s else 4) * b, 10 + i // (2 if s else 4) * h
            an, z = self.z.get(was), m.flaeche(was, x, y, b, h, lambda w=was: self.tippen(w))
            r = 21
            m.kreis(x + b / 2, y + 26, r, f if an else m.f.flaeche2)
            if z:
                m.kreis(x + b / 2, y + 26, r, (*m.f.text[:3], .10 if z == 1 else .22))
            m.symbol(sym, x + b / 2 - 10, y + 16, 20, "#ffffff" if an else m.f.text, 2)
            m.text(x + 1, y + 51, name, 10.5, m.f.text if an else m.f.text2, "mittel", b - 2, ausrichtung="m")


@dabei
class Zeit(Widget):
    art, gruppe, symbol, farbe, groessen = "bildschirmzeit", "mac", "hourglass", INDIGO, "sm"
    name = _("Bildschirmzeit")
    text = _("Wie lange du heute und in dieser Woche am Mac warst. Bleibt auf deinem Mac.")
    suche = "screen time nutzung pause"

    def anfang(self):
        self.q = self.quelle(Bildschirmzeit)

    def klick(self):
        starten("boskoop-einstellungen", "bildschirmzeit")

    def malen(self, m):
        d = self.quelle(Bildschirmzeit).daten if self.probe else getattr(self, "q", None) and self.q.daten
        if not d:
            return m.leer("hourglass", _("Bildschirmzeit"), _("Zählt …"))
        wt = 3 if self.probe else time.localtime().tm_wday
        s = self.groesse == "s"
        m.kopf("hourglass", _("Heute"), INDIGO)
        m.text(16, 32, dauer_wort(d[-1]), 20 if s else 24, None, "halbfett", m.b - 28)
        if s:
            x, y, b, h = 14, 68, m.b - 28, 66
        else:
            mit = sum(d) / len(d)
            m.text(16, 74, _("Schnitt pro Tag"), 11.5, m.f.text2)
            m.text(16, 90, dauer_wort(mit), 14, None, "mittel")
            if mit:
                ab = round((d[-1] / mit - 1) * 100)
                m.symbol("arrow-up" if ab > 0 else "arrow-down", 15, 121, 14, ORANGE if ab > 0 else GRUEN, 2.6)
                m.text(33, 120, _("{n} % zum Schnitt").format(n=abs(ab)), 11.5, m.f.text2)
            x, y, b, h = 192, 20, m.b - 210, 108
        hoch = max(60, max(d))
        sb = b / 7
        for i, w in enumerate(d):
            hh = max(3, h * w / hoch * m.a)
            m.kasten(x + i * sb + sb * .18, y + h - hh, sb * .64, hh, min(4, sb * .3), INDIGO if i == 6 else m.f.flaeche2)
            m.text(x + (i + .5) * sb, y + h + 4, TAGE_KURZ[(wt - 6 + i) % 7][:1 if s else 2], 10.5, m.f.text if i == 6 else m.f.text2,
                   "halbfett" if i == 6 else "normal", ausrichtung="m")
        if not s:
            schnitt = y + h - h * sum(d) / len(d) / hoch
            m.cr.set_dash([3, 3])
            m.linie(x, schnitt, x + b, schnitt, GRUEN, 1.3)
            m.cr.set_dash([])
